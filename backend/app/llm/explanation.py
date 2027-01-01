import json
import logging
import os

from groq import Groq

from app.models.dj_optimizer import CAMELOT_WHEEL, compatible_keys, transpose

log = logging.getLogger(__name__)

DEFAULT_MODEL = "openai/gpt-oss-20b"
ACTIONS = {"SET_MIX_MODE", "CLEAR_DECK", "REMOVE_TRACK", "SEARCH_AND_ADD", "GENERATE_MIX"}

_client = None


def ask_model(messages: list[dict], **options) -> str | None:
    """The model's reply, or None if there's no API key or the call fails. Mixing never depends on it."""
    global _client
    if not os.environ.get("GROQ_API_KEY"):
        return None
    try:
        if _client is None:
            _client = Groq(timeout=20)
        model = os.environ.get("GROQ_MODEL") or DEFAULT_MODEL
        reply = _client.chat.completions.create(model=model, messages=messages, **options)
        return reply.choices[0].message.content
    except Exception as error:
        log.warning("Groq call failed: %s", error)
        return None


def describe(track: dict) -> str:
    tempo = f"{track['bpm']:.1f} BPM" if track["steady"] else "no clear beat"
    return f"{track['title']} ({tempo}, {track['key']}, {CAMELOT_WHEEL[track['key']]})"


def transition_facts(playlist: list[dict], transitions: list[dict]) -> list[str]:
    """One sentence per transition, worked out from the numbers. The model is only given these facts."""
    facts = []
    for a, b, step in zip(playlist, playlist[1:], transitions):
        problems = " and ".join(step["problems"]) or ("the tempo and keys fit" if step["steady"] else "the keys fit")
        facts.append(f"{describe(a)} into {describe(b)}: {step['score']:.0f}/100, {problems}.")
    return facts


def explain_mix(playlist: list[dict], transitions: list[dict], bpm: float | None) -> str:
    lines = transition_facts(playlist, transitions)
    for track in playlist:
        if shift := track.get("shift"):
            lines.append(
                f"{track['title']} was moved {'up' if shift > 0 else 'down'} {abs(shift)} semitone{'s' * (abs(shift) > 1)}, "
                f"to {transpose(track['key'], shift)}, so the keys fit."
            )
    if bpm is None:
        lines.append("The beats can't be matched, so every song keeps its own speed.")
    elif all(step["steady"] for step in transitions):
        lines.append(f"Mixed at {bpm} BPM.")
    else:
        lines.append(f"Mixed at {bpm} BPM, with a plain fade where there's no clear beat.")
    facts = "\n".join(lines)
    comment = ask_model([{"role": "user", "content": (
        "You are a DJ telling a friend what this mix is like. Write two short sentences of plain text. "
        "They can already see the facts below, so don't mention any numbers.\n\n" + facts
    )}])
    return f"{facts}\n\n{comment}" if comment else facts


def explain_rejection(playlist: list[dict], transitions: list[dict]) -> str:
    worst = min(range(len(transitions)), key=lambda i: transitions[i]["score"])
    first = playlist[worst]
    keys = ", ".join(compatible_keys(CAMELOT_WHEEL[first["key"]]))
    tempo = f"around {first['bpm']:.0f} BPM " if first["steady"] else ""
    facts = (
        transition_facts(playlist, transitions)[worst]
        + f"\nA better match for {first['title']} is {tempo}in {keys}."
    )
    suggestion = ask_model([{"role": "user", "content": (
        "Suggest one well known song that could mix with the first song below. In under 50 words of plain "
        "text, give the artist and title and say that its tempo and key still need checking.\n\n" + facts
    )}])
    return f"{facts}\n\n{suggestion}" if suggestion else facts


def chat_with_dj(deck: list[dict], message: str, history: list[dict]) -> dict:
    """Chat with DJ Bro. The reply can carry actions, which the app then runs on the deck."""
    songs = "\n".join(f"{i}. {t.get('title')} by {t.get('artist')}" for i, t in enumerate(deck)) or "Empty"
    system = f"""You are DJ Bro, a friendly DJ helping someone build a mix. Keep replies short.
Camelot codes name musical keys: 8A is A minor, 8B is C major. Two songs fit when their codes are the
same, one number apart with the same letter, or the same number with the other letter.
Their deck:
{songs}

Reply in JSON with two keys: "response" (your message) and "actions" (a list, often empty).
Actions you can use, only when they ask for that change:
{{"type": "SET_MIX_MODE", "payload": "mashup"}} or "transition"
{{"type": "CLEAR_DECK"}}
{{"type": "REMOVE_TRACK", "payload": 0}} (the number in the deck above)
{{"type": "SEARCH_AND_ADD", "payload": "song and artist"}}
{{"type": "GENERATE_MIX"}}"""

    messages = [{"role": "system", "content": system}]
    for old in history[-10:]:
        role = "assistant" if old.get("role") == "dj" else "user"
        messages.append({"role": role, "content": str(old.get("content", ""))})
    messages.append({"role": "user", "content": message})

    answer = ask_model(messages, response_format={"type": "json_object"})
    if answer is None:
        return {"response": "I can't chat right now. Check GROQ_API_KEY in backend/.env. Mixing still works.",
                "actions": []}
    try:
        data = json.loads(answer)
        actions = [a for a in data.get("actions") or [] if isinstance(a, dict) and a.get("type") in ACTIONS]
        return {"response": str(data.get("response") or "Done."), "actions": actions}
    except (json.JSONDecodeError, AttributeError, TypeError):
        return {"response": "I didn't get that, try asking another way.", "actions": []}
