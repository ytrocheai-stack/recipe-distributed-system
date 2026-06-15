"""
Lógica local de análisis de sentimiento basada en palabras clave (español).

NOTA: Esta función está aislada a propósito. Para reemplazarla por el modelo de
análisis de sentimiento hecho en clase, solo hay que sustituir el cuerpo de
`analyze(text)` manteniendo la misma firma y formato de retorno:
    {"sentiment": "positive | negative | neutral", "confidence": float}
"""
import unicodedata

POSITIVE_WORDS = [
    "buena", "bueno", "excelente", "deliciosa", "delicioso", "rica", "rico",
    "facil", "increible", "perfecta", "perfecto", "recomendable", "me gusto",
    "sabrosa", "sabroso", "espectacular", "maravillosa", "fantastica",
]

NEGATIVE_WORDS = [
    "mala", "malo", "horrible", "dificil", "fea", "feo", "asquerosa",
    "asqueroso", "quemada", "quemado", "salada", "salado", "no me gusto",
    "pesima", "pesimo", "terrible", "desagradable",
]


def _normalize(text):
    """Pasa a minúsculas y elimina acentos para comparar de forma robusta."""
    text = text.lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text


def _count_matches(text, words):
    return sum(1 for word in words if word in text)


def analyze(text):
    normalized = _normalize(text)

    negatives = _count_matches(normalized, NEGATIVE_WORDS)
    positives = _count_matches(normalized, POSITIVE_WORDS)

    # "no me gusto" contiene la subcadena "me gusto" (positiva); corrige el doble conteo.
    if "no me gusto" in normalized:
        positives = max(0, positives - normalized.count("no me gusto"))

    if positives > negatives:
        sentiment = "positive"
        strength = positives - negatives
    elif negatives > positives:
        sentiment = "negative"
        strength = negatives - positives
    else:
        sentiment = "neutral"
        strength = 0

    # Confianza simple: crece con la diferencia de coincidencias, con tope 0.95.
    if sentiment == "neutral":
        confidence = 0.5
    else:
        confidence = min(0.6 + 0.15 * strength, 0.95)

    return {"sentiment": sentiment, "confidence": round(confidence, 2)}
