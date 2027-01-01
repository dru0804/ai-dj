// src/components/SearchPanel.tsx

"use client";
import React, { useState } from "react";
import { Track } from "@/types";
import { searchITunes } from "@/lib/api";

interface SearchPanelProps {
  onAddToDeck: (track: Track) => void;
  playingTrackId: number | null;
  onTogglePlay: (track: Track) => void;
}

export default function SearchPanel({ onAddToDeck, playingTrackId, onTogglePlay }: SearchPanelProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Track[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setIsSearching(true);
    setMessage(null);
    try {
      const tracks = await searchITunes(searchQuery);
      setSearchResults(tracks);
      if (tracks.length === 0) setMessage("No songs found. Try another search.");
    } catch {
      setMessage("iTunes search isn't responding. Try again in a minute.");
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="glass-panel p-6 rounded-2xl relative overflow-hidden">
      <form onSubmit={handleSearch} className="flex gap-4">
        <input
          type="text"
          placeholder="Search for an artist or song..."
          className="flex-1 min-w-0 bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white outline-none focus:border-primary/50 transition-colors"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
        <button
          type="submit"
          disabled={isSearching}
          className="bg-primary/20 text-primary border border-primary/30 px-6 py-3 rounded-xl font-bold hover:bg-primary/30 transition-colors"
        >
          {isSearching ? "..." : "Search"}
        </button>
      </form>

      {message && <p className="mt-4 text-sm text-gray-400">{message}</p>}

      {searchResults.length > 0 && (
        <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-4">
          {searchResults.map((track) => (
            <div
              key={track.id}
              className="p-3 rounded-xl bg-black/40 border border-white/5 hover:border-primary/50 transition-all flex flex-col gap-3 group"
            >
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  aria-label={`${playingTrackId === track.id ? "Pause" : "Play"} ${track.title}`}
                  className="relative cursor-pointer group/img shrink-0"
                  onClick={() => onTogglePlay(track)}
                >
                  <img
                    src={track.artworkUrl}
                    alt={track.title}
                    className={`w-12 h-12 rounded-lg object-cover shadow-md transition-opacity ${
                      playingTrackId === track.id ? "opacity-50" : "group-hover/img:opacity-50"
                    }`}
                  />
                  <div
                    className={`absolute inset-0 flex items-center justify-center text-white ${
                      playingTrackId === track.id ? "opacity-100" : "opacity-0 group-hover/img:opacity-100"
                    }`}
                  >
                    {playingTrackId === track.id ? "⏸" : "▶"}
                  </div>
                </button>
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-sm truncate text-white">{track.title}</h3>
                  <p className="text-xs text-gray-400 truncate">{track.artist}</p>
                </div>
                <button
                  onClick={() => onAddToDeck(track)}
                  className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center text-lg hover:bg-primary text-white transition-colors cursor-pointer shadow-sm"
                  aria-label={`Add ${track.title} to the deck`}
                >
                  +
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
