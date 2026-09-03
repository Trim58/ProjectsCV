from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import onnxruntime as ort
from PIL import Image

CATEGORIES = [
    "groceries",
    "dining",
    "transport",
    "shopping",
    "health",
    "entertainment",
    "other",
]

KEYWORDS: dict[str, tuple[str, ...]] = {
    "groceries": (
        "grocery", "market", "supermarket", "walmart", "aldi", "lidl", "tesco",
        "kroger", "costco", "trader", "whole foods", "produce", "milk", "bread",
        "safeway", "spar", "carrefour", "rewe",
    ),
    "dining": (
        "restaurant", "cafe", "coffee", "starbucks", "mcdonald", "burger", "pizza",
        "diner", "grill", "kitchen", "bistro", "latte", "chipotle", "doordash",
        "uber eats", "bar ", "bakery", "sushi",
    ),
    "transport": (
        "uber", "lyft", "shell", "exxon", "chevron", "bp ", "gas", "fuel",
        "parking", "metro", "transit", "taxi", "toll", "petrol",
    ),
    "shopping": (
        "amazon", "target", "best buy", "ikea", "mall", "outlet", "clothing",
        "nike", "h&m", "zara", "store", "invoice",
    ),
    "health": (
        "pharmacy", "cvs", "walgreens", "hospital", "clinic", "doctor",
        "dental", "rx", "drug", "boots",
    ),
    "entertainment": (
        "netflix", "spotify", "cinema", "theater", "ticket", "steam",
        "game", "amc", "concert",
    ),
}

VISION_HINTS: dict[str, tuple[str, ...]] = {
    "groceries": (
        "grocery", "cucumber", "broccoli", "orange", "banana", "apple",
        "cabbage", "pineapple", "strawberry", "head cabbage", "bell pepper",
    ),
    "dining": (
        "espresso", "coffee", "pizza", "bagel", "hotdog", "cheeseburger",
        "ice cream", "restaurant", "plate", "wine", "beer", "pretzel", "soup",
    ),
    "transport": (
        "sports car", "minivan", "parking meter", "mountain bike", "limousine",
        "fire engine", "jeep", "pickup",
    ),
    "shopping": (
        "t-shirt", "running shoe", "handbag", "backpack", "suit", "necklace",
        "wallet", "purse", "sandal",
    ),
    "health": ("stethoscope", "pill bottle", "hospital", "lab coat"),
    "entertainment": (
        "guitar", "drum", "television", "joystick", "cinema", "stage",
        "microphone",
    ),
}

MODELS_DIR = Path(__file__).resolve().parent / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

MODEL_URLS = [
    "https://github.com/onnx/models/raw/main/validated/vision/classification/squeezenet/model/squeezenet1.1-7.onnx",
    "https://media.githubusercontent.com/media/onnx/models/main/validated/vision/classification/squeezenet/model/squeezenet1.1-7.onnx",
]
LABELS_URL = "https://raw.githubusercontent.com/pytorch/hub/master/imagenet_classes.txt"
MODEL_PATH = MODELS_DIR / "squeezenet1.1-7.onnx"
LABELS_PATH = MODELS_DIR / "imagenet_classes.txt"


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=60) as response, dest.open("wb") as handle:
        handle.write(response.read())


def _ensure_file(dest: Path, urls: list[str]) -> Path | None:
    if dest.exists() and dest.stat().st_size > 1_000:
        return dest
    for url in urls:
        try:
            _download(url, dest)
            if dest.exists() and dest.stat().st_size > 1_000:
                return dest
        except Exception:
            continue
    return dest if dest.exists() else None


@lru_cache(maxsize=1)
def _labels() -> list[str]:
    path = _ensure_file(LABELS_PATH, [LABELS_URL])
    if not path:
        return [f"class_{i}" for i in range(1000)]
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    return lines or [f"class_{i}" for i in range(1000)]


@lru_cache(maxsize=1)
def _session() -> ort.InferenceSession | None:
    path = _ensure_file(MODEL_PATH, MODEL_URLS)
    if not path:
        return None
    return ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])


def _preprocess(image: Image.Image) -> np.ndarray:
    resized = image.convert("RGB").resize((224, 224), Image.BILINEAR)
    array = np.asarray(resized).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    array = (array - mean) / std
    array = np.transpose(array, (2, 0, 1))
    return np.expand_dims(array, 0)


def _softmax(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values)
    exp = np.exp(shifted)
    return exp / np.sum(exp)


def classify_image(image: Image.Image) -> dict:
    try:
        session = _session()
    except Exception as exc:  # noqa: BLE001
        return {"model": "unavailable", "top": [], "error": str(exc)}
    if session is None:
        return {"model": "unavailable", "top": [], "error": "Could not download SqueezeNet weights."}

    tensor = _preprocess(image)
    input_name = session.get_inputs()[0].name
    output = session.run(None, {input_name: tensor})[0].reshape(-1)
    probs = _softmax(output)
    labels = _labels()
    top_idx = np.argsort(probs)[-5:][::-1]
    top = []
    for index in top_idx:
        label = labels[index] if index < len(labels) else f"class_{index}"
        top.append({"label": label, "score": round(float(probs[index]), 4)})
    return {"model": "squeezenet1.1-imagenet", "top": top, "error": None}


def _map_vision_label(label: str) -> str | None:
    lowered = label.lower()
    for category, hints in VISION_HINTS.items():
        if any(hint in lowered for hint in hints):
            return category
    return None


def classify_receipt(ocr_text: str, vision_top: list[dict]) -> dict:
    scores = {category: 0.08 for category in CATEGORIES}
    text = (ocr_text or "").lower()
    for category, words in KEYWORDS.items():
        hits = sum(1 for word in words if word in text)
        scores[category] += hits * 0.6
    for item in vision_top:
        mapped = _map_vision_label(item.get("label", ""))
        if mapped:
            scores[mapped] += float(item.get("score", 0)) * 0.8

    # Receipt photos are often classified as "envelope" / "menu" / "packet".
    # If OCR found a total, nudge away from "other".
    if any(char.isdigit() for char in text):
        scores["other"] *= 0.6

    # Sharpen the distribution so a clear keyword match does not look like a coin flip.
    temperature = 5.0
    total = sum(math.exp(value * temperature) for value in scores.values())
    probs = {key: round(math.exp(value * temperature) / total, 4) for key, value in scores.items()}
    label = max(probs, key=probs.get)
    return {"label": label, "confidence": probs[label], "scores": probs}
