import { Track } from "@/types";
import { MAX_TRACKS } from "./constants";

/** The deck with the track added, unless it's already there or the deck is full. */
export function withTrack(deck: Track[], track: Track): Track[] {
  if (deck.length >= MAX_TRACKS || deck.some((t) => t.id === track.id)) return deck;
  return [...deck, track];
}
