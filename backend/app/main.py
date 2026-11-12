from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import os
import uvicorn
from dotenv import load_dotenv

# Load env variables (like GROQ_API_KEY)
load_dotenv()

from app.services.downloader import download_audio_from_url
from app.services.utils import DOWNLOAD_DIR, ensure_dir
from app.audio_processing.analyzer import analyze_audio
from app.models.dj_optimizer import optimize_playlist_order, calculate_transition_score
from app.llm.explanation import generate_transition_explanation, generate_track_suggestion, chat_with_dj
from app.audio_processing.transition import create_mix

app = FastAPI(
    title="AI DJ API",
    description="Backend API for the AI DJ app.",
    version="1.0.0"
)

# Serve downloads directory statically
ensure_dir(DOWNLOAD_DIR)
app.mount("/downloads", StaticFiles(directory=DOWNLOAD_DIR), name="downloads")

# Enable CORS for the Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, replace with frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MixRequest(BaseModel):
    audio_urls: List[str]
    crossfade_duration_ms: int = 4000
    mix_mode: str = "transition"

class ChatRequest(BaseModel):
    message: str
    deck: List[dict] = []
    history: List[dict] = []

@app.get("/")
def read_root():
    return {"status": "AI DJ Backend is running", "message": "Let's mix!"}

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    return chat_with_dj(req.deck, req.message, req.history)

@app.post("/api/mix")
def generate_dj_mix(request: MixRequest):
    """
    End-to-end pipeline:
    1. Downloads raw audio from URLs
    2. Analyzes BPM, Key, Energy
    3. Optimizes order for harmonic mixing
    4. Mixes them together with crossfades
    5. Generates LLM explanation
    """
    if len(request.audio_urls) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 tracks to mix.")
        
    try:
        # 1. Download
        downloaded_files = []
        for i, url in enumerate(request.audio_urls):
            print(f"Downloading {url}...")
            path = download_audio_from_url(url, f"track_{i}")
            downloaded_files.append(path)
            
        # 2. Analyze
        analyzed_tracks = []
        for file_path in downloaded_files:
            print(f"Analyzing {file_path}...")
            data = analyze_audio(file_path)
            analyzed_tracks.append(data)
            
        # 3. Optimize Order
        print("Optimizing playlist order...")
        optimized_playlist = optimize_playlist_order(analyzed_tracks)
        
        # Calculate match score between first two tracks
        match_score = 100.0
        if len(optimized_playlist) >= 2:
            match_score = calculate_transition_score(optimized_playlist[0], optimized_playlist[1])
            
        print(f"Match Score: {match_score:.1f}/100")
        
        # AI Set Curator Rejection
        if match_score < 60:
            print("Score too low! AI is rejecting the mix and suggesting an alternative...")
            suggestion = generate_track_suggestion(optimized_playlist[0], optimized_playlist[1], match_score)
            return {
                "status": "rejected",
                "match_score": match_score,
                "explanation": suggestion,
                "playlist_order": optimized_playlist
            }
        
        # 4. Generate Mix (Only if score >= 60)
        output_mix_path = os.path.join(DOWNLOAD_DIR, "final_mix.mp3")
        print(f"Creating audio mix with advanced DSP in {request.mix_mode.upper()} mode...")
        final_mix = create_mix(optimized_playlist, output_mix_path, request.crossfade_duration_ms, request.mix_mode)
        
        # 5. Explain
        print("Generating DJ explanation...")
        explanation = generate_transition_explanation(optimized_playlist)
        
        # Return URL instead of local path
        filename = os.path.basename(final_mix)
        mix_url = f"http://127.0.0.1:8000/downloads/{filename}"
        
        return {
            "status": "success",
            "mix_path": mix_url,
            "match_score": match_score,
            "explanation": explanation,
            "playlist_order": optimized_playlist
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
