import librosa
import numpy as np

from app.audio_processing.audio_io import SR, load_audio

HOP = 256  # about 6 ms per step
BINS = 48  # how finely a beat is divided when looking for the kick
MIN_BEAT_STRENGTH = 0.12  # noise scores about 0.08, and real songs 0.2 or more

PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Krumhansl-Schmuckler profiles: how strongly each note of the scale is heard in a key.
MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def find_beat(y: np.ndarray) -> tuple[float, float, bool]:
    """
    Returns (bpm, time of the first beat, whether the beat is clear enough to trust).

    Tempo: tries every tempo from 70 to 200 BPM and keeps the one the song's hits line up with best.
    Each hit becomes a point on a circle that turns once per beat. At the right tempo the hits land on
    the same side and add up; at a wrong one they spread out and cancel.

    First beat: with the tempo known, the kick drum says where in each beat the "one" falls. Hi-hats and
    guitars are often louder between the beats, so using every sound put some songs half a beat out.
    """
    kick = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP, fmax=150, n_mels=8)
    everything = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
    if kick.mean() <= 0 or everything.mean() <= 0:
        raise ValueError("One of the songs is silent. Try another one.")
    times = np.arange(len(kick)) * HOP / SR

    hits = kick / kick.mean() + everything / everything.mean()
    hits = (hits - hits.mean()) / (hits.std() * len(hits))

    def lined_up(bpm):
        return abs(np.exp(-2j * np.pi * times * bpm / 60) @ hits)

    def strength(bpm):
        return lined_up(bpm) + lined_up(bpm * 2)

    bpm = float(max(np.arange(70, 200, 0.05), key=strength))
    steady = bool(strength(bpm) >= MIN_BEAT_STRENGTH)
    # A song also lines up at double its tempo. If half fits well too, half is the real beat.
    if bpm >= 140 and strength(bpm / 2) > 0.65 * strength(bpm):
        bpm /= 2

    # Lay all the beats on top of each other and find where the kick is loudest.
    beat = 60 / bpm
    position = ((times / beat) % 1 * BINS).astype(int)
    loudness = np.bincount(position, kick, BINS) / np.maximum(1, np.bincount(position, minlength=BINS))
    smooth = loudness + np.roll(loudness, 1) + np.roll(loudness, -1)
    return bpm, float((np.argmax(smooth) + 0.5) / BINS * beat), steady


def detect_key(y: np.ndarray) -> str:
    """Compares the song's average chroma with all 24 major and minor keys and picks the closest."""
    chroma = librosa.feature.chroma_cqt(y=y, sr=SR).mean(axis=1)
    scores = {}
    for i, note in enumerate(PITCH_CLASSES):
        scores[f"{note} Major"] = np.corrcoef(chroma, np.roll(MAJOR_PROFILE, i))[0, 1]
        scores[f"{note} Minor"] = np.corrcoef(chroma, np.roll(MINOR_PROFILE, i))[0, 1]
    return max(scores, key=scores.get)


def find_drop(rms: np.ndarray, hop: int = 512) -> float:
    """Time of the loudest second. Averaging over a second stops one loud hit from winning."""
    window = max(1, min(len(rms), SR // hop))
    smooth = np.convolve(rms, np.ones(window) / window, mode="valid")
    return float(np.argmax(smooth) * hop / SR)


def analyze_audio(path: str) -> dict:
    y = load_audio(path).mean(axis=1)

    bpm, first_beat, steady = find_beat(y)
    rms = librosa.feature.rms(y=y)[0]
    return {
        "file_path": path,
        "bpm": round(bpm, 2),
        "first_beat": first_beat,
        "steady": steady,
        "key": detect_key(y),
        "energy": float(rms.mean()),
        "drop": find_drop(rms),
        "duration": len(y) / SR,
    }
