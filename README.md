# AI DJ

A web app that takes two commercial songs, figures out their tempo and musical key using signal processing, checks if they actually sound good together on the Camelot Wheel, and mixes them automatically.

If the tracks clash too hard, the AI refuses to mix them and suggests a better song to pair with your first track. It also comes with **DJ Bro**, a chat co-pilot that can search tracks, queue up your deck, flip between transition and mashup modes, and fire off a mix for you.

![AI DJ Web Interface](./docs/screenshot.jpg)

---

## How the Pipeline Works

![AI DJ Pipeline Architecture](./docs/pipeline.svg)

When you add two songs to your deck and hit **Generate Mix**, here is what happens under the hood:

1. **Audio Fetching**: The frontend pulls 30-second M4A previews from the iTunes Search API and sends the audio URLs to the FastAPI backend.
2. **BPM, Key & Energy Analysis (`librosa`)**:
   - **Tempo**: Extracts the onset strength envelope and runs dynamic programming beat tracking to get the BPM.
   - **Musical Key**: Computes a 12-bin Constant-Q Transform (CQT) chromagram and correlates it against all 24 Krumhansl-Schmuckler Major and Minor tonal profiles to find the root note and scale.
   - **Energy & Drop Detection**: Calculates frame-level RMS energy to measure overall loudness and pinpoint the exact millisecond of the biggest beat drop.
3. **Camelot Wheel Scoring**:
   - Converts each track's key into Camelot notation (`1A`–`12B`, e.g., `A Minor` → `8A`, `C Major` → `8B`).
   - Scores the pair out of `100` based on BPM difference (gentle penalty up to 8% difference, steep penalty past 8%), key compatibility (same key, ±1 step on the wheel, or relative major/minor), and energy flow. Clashing keys cost 45 points, so a key clash is rejected even when the tempos match.
   - **Curator Gate (`Score < 60`)**: If the score drops below 60, the backend skips rendering a trainwreck mix and asks Llama 3.1 to recommend a real song that matches Track 1's BPM and Camelot key.
4. **Audio Mixing (`pydub`)**:
   - Instead of using a phase vocoder (which makes full songs sound metallic and watery), both tracks are speed-shifted like a vinyl turntable to meet at their midway BPM.
   - **Transition Mode**: Crossfades Track 1 into Track 2 and overlays a 4-second EDM riser FX timed to finish right as Track 2 hits its energy peak.
   - **Mashup (Overlay) Mode**: Finds the energy peak of both tracks, recalculates their timestamps after the tempo shift, pads the earlier track with silence so both drops land on the exact same millisecond, and layers them together.
5. **DJ Commentary (`Groq / Llama 3.1`)**: Generates a technical breakdown of why the transition works (or why it was rejected) and streams the finished `final_mix.mp3` back to the browser.

---

## Sample Outputs

### Backend Console Trace

```text
Downloading https://audio-ssl.itunes.apple.com/.../mzaf_17425013564667354136.plus.aac.p.m4a...
Downloading https://audio-ssl.itunes.apple.com/.../mzaf_3672811142100052985.plus.aac.p.m4a...
Analyzing backend/downloads/track_0.mp3...
Analyzing backend/downloads/track_1.mp3...
Optimizing playlist order...
Match Score: 94.3/100
Creating audio mix with advanced DSP in TRANSITION mode...
   Vinyl-style speed shift to 143.665 BPM (1.03x)
   Vinyl-style speed shift to 143.665 BPM (0.97x)
   Found energy drop at 15011ms
Pre-fetching Professional DJ FX Riser...
   Overlaying Real EDM Riser FX leading up to the drop...
Exporting mix to backend/downloads/final_mix.mp3...
Generating DJ explanation...
INFO:     127.0.0.1:62266 - "POST /api/mix HTTP/1.1" 200 OK
```

### AI Analysis Console (Accepted Mix — `94% Match`)

```text
DJ_BOT@Llama3 ~ % mix_analyzer --verbose

What is up fam, this transition is pure mathematical perfection! We are kicking things off with
track_0 at 139.6 BPM in A Minor (8A on the Camelot Wheel) and gliding right into track_1 at
147.7 BPM in C Major (8B).

Because 8A and 8B are relative minor and major keys, they share the exact same pitch classes—zero
harmonic clash! Our DSP engine meets both tracks right in the middle at 143.7 BPM using a subtle
3% vinyl pitch shift, keeping the transients crisp without any phase-vocoder artifacts. Right as
the 4-second riser sweeps into the 15.0s mark, track_1 hits its RMS energy peak (0.24) for a
seamless drop!
```

> **Known issue:** the "zero harmonic clash" line above is wrong for this pair. Changing speed also
> changes pitch: meeting at 143.7 BPM moves track_0 up about half a semitone and track_1 down about
> half, so they end up about a semitone apart. The match score uses the original keys, so it doesn't
> catch this yet.

### Curator Rejection (`Score < 60`)

Scores from `calculate_transition_score` for a few pairs at the same energy. Anything under 60 is not
mixed, and Llama suggests another song instead.

| Track 1 | Track 2 | Score | Result |
|---|---|---|---|
| 124 BPM, A Minor (8A) | 126 BPM, C Major (8B) | 100 | Mixed |
| 124 BPM, A Minor (8A) | 126 BPM, F# Major (2B) | 53.4 | Rejected: keys clash |
| 100 BPM, A Minor (8A) | 120 BPM, A Minor (8A) | 50 | Rejected: tempo too far apart |
| 92 BPM, F# Minor (11A) | 128 BPM, C Major (8B) | 0 | Rejected: both |

### DJ Bro Chat Actions

When you chat with **DJ Bro**, the backend returns both a reply and an array of UI commands that the frontend executes automatically:

```json
{
  "response": "Gotchu bro! Cleared the deck, loaded up Starboy and Levels, and flipped to Mashup mode.",
  "actions": [
    { "type": "CLEAR_DECK" },
    { "type": "SEARCH_AND_ADD", "payload": "Starboy The Weeknd" },
    { "type": "SEARCH_AND_ADD", "payload": "Levels Avicii" },
    { "type": "SET_MIX_MODE", "payload": "mashup" }
  ]
}
```

---

## Project Structure

```text
ai-dj/
├── docs/
│   ├── pipeline.svg                # System & DSP pipeline diagram
│   └── screenshot.jpg              # UI screenshot
├── backend/                        # FastAPI + Python DSP backend (port 8000)
│   ├── app/
│   │   ├── audio_processing/
│   │   │   ├── analyzer.py         # Librosa BPM, CQT key & RMS energy analysis
│   │   │   └── transition.py       # Pydub vinyl speed-shift, drop alignment & riser FX
│   │   ├── llm/
│   │   │   └── explanation.py      # Groq Llama 3.1 commentary, track suggestions & chat
│   │   ├── models/
│   │   │   └── dj_optimizer.py     # Camelot Wheel lookup & greedy playlist ordering
│   │   ├── services/
│   │   │   ├── downloader.py       # Audio preview downloader
│   │   │   └── utils.py            # Shared downloads directory helper
│   │   └── main.py                 # API routes (/api/mix, /api/chat) & static file mount
│   ├── downloads/                  # Downloaded track previews & final_mix.mp3
│   └── requirements.txt
└── frontend/                       # Next.js 16 + TypeScript + Tailwind v4 (port 4040)
    └── src/
        ├── app/
        │   ├── globals.css
        │   ├── layout.tsx
        │   └── page.tsx            # Main page wiring hooks and panels together
        ├── components/
        │   ├── SearchPanel.tsx     # iTunes track search & preview player
        │   ├── DeckPanel.tsx       # Track queue, Transition/Mashup toggle & mix button
        │   ├── AnalysisPanel.tsx   # Match score, terminal readout & audio player
        │   └── ChatPanel.tsx       # DJ Bro chat box
        ├── hooks/
        │   ├── useAudioPlayer.ts   # Preview playback state
        │   ├── useChat.ts          # Chat state & UI action dispatcher
        │   ├── useDeck.ts          # Deck state (add/remove/clear)
        │   └── useMixEngine.ts     # Mix API call & loading/error state
        ├── lib/
        │   ├── api.ts              # Fetch wrappers for iTunes & backend endpoints
        │   └── constants.ts        # Backend base URL
        └── types/
            └── index.ts            # TypeScript interfaces
```

---

## Running Locally

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **FFmpeg** (needed by `pydub` and `librosa` to decode M4A/MP3 files):
  ```bash
  brew install ffmpeg
  ```
- A free **Groq API key** from [console.groq.com](https://console.groq.com)

### 1. Start the Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Run the server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Start the Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **[http://localhost:4040](http://localhost:4040)** in your browser.
