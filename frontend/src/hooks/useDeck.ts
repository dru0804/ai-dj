// src/hooks/useDeck.ts

import { useState } from "react";
import { Track } from "@/types";

export function useDeck() {
  const [deck, setDeck] = useState<Track[]>([]);

  const addToDeck = (track: Track) => {
    setDeck((prev) => {
      if (prev.find((t) => t.id === track.id)) return prev;
      return [...prev, track];
    });
  };

  const removeFromDeck = (trackId: number) => {
    setDeck((prev) => prev.filter((t) => t.id !== trackId));
  };

  return { deck, setDeck, addToDeck, removeFromDeck };
}
