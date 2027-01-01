import subprocess

import numpy as np
import pytest
import soundfile as sf
from conftest import make_song
from scipy.signal import butter, sosfiltfilt

from app.audio_processing.analyzer import analyze_audio
from app.audio_processing.audio_io import SR, load_audio
from app.audio_processing.mixer import create_mix


@pytest.fixture
def song(tmp_path):
    def make(bpm, root=57, minor=True, **options):
        path = tmp_path / f"{bpm}-{root}-{minor}.wav"
        sf.write(path, make_song(bpm, root, minor, **options), SR)
        return analyze_audio(str(path))
    return make


def kick_times(path):
    """Finds the kicks by their 60 Hz thump."""
    y = load_audio(str(path)).mean(axis=1)
    low = np.abs(sosfiltfilt(butter(4, 90, fs=SR, output="sos"), y))
    low = np.convolve(low, np.ones(441) / 441, "same")
    loud = low > 0.35 * low.max()
    times = np.flatnonzero(loud[1:] & ~loud[:-1]) / SR
    return times[np.diff(times, prepend=-1) > 0.15]  # one kick can cross the line twice


def off_grid(times, bpm):
    """How far each kick is from a steady beat, in seconds."""
    beat = 60 / bpm
    phase = np.angle(np.exp(2j * np.pi * times / beat).sum()) / (2 * np.pi) * beat
    return np.abs((times - phase + beat / 2) % beat - beat / 2)


@pytest.mark.parametrize("bpm", [93.3, 112, 124, 139.6, 147.7])
def test_tempo_is_precise(song, bpm):
    assert song(bpm)["bpm"] == pytest.approx(bpm, abs=0.3)


@pytest.mark.parametrize("root,minor,key", [(56, False, "G# Major"), (58, False, "A# Major"), (57, True, "A Minor")])
def test_key(song, root, minor, key):
    assert song(120, root, minor)["key"] == key


def test_kick_decides_where_the_beat_is(tmp_path):
    """Loud hi-hats between the beats used to pull the grid half a beat out."""
    y = make_song(124, 57, True)
    beat, rng = 60 / 124, np.random.default_rng(1)
    for k in range(50):
        i = int((0.37 + (k + 0.5) * beat) * SR)
        y[i:i + 2000] += np.diff(rng.standard_normal(2001)) * np.exp(-np.arange(2000) / 300)
    sf.write(tmp_path / "hats.wav", y / np.abs(y).max(), SR)
    first_beat = analyze_audio(str(tmp_path / "hats.wav"))["first_beat"]
    assert abs((first_beat - 0.37 + beat / 2) % beat - beat / 2) < 0.03


def test_silence_gives_a_clear_error(tmp_path):
    sf.write(tmp_path / "x.wav", np.zeros(SR * 20), SR)
    with pytest.raises(ValueError, match="silent"):
        analyze_audio(str(tmp_path / "x.wav"))


@pytest.fixture
def no_beat(tmp_path):
    """A slowly swelling chord, like a quiet intro."""
    t = np.arange(SR * 28) / SR
    chord = sum(np.sin(2 * np.pi * f * t) for f in (220, 277.2, 329.6)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
    chord += 0.05 * np.random.default_rng(0).standard_normal(len(t))
    sf.write(tmp_path / "pad.wav", 0.2 * chord, SR)
    return analyze_audio(str(tmp_path / "pad.wav"))


@pytest.mark.parametrize("mode", ["transition", "mashup"])
def test_a_song_without_a_beat_keeps_its_speed(song, no_beat, tmp_path, mode):
    assert not no_beat["steady"]
    assert create_mix([song(124), no_beat], str(tmp_path / "mix.mp3"), mode) is None
    seconds = len(load_audio(str(tmp_path / "mix.mp3"))) / SR
    if mode == "transition":
        assert seconds == pytest.approx(28 + 28 - 6, abs=0.1)


def test_beats_still_line_up_around_a_song_without_one(song, no_beat, tmp_path):
    assert create_mix([song(124), song(126), no_beat], str(tmp_path / "mix.mp3")) == pytest.approx(125, abs=0.2)


def test_reads_m4a_like_itunes_previews(tmp_path):
    sf.write(tmp_path / "a.wav", make_song(120, 57, True), SR)
    subprocess.run(["ffmpeg", "-v", "error", "-i", tmp_path / "a.wav", "-c:a", "aac", tmp_path / "a.m4a"], check=True)
    assert analyze_audio(str(tmp_path / "a.m4a"))["bpm"] == pytest.approx(120, abs=0.3)


@pytest.mark.parametrize("speed", [0.92, 1.03, 1.08])
def test_changing_speed_keeps_the_pitch(tmp_path, speed):
    t = np.arange(SR * 8) / SR
    sf.write(tmp_path / "tone.wav", 0.5 * np.sin(2 * np.pi * 440 * t), SR)
    y = load_audio(str(tmp_path / "tone.wav"), speed)[:, 0]
    assert len(y) / SR == pytest.approx(8 / speed, abs=0.1)
    assert np.argmax(np.abs(np.fft.rfft(y))) * SR / len(y) == pytest.approx(440, abs=1)


def test_moving_the_key_keeps_the_speed(tmp_path):
    t = np.arange(SR * 8) / SR
    sf.write(tmp_path / "tone.wav", 0.5 * np.sin(2 * np.pi * 440 * t), SR)
    y = load_audio(str(tmp_path / "tone.wav"), semitones=1)[:, 0]
    assert len(y) / SR == pytest.approx(8, abs=0.1)
    assert np.argmax(np.abs(np.fft.rfft(y))) * SR / len(y) == pytest.approx(466.2, abs=1)


@pytest.mark.parametrize("bpm1,bpm2", [(124, 126), (139.6, 147.7), (70, 140)])
def test_beats_line_up_through_a_transition(song, tmp_path, bpm1, bpm2):
    bpm = create_mix([song(bpm1), song(bpm2, lead_in=0.21)], str(tmp_path / "mix.mp3"))
    times = kick_times(tmp_path / "mix.mp3")
    assert len(times) > 50
    grid = bpm * 2 if bpm2 == 2 * bpm1 else bpm  # the double-time song also kicks between beats
    assert off_grid(times, grid).max() < 0.03


def test_beats_line_up_in_a_mashup(song, tmp_path):
    bpm = create_mix([song(124), song(128, lead_in=0.21)], str(tmp_path / "mix.mp3"), "mashup")
    assert off_grid(kick_times(tmp_path / "mix.mp3"), bpm).max() < 0.03


def test_every_song_in_the_deck_is_mixed(song, tmp_path):
    tracks = [song(120), song(122), song(124)]
    create_mix(tracks, str(tmp_path / "mix.mp3"))
    mix = load_audio(str(tmp_path / "mix.mp3"))
    assert 70 < len(mix) / SR < 84  # three 28 s songs, less two 4 s fades and the lead-ins
    assert np.abs(mix).max() <= 1.0
