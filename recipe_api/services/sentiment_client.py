import requests

from config import GEMINI_SENTIMENT_URL, LOCAL_SENTIMENT_URL, SENTIMENT_TIMEOUT

# Mapa de servicio -> URL del microservicio correspondiente.
_SERVICE_URLS = {
    "local": LOCAL_SENTIMENT_URL,
    "gemini": GEMINI_SENTIMENT_URL,
}

VALID_SERVICES = set(_SERVICE_URLS.keys())


class SentimentServiceError(Exception):
    """Error al comunicarse con un servicio de sentimiento (red o respuesta inválida)."""

    def __init__(self, message, status_code=503):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def analyze_sentiment(service, text):
    """
    Llama por HTTP al microservicio de sentimiento elegido ('local' o 'gemini').

    Devuelve un dict con al menos 'sentiment' y 'confidence'.
    Lanza SentimentServiceError si el servicio falla o no está disponible.
    """
    url = _SERVICE_URLS.get(service)
    if url is None:
        raise SentimentServiceError(f"Unknown sentiment service: {service}", status_code=400)

    try:
        response = requests.post(url, json={"text": text}, timeout=SENTIMENT_TIMEOUT)
    except requests.exceptions.RequestException as exc:
        # El servicio no respondió (caído, DNS, timeout, etc.) -> 503.
        raise SentimentServiceError(
            f"Sentiment service '{service}' is unavailable: {exc}", status_code=503
        )

    # Intenta parsear el cuerpo JSON de la respuesta (sea éxito o error).
    try:
        data = response.json()
    except ValueError:
        raise SentimentServiceError(
            f"Sentiment service '{service}' returned a non-JSON response", status_code=502
        )

    if response.status_code != 200:
        # El downstream devolvió un error controlado (p. ej. Gemini sin API key).
        detail = data.get("error", "unknown error") if isinstance(data, dict) else "unknown error"
        raise SentimentServiceError(
            f"Sentiment service '{service}' error: {detail}", status_code=503
        )

    if not isinstance(data, dict) or "sentiment" not in data:
        raise SentimentServiceError(
            f"Sentiment service '{service}' returned an invalid payload", status_code=502
        )

    return data
