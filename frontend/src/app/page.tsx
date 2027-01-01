// src/app/page.tsx

"use client";
import React, { useState } from "react";
import { MixMode } from "@/types";
import { useDeck } from "@/hooks/useDeck";
import { useAudioPlayer } from "@/hooks/useAudioPlayer";
import { useMixEngine } from "@/hooks/useMixEngine";
import { useChat } from "@/hooks/useChat";
import SearchPanel from "@/components/SearchPanel";
import DeckPanel from "@/components/DeckPanel";
import AnalysisPanel from "@/components/AnalysisPanel";
import ChatPanel from "@/components/ChatPanel";

export default function Home() {
  const [mixMode, setMixMode] = useState<MixMode>("transition");

  const { deck, setDeck, addToDeck, removeFromDeck } = useDeck();
  const { playingTrackId, setPlayingTrackId, audioRef, togglePlay } = useAudioPlayer();
  const { isMixing, mixResult, error, mix } = useMixEngine();
  const { chatMessages, chatInput, setChatInput, isChatting, handleSendChat } = useChat({
    deck,
    mixMode,
    setDeck,
    setMixMode,
    onMix: mix,
  });

  return (
    <main className="min-h-screen relative overflow-hidden text-foreground pb-20">
      <audio ref={audioRef} onEnded={() => setPlayingTrackId(null)} className="hidden" />
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-primary/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full bg-secondary/20 blur-[120px] pointer-events-none" />

      <div className="max-w-6xl mx-auto px-6 pt-16 relative z-10">
        <header className="text-center mb-12">
          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tighter mb-4">
            <span className="bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">AI</span> DJ
          </h1>
          <p className="text-lg md:text-xl text-gray-400 font-light max-w-2xl mx-auto">
            Search for real songs below. AI DJ compares their tempo, key and energy, then mixes them if they
            fit.
          </p>
        </header>

        {error && (
          <div role="alert" className="mb-8 p-4 bg-red-500/10 border border-red-500/50 rounded-xl text-red-400 text-center glass-panel">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Left Column: Search & Deck */}
          <section className="lg:col-span-7 flex flex-col gap-6">
            <SearchPanel
              onAddToDeck={addToDeck}
              playingTrackId={playingTrackId}
              onTogglePlay={togglePlay}
            />
            <DeckPanel
              deck={deck}
              mixMode={mixMode}
              isMixing={isMixing}
              onRemoveFromDeck={removeFromDeck}
              onSetMixMode={setMixMode}
              onGenerateMix={() => mix(deck, mixMode)}
            />
          </section>

          {/* Right Column: Output & Chat */}
          <section className="lg:col-span-5 flex flex-col gap-6">
            <AnalysisPanel
              isMixing={isMixing}
              mixResult={mixResult}
              onMixAnyway={() => mix(deck, mixMode, true)}
            />
            <ChatPanel
              chatMessages={chatMessages}
              chatInput={chatInput}
              isChatting={isChatting}
              onChatInputChange={setChatInput}
              onSendChat={handleSendChat}
            />
          </section>
        </div>
      </div>
    </main>
  );
}
