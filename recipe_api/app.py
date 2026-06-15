from flask import Flask, jsonify

from db import ping
from routes.recipes import recipes_bp
from routes.reviews import reviews_bp


def create_app():
    app = Flask(__name__)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(reviews_bp)

    @app.route("/health", methods=["GET"])
    def health():
        # Verifica que el servicio esté vivo e intenta confirmar la conexión a MongoDB.
        try:
            ping()
            mongo_ok = True
        except Exception:
            mongo_ok = False

        status_code = 200 if mongo_ok else 503
        return (
            jsonify(
                {
                    "service": "recipe_api",
                    "status": "ok" if mongo_ok else "degraded",
                    "mongodb": "connected" if mongo_ok else "unreachable",
                }
            ),
            status_code,
        )

    # Respuestas de error consistentes en JSON.
    @app.errorhandler(400)
    def bad_request(_error):
        return jsonify({"error": "Bad request"}), 400

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def server_error(_error):
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    # host=0.0.0.0 para ser accesible desde otros contenedores y desde el host.
    app.run(host="0.0.0.0", port=5000)
