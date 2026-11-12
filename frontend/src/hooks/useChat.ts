// src/hooks/useChat.ts

import { useState } from "react";
import { Track, ChatMessage, MixMode } from "@/types";
import { sendChatMessage, searchITunes } from "@/lib/api";

interface UseChatParams {
  deck: Track[];
  setDeck: React.Dispatch<React.SetStateAction<Track[]>>;
  setMixMode: React.Dispatch<React.SetStateAction<MixMode>>;
}

export function useChat({ deck, setDeck, setMixMode }: UseChatParams) {
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([
    { role: "dj", content: "What's up bro? Tell me what to add to your deck or ask for mix advice!" },
  ]);
  const [chatInput, setChatInput] = useState("");
  const [isChatting, setIsChatting] = useState(false);

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim() || isChatting) return;

    const userText = chatInput;
    setChatMessages((prev) => [...prev, { role: "user", content: userText }]);
    setChatInput("");
    setIsChatting(true);

    try {
      const data = await sendChatMessage(userText, deck, chatMessages);
      setChatMessages((prev) => [...prev, { role: "dj", content: data.response }]);

      // Execute Agentic Actions
      if (data.actions && Array.isArray(data.actions)) {
        for (const action of data.actions) {
          if (action.type === "SET_MIX_MODE") {
            setMixMode(action.payload);
          } else if (action.type === "CLEAR_DECK") {
            setDeck([]);
          } else if (action.type === "REMOVE_TRACK") {
            setDeck((prev) => prev.filter((_, i) => i !== action.payload));
          } else if (action.type === "SEARCH_AND_ADD") {
            const results = await searchITunes(action.payload, 1);
            if (results.length > 0) {
              const newTrack = results[0];
              setDeck((prev) => {
                if (!prev.find((t) => t.id === newTrack.id)) return [...prev, newTrack];
                return prev;
              });
            }
          } else if (action.type === "GENERATE_MIX") {
            setTimeout(() => {
              const btn = document.getElementById("generate-mix-btn");
              if (btn && !btn.hasAttribute("disabled")) btn.click();
            }, 1000);
          }
        }
      }
    } catch {
      setChatMessages((prev) => [
        ...prev,
        { role: "dj", content: "Error connecting to AI backend." },
      ]);
    } finally {
      setIsChatting(false);
    }
  };

  return { chatMessages, chatInput, setChatInput, isChatting, handleSendChat };
}
