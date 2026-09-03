from __future__ import annotations

import io

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

from dogbreed.config import IMAGENET_MEAN, IMAGENET_STD


def last_conv2d(model: nn.Module) -> nn.Conv2d:
    layer = None
    for module in model.modules():
        if isinstance(module, nn.Conv2d):
            layer = module
    if layer is None:
        raise RuntimeError("No Conv2d layer found for Grad-CAM")
    return layer


class GradCAM:
    def __init__(self, model: nn.Module, target_layer: nn.Module | None = None):
        self.model = model
        self.layer = target_layer or last_conv2d(model)
        self._activations = None
        self._gradients = None
        self._hooks = [
            self.layer.register_forward_hook(self._on_forward),
            self.layer.register_full_backward_hook(self._on_backward),
        ]

    def _on_forward(self, _module, _inp, output):
        self._activations = output.detach()

    def _on_backward(self, _module, _gin, gout):
        self._gradients = gout[0].detach()

    def close(self):
        for h in self._hooks:
            h.remove()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def __call__(self, logits: torch.Tensor, class_idx: int) -> np.ndarray:
        self.model.zero_grad(set_to_none=True)
        score = logits[:, class_idx].sum()
        score.backward(retain_graph=True)
        grads = self._gradients
        acts = self._activations
        weights = grads.mean(dim=(2, 3), keepdim=True)
        cam = (weights * acts).sum(dim=1, keepdim=True)
        cam = F.relu(cam)
        cam = F.interpolate(cam, size=(224, 224), mode="bilinear", align_corners=False)
        cam = cam.squeeze().cpu().numpy()
        cam -= cam.min()
        if cam.max() > 0:
            cam /= cam.max()
        return cam


def tensor_to_image(x: torch.Tensor) -> Image.Image:
    mean = torch.tensor(IMAGENET_MEAN, device=x.device).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=x.device).view(3, 1, 1)
    x = (x * std + mean).clamp(0, 1).detach().cpu()
    arr = (x.permute(1, 2, 0).numpy() * 255).astype(np.uint8)
    return Image.fromarray(arr)


def colorize_cam(cam: np.ndarray) -> Image.Image:
    """Copper heatmap without matplotlib."""
    t = np.clip(cam, 0, 1)
    r = np.clip(80 + 175 * np.sqrt(t), 0, 255)
    g = np.clip(40 + 90 * t + 40 * (t**2), 0, 255)
    b = np.clip(24 + 20 * (1 - t), 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return Image.fromarray(rgb)


def overlay_cam(base: Image.Image, cam: np.ndarray, alpha: float = 0.45) -> Image.Image:
    base = base.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
    heat = colorize_cam(cam).resize(base.size, Image.Resampling.BILINEAR)
    return Image.blend(base, heat, alpha)


def image_to_png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()
