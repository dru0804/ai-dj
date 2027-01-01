import os
import time

# backend/downloads/, three levels up from app/services/utils.py
DOWNLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "downloads",
)


def delete_old_mixes(max_age_seconds: int = 3600) -> None:
    """Every mix gets its own file, so finished ones are cleared after an hour."""
    for name in os.listdir(DOWNLOAD_DIR):
        path = os.path.join(DOWNLOAD_DIR, name)
        if name.startswith("mix_") and time.time() - os.path.getmtime(path) > max_age_seconds:
            os.remove(path)
