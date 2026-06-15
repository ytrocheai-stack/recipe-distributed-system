from flask import Flask, jsonify, request

from sentiment import analyze

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "local_sentiment_service", "status": "ok"}), 200


@app.route("/analyze", methods=["POST"])
def analyze_endpoint():
    data = request.get_json(silent=True)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("text"), str)
        or not data["text"].strip()
    ):
        return jsonify({"error": "Field 'text' is required"}), 400

    result = analyze(data["text"])
    return (
        jsonify(
            {
                "sentiment": result["sentiment"],
                "service": "local",
                "confidence": result["confidence"],
            }
        ),
        200,
    )


if __name__ == "__main__":
    # host=0.0.0.0 para ser accesible desde recipe_api dentro de la red de Docker.
    app.run(host="0.0.0.0", port=5001)
