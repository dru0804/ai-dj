"""
Checks tempo and key detection on well known songs, using their iTunes previews.

Run from backend/:  python -m scripts.evaluate
"""
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

import requests

from app.audio_processing.analyzer import analyze_audio
from app.models.dj_optimizer import CAMELOT_WHEEL, compatible_keys, fold_tempo
from app.services.downloader import download_preview

SONGS = [
    ("Levels", "Avicii", 126, "C# Minor"),
    ("Wake Me Up", "Avicii", 124, "B Minor"),
    ("One More Time", "Daft Punk", 123, "D Major"),
    ("Blinding Lights", "The Weeknd", 171, "F Minor"),
    ("Starboy", "The Weeknd", 186, "A Minor"),
    ("Get Lucky", "Daft Punk", 116, "F# Minor"),
    ("Titanium", "David Guetta", 126, "D# Major"),
    ("Uptown Funk", "Mark Ronson", 115, "D Minor"),
    ("Billie Jean", "Michael Jackson", 117, "F# Minor"),
    ("Shape of You", "Ed Sheeran", 96, "C# Minor"),
    ("Rolling in the Deep", "Adele", 105, "C Minor"),
    ("Clocks", "Coldplay", 131, "D# Major"),
    ("Dancing Queen", "ABBA", 101, "A Major"),
    ("Closer", "The Chainsmokers", 95, "G# Major"),
    ("Around the World", "Daft Punk", 121, "A Minor"),
    ("bad guy", "Billie Eilish", 135, "G Minor"),
]


def find_preview(title: str, artist: str) -> str | None:
    response = requests.get(
        "https://itunes.apple.com/search",
        params={"term": f"{title} {artist}", "entity": "song", "limit": 10},
        timeout=15,
    )
    for song in response.json()["results"]:
        name = song["trackName"].lower()
        if (name.startswith(title.lower()) and "remix" not in name
                and artist.lower() in song["artistName"].lower() and song.get("previewUrl")):
            return song["previewUrl"]
    return None


def compare_keys(found: str, expected: str) -> str:
    if found == expected:
        return "exact"
    fits = CAMELOT_WHEEL[found] in compatible_keys(CAMELOT_WHEEL[expected])
    return "one step away" if fits else "wrong"


def main():
    with tempfile.TemporaryDirectory() as folder:
        def fetch(item):
            i, (title, artist, *_) = item
            url = find_preview(title, artist)
            if url:
                download_preview(url, os.path.join(folder, str(i)))
            return bool(url)

        with ThreadPoolExecutor(4) as pool:
            ready = list(pool.map(fetch, enumerate(SONGS)))

        tempo_ok, keys = 0, {"exact": 0, "one step away": 0, "wrong": 0}
        for i, (title, _, bpm, key) in enumerate(SONGS):
            if not ready[i]:
                print(f"{title:20} no preview found")
                continue
            result = analyze_audio(os.path.join(folder, str(i)))
            found = fold_tempo(result["bpm"], bpm)
            good = abs(found / bpm - 1) < 0.015
            tempo_ok += good
            keys[compare_keys(result["key"], key)] += 1
            print(f"{title:20} {found:6.1f} BPM (listed {bpm}) {'ok   ' if good else 'WRONG'}  "
                  f"{result['key']:8} (listed {key}) {compare_keys(result['key'], key)}")
        print(f"\nTempo right: {tempo_ok} of {sum(ready)}. Key: {keys}")


if __name__ == "__main__":
    main()
