import json
import os
import re

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

app = Flask(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
GEMINI_TIMEOUT = float(os.getenv("GEMINI_TIMEOUT", "20"))

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

VALID_SENTIMENTS = {"positive", "negative", "neutral"}

PROMPT_TEMPLATE = (
    "Eres un clasificador de sentimiento de reseñas de recetas. "
    "Clasifica el sentimiento del siguiente texto como positive, negative o neutral. "
    "Responde ÚNICAMENTE con un objeto JSON válido, sin texto adicional, con esta forma: "
    '{{"sentiment": "positive | negative | neutral", "confidence": number}} '
    "donde confidence es un número entre 0 y 1.\n\n"
    "Texto: {text}"
)


@app.route("/health", methods=["GET"])
def health():
    return (
        jsonify(
            {
                "service": "gemini_sentiment_service",
                "status": "ok",
                "api_key_configured": bool(GEMINI_API_KEY),
                "model": GEMINI_MODEL,
            }
        ),
        200,
    )


def _extract_json(text):
    """Intenta parsear JSON; si viene con texto extra, extrae el primer bloque {...}."""
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except ValueError:
            return None
    return None


@app.route("/analyze", methods=["POST"])
def analyze_endpoint():
    if not GEMINI_API_KEY:
        # No rompe el sistema: error claro y el camino 'local' sigue disponible.
        return jsonify({"error": "GEMINI_API_KEY is not configured"}), 503

    data = request.get_json(silent=True)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("text"), str)
        or not data["text"].strip()
    ):
        return jsonify({"error": "Field 'text' is required"}), 400

    prompt = PROMPT_TEMPLATE.format(text=data["text"])
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY,
    }

    try:
        response = requests.post(
            GEMINI_ENDPOINT, json=payload, headers=headers, timeout=GEMINI_TIMEOUT
        )
    except requests.exceptions.RequestException as exc:
        return jsonify({"error": f"Could not reach Gemini API: {exc}"}), 503

    if response.status_code != 200:
        return (
            jsonify(
                {
                    "error": "Gemini API returned an error",
                    "status": response.status_code,
                    "detail": response.text[:500],
                }
            ),
            502,
        )

    # Estructura esperada: candidates[0].content.parts[0].text
    try:
        body = response.json()
        generated_text = body["candidates"][0]["content"]["parts"][0]["text"]
    except (ValueError, KeyError, IndexError, TypeError):
        return jsonify({"error": "Unexpected Gemini API response structure"}), 502

    parsed = _extract_json(generated_text)
    if not isinstance(parsed, dict) or "sentiment" not in parsed:
        return jsonify({"error": "Could not parse sentiment from Gemini response"}), 502

    sentiment = str(parsed.get("sentiment", "")).lower().strip()
    if sentiment not in VALID_SENTIMENTS:
        return jsonify({"error": f"Gemini returned an invalid sentiment: {sentiment}"}), 502

    # Normaliza la confianza a [0, 1]; si no es numérica, usa un valor por defecto.
    try:
        confidence = float(parsed.get("confidence", 0.5))
    except (ValueError, TypeError):
        confidence = 0.5
    confidence = max(0.0, min(1.0, confidence))

    return (
        jsonify(
            {"sentiment": sentiment, "service": "gemini", "confidence": round(confidence, 2)}
        ),
        200,
    )


if __name__ == "__main__":
    # host=0.0.0.0 para ser accesible desde recipe_api dentro de la red de Docker.
    app.run(host="0.0.0.0", port=5002)
