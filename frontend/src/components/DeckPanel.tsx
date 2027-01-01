// src/components/DeckPanel.tsx

"use client";
import React from "react";
import { MAX_TRACKS } from "@/lib/constants";
import { Track, MixMode } from "@/types";

interface DeckPanelProps {
  deck: Track[];
  mixMode: MixMode;
  isMixing: boolean;
  onRemoveFromDeck: (trackId: number) => void;
  onSetMixMode: (mode: MixMode) => void;
  onGenerateMix: () => void;
}

export default function DeckPanel({
  deck,
  mixMode,
  isMixing,
  onRemoveFromDeck,
  onSetMixMode,
  onGenerateMix,
}: DeckPanelProps) {
  const wrongMashupSize = mixMode === "mashup" && deck.length > 2;
  const canMix = !isMixing && deck.length >= 2 && !wrongMashupSize;

  return (
    <div className="glass-panel p-8 rounded-2xl relative overflow-hidden group flex-1">
      <div className="absolute inset-0 bg-gradient-to-br from-white/5 to-transparent pointer-events-none" />
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary">
            1
          </div>
          Your Deck
        </h2>
        <span className="text-sm text-gray-400">{deck.length} of {MAX_TRACKS} songs</span>
      </div>

      <div className="space-y-3 min-h-[150px]">
        {deck.length === 0 ? (
          <div className="h-full flex items-center justify-center text-gray-500 italic py-8 border border-dashed border-white/10 rounded-xl">
            Search and add tracks to start your set
          </div>
        ) : (
          deck.map((track, index) => (
            <div
              key={track.id}
              className="p-3 rounded-xl bg-gradient-to-r from-primary/10 to-secondary/5 border border-primary/20 flex items-center gap-4 animate-fade-in"
            >
              <div className="w-6 h-6 rounded-full bg-black/40 flex items-center justify-center text-xs text-gray-400">
                {index + 1}
              </div>
              <img src={track.artworkUrl} alt={track.title} className="w-10 h-10 rounded-md shadow-lg" />
              <div className="flex-1 min-w-0">
                <h3 className="font-bold text-sm truncate">{track.title}</h3>
                <p className="text-xs text-primary/80 truncate">{track.artist}</p>
              </div>
              <button
                onClick={() => onRemoveFromDeck(track.id)}
                aria-label={`Remove ${track.title}`}
                className="text-gray-500 hover:text-red-400 p-2"
              >
                ✕
              </button>
            </div>
          ))
        )}
      </div>

      <div className="mt-8">
        <div className="flex justify-center gap-2 bg-black/40 p-1.5 rounded-xl border border-white/5 w-fit mx-auto mb-4">
          <button
            onClick={() => onSetMixMode("transition")}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              mixMode === "transition"
                ? "bg-primary text-white shadow-md"
                : "text-gray-400 hover:text-white hover:bg-white/5"
            }`}
          >
            Transition
          </button>
          <button
            onClick={() => onSetMixMode("mashup")}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              mixMode === "mashup"
                ? "bg-secondary text-white shadow-md"
                : "text-gray-400 hover:text-white hover:bg-white/5"
            }`}
          >
            Mashup (Overlay)
          </button>
        </div>

        {wrongMashupSize && (
          <p className="text-sm text-yellow-400 text-center mb-4">A mashup plays 2 songs at once. Remove some to continue.</p>
        )}

        <button
          onClick={onGenerateMix}
          disabled={!canMix}
          className={`w-full py-4 rounded-xl font-bold text-lg transition-all duration-300 ${
            canMix
              ? "bg-gradient-to-r from-primary to-secondary text-white hover:scale-[1.02] active:scale-[0.98] glow-primary"
              : "bg-white/10 text-gray-500 cursor-not-allowed"
          }`}
        >
          {isMixing ? "Analyzing & Mixing..." : "Generate Mix"}
        </button>
      </div>
    </div>
  );
}
