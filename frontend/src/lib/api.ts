import { ChatAction, ChatMessage, MixMode, MixResult, Track } from "@/types";
import { BACKEND_URL } from "./constants";

interface ITunesSong {
  trackId: number;
  trackName: string;
  artistName: string;
  previewUrl?: string;
  artworkUrl100: string;
}

// Asking iTunes for a single song sometimes returns none, so always ask for a few.
export async function searchITunes(query: string): Promise<Track[]> {
  const response = await fetch(
    `https://itunes.apple.com/search?term=${encodeURIComponent(query)}&entity=song&limit=6`
  );
  if (!response.ok) throw new Error("iTunes search isn't responding. Try again in a minute.");

  const data: { results: ITunesSong[] } = await response.json();
  return data.results.flatMap((song) =>
    // Some songs have no preview, so there's nothing to mix.
    song.previewUrl
      ? [{
          id: song.trackId,
          title: song.trackName,
          artist: song.artistName,
          url: song.previewUrl,
          artworkUrl: song.artworkUrl100,
        }]
      : []
  );
}

async function post<T>(path: string, body: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BACKEND_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach the backend. Is it running on port 8000?");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof data?.detail === "string" ? data.detail : "Something went wrong. Try again.");
  }
  return data;
}

export function sendChatMessage(message: string, deck: Track[], history: ChatMessage[]) {
  return post<{ response: string; actions: ChatAction[] }>("/api/chat", { message, deck, history });
}

export function generateMix(deck: Track[], mode: MixMode, anyway: boolean) {
  const tracks = deck.map(({ url, title, artist }) => ({ url, title, artist }));
  return post<MixResult>("/api/mix", { tracks, mix_mode: mode, anyway });
}
