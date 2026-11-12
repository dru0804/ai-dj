// src/lib/api.ts

import { Track, ChatMessage, MixResult } from "@/types";
import { BACKEND_URL } from "./constants";

export async function searchITunes(query: string, limit: number = 6): Promise<Track[]> {
  const response = await fetch(
    `https://itunes.apple.com/search?term=${encodeURIComponent(query)}&entity=song&limit=${limit}`
  );
  const data = await response.json();
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return data.results.map((r: any) => ({
    id: r.trackId,
    title: r.trackName,
    artist: r.artistName,
    url: r.previewUrl,
    artworkUrl: r.artworkUrl100,
  }));
}

export async function sendChatMessage(
  message: string,
  deck: Track[],
  history: ChatMessage[]
): Promise<{ response: string; actions: any[] }> {
  const response = await fetch(`${BACKEND_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, deck, history }),
  });
  return response.json();
}

export async function generateMix(
  urls: string[],
  crossfade: number,
  mode: string
): Promise<MixResult> {
  const response = await fetch(`${BACKEND_URL}/api/mix`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      audio_urls: urls,
      crossfade_duration_ms: crossfade,
      mix_mode: mode,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || "Failed to connect to backend");
  }

  return response.json();
}
