import os

from dotenv import load_dotenv

# Carga variables desde un archivo .env si existe (útil al correr fuera de Docker).
load_dotenv()

# Conexión a MongoDB. En Docker apunta al servicio "mongodb"; la base es recipes_db.
MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongodb:27017/recipes_db")

# URLs de los microservicios de sentimiento (nombres de servicio de Docker).
LOCAL_SENTIMENT_URL = os.getenv(
    "LOCAL_SENTIMENT_URL", "http://local_sentiment_service:5001/analyze"
)
GEMINI_SENTIMENT_URL = os.getenv(
    "GEMINI_SENTIMENT_URL", "http://gemini_sentiment_service:5002/analyze"
)

# Timeout (segundos) para las llamadas HTTP a los servicios de sentimiento.
SENTIMENT_TIMEOUT = float(os.getenv("SENTIMENT_TIMEOUT", "10"))
