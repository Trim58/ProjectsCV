from __future__ import annotations

from pathlib import Path

import pandas as pd
import torch
from PIL import Image, ImageFile
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from dogbreed.config import (
    CSV_PATH,
    DATA_DIR,
    DISPLAY_NAMES,
    IMAGENET_MEAN,
    IMAGENET_STD,
    TrainConfig,
)

ImageFile.LOAD_TRUNCATED_IMAGES = True


def normalize_label(raw: str) -> str:
    return " ".join(str(raw).split())


def display_name(label: str) -> str:
    return DISPLAY_NAMES.get(label, DISPLAY_NAMES.get(normalize_label(label), normalize_label(label)))


def load_frame(breeds: list[str] | None = None) -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df.columns = df.columns.str.strip()
    df["labels"] = df["labels"].map(normalize_label)
    df["filepaths"] = df["filepaths"].astype(str).str.replace("\\", "/", regex=False)
    df["abs_path"] = df["filepaths"].map(lambda p: DATA_DIR / p)
    df = df[df["abs_path"].map(lambda p: Path(p).is_file())].reset_index(drop=True)
    if breeds:
        wanted = {normalize_label(b) for b in breeds}
        df = df[df["labels"].isin(wanted)].reset_index(drop=True)
    return df


def class_list(df: pd.DataFrame) -> list[str]:
    return sorted(df["labels"].unique().tolist())


class DogBreedDataset(Dataset):
    def __init__(self, frame: pd.DataFrame, class_to_idx: dict[str, int], transform=None):
        self.frame = frame.reset_index(drop=True)
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self) -> int:
        return len(self.frame)

    def __getitem__(self, idx: int):
        row = self.frame.iloc[idx]
        image = Image.open(row["abs_path"]).convert("RGB")
        if self.transform:
            image = self.transform(image)
        target = self.class_to_idx[row["labels"]]
        return image, target


def build_transforms(image_size: int, train: bool):
    if train:
        return transforms.Compose(
            [
                transforms.RandomResizedCrop(image_size, scale=(0.7, 1.0)),
                transforms.RandomHorizontalFlip(),
                transforms.ColorJitter(0.2, 0.2, 0.2, 0.05),
                transforms.ToTensor(),
                transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
                transforms.RandomErasing(p=0.15),
            ]
        )
    return transforms.Compose(
        [
            transforms.Resize(int(image_size * 1.14)),
            transforms.CenterCrop(image_size),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def infer_transform(image_size: int = 224):
    return build_transforms(image_size, train=False)


def make_loaders(cfg: TrainConfig):
    df = load_frame(cfg.breeds)
    classes = class_list(df)
    class_to_idx = {name: i for i, name in enumerate(classes)}

    splits = {}
    for split, key in (("train", "train"), ("val", "valid"), ("test", "test")):
        part = df[df["data set"] == key].copy()
        part = part[part["labels"].isin(class_to_idx)]
        splits[split] = part.reset_index(drop=True)

    train_ds = DogBreedDataset(splits["train"], class_to_idx, build_transforms(cfg.image_size, True))
    val_ds = DogBreedDataset(splits["val"], class_to_idx, build_transforms(cfg.image_size, False))
    test_ds = DogBreedDataset(splits["test"], class_to_idx, build_transforms(cfg.image_size, False))

    loader_kw = dict(
        batch_size=cfg.batch_size,
        num_workers=cfg.num_workers,
        pin_memory=torch.cuda.is_available(),
    )
    loaders = {
        "train": DataLoader(train_ds, shuffle=True, **loader_kw),
        "val": DataLoader(val_ds, shuffle=False, **loader_kw),
        "test": DataLoader(test_ds, shuffle=False, **loader_kw),
    }
    return loaders, classes, class_to_idx, splits
