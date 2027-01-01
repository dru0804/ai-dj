import pytest

from app.models.dj_optimizer import CAMELOT_WHEEL, MIN_SCORE, best_order, compatible_keys, score_transition

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
KEYS = [f"{note} {mode}" for note in NOTES for mode in ("Major", "Minor")]


def track(bpm, key="A Minor", energy=0.2):
    return {"bpm": bpm, "key": key, "energy": energy}


def test_wheel_follows_the_circle_of_fifths():
    for i, note in enumerate(NOTES):
        assert CAMELOT_WHEEL[f"{note} Major"] == f"{(7 + 7 * i) % 12 + 1}B"
        assert CAMELOT_WHEEL[f"{note} Minor"] == f"{(7 + 7 * (i + 3)) % 12 + 1}A"


def test_compatible_keys_wrap_around_the_wheel():
    assert set(compatible_keys("12A")) == {"12A", "11A", "1A", "12B"}
    assert set(compatible_keys("1B")) == {"1B", "12B", "2B", "1A"}


@pytest.mark.parametrize("gap", [0, 2, 5, 7.9])
def test_close_tempos_pass_only_when_the_keys_fit(gap):
    for key1 in KEYS:
        for key2 in KEYS:
            result = score_transition(track(120, key1), track(120 * (1 + gap / 100), key2))
            assert (result["score"] >= MIN_SCORE) == result["keys_fit"]


def test_far_tempos_are_rejected_and_explained():
    result = score_transition(track(100), track(125))
    assert result["score"] < MIN_SCORE
    assert result["problems"] == ["the tempos are 25% apart"]


def test_half_time_counts_as_the_same_tempo():
    assert score_transition(track(70), track(140))["score"] == 100


def test_order_avoids_the_bad_transition():
    # 8A to 10A clashes, but 9A fits both, so it has to go in the middle.
    a, b, c = track(120, "A Minor"), track(120, "B Minor"), track(120, "E Minor")
    assert best_order([a, b, c])[1] is c


def test_order_keeps_the_users_choice_on_a_tie():
    a, b = track(126), track(124)
    assert best_order([a, b]) == [a, b]
