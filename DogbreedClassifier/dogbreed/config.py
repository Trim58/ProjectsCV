from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "kaggle" / "70-dog-breedsimage-data-set"
CSV_PATH = DATA_DIR / "dogs.csv"
OUTPUTS_DIR = ROOT / "outputs"

# Dataset CSV has a few misspellings; show the corrected name in the UI.
DISPLAY_NAMES = {
    "German Sheperd": "German Shepherd",
    "Dalmation": "Dalmatian",
    "Great Perenees": "Great Pyrenees",
    "Elk Hound": "Elkhound",
    "Pekinese": "Pekingese",
    "Rhodesian": "Rhodesian Ridgeback",
    "Scotch Terrier": "Scottish Terrier",
    "Mex Hairless": "Mexican Hairless",
    "Bermaise": "Bernese Mountain Dog",
    "Blenheim": "Blenheim Spaniel",
    "American  Spaniel": "American Spaniel",
}

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


@dataclass
class TrainConfig:
    model_name: str = "mobilenet_v3"
    epochs: int = 8
    batch_size: int = 32
    lr: float = 1e-3
    finetune_lr: float = 1e-4
    weight_decay: float = 1e-4
    num_workers: int = 0
    seed: int = 42
    image_size: int = 224
    freeze_backbone: bool = True
    unfreeze_epoch: int = 5
    label_smoothing: float = 0.08
    early_stop_patience: int = 4
    breeds: list[str] | None = field(default=None)

    def run_dir(self) -> Path:
        return OUTPUTS_DIR / self.model_name
