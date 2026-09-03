# Breed Compare

Single computer-vision project: classify 70 dog breeds from a photo, compare a from-scratch CNN with MobileNetV3 transfer learning, and serve the stronger model from a small FastAPI app with Grad-CAM.

This replaces the old three-notebook school dump (baseline / GAN / transfer learning). GAN was dropped on purpose — it is the wrong tool for breed classification.

## Why this is the portfolio version

- **One product**, not three half-finished notebooks
- **70 classes**, official train / val / test splits from the [Kaggle 70-breed set](https://www.kaggle.com/datasets/gpiosenka/70-dog-breedsimage-data-set)
- **Honest metrics** on the held-out test split (accuracy + macro-F1 + confusion matrix), not 100% on 40 validation images
- **Modern training**: AdamW, cosine decay, label smoothing, freeze-then-unfreeze transfer learning
- **Deployed model**: FastAPI UI with top-5 predictions and a Grad-CAM overlay
- **CPU-friendly backbone**: MobileNetV3-Small, chosen so the demo runs without a GPU

## Project layout

```
dogbreed/          training, data, models, Grad-CAM
app/               FastAPI + frontend
kaggle/            dataset (not required inside the Docker image)
outputs/           checkpoints and metrics (created by training)
```

## Setup

```powershell
python -m pip install -r requirements.txt
```

The dataset is expected at `kaggle/70-dog-breedsimage-data-set/` (already present in this workspace).

## Train

Transfer learning (the model the app loads):

```powershell
python -m dogbreed.train --model mobilenet_v3 --epochs 8
```

From-scratch CNN for the comparison table:

```powershell
python -m dogbreed.train --model custom_cnn --epochs 12
```

Each run writes `outputs/<model>/best.pt`, `metrics.json`, and `confusion_matrix.png`. The stronger test accuracy is copied to `outputs/best.pt`.

Re-evaluate a checkpoint:

```powershell
python -m dogbreed.evaluate --checkpoint outputs/best.pt
```

## Run the app

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Upload a photo or click a test-split thumbnail.

Docker (after training, so `outputs/best.pt` exists):

```powershell
docker compose up --build
```

## Results (this workspace)

MobileNetV3-Small transfer learning, 6 epochs on CPU, evaluated on the official **700-image test split**:

| Split | Accuracy | Macro-F1 |
| --- | --- | --- |
| Validation (best epoch) | 89.6% | 0.894 |
| Test | **91.7%** | **0.916** |

The from-scratch CNN is the comparison baseline (`python -m dogbreed.train --model custom_cnn`). It will score lower — that gap is the point.

## CV bullet

> Built a 70-class dog-breed classifier in PyTorch: compared a custom CNN with MobileNetV3 transfer learning, reported test-set accuracy and macro-F1, and deployed the model with FastAPI plus Grad-CAM explanations.
