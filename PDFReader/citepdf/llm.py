"""Gemini writes the answer. MiniLM never does."""

from google import genai
from google.genai import types

from citepdf.config import SYSTEM_RULES, gemini_api_key, gemini_model


def llm_ready() -> bool:
    """True if .env has a Gemini key so we can call the API."""
    return bool(gemini_api_key())


def generate(question: str, hits: list[dict]) -> str:
    """Ask Gemini to answer using only the retrieved excerpts (plus SYSTEM_RULES)."""
    key = gemini_api_key()
    if not key:
        raise RuntimeError("Set GEMINI_API_KEY in .env")

    excerpts = "\n\n".join(f"[{h['filename']}, p.{h['page']}] {h['text']}" for h in hits)
    user = f"Excerpts:\n{excerpts}\n\nQuestion: {question}"

    client = genai.Client(api_key=key)
    chat = client.chats.create(
        model=gemini_model(),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_RULES,
            temperature=0.1,
        ),
    )
    return chat.send_message(user).text or ""
