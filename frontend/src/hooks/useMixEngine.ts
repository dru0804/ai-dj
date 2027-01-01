import { useState } from "react";
import { generateMix } from "@/lib/api";
import { MixMode, MixResult, Track } from "@/types";

export function useMixEngine() {
  const [isMixing, setIsMixing] = useState(false);
  const [mixResult, setMixResult] = useState<MixResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // The deck and mode are passed in, so DJ Bro can mix the deck it just changed.
  const mix = async (deck: Track[], mode: MixMode, anyway = false) => {
    setError(null);
    setMixResult(null);
    setIsMixing(true);
    try {
      setMixResult(await generateMix(deck, mode, anyway));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setIsMixing(false);
    }
  };

  return { isMixing, mixResult, error, mix };
}
