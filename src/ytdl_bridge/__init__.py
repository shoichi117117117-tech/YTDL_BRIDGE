"""ytdl-bridge: Flask API + background pipeline for YouTube audio ingestion."""
from .app import create_app

__all__ = ["create_app"]


def main() -> None:
    """CLI entrypoint: `ytdl-bridge` console script."""
    from .app import create_app
    from .config import settings

    app = create_app()
    app.run(host=settings.host, port=settings.port, debug=False, use_reloader=False)
