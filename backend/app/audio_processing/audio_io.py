"""Reading and writing audio through ffmpeg, so every format it knows (m4a, mp3, wav) works."""
import subprocess

import numpy as np

SR = 44100


def load_audio(path: str, speed: float = 1.0) -> np.ndarray:
    """
    Reads a file as stereo samples, shape (n, 2).

    speed > 1 plays it faster. ffmpeg's atempo filter changes the tempo but not the pitch, so the
    song stays in its own key.
    """
    command = ["ffmpeg", "-v", "error", "-i", path]
    if abs(speed - 1) > 1e-4:
        command += ["-filter:a", f"atempo={speed:.6f}"]
    command += ["-f", "f32le", "-ac", "2", "-ar", str(SR), "pipe:1"]
    result = subprocess.run(command, capture_output=True)
    if result.returncode != 0 or not result.stdout:
        raise ValueError(f"ffmpeg couldn't read the audio: {result.stderr.decode(errors='replace')[:200]}")
    return np.frombuffer(result.stdout, dtype=np.float32).reshape(-1, 2).copy()


def save_mp3(samples: np.ndarray, path: str) -> None:
    command = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "pipe:0",
               "-b:a", "192k", path]
    subprocess.run(command, input=samples.astype(np.float32).tobytes(), check=True, capture_output=True)
