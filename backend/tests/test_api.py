import pytest
import soundfile as sf
from conftest import make_song
from fastapi.testclient import TestClient

from app import main
from app.audio_processing.audio_io import SR
from app.services.downloader import download_preview

SONGS = {"am": (124, 57, True), "c": (128, 60, False), "fsharp": (124, 54, False)}


@pytest.fixture
def client(monkeypatch, tmp_path):
    def fake_download(url, path):
        with open(path, "wb") as f:
            sf.write(f, make_song(*SONGS[url]), SR, format="WAV")
    monkeypatch.setattr(main, "download_preview", fake_download)
    monkeypatch.setattr(main, "DOWNLOAD_DIR", str(tmp_path))
    return TestClient(main.app)


def post(client, *names, mode="transition", anyway=False):
    tracks = [{"url": n, "title": n, "artist": "test"} for n in names]
    return client.post("/api/mix", json={"tracks": tracks, "mix_mode": mode, "anyway": anyway})


def test_mix_works_without_a_groq_key(client, tmp_path):
    first, second = post(client, "am", "c").json(), post(client, "am", "c").json()
    assert first["status"] == "success" and "126.0 BPM" in first["explanation"]
    assert first["mix_path"] != second["mix_path"]
    assert len(list(tmp_path.glob("mix_*.mp3"))) == 2


def test_clash_is_rejected_with_the_reason(client, tmp_path):
    result = post(client, "am", "fsharp").json()
    assert result["status"] == "rejected" and "keys clash (8A and 2B)" in result["explanation"]
    assert not list(tmp_path.glob("mix_*.mp3"))


def test_a_clash_can_be_mixed_anyway(client, tmp_path):
    result = post(client, "am", "fsharp", anyway=True).json()
    assert result["status"] == "success" and "semitone" in result["explanation"]
    assert len(list(tmp_path.glob("mix_*.mp3"))) == 1


@pytest.mark.parametrize("names,mode", [(["am"], "transition"), (["am"] * 7, "transition"), (["am"] * 3, "mashup")])
def test_wrong_number_of_songs(client, names, mode):
    assert post(client, *names, mode=mode).status_code == 400


@pytest.mark.parametrize("url", [
    "http://audio-ssl.itunes.apple.com/a.m4a",
    "https://127.0.0.1/a.m4a",
    "https://itunes.apple.com.evil.test/a.m4a",
    "file:///etc/hosts",
])
def test_only_itunes_links_are_fetched(url, tmp_path):
    with pytest.raises(ValueError, match="Only iTunes"):
        download_preview(url, str(tmp_path / "x"))


def test_chat_without_a_key_says_so(client):
    reply = client.post("/api/chat", json={"message": "hi"}).json()
    assert reply["actions"] == [] and "GROQ_API_KEY" in reply["response"]
