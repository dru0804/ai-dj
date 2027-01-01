import { useState } from "react";
import { searchITunes, sendChatMessage } from "@/lib/api";
import { withTrack } from "@/lib/deck";
import { ChatAction, ChatMessage, MixMode, Track } from "@/types";

interface UseChatParams {
  deck: Track[];
  mixMode: MixMode;
  setDeck: (deck: Track[]) => void;
  setMixMode: (mode: MixMode) => void;
  onMix: (deck: Track[], mode: MixMode) => void;
}

export function useChat({ deck, mixMode, setDeck, setMixMode, onMix }: UseChatParams) {
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([
    { role: "dj", content: "Hey! Tell me what to put on your deck, or ask me for mixing advice." },
  ]);
  const [chatInput, setChatInput] = useState("");
  const [isChatting, setIsChatting] = useState(false);

  const say = (message: ChatMessage) => setChatMessages((prev) => [...prev, message]);

  // Each action works on the deck the one before it left, so "add these two and mix them" works.
  const runActions = async (actions: ChatAction[]) => {
    let nextDeck = deck;
    let nextMode = mixMode;
    for (const action of actions) {
      if (action.type === "SET_MIX_MODE" && ["transition", "mashup"].includes(action.payload)) {
        nextMode = action.payload;
        setMixMode(nextMode);
      } else if (action.type === "CLEAR_DECK") {
        nextDeck = [];
      } else if (action.type === "REMOVE_TRACK") {
        nextDeck = nextDeck.filter((_, i) => i !== Number(action.payload));
      } else if (action.type === "SEARCH_AND_ADD") {
        const [song] = await searchITunes(action.payload);
        if (song) nextDeck = withTrack(nextDeck, song);
        else say({ role: "dj", content: `I couldn't find a preview for "${action.payload}".` });
      } else if (action.type === "GENERATE_MIX") {
        onMix(nextDeck, nextMode);
      }
      setDeck(nextDeck);
    }
  };

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = chatInput.trim();
    if (!text || isChatting) return;

    say({ role: "user", content: text });
    setChatInput("");
    setIsChatting(true);
    try {
      const { response, actions } = await sendChatMessage(text, deck, chatMessages.slice(1));
      say({ role: "dj", content: response });
      await runActions(actions);
    } catch (err) {
      say({ role: "dj", content: err instanceof Error ? err.message : "Something went wrong. Try again." });
    } finally {
      setIsChatting(false);
    }
  };

  return { chatMessages, chatInput, setChatInput, isChatting, handleSendChat };
}
