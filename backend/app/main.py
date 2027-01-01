import logging
import os
import tempfile
import uuid
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.audio_processing.analyzer import analyze_audio
from app.audio_processing.mixer import create_mix
from app.llm.explanation import chat_with_dj, explain_mix, explain_rejection
from app.models.dj_optimizer import CAMELOT_WHEEL, MIN_SCORE, best_order, key_shift, score_transition, transpose
from app.services.downloader import download_preview
from app.services.utils import DOWNLOAD_DIR, delete_old_mixes

load_dotenv()
log = logging.getLogger(__name__)

MAX_TRACKS = 6

app = FastAPI(title="AI DJ API")

os.makedirs(DOWNLOAD_DIR, exist_ok=True)
app.mount("/downloads", StaticFiles(directory=DOWNLOAD_DIR), name="downloads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("FRONTEND_URL", "http://localhost:4040,http://127.0.0.1:4040").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class TrackIn(BaseModel):
    url: str
    title: str
    artist: str


class MixRequest(BaseModel):
    tracks: list[TrackIn]
    mix_mode: Literal["transition", "mashup"] = "transition"
    anyway: bool = False  # mix even if the score is too low, moving keys so they fit


class ChatRequest(BaseModel):
    message: str
    deck: list[dict] = []
    history: list[dict] = []


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.post("/api/chat")
def chat(request: ChatRequest):
    return chat_with_dj(request.deck, request.message, request.history)


@app.post("/api/mix")
def mix(request: MixRequest):
    """Downloads the previews, analyzes them, picks an order, and mixes them if every step fits."""
    if not 2 <= len(request.tracks) <= MAX_TRACKS:
        raise HTTPException(400, f"Add between 2 and {MAX_TRACKS} songs.")
    if request.mix_mode == "mashup" and len(request.tracks) != 2:
        raise HTTPException(400, "A mashup needs exactly 2 songs.")

    try:
        with tempfile.TemporaryDirectory() as folder:
            tracks = []
            for i, track in enumerate(request.tracks):
                path = os.path.join(folder, str(i))
                download_preview(track.url, path)
                tracks.append({**analyze_audio(path), "title": track.title, "artist": track.artist})

            # In a mashup both songs play together, so the first one in the deck stays the lead.
            playlist = tracks if request.mix_mode == "mashup" else best_order(tracks)
            transitions = [score_transition(a, b) for a, b in zip(playlist, playlist[1:])]
            score = min(t["score"] for t in transitions)
            if request.anyway:
                for a, b in zip(playlist, playlist[1:]):
                    b["shift"] = key_shift(transpose(a["key"], a.get("shift", 0)), b["key"])
            result = {
                "match_score": score,
                "tracks": [
                    {"title": t["title"], "artist": t["artist"], "bpm": t["bpm"] if t["steady"] else None, "key": t["key"],
                     "camelot": CAMELOT_WHEEL[t["key"]]}
                    for t in playlist
                ],
                "transitions": transitions,
            }
            if score < MIN_SCORE and not request.anyway:
                return {**result, "status": "rejected", "explanation": explain_rejection(playlist, transitions)}

            delete_old_mixes()
            name = f"mix_{uuid.uuid4().hex}.mp3"
            bpm = create_mix(playlist, os.path.join(DOWNLOAD_DIR, name), request.mix_mode)
            return {
                **result,
                "status": "success",
                "bpm": bpm,
                "mix_path": f"/downloads/{name}",
                "explanation": explain_mix(playlist, transitions, bpm),
            }
    except ValueError as error:  # something wrong with a song, worded for the user
        raise HTTPException(400, str(error)) from error
    except Exception as error:
        log.exception("Mix failed")
        raise HTTPException(500, "Something went wrong while mixing. Try again.") from error
