export const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000";

// The backend refuses bigger decks too, see MAX_TRACKS in backend/app/main.py.
export const MAX_TRACKS = 6;
