"""Flask API for ytdl-bridge."""
from flask import Flask, jsonify, request

from .config import settings
from .executor import trigger_download_async


def create_app() -> Flask:
    """Factory function to create the Flask app (for gunicorn)."""
    app = Flask(__name__)

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        return response

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({"status": "online", "service": "ytdl-bridge"}), 200

    @app.route("/download", methods=["POST"])
    def download_route():
        data = request.get_json() or {}
        url = data.get("url")

        if not url:
            return jsonify({"error": "No URL provided"}), 400

        try:
            trigger_download_async(url)
            return (
                jsonify(
                    {
                        "status": "success",
                        "message": "Download triggered in background",
                        "url": url,
                    }
                ),
                202,
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return app


# Module-level app instance for gunicorn (created once at import time)
app = create_app()


# For direct `python -m ytdl_bridge.app` invocation (development only)
# Gunicorn should use `ytdl_bridge.app:app` which uses the module-level `app`
if __name__ == "__main__":
    # In production, use gunicorn --workers 1 --threads 4 ytdl_bridge.app:app
    # This block is only for local development with the Flask dev server
    app.run(host=settings.host, port=settings.port, debug=False, use_reloader=False)
