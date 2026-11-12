import os

# backend/downloads/ — three levels up from app/services/utils.py
DOWNLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "downloads",
)

def ensure_dir(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path)
