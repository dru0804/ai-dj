import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Lazy Groq client — initialised on first use so missing key won't crash import.
_client = None

def _get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    return _client

def generate_transition_explanation(playlist: list) -> str:
    """
    Given an ordered playlist with analysis data, uses Llama 3 on Groq to explain
    why these transitions make sense musically (BPM, Key, Energy).
    """
    if len(playlist) < 2:
        return "Not enough tracks to generate a transition explanation."
        
    prompt = "You are an expert, professional DJ who is famous for technical mixing. "
    prompt += "I have selected a sequence of tracks to mix together. Explain the transitions between these tracks, "
    prompt += "highlighting how the BPM, musical key (using Camelot wheel if applicable), and energy levels complement each other.\n\n"
    prompt += "Keep the explanation punchy, enthusiastic, and sound like a cool IIT Delhi student who loves DSP and EDM.\n"
    prompt += "IMPORTANT: Do NOT use any markdown formatting like ** or ## or bullet points. Write in plain text only.\n\n"
    
    prompt += "Here is the setlist in order:\n"
    for i, track in enumerate(playlist):
        filename = os.path.basename(track["file_path"])
        prompt += f"{i+1}. {filename} - BPM: {track['bpm']}, Key: {track['key']}, Energy: {track['energy']:.2f}\n"
        
    prompt += "\nNow, explain why this mix works."

    try:
        chat_completion = _get_client().chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="llama-3.1-8b-instant",
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        return f"Error generating explanation: {e}"

def generate_track_suggestion(track1: dict, track2: dict, match_score: float) -> str:
    """
    If the match score is low, uses Groq to suggest a better commercial track
    that fits the BPM and Key of track1.
    """
    prompt = f"""
    You are an expert, world-renowned DJ. 
    A user tried to mix two tracks but the match score was too low ({match_score:.1f}/100):
    Track 1: {track1.get('bpm', 'Unknown')} BPM in Key {track1.get('key', 'Unknown')}
    Track 2: {track2.get('bpm', 'Unknown')} BPM in Key {track2.get('key', 'Unknown')}
    
    This is a terrible mix that will sound like a trainwreck. 
    Politely refuse to mix them. Then, suggest exactly ONE popular commercial EDM or Pop track 
    (provide the Artist and Title) that would be a PERFECT mix for Track 1 based on Harmonic Mixing rules 
    and matching BPM. Explain why your suggested track works perfectly.
    
    Keep the response under 100 words. Be confident and sound like a cool DJ.
    """
    
    try:
        chat_completion = _get_client().chat.completions.create(
            messages=[
                {"role": "system", "content": prompt}
            ],
            model="llama-3.1-8b-instant",
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        return f"Error generating suggestion: {e}"

def chat_with_dj(deck_context: list, user_message: str, history: list = None) -> dict:
    """Interactive agentic chat with DJ Bro, returning JSON with response and actions."""
    import json
    
    if history is None:
        history = []
        
    if not os.environ.get("GROQ_API_KEY"):
        return {"response": "I'm offline! Add your GROQ_API_KEY to the backend .env to talk to me.", "actions": []}
    
    deck_str = "Empty Deck"
    if deck_context:
        deck_str = "\n".join([f"{i}. {t.get('title', 'Unknown')} by {t.get('artist', 'Unknown')}" for i, t in enumerate(deck_context)])
        
    prompt = f"""You are DJ Bro, a professional festival DJ and music producer assisting the user.
Here is the current state of the user's DJ Deck:
{deck_str}

You must respond in JSON format with exactly two keys: "response" and "actions".
"response" is your verbal reply to the user. Keep it punchy, cool, and professional. Call them bro. Avoid being repetitive. Read the context and the user's recent messages closely. If they ask for a specific track, give them EXACTLY ONE Artist and Title and tell them why.
"actions" is a list of objects representing UI commands to execute based on their request.

Valid actions:
- {{"type": "SET_MIX_MODE", "payload": "mashup"}} or "transition"
- {{"type": "CLEAR_DECK"}}
- {{"type": "REMOVE_TRACK", "payload": index}} (0-based integer index)
- {{"type": "SEARCH_AND_ADD", "payload": "song or artist name"}}
- {{"type": "GENERATE_MIX"}}

Only include actions if the user explicitly asks you to do something to their deck or mix mode. Otherwise, leave the actions list empty.
"""
    
    # Build messages array starting with system prompt
    messages = [{"role": "system", "content": prompt}]
    
    # Add history (up to last 10 messages to save context limit, ignore the very first system greeting)
    recent_history = history[-10:] if len(history) > 10 else history
    for msg in recent_history:
        # Map 'dj' to 'assistant'
        role = "assistant" if msg.get("role") == "dj" else "user"
        content = msg.get("content", "")
        # Do not include the initial static greeting
        if "What's up bro?" in content:
            continue
        messages.append({"role": role, "content": content})
        
    # Add current message
    messages.append({"role": "user", "content": user_message})

    try:
        chat_completion = _get_client().chat.completions.create(
            messages=messages,
            model="llama-3.1-8b-instant",
            response_format={"type": "json_object"}
        )
        return json.loads(chat_completion.choices[0].message.content)
    except Exception as e:
        return {"response": f"Error connecting to AI: {e}", "actions": []}

if __name__ == "__main__":
    # Test
    test_playlist = [
        {"file_path": "track1.mp3", "bpm": 120, "key": "C Major", "energy": 0.6},
        {"file_path": "track2.mp3", "bpm": 122, "key": "A Minor", "energy": 0.75},
        {"file_path": "track3.mp3", "bpm": 124, "key": "E Minor", "energy": 0.9}
    ]
    print(generate_transition_explanation(test_playlist))
