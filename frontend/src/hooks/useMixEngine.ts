// src/hooks/useMixEngine.ts

import { useState } from "react";
import { MixResult, MixMode } from "@/types";
import { generateMix } from "@/lib/api";

export function useMixEngine(deck: { url: string }[], mixMode: MixMode) {
  const [isMixing, setIsMixing] = useState(false);
  const [mixResult, setMixResult] = useState<MixResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleGenerateMix = async () => {
    if (deck.length < 2) {
      setError("Please add at least 2 tracks to your deck to mix.");
      return;
    }
    setError(null);
    setIsMixing(true);
    setMixResult(null);

    const urls = deck.map((t) => t.url);

    try {
      const data = await generateMix(urls, 4000, mixMode);
      setMixResult(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "An unexpected error occurred.";
      setError(message);
    } finally {
      setIsMixing(false);
    }
  };

  return { isMixing, mixResult, error, setError, handleGenerateMix };
}
