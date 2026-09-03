from __future__ import annotations

import torch.nn as nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small


class ConvBNAct(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, stride: int = 1):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, stride=stride, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.SiLU(inplace=True),
        )

    def forward(self, x):
        return self.block(x)


class ResidualStage(nn.Module):
    def __init__(self, channels: int):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
            nn.SiLU(inplace=True),
            nn.Conv2d(channels, channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
        )
        self.act = nn.SiLU(inplace=True)

    def forward(self, x):
        return self.act(x + self.block(x))


class CustomCNN(nn.Module):
    """Small residual CNN trained from scratch (no pretrained weights)."""

    def __init__(self, num_classes: int):
        super().__init__()
        self.features = nn.Sequential(
            ConvBNAct(3, 32, stride=2),
            ConvBNAct(32, 64, stride=2),
            ResidualStage(64),
            ConvBNAct(64, 128, stride=2),
            ResidualStage(128),
            ConvBNAct(128, 256, stride=2),
            ResidualStage(256),
            nn.Conv2d(256, 320, 1, bias=False),
            nn.BatchNorm2d(320),
            nn.SiLU(inplace=True),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Sequential(
            nn.Dropout(0.35),
            nn.Linear(320, num_classes),
        )

    def forward(self, x):
        x = self.features(x)
        x = self.pool(x).flatten(1)
        return self.classifier(x)


def _replace_mobilenet_head(model: nn.Module, num_classes: int) -> None:
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)


def build_model(name: str, num_classes: int, pretrained: bool = True) -> nn.Module:
    name = name.lower()
    if name in {"custom", "custom_cnn"}:
        return CustomCNN(num_classes)
    if name in {"mobilenet_v3", "mobilenet", "transfer"}:
        weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
        model = mobilenet_v3_small(weights=weights)
        _replace_mobilenet_head(model, num_classes)
        return model
    raise ValueError(f"Unknown model '{name}'. Use 'custom_cnn' or 'mobilenet_v3'.")


def set_backbone_trainable(model: nn.Module, trainable: bool, last_block_only: bool = False) -> None:
    if isinstance(model, CustomCNN):
        for p in model.parameters():
            p.requires_grad = True
        return
    if not hasattr(model, "features"):
        for p in model.parameters():
            p.requires_grad = True
        return
    for p in model.features.parameters():
        p.requires_grad = False
    for p in model.classifier.parameters():
        p.requires_grad = True
    if trainable and last_block_only:
        last = model.features[-1]
        for p in last.parameters():
            p.requires_grad = True
    elif trainable:
        for p in model.features.parameters():
            p.requires_grad = True


def count_parameters(model: nn.Module) -> tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable
