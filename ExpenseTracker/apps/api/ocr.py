from __future__ import annotations

import re
from datetime import date, datetime
from functools import lru_cache
from typing import Any

import numpy as np
from PIL import Image

MONEY_RE = re.compile(
    r"(?<!\d)(?:[$€£]\s*)?(\d{1,3}(?:[.,]\d{3})*[.,]\d{2})(?:\s*[$€£])?"
)
TOTAL_HINT = re.compile(
    r"(grand\s*)?total|amount\s*due|balance\s*due|summe|gesamt|to\s*pay",
    re.I,
)
DATE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b"
)
SKIP_MERCHANT = re.compile(
    r"total|subtotal|tax|tel|www|http|receipt|invoice|thank|visa|mastercard|change|cash",
    re.I,
)


@lru_cache(maxsize=1)
def _engine() -> Any:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:  # pragma: no cover - package rename fallback
        from rapidocr import RapidOCR
    return RapidOCR()


def _parse_money(raw: str) -> float | None:
    cleaned = raw.replace(" ", "").replace(",", "")
    if raw.count(",") == 1 and raw.count(".") == 0:
        cleaned = raw.replace(" ", "").replace(",", ".")
    try:
        value = float(cleaned)
    except ValueError:
        return None
    if value <= 0 or value > 1_000_000:
        return None
    return round(value, 2)


def extract_amount(lines: list[str]) -> float | None:
    hinted: list[float] = []
    all_values: list[float] = []
    for line in lines:
        matches = MONEY_RE.findall(line)
        parsed = [v for v in (_parse_money(m) for m in matches) if v is not None]
        all_values.extend(parsed)
        if TOTAL_HINT.search(line):
            hinted.extend(parsed)
    if hinted:
        return max(hinted)
    return max(all_values) if all_values else None


def extract_date(lines: list[str]) -> str | None:
    for line in lines:
        match = DATE_RE.search(line)
        if not match:
            continue
        raw = match.group(1)
        for fmt in ("%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                parsed = datetime.strptime(raw, fmt).date()
                if parsed <= date.today():
                    return parsed.isoformat()
            except ValueError:
                continue
    return None


def extract_merchant(lines: list[str]) -> str | None:
    for line in lines[:8]:
        text = line.strip()
        if len(text) < 3 or MONEY_RE.search(text) or SKIP_MERCHANT.search(text):
            continue
        if DATE_RE.search(text):
            continue
        return text[:80]
    return None


def read_receipt(image: Image.Image) -> dict[str, Any]:
    rgb = image.convert("RGB")
    array = np.array(rgb)
    try:
        output = _engine()(array)
    except Exception as exc:  # noqa: BLE001
        return {
            "lines": [],
            "full_text": "",
            "merchant": None,
            "amount": None,
            "date": None,
            "error": str(exc),
        }

    pairs: list[tuple[str, float]] = []
    if output is None:
        pairs = []
    elif hasattr(output, "txts"):
        txts = list(output.txts or [])
        scores = list(output.scores or [1.0] * len(txts))
        pairs = list(zip(txts, scores))
    elif isinstance(output, tuple):
        result = output[0] or []
        pairs = [(item[1], float(item[2])) for item in result if len(item) >= 3]
    elif isinstance(output, list):
        pairs = [(item[1], float(item[2])) for item in output if len(item) >= 3]

    lines = [text for text, _ in pairs if text and str(text).strip()]
    return {
        "lines": [{"text": text, "confidence": round(float(score), 3)} for text, score in pairs],
        "full_text": "\n".join(lines),
        "merchant": extract_merchant(lines),
        "amount": extract_amount(lines),
        "date": extract_date(lines),
        "error": None,
    }
