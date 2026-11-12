// src/types/index.ts

export interface Track {
  id: number;
  title: string;
  artist: string;
  url: string;
  artworkUrl: string;
}

export interface ChatMessage {
  role: string;
  content: string;
}

export interface MixResult {
  status: string;
  explanation: string;
  match_score?: number;
  mix_path?: string;
}

export type MixMode = "transition" | "mashup";
