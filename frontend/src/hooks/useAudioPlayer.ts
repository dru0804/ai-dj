// src/hooks/useAudioPlayer.ts

import { useState, useRef } from "react";
import { Track } from "@/types";

export function useAudioPlayer() {
  const [playingTrackId, setPlayingTrackId] = useState<number | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const togglePlay = (track: Track) => {
    if (playingTrackId === track.id) {
      audioRef.current?.pause();
      setPlayingTrackId(null);
    } else {
      if (audioRef.current) {
        audioRef.current.src = track.url;
        audioRef.current.play();
        setPlayingTrackId(track.id);
      }
    }
  };

  return { playingTrackId, setPlayingTrackId, audioRef, togglePlay };
}
