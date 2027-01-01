# AI DJ

Pick two or more songs and AI DJ works out their tempo and key, checks that they fit together, and mixes them with the beats lined up. If they don't fit, it says why and tells you what would.

I made this for fun, because I love transitions between songs.

![AI DJ](./docs/screenshot.jpg)

## How it works

![Pipeline](./docs/pipeline.svg)

1. **Get the songs.** The app searches iTunes and sends the 30 second previews to the backend.
2. **Find the tempo.** It tries every tempo from 70 to 200 BPM and keeps the one that the song's hits line up with best. The kick drum then decides where in the beat to start counting.
3. **Find the key.** It measures how much of each note is in the song and compares that with the Krumhansl-Schmuckler profiles of all 24 keys.
4. **Score each transition out of 100.** Keys are compared on the Camelot wheel, where 8A is A minor and 8B is C major. Two songs fit if they have the same code, are one number apart, or share the number. A clash costs 45 points, a tempo gap costs points too, and anything under 60 is rejected. 70 and 140 BPM count as the same tempo.
5. **Pick the order.** With up to 6 songs it can try every order, and it keeps the one whose weakest transition is strongest.
6. **Mix.** Every song is brought to one tempo without changing its key.
   - **Transition:** each song fades into the next over 8 beats, starting on a beat, with a riser into the drop.
   - **Mashup:** two songs play at once, with their loudest moments on the same beat.
   - **No clear beat:** soft songs without a steady beat keep their own speed and get a longer, plain fade.
   - **Mix it anyway:** a rejected pair can still be mixed. Songs are moved by up to 2 semitones so the keys fit.
7. **Explain.** The tempos, keys and scores come from the code. A language model on Groq only adds a short comment or a song suggestion, and it runs the chat (DJ Bro), which can change your deck for you.

Some scores, for songs of the same energy:

| Song 1 | Song 2 | Score | |
|---|---|---|---|
| 124 BPM, A minor (8A) | 126 BPM, C major (8B) | 100 | Mixed |
| 124 BPM, A minor (8A) | 126 BPM, F# major (2B) | 53.4 | Keys clash |
| 100 BPM, A minor (8A) | 120 BPM, A minor (8A) | 50 | Tempos too far apart |
| 92 BPM, F# minor (11A) | 128 BPM, C major (8B) | 0 | Both |

## How accurate is it?

`python -m scripts.evaluate` checks 16 well known songs:

| | Result |
|---|---|
| Tempo within 1.5% (half or double counts) | 16 of 16 |
| Key exactly right | 7 of 16 |
| Key wrong, but one step away on the wheel | 6 of 16 |
| Key wrong | 3 of 16 |

Finding the tempo used to rely on librosa's beat tracker, which got 12 of the 16. It also put the beat in the wrong place in some songs, like Wake Me Up, where the kick was about 200 ms away from it.

## What it can't do yet

- **Mood.** Energy is only loudness. A happy dance song and a sad ballad can match in tempo and key and still be wrong together, and I haven't worked out how to measure that.
- **Keys.** They're the weakest part. A wrong key can reject two songs that would have been fine.
- **Bars.** Beats line up, but the first beat of the bar might land on the third.
- **Songs that change tempo.** It assumes one steady tempo.

## Run it

You need Python 3.10+, Node.js 20.9+ and [FFmpeg](https://ffmpeg.org) (`brew install ffmpeg`).

Backend:

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --port 8000 --reload
```

The chat and comments need a free key from [Groq](https://console.groq.com) in `.env`. Mixing works without one.

Frontend, in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:4040.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests make their own songs, with a known tempo, key and kick drum. Then they check the finished mix: every kick has to land within 30 ms of the beat, and changing the speed must not change the pitch.

## Where things are

```text
backend/app/
  main.py                        API
  audio_processing/analyzer.py   tempo, key, energy and drop
  audio_processing/mixer.py      transitions and mashups
  audio_processing/audio_io.py   reading and writing audio with ffmpeg
  models/dj_optimizer.py         scoring and song order
  llm/explanation.py             explanations and DJ Bro
  services/downloader.py         iTunes previews
backend/scripts/evaluate.py      accuracy check on real songs
backend/tests/
frontend/src/
  components/                    search, deck, analysis and chat panels
  hooks/                         deck, mixing, chat and preview player
  lib/api.ts                     iTunes and backend calls
```
