// src/components/AnalysisPanel.tsx

"use client";
import React from "react";
import { BACKEND_URL } from "@/lib/constants";
import { MixResult } from "@/types";

interface AnalysisPanelProps {
  isMixing: boolean;
  mixResult: MixResult | null;
  onMixAnyway: () => void;
}

export default function AnalysisPanel({ isMixing, mixResult, onMixAnyway }: AnalysisPanelProps) {
  const allOnBeat = mixResult?.transitions.every((t) => t.steady);

  return (
    <div className="glass-panel p-8 rounded-2xl h-full flex flex-col relative overflow-hidden min-h-[600px]">
      <div className="absolute inset-0 bg-gradient-to-br from-secondary/5 to-transparent pointer-events-none" />
      <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
        <div className="w-8 h-8 rounded-full bg-secondary/20 flex items-center justify-center text-secondary">
          2
        </div>
        Analysis
      </h2>

      {isMixing && (
        <div className="flex-1 flex flex-col items-center justify-center gap-8 text-gray-400 animate-pulse-slow">
          <div className="relative w-24 h-24">
            <div className="absolute inset-0 border-4 border-t-primary border-r-secondary border-b-transparent border-l-transparent rounded-full animate-spin" />
            <div
              className="absolute inset-2 border-4 border-t-transparent border-r-transparent border-b-primary border-l-secondary rounded-full animate-spin animate-reverse"
              style={{ animationDirection: "reverse", animationDuration: "1.5s" }}
            />
          </div>
          <div className="text-center space-y-2">
            <p className="text-lg font-semibold text-white">Making your mix</p>
            <p>Estimating tempo and key...</p>
            <p>Checking that the keys fit...</p>
            <p>Lining up the beats...</p>
          </div>
        </div>
      )}

      {!isMixing && !mixResult && (
        <div className="flex-1 flex flex-col items-center justify-center text-gray-500 text-center p-6 gap-4">
          <div className="text-6xl opacity-20">🎛️</div>
          <p>Build your deck on the left to see the magic happen.</p>
        </div>
      )}

      {!isMixing && mixResult && (
        <div className="flex-1 flex flex-col gap-6 animate-fade-in">
          {/* Match Score Badge */}
          <div className="bg-black/40 p-4 rounded-xl border border-white/5 flex flex-col gap-4">
            <div className="flex items-center gap-3">
              <div
                className={`text-2xl font-bold ${
                  mixResult.match_score >= 80
                    ? "text-green-400"
                    : mixResult.match_score >= 60
                    ? "text-yellow-400"
                    : "text-red-400"
                }`}
              >
                {mixResult.match_score.toFixed(0)}%
              </div>
              <div>
                <p className="font-semibold text-sm text-white">Match Compatibility</p>
                <p className="text-xs text-gray-400">
                  {mixResult.transitions.length > 1 ? "The weakest transition" : "Based on tempo, key and energy"}
                </p>
              </div>
            </div>
            <ol className="text-sm space-y-1">
              {mixResult.tracks.map((track, i) => (
                <li key={i} className="flex justify-between gap-4">
                  <span className="truncate text-gray-200">{i + 1}. {track.title}</span>
                  <span className="shrink-0 font-mono text-xs text-gray-400 leading-5">
                    {track.bpm ? `${track.bpm.toFixed(1)} BPM` : "no clear beat"}, {track.camelot}
                    {i > 0 && `, ${mixResult.transitions[i - 1].score.toFixed(0)}%`}
                  </span>
                </li>
              ))}
            </ol>
          </div>

          <div className="bg-black/40 rounded-xl p-5 border border-white/5 font-mono text-sm flex-1 overflow-y-auto">
            <div className="flex gap-2 mb-4 sticky top-0 bg-black/40 pb-2 backdrop-blur-md">
              <div className="w-3 h-3 rounded-full bg-red-500/80" />
              <div className="w-3 h-3 rounded-full bg-yellow-500/80" />
              <div className="w-3 h-3 rounded-full bg-green-500/80" />
            </div>
            <div className="text-green-400 mb-2">
              DJ_BOT ~ %{" "}
              {mixResult.status === "rejected" ? "curator_mode --suggest" : "mix_analyzer --verbose"}
            </div>
            <div className="text-gray-300 leading-relaxed whitespace-pre-wrap">{mixResult.explanation}</div>
          </div>

          {mixResult.status === "rejected" ? (
            <div className="mt-auto pt-6 border-t border-white/10">
              <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-center">
                <p className="font-bold mb-1">Mix Rejected</p>
                <p className="text-sm">Song suggestions come from an AI model, so check their tempo and key.</p>
                <button
                  onClick={onMixAnyway}
                  className="mt-3 px-4 py-2 rounded-lg bg-white/10 text-white text-sm font-bold hover:bg-white/20 transition-colors"
                >
                  Mix it anyway
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-auto pt-6 border-t border-white/10">
              <p className="text-sm font-semibold text-gray-400 mb-3 uppercase tracking-wider">Final Mix Ready</p>
              <div className="p-4 rounded-xl bg-white/5 border border-white/10 flex flex-col gap-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-gradient-to-r from-primary to-secondary flex items-center justify-center pl-1 glow-primary text-xl">
                      🎵
                    </div>
                    <div>
                      <p className="font-semibold text-sm">Automated DJ Mix</p>
                      <p className="text-xs text-gray-400">{!mixResult.bpm ? "No beats to match, so each song keeps its own speed"
                          : allOnBeat ? `${mixResult.bpm} BPM, beats lined up`
                          : `${mixResult.bpm} BPM, beats lined up where there are any`}</p>
                    </div>
                  </div>
                </div>
                <audio
                  controls
                  className="w-full h-10 rounded-lg outline-none [&::-webkit-media-controls-panel]:bg-white/10 [&::-webkit-media-controls-panel]:text-white"
                  src={`${BACKEND_URL}${mixResult.mix_path}`}
                >
                  Your browser does not support the audio element.
                </audio>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
