from flask import Blueprint, jsonify, request

from db import (
    get_recipes_collection,
    get_reviews_collection,
    parse_object_id,
    serialize_recipe,
    utcnow,
)

recipes_bp = Blueprint("recipes", __name__)


def _validate_recipe_payload(data, partial=False):
    """
    Valida el cuerpo de una receta. Devuelve (clean_dict, error_message).
    Si partial=True (PUT), solo valida los campos presentes.
    """
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    clean = {}

    if not partial or "title" in data:
        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            return None, "Field 'title' is required and must be a non-empty string"
        clean["title"] = title.strip()

    if "description" in data:
        description = data.get("description")
        if description is not None and not isinstance(description, str):
            return None, "Field 'description' must be a string"
        clean["description"] = description

    for list_field in ("ingredients", "steps"):
        if list_field in data:
            value = data.get(list_field)
            if not isinstance(value, list):
                return None, f"Field '{list_field}' must be a list"
            clean[list_field] = value

    return clean, None


@recipes_bp.route("/recipes", methods=["POST"])
def create_recipe():
    data = request.get_json(silent=True)
    clean, error = _validate_recipe_payload(data, partial=False)
    if error:
        return jsonify({"error": error}), 400

    now = utcnow()
    document = {
        "title": clean["title"],
        "description": clean.get("description", ""),
        "ingredients": clean.get("ingredients", []),
        "steps": clean.get("steps", []),
        "created_at": now,
        "updated_at": now,
    }
    result = get_recipes_collection().insert_one(document)
    document["_id"] = result.inserted_id
    return jsonify(serialize_recipe(document)), 201


@recipes_bp.route("/recipes", methods=["GET"])
def list_recipes():
    recipes = [serialize_recipe(doc) for doc in get_recipes_collection().find()]
    return jsonify(recipes), 200


@recipes_bp.route("/recipes/<recipe_id>", methods=["GET"])
def get_recipe(recipe_id):
    oid = parse_object_id(recipe_id)
    if oid is None:
        return jsonify({"error": "Invalid recipe id"}), 400
    doc = get_recipes_collection().find_one({"_id": oid})
    if doc is None:
        return jsonify({"error": "Recipe not found"}), 404
    return jsonify(serialize_recipe(doc)), 200


@recipes_bp.route("/recipes/<recipe_id>", methods=["PUT"])
def update_recipe(recipe_id):
    oid = parse_object_id(recipe_id)
    if oid is None:
        return jsonify({"error": "Invalid recipe id"}), 400

    data = request.get_json(silent=True)
    clean, error = _validate_recipe_payload(data, partial=True)
    if error:
        return jsonify({"error": error}), 400
    if not clean:
        return jsonify({"error": "No valid fields to update"}), 400

    clean["updated_at"] = utcnow()
    collection = get_recipes_collection()
    result = collection.update_one({"_id": oid}, {"$set": clean})
    if result.matched_count == 0:
        return jsonify({"error": "Recipe not found"}), 404

    doc = collection.find_one({"_id": oid})
    return jsonify(serialize_recipe(doc)), 200


@recipes_bp.route("/recipes/<recipe_id>", methods=["DELETE"])
def delete_recipe(recipe_id):
    oid = parse_object_id(recipe_id)
    if oid is None:
        return jsonify({"error": "Invalid recipe id"}), 400

    result = get_recipes_collection().delete_one({"_id": oid})
    if result.deleted_count == 0:
        return jsonify({"error": "Recipe not found"}), 404

    # Borrado en cascada: elimina también las reseñas asociadas a la receta.
    deleted_reviews = get_reviews_collection().delete_many({"recipe_id": oid})
    return (
        jsonify(
            {
                "message": "Recipe deleted",
                "recipe_id": recipe_id,
                "deleted_reviews": deleted_reviews.deleted_count,
            }
        ),
        200,
    )
