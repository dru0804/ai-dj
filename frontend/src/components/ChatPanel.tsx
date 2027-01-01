// src/components/ChatPanel.tsx

"use client";
import React from "react";
import { ChatMessage } from "@/types";

interface ChatPanelProps {
  chatMessages: ChatMessage[];
  chatInput: string;
  isChatting: boolean;
  onChatInputChange: (value: string) => void;
  onSendChat: (e: React.FormEvent) => void;
}

export default function ChatPanel({
  chatMessages,
  chatInput,
  isChatting,
  onChatInputChange,
  onSendChat,
}: ChatPanelProps) {
  return (
    <div className="glass-panel p-6 rounded-2xl flex flex-col relative overflow-hidden h-[400px]">
      <div className="absolute inset-0 bg-gradient-to-br from-primary/5 to-transparent pointer-events-none" />
      <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
        <span className="text-xl">🤖</span> DJ Bro 🎧
      </h2>

      <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2 custom-scrollbar">
        {chatMessages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] p-3 rounded-2xl text-sm ${
                msg.role === "user"
                  ? "bg-primary/20 text-white rounded-br-none border border-primary/30"
                  : "bg-black/40 text-gray-300 rounded-bl-none border border-white/5"
              }`}
            >
              {msg.content}
            </div>
          </div>
        ))}
        {isChatting && (
          <div className="flex justify-start">
            <div className="bg-black/40 p-3 rounded-2xl rounded-bl-none border border-white/5 flex gap-1">
              <div className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" />
              <div
                className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce"
                style={{ animationDelay: "0.2s" }}
              />
              <div
                className="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce"
                style={{ animationDelay: "0.4s" }}
              />
            </div>
          </div>
        )}
      </div>

      <form onSubmit={onSendChat} className="flex gap-2 mt-auto">
        <input
          type="text"
          value={chatInput}
          onChange={(e) => onChatInputChange(e.target.value)}
          placeholder="Ask for track suggestions..."
          className="flex-1 min-w-0 bg-black/40 border border-white/10 rounded-xl px-4 py-2 text-sm text-white outline-none focus:border-primary/50 transition-colors"
        />
        <button
          type="submit"
          disabled={isChatting || !chatInput.trim()}
          className="bg-primary/20 text-primary border border-primary/30 px-4 py-2 rounded-xl font-bold hover:bg-primary/30 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Send
        </button>
      </form>
    </div>
  );
}
