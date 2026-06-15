from flask import Blueprint, jsonify, request

from db import (
    get_recipes_collection,
    get_reviews_collection,
    parse_object_id,
    serialize_review,
    utcnow,
)
from services.sentiment_client import (
    VALID_SERVICES,
    SentimentServiceError,
    analyze_sentiment,
)

reviews_bp = Blueprint("reviews", __name__)

VALID_SENTIMENTS = {"positive", "negative", "neutral"}


@reviews_bp.route("/recipes/<recipe_id>/reviews", methods=["POST"])
def create_review(recipe_id):
    oid = parse_object_id(recipe_id)
    if oid is None:
        return jsonify({"error": "Invalid recipe id"}), 400

    # La receta debe existir antes de agregarle una reseña.
    if get_recipes_collection().find_one({"_id": oid}) is None:
        return jsonify({"error": "Recipe not found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    author = data.get("author")
    comment = data.get("comment")
    if not isinstance(author, str) or not author.strip():
        return jsonify({"error": "Field 'author' is required"}), 400
    if not isinstance(comment, str) or not comment.strip():
        return jsonify({"error": "Field 'comment' is required"}), 400

    # 'local' por defecto; solo se permiten 'local' o 'gemini'.
    sentiment_service = data.get("sentiment_service", "local")
    if sentiment_service not in VALID_SERVICES:
        return (
            jsonify(
                {
                    "error": "Field 'sentiment_service' must be one of: "
                    + ", ".join(sorted(VALID_SERVICES))
                }
            ),
            400,
        )

    # Llama por HTTP al microservicio de sentimiento elegido.
    try:
        result = analyze_sentiment(sentiment_service, comment)
    except SentimentServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    document = {
        "recipe_id": oid,
        "author": author.strip(),
        "comment": comment.strip(),
        "sentiment_service": sentiment_service,
        "sentiment": result.get("sentiment"),
        "confidence": result.get("confidence"),
        "created_at": utcnow(),
    }
    inserted = get_reviews_collection().insert_one(document)
    document["_id"] = inserted.inserted_id
    return jsonify(serialize_review(document)), 201


@reviews_bp.route("/recipes/<recipe_id>/reviews", methods=["GET"])
def list_recipe_reviews(recipe_id):
    oid = parse_object_id(recipe_id)
    if oid is None:
        return jsonify({"error": "Invalid recipe id"}), 400
    if get_recipes_collection().find_one({"_id": oid}) is None:
        return jsonify({"error": "Recipe not found"}), 404

    reviews = [
        serialize_review(doc) for doc in get_reviews_collection().find({"recipe_id": oid})
    ]
    return jsonify(reviews), 200


@reviews_bp.route("/reviews", methods=["GET"])
def list_all_reviews():
    query = {}
    sentiment = request.args.get("sentiment")
    if sentiment is not None:
        if sentiment not in VALID_SENTIMENTS:
            return (
                jsonify(
                    {
                        "error": "Query 'sentiment' must be one of: "
                        + ", ".join(sorted(VALID_SENTIMENTS))
                    }
                ),
                400,
            )
        query["sentiment"] = sentiment

    reviews = [serialize_review(doc) for doc in get_reviews_collection().find(query)]
    return jsonify(reviews), 200
