"""Decide French → Dutch or Dutch → French."""

from __future__ import annotations

from langdetect import DetectorFactory, detect
from langdetect.lang_detect_exception import LangDetectException

from pdftranslator.config import LANG_NAMES

DetectorFactory.seed = 0


def detect_lang(text: str) -> str | None:
    """Return a language code, or None if the sample is too short to judge."""
    sample = " ".join(text.split())[:4000]
    if len(sample) < 20:
        return None
    try:
        return detect(sample)
    except LangDetectException:
        return None


def resolve_direction(text: str, direction: str) -> tuple[str, str, str | None]:
    """Return (source_lang, target_lang, warning).

    `auto` follows the detected language. An explicit direction is kept, and a
    warning is attached when the PDF looks like the other language.
    """
    if direction not in {"auto", "fr-nl", "nl-fr"}:
        raise ValueError("Direction must be auto, fr-nl, or nl-fr.")

    detected = detect_lang(text)
    if direction == "auto":
        if detected == "fr":
            return "fr", "nl", None
        if detected == "nl":
            return "nl", "fr", None
        if detected is None:
            raise ValueError("Could not tell if this PDF is French or Dutch. Choose a direction.")
        raise ValueError(
            f"Detected {detected}. Choose French → Dutch or Dutch → French."
        )

    source, target = ("fr", "nl") if direction == "fr-nl" else ("nl", "fr")
    warning = None
    if detected and detected != source:
        seen = LANG_NAMES.get(detected, detected)
        warning = (
            f"This PDF looks {seen}. "
            f"The selected direction is {LANG_NAMES[source]} → {LANG_NAMES[target]}."
        )
    return source, target, warning
