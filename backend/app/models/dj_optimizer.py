import math
from itertools import permutations

MIN_SCORE = 60

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

CAMELOT_WHEEL = {
    "B Major": "1B", "G# Minor": "1A",
    "F# Major": "2B", "D# Minor": "2A",
    "C# Major": "3B", "A# Minor": "3A",
    "G# Major": "4B", "F Minor": "4A",
    "D# Major": "5B", "C Minor": "5A",
    "A# Major": "6B", "G Minor": "6A",
    "F Major": "7B", "D Minor": "7A",
    "C Major": "8B", "A Minor": "8A",
    "G Major": "9B", "E Minor": "9A",
    "D Major": "10B", "B Minor": "10A",
    "A Major": "11B", "F# Minor": "11A",
    "E Major": "12B", "C# Minor": "12A",
}


def compatible_keys(camelot: str) -> list[str]:
    """Same key, one step either way round the wheel, and the relative major or minor."""
    number, letter = int(camelot[:-1]), camelot[-1]
    return [
        camelot,
        f"{(number - 2) % 12 + 1}{letter}",
        f"{number % 12 + 1}{letter}",
        f"{number}{'A' if letter == 'B' else 'B'}",
    ]


def transpose(key: str, semitones: int) -> str:
    note, mode = key.split()
    return f"{NOTES[(NOTES.index(note) + semitones) % 12]} {mode}"


def key_shift(key1: str, key2: str) -> int:
    """
    The smallest move, in semitones, that puts key2 next to key1 on the wheel.

    Neighbours on the wheel share all but one of their notes. 2 semitones is always enough.
    """
    def number(key):
        return int(CAMELOT_WHEEL[key][:-1])

    return next(n for n in (0, 1, -1, 2, -2) if (number(transpose(key2, n)) - number(key1)) % 12 in (0, 1, 11))


def fold_tempo(bpm: float, reference: float) -> float:
    """Half time and double time count as the same tempo: 70 BPM sits on top of 140."""
    return min((bpm / 2, bpm, bpm * 2), key=lambda b: abs(math.log2(b / reference)))


def score_transition(track1: dict, track2: dict) -> dict:
    """Scores going from track1 into track2 out of 100, and says what cost it points."""
    score = 100.0
    problems = []

    # Tempo only matters if both songs have a beat to follow. Without one, they just fade.
    steady = track1["steady"] and track2["steady"]
    bpm2 = fold_tempo(track2["bpm"], track1["bpm"]) if steady else track1["bpm"]
    tempo_gap = (max(track1["bpm"], bpm2) / min(track1["bpm"], bpm2) - 1) * 100
    if tempo_gap > 8:
        score -= tempo_gap * 3
        problems.append(f"the tempos are {tempo_gap:.0f}% apart")
    else:
        score -= tempo_gap

    camelot1, camelot2 = CAMELOT_WHEEL[track1["key"]], CAMELOT_WHEEL[track2["key"]]
    keys_fit = camelot2 in compatible_keys(camelot1)
    if keys_fit:
        score += 10
    else:
        score -= 45  # enough to fall below MIN_SCORE on its own
        problems.append(f"the keys clash ({camelot1} and {camelot2})")

    if track2["energy"] - track1["energy"] < -0.1:
        score -= 10
        problems.append("the second song is much quieter")

    return {
        "score": round(max(0.0, min(100.0, score)), 1),
        "tempo_gap": round(tempo_gap, 1),
        "keys_fit": keys_fit,
        "steady": steady,
        "problems": problems,
    }


def best_order(tracks: list[dict]) -> list[dict]:
    """
    Tries every order and keeps the one whose weakest transition is strongest, then the best total.
    The deck holds 6 songs at most, so that is 720 orders. A tie keeps the order the user chose.
    """
    n = len(tracks)
    scores = [[score_transition(a, b)["score"] for b in tracks] for a in tracks]

    def quality(order):
        steps = [scores[a][b] for a, b in zip(order, order[1:])]
        return min(steps), sum(steps)

    return [tracks[i] for i in max(permutations(range(n)), key=quality)]
