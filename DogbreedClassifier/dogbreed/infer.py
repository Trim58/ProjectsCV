from __future__ import annotations

from pathlib import Path

import torch
from PIL import Image

from dogbreed.cam import GradCAM, image_to_png_bytes, overlay_cam, tensor_to_image
from dogbreed.config import OUTPUTS_DIR
from dogbreed.data import infer_transform
from dogbreed.models import build_model


def checkpoint_path() -> Path:
    return OUTPUTS_DIR / "best.pt"


def load_runtime(path: Path | None = None, map_device: str | None = None):
    path = path or checkpoint_path()
    if not path.exists():
        raise FileNotFoundError(
            f"No trained model at {path}. Run: python -m dogbreed.train --model mobilenet_v3"
        )
    device = torch.device(map_device or ("cuda" if torch.cuda.is_available() else "cpu"))
    ckpt = torch.load(path, map_location=device, weights_only=False)
    classes = ckpt["classes"]
    display_names = ckpt.get("display_names") or classes
    model = build_model(ckpt["model_name"], len(classes), pretrained=False)
    model.load_state_dict(ckpt["model_state"])
    model.to(device)
    model.eval()
    tfm = infer_transform(ckpt.get("image_size", 224))
    return {
        "model": model,
        "classes": classes,
        "display_names": display_names,
        "image_size": ckpt.get("image_size", 224),
        "model_name": ckpt["model_name"],
        "metrics": ckpt.get("metrics", {}),
        "device": device,
        "transform": tfm,
        "path": str(path),
    }


@torch.no_grad()
def _forward(runtime, tensor):
    return runtime["model"](tensor)


def predict_pil(image: Image.Image, runtime: dict, topk: int = 5, explain: bool = False) -> dict:
    image = image.convert("RGB")
    tensor = runtime["transform"](image).unsqueeze(0).to(runtime["device"])
    model = runtime["model"]
    classes = runtime["classes"]
    display_names = runtime["display_names"]
    k = max(1, min(topk, len(classes)))

    if explain:
        model.zero_grad(set_to_none=True)
        with torch.enable_grad():
            tensor_g = tensor.detach().requires_grad_(True)
            with GradCAM(model) as cam_engine:
                logits = model(tensor_g)
                probs = torch.softmax(logits, dim=1).squeeze(0)
                confs, idxs = torch.topk(probs, k)
                heatmap = cam_engine(logits, int(idxs[0].item()))
        overlay = overlay_cam(tensor_to_image(tensor.squeeze(0)), heatmap)
        cam_png = image_to_png_bytes(overlay)
    else:
        logits = _forward(runtime, tensor)
        probs = torch.softmax(logits, dim=1).squeeze(0)
        confs, idxs = torch.topk(probs, k)
        cam_png = None

    top = []
    for conf, idx in zip(confs.tolist(), idxs.tolist()):
        top.append(
            {
                "class_id": int(idx),
                "label": classes[int(idx)],
                "display_name": display_names[int(idx)],
                "confidence": round(float(conf) * 100, 2),
            }
        )
    return {"top1": top[0], "topk": top, "cam_png": cam_png}
