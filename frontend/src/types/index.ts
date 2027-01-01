export interface Track {
  id: number;
  title: string;
  artist: string;
  url: string;
  artworkUrl: string;
}

export interface ChatMessage {
  role: "dj" | "user";
  content: string;
}

export type MixMode = "transition" | "mashup";

export interface Transition {
  score: number;
  tempo_gap: number;
  keys_fit: boolean;
  steady: boolean;
  problems: string[];
}

export interface MixedTrack {
  title: string;
  artist: string;
  bpm: number | null; // null when there is no clear beat
  key: string;
  camelot: string;
}

export interface MixResult {
  status: "success" | "rejected";
  explanation: string;
  match_score: number;
  tracks: MixedTrack[];
  transitions: Transition[];
  bpm?: number | null;
  mix_path?: string;
}

export type ChatAction =
  | { type: "SET_MIX_MODE"; payload: MixMode }
  | { type: "CLEAR_DECK" }
  | { type: "REMOVE_TRACK"; payload: number }
  | { type: "SEARCH_AND_ADD"; payload: string }
  | { type: "GENERATE_MIX" };
