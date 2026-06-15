from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient

from config import MONGO_URI

# Cliente único a nivel de módulo: pymongo es thread-safe y abre la conexión de
# forma perezosa (no se conecta hasta la primera operación real).
_client = MongoClient(MONGO_URI)


def get_db():
    """Devuelve la base de datos por defecto definida en MONGO_URI (recipes_db)."""
    return _client.get_default_database()


def get_recipes_collection():
    return get_db()["recipes"]


def get_reviews_collection():
    return get_db()["reviews"]


def ping():
    """Verifica la conexión con MongoDB. Lanza excepción si no responde."""
    _client.admin.command("ping")
    return True


def utcnow():
    return datetime.now(timezone.utc)


def parse_object_id(value):
    """Convierte una cadena a ObjectId. Devuelve None si no es un ObjectId válido."""
    if not ObjectId.is_valid(value):
        return None
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def _iso(value):
    """Convierte datetime a ISO 8601; deja el valor igual si no es datetime."""
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def serialize_recipe(doc):
    """Convierte un documento de receta de Mongo a un dict JSON-serializable."""
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "title": doc.get("title"),
        "description": doc.get("description"),
        "ingredients": doc.get("ingredients", []),
        "steps": doc.get("steps", []),
        "created_at": _iso(doc.get("created_at")),
        "updated_at": _iso(doc.get("updated_at")),
    }


def serialize_review(doc):
    """Convierte un documento de reseña de Mongo a un dict JSON-serializable."""
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "recipe_id": str(doc["recipe_id"]),
        "author": doc.get("author"),
        "comment": doc.get("comment"),
        "sentiment_service": doc.get("sentiment_service"),
        "sentiment": doc.get("sentiment"),
        "confidence": doc.get("confidence"),
        "created_at": _iso(doc.get("created_at")),
    }
