from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, f1_score
from tqdm import tqdm

from dogbreed.config import OUTPUTS_DIR, TrainConfig
from dogbreed.data import display_name, make_loaders
from dogbreed.evaluate import evaluate_loader, save_confusion_matrix
from dogbreed.models import build_model, count_parameters, set_backbone_trainable


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


@torch.no_grad()
def run_split(model, loader, dev) -> tuple[float, float]:
    model.eval()
    y_true, y_pred = [], []
    for xb, yb in loader:
        xb = xb.to(dev, non_blocking=True)
        logits = model(xb)
        y_true.extend(yb.tolist())
        y_pred.extend(logits.argmax(1).cpu().tolist())
    return (
        float(accuracy_score(y_true, y_pred)),
        float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
    )


def train_one_epoch(model, loader, criterion, optimizer, scaler, dev) -> float:
    model.train()
    running = 0.0
    n = 0
    for xb, yb in tqdm(loader, desc="train", leave=False):
        xb = xb.to(dev, non_blocking=True)
        yb = yb.to(dev, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        if scaler is not None:
            with torch.autocast(device_type=dev.type, dtype=torch.float16):
                loss = criterion(model(xb), yb)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss = criterion(model(xb), yb)
            loss.backward()
            optimizer.step()
        running += loss.item() * xb.size(0)
        n += xb.size(0)
    return running / max(n, 1)


def save_checkpoint(path: Path, model, cfg: TrainConfig, classes, metrics: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model_name": cfg.model_name,
        "model_state": model.state_dict(),
        "classes": classes,
        "display_names": [display_name(c) for c in classes],
        "image_size": cfg.image_size,
        "metrics": metrics,
        "config": {
            "epochs": cfg.epochs,
            "batch_size": cfg.batch_size,
            "lr": cfg.lr,
            "weight_decay": cfg.weight_decay,
            "label_smoothing": cfg.label_smoothing,
        },
    }
    torch.save(payload, path)
    with (path.parent / "class_index.json").open("w", encoding="utf-8") as f:
        json.dump({"classes": classes, "display_names": payload["display_names"]}, f, indent=2)


def train(cfg: TrainConfig) -> dict:
    set_seed(cfg.seed)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    dev = device()
    loaders, classes, _class_to_idx, _splits = make_loaders(cfg)
    pretrained = cfg.model_name.lower() not in {"custom", "custom_cnn"}
    model = build_model(cfg.model_name, len(classes), pretrained=pretrained).to(dev)

    if pretrained and cfg.freeze_backbone:
        set_backbone_trainable(model, trainable=False)
    total, trainable = count_parameters(model)
    print(f"Device: {dev}")
    print(f"Model: {cfg.model_name} | classes: {len(classes)}")
    print(f"Params: {total:,} total / {trainable:,} trainable")
    print(
        f"Splits: train={len(loaders['train'].dataset)} "
        f"val={len(loaders['val'].dataset)} test={len(loaders['test'].dataset)}"
    )

    criterion = nn.CrossEntropyLoss(label_smoothing=cfg.label_smoothing)
    scaler = torch.amp.GradScaler("cuda") if dev.type == "cuda" else None
    history = []
    best_f1 = -1.0
    best_path = cfg.run_dir() / "best.pt"
    stale = 0
    t0 = time.perf_counter()
    unfrozen = False

    def make_optimizer(finetune: bool, remaining: int):
        params = [p for p in model.parameters() if p.requires_grad]
        lr = cfg.finetune_lr if finetune else cfg.lr
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=cfg.weight_decay)
        sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(remaining, 1))
        return opt, sch, lr

    optimizer, scheduler, lr = make_optimizer(False, cfg.epochs)

    for epoch in range(1, cfg.epochs + 1):
        if pretrained and cfg.freeze_backbone and not unfrozen and epoch >= cfg.unfreeze_epoch:
            set_backbone_trainable(model, trainable=True, last_block_only=True)
            unfrozen = True
            optimizer, scheduler, lr = make_optimizer(True, cfg.epochs - epoch + 1)
            print("Unfroze last backbone block for fine-tuning")

        epoch_t0 = time.perf_counter()
        train_loss = train_one_epoch(model, loaders["train"], criterion, optimizer, scaler, dev)
        scheduler.step()
        val_acc, val_f1 = run_split(model, loaders["val"], dev)
        elapsed = time.perf_counter() - epoch_t0
        row = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_acc": round(val_acc, 4),
            "val_macro_f1": round(val_f1, 4),
            "seconds": round(elapsed, 1),
            "lr": lr,
        }
        history.append(row)
        print(
            f"epoch {epoch}/{cfg.epochs}  loss={train_loss:.4f}  "
            f"val_acc={val_acc:.3f}  val_f1={val_f1:.3f}  ({elapsed:.0f}s)"
        )

        if val_f1 > best_f1:
            best_f1 = val_f1
            stale = 0
            save_checkpoint(
                best_path,
                model,
                cfg,
                classes,
                {"val_acc": val_acc, "val_macro_f1": val_f1, "epoch": epoch},
            )
            print(f"  saved {best_path}")
        else:
            stale += 1
            if stale >= cfg.early_stop_patience:
                print("Early stopping")
                break

    ckpt = torch.load(best_path, map_location=dev, weights_only=False)
    model.load_state_dict(ckpt["model_state"])
    test_metrics, y_true, y_pred = evaluate_loader(model, loaders["test"], dev, classes)
    save_confusion_matrix(y_true, y_pred, [display_name(c) for c in classes], cfg.run_dir() / "confusion_matrix.png")

    summary = {
        "model": cfg.model_name,
        "device": str(dev),
        "num_classes": len(classes),
        "params_total": total,
        "train_seconds": round(time.perf_counter() - t0, 1),
        "history": history,
        "best_val": ckpt.get("metrics", {}),
        "test": test_metrics,
    }
    with (cfg.run_dir() / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    promote_best(best_path, test_metrics.get("accuracy", 0))
    print(f"Test acc={test_metrics['accuracy']:.3f}  macro_f1={test_metrics['macro_f1']:.3f}")
    return summary


def promote_best(candidate: Path, test_acc: float) -> None:
    """Keep outputs/best.pt pointed at the strongest evaluated run."""
    dest = OUTPUTS_DIR / "best.pt"
    meta_path = OUTPUTS_DIR / "best_meta.json"
    current = 0.0
    if meta_path.exists():
        try:
            current = json.loads(meta_path.read_text(encoding="utf-8")).get("test_accuracy", 0)
        except json.JSONDecodeError:
            current = 0.0
    if test_acc >= current or not dest.exists():
        payload = torch.load(candidate, map_location="cpu", weights_only=False)
        torch.save(payload, dest)
        meta_path.write_text(json.dumps({"source": str(candidate), "test_accuracy": test_acc}, indent=2), encoding="utf-8")
        print(f"Promoted {candidate} -> {dest}")


def parse_args() -> TrainConfig:
    p = argparse.ArgumentParser(description="Train a dog-breed classifier")
    p.add_argument("--model", default="mobilenet_v3", choices=["mobilenet_v3", "custom_cnn"])
    p.add_argument("--epochs", type=int, default=8)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--image-size", type=int, default=224)
    p.add_argument("--unfreeze-epoch", type=int, default=5)
    p.add_argument("--patience", type=int, default=4)
    args = p.parse_args()
    return TrainConfig(
        model_name=args.model,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        image_size=args.image_size,
        unfreeze_epoch=args.unfreeze_epoch,
        early_stop_patience=args.patience,
    )


def main() -> None:
    summary = train(parse_args())
    print(json.dumps({k: summary[k] for k in ("model", "num_classes", "test")}, indent=2))


if __name__ == "__main__":
    main()
