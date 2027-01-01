import { useState } from "react";
import { withTrack } from "@/lib/deck";
import { Track } from "@/types";

export function useDeck() {
  const [deck, setDeck] = useState<Track[]>([]);

  const addToDeck = (track: Track) => setDeck((prev) => withTrack(prev, track));
  const removeFromDeck = (trackId: number) => setDeck((prev) => prev.filter((t) => t.id !== trackId));

  return { deck, setDeck, addToDeck, removeFromDeck };
}
