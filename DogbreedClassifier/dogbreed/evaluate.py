from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from dogbreed.config import OUTPUTS_DIR, TrainConfig
from dogbreed.data import display_name, make_loaders
from dogbreed.models import build_model


@torch.no_grad()
def evaluate_loader(model, loader, device, classes: list[str]):
    model.eval()
    y_true, y_pred = [], []
    for xb, yb in loader:
        xb = xb.to(device, non_blocking=True)
        logits = model(xb)
        y_true.extend(yb.tolist())
        y_pred.extend(logits.argmax(1).cpu().tolist())
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(classes))),
        target_names=[display_name(c) for c in classes],
        zero_division=0,
        output_dict=True,
    )
    metrics = {"accuracy": acc, "macro_f1": macro_f1, "n": len(y_true), "report": report}
    return metrics, y_true, y_pred


def save_confusion_matrix(y_true, y_pred, labels: list[str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(labels))))
    fig_w = max(8, min(28, 0.28 * len(labels) + 4))
    fig, ax = plt.subplots(figsize=(fig_w, fig_w * 0.82))
    im = ax.imshow(cm, cmap="YlOrBr")
    ax.set_title("Test-set confusion matrix")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    if len(labels) <= 20:
        ax.set_xticks(range(len(labels)), labels, rotation=90, fontsize=8)
        ax.set_yticks(range(len(labels)), labels, fontsize=8)
    else:
        ax.set_xticks([])
        ax.set_yticks([])
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def load_checkpoint(path: Path, device):
    ckpt = torch.load(path, map_location=device, weights_only=False)
    classes = ckpt["classes"]
    model = build_model(ckpt["model_name"], len(classes), pretrained=False)
    model.load_state_dict(ckpt["model_state"])
    model.to(device)
    model.eval()
    return model, ckpt


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluate a saved dog-breed checkpoint on the test split")
    p.add_argument("--checkpoint", type=Path, default=OUTPUTS_DIR / "best.pt")
    args = p.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, ckpt = load_checkpoint(args.checkpoint, device)
    cfg = TrainConfig(model_name=ckpt["model_name"], image_size=ckpt.get("image_size", 224), breeds=None)
    loaders, classes, _, _ = make_loaders(cfg)
    if classes != ckpt["classes"]:
        print("Warning: live class list does not match checkpoint; evaluating with checkpoint labels.")
    metrics, y_true, y_pred = evaluate_loader(model, loaders["test"], device, ckpt["classes"])
    out_dir = args.checkpoint.parent
    save_confusion_matrix(
        y_true, y_pred, [display_name(c) for c in ckpt["classes"]], out_dir / "confusion_matrix.png"
    )
    (out_dir / "test_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps({"accuracy": metrics["accuracy"], "macro_f1": metrics["macro_f1"], "n": metrics["n"]}, indent=2))


if __name__ == "__main__":
    main()
