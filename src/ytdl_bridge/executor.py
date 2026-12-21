"""Background job dispatcher (replaces PowerShell subprocess calls)."""
import threading
from .pipeline import trigger_download as run_pipeline


def trigger_download_async(url: str) -> None:
    """Run the full pipeline in a background daemon thread."""
    thread = threading.Thread(
        target=run_pipeline,
        args=(url,),
        daemon=True,
        name=f"download-{url[-8:]}",  # short traceable name
    )
    thread.start()


# Alias to match old API
def trigger_download(url: str) -> None:
    """Public alias that kicks off a background download thread."""
    trigger_download_async(url)