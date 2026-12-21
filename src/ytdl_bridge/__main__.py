"""CLI entrypoint: `python -m ytdl_bridge`."""
import sys

from .app import create_app
from .config import settings


def main() -> None:
    """Run the Flask dev server (development only)."""
    app = create_app()
    app.run(host=settings.host, port=settings.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        main()
    else:
        print("Usage: python -m ytdl_bridge run", file=sys.stderr)
        sys.exit(1)
