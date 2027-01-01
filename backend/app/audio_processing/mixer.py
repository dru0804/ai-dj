import numpy as np

from app.audio_processing.audio_io import SR, load_audio, save_mp3
from app.models.dj_optimizer import fold_tempo

CROSSFADE_BEATS = 8  # about 4 seconds
RISER_SECONDS = 4


def target_tempo(tracks: list[dict]) -> float:
    """The tempo everything is mixed at: halfway between the slowest and the fastest song."""
    tempos = [fold_tempo(t["bpm"], tracks[0]["bpm"]) for t in tracks]
    return (min(tempos) + max(tempos)) / 2


def prepare(track: dict, bpm: float, loudness: float) -> dict:
    """Loads a song at the mix's tempo and loudness. Times move with the speed, so they're rescaled."""
    speed = bpm / fold_tempo(track["bpm"], bpm)
    samples = load_audio(track["file_path"], speed)
    rms = float(np.sqrt(np.mean(samples**2)))
    return {
        "samples": samples * (loudness / max(rms, 1e-6)),
        "first_beat": track["first_beat"] / speed,
        "beat": 60 / track["bpm"] / speed,
        "drop": track["drop"] / speed,
    }


def make_riser() -> np.ndarray:
    """Four seconds of hiss and a rising tone that build up to the drop."""
    t = np.linspace(0, 1, RISER_SECONDS * SR)
    hiss = np.diff(np.random.default_rng(0).standard_normal(len(t)), prepend=0)  # diff removes the rumble
    tone = np.sin(2 * np.pi * np.cumsum(300 * 6**t) / SR)  # 300 Hz up to 1800 Hz
    sound = (0.06 * hiss + 0.05 * tone) * t**2
    return np.column_stack([sound, sound])


def add(base: np.ndarray, extra: np.ndarray, start: int) -> np.ndarray:
    """Lays extra over base from sample `start`, making base longer if it has to be."""
    end = start + len(extra)
    if end > len(base):
        base = np.vstack([base, np.zeros((end - len(base), 2), dtype=base.dtype)])
    base[start:end] += extra
    return base


def blend(tracks: list[dict]) -> np.ndarray:
    """Plays the songs one after another, crossfading over 8 beats with the beats lined up."""
    riser = make_riser()
    mix = tracks[0]["samples"]
    first_beat, beat = tracks[0]["first_beat"], tracks[0]["beat"]

    for track in tracks[1:]:
        # The new song starts on its own first beat, on top of the last beat that leaves room to fade.
        incoming = track["samples"][round(track["first_beat"] * SR):]
        fade_beats = CROSSFADE_BEATS * (2 if beat < 60 / 140 else 1)  # double time needs twice as many
        fade = min(round(fade_beats * beat * SR), len(incoming) // 2, len(mix) // 2)
        beats_before = int((len(mix) - fade - first_beat * SR) // (beat * SR))
        start = round((first_beat + beats_before * beat) * SR)

        # Equal-power curves: the volume doesn't dip in the middle of the fade.
        t = np.linspace(0, np.pi / 2, fade)[:, None]
        overlap = mix[start:start + fade] * np.cos(t) + incoming[:fade] * np.sin(t)
        mix = np.vstack([mix[:start], overlap, incoming[fade:]])

        drop = start + round((track["drop"] - track["first_beat"]) * SR)
        if drop >= len(riser):
            mix = add(mix, riser, drop - len(riser))
        first_beat, beat = start / SR, track["beat"]
    return mix


def overlay(lead: dict, under: dict) -> np.ndarray:
    """Plays both songs at once with their drops together, moved to the nearest beat."""
    beat = min(lead["beat"], under["beat"])
    shift = lead["drop"] - under["drop"]
    off_beat = under["first_beat"] + shift - lead["first_beat"]
    shift += round(off_beat / beat) * beat - off_beat

    lead_start, under_start = round(max(0, -shift) * SR), round(max(0, shift) * SR)
    mix = add(np.zeros((0, 2), dtype=np.float32), lead["samples"], lead_start)
    return add(mix, under["samples"] * 0.63, under_start)  # -4 dB, so the first song leads


def create_mix(playlist: list[dict], output_path: str, mode: str = "transition") -> float:
    """Mixes the playlist into an mp3 and returns the tempo it was mixed at."""
    bpm = target_tempo(playlist)
    loudness = float(np.mean([t["energy"] for t in playlist]))
    tracks = [prepare(t, bpm, loudness) for t in playlist]

    mix = overlay(*tracks) if mode == "mashup" else blend(tracks)
    peak = float(np.abs(mix).max())
    if peak > 0.97:
        mix = mix * (0.97 / peak)  # turn the whole mix down instead of letting it distort
    save_mp3(mix, output_path)
    return round(bpm, 1)
