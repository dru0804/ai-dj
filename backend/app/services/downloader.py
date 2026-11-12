import os
import requests
from typing import Optional
import uuid

from app.services.utils import DOWNLOAD_DIR, ensure_dir


def download_audio_from_url(url: str, output_filename: Optional[str] = None) -> str:
    """
    Downloads a raw audio file (e.g., .mp3, .wav) from a direct HTTP URL.
    """
    ensure_dir(DOWNLOAD_DIR)

    if not output_filename:
        output_filename = f"track_{uuid.uuid4().hex[:8]}"

    final_path = os.path.join(DOWNLOAD_DIR, f"{output_filename}.mp3")

    print(f"Downloading from {url} to {final_path}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()

    with open(final_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    return final_path
