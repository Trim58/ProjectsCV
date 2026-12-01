"""LangChain prompt → Gemini. One call covers a small batch of segments."""

from __future__ import annotations

import re

from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from pdftranslator.config import BATCH_SIZE, LANG_NAMES, gemini_api_key, gemini_model

SYSTEM_RULES = (
    "You translate French and Dutch internal notes. "
    "Translate every block into the requested language and stop there. "
    "Keep numbers, dates, and proper names as written, and inflect glossary terms "
    "so the sentence reads naturally. "
    "When a term pair is listed, use that wording for the term. "
    "Do not add notes, quotes, or labels. "
    "Keep each <<<id>>> marker and put only the translation under it."
)


def translate_segments(
    items: list[dict],
    source_lang: str,
    target_lang: str,
) -> tuple[list[str], int]:
    """Translate `items` ({text, hints}) and return (translations, gemini calls)."""
    if not items:
        return [], 0
    output: list[str | None] = [None] * len(items)
    calls = 0
    for start in range(0, len(items), BATCH_SIZE):
        batch = items[start : start + BATCH_SIZE]
        calls += 1
        parsed = _call(batch, source_lang, target_lang)
        missing = [offset for offset in range(len(batch)) if not parsed.get(offset + 1)]
        for offset in missing:
            calls += 1
            single = _call([batch[offset]], source_lang, target_lang)
            if not single.get(1):
                raise RuntimeError("The model returned a translation that could not be read. Try again.")
            parsed[offset + 1] = single[1]
        for offset in range(len(batch)):
            output[start + offset] = parsed[offset + 1]
    return [text or "" for text in output], calls


def _call(items: list[dict], source_lang: str, target_lang: str) -> dict[int, str]:
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_RULES),
            ("human", "{body}"),
        ]
    )
    model = ChatGoogleGenerativeAI(
        model=gemini_model(),
        temperature=0.1,
        max_retries=2,
        max_output_tokens=4096,
        google_api_key=gemini_api_key(),
    )
    message = (prompt | model).invoke({"body": _body(items, source_lang, target_lang)})
    return _parse(_message_text(message), len(items))


def _body(items: list[dict], source_lang: str, target_lang: str) -> str:
    source = LANG_NAMES[source_lang]
    target = LANG_NAMES[target_lang]
    blocks = []
    for index, item in enumerate(items, start=1):
        hints = item.get("hints") or []
        if hints:
            lines = "\n".join(f"- {hint['source']} → {hint['target']}" for hint in hints)
            term_block = f"Term pairs:\n{lines}"
        else:
            term_block = "Term pairs: none"
        blocks.append(f"<<<{index}>>>\n{term_block}\nText:\n{item['text']}")
    return (
        f"Translate each block from {source} into {target}.\n"
        "Reply with the same <<<id>>> markers and the translation under each one.\n\n"
        + "\n\n".join(blocks)
    )


def _message_text(message: AIMessage | object) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                parts.append(str(part.get("text") or ""))
        return "".join(parts)
    return str(content or "")


def _parse(raw: str, count: int) -> dict[int, str]:
    text = raw.strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    matches = list(re.finditer(r"<<<\s*(\d+)\s*>>>", text))
    found: dict[int, str] = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        piece = text[start:end].strip()
        piece = re.sub(
            r"^(Translation|Vertaling|Traduction)\s*:\s*",
            "",
            piece,
            flags=re.IGNORECASE,
        ).strip()
        if piece:
            found[int(match.group(1))] = piece
    if count == 1 and 1 not in found and text and "<<<" not in text:
        found[1] = text
    return found
