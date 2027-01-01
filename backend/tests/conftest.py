import numpy as np
import pytest

from app.audio_processing.audio_io import SR


def make_song(bpm: float, root: int, minor: bool, seconds: float = 28, lead_in: float = 0.37) -> np.ndarray:
    """A kick drum and a simple chord loop, so the right tempo, key and beat times are known."""
    y = np.zeros(int(seconds * SR))
    beat = 60 / bpm
    for k in range(int((seconds - lead_in) / beat)):
        i = int((lead_in + k * beat) * SR)
        t = np.arange(min(int(0.12 * SR), len(y) - i)) / SR
        y[i:i + len(t)] += 0.6 * np.sin(2 * np.pi * 60 * t) * np.exp(-30 * t)
        t = np.arange(min(int(beat * SR), len(y) - i)) / SR
        step = (0, 0, 0, 0, 5, 5, 7, 7)[k % 8]
        for note in (0, 3 if minor else 4, 7):
            pitch = 440 * 2 ** ((root + step + note - 69) / 12)
            y[i:i + len(t)] += 0.12 * np.sin(2 * np.pi * pitch * t) * np.exp(-2 * t)
    return y / np.abs(y).max() * 0.8


@pytest.fixture(autouse=True)
def no_groq_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
