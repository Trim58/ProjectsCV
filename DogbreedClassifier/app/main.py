from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

from dogbreed.config import DATA_DIR, OUTPUTS_DIR, ROOT
from dogbreed.data import load_frame, display_name
from dogbreed.infer import checkpoint_path, load_runtime, predict_pil

STATIC_DIR = ROOT / "app" / "static"
LOG_PATH = OUTPUTS_DIR / "prediction_log.jsonl"

app = FastAPI(title="Dog Breed Classifier", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_runtime = None
_runtime_error = None


def get_runtime():
    global _runtime, _runtime_error
    if _runtime is not None:
        return _runtime
    try:
        _runtime = load_runtime()
        _runtime_error = None
    except Exception as exc:
        _runtime_error = str(exc)
        raise HTTPException(status_code=503, detail=_runtime_error) from exc
    return _runtime


@app.get("/")
def index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=500, detail="Frontend missing")
    return FileResponse(index_path)


@app.get("/api/health")
def health():
    path = checkpoint_path()
    ok = path.exists()
    return {
        "status": "ok" if ok else "model_missing",
        "checkpoint": str(path),
        "error": _runtime_error,
    }


@app.get("/api/meta")
def meta():
    rt = get_runtime()
    return {
        "model_name": rt["model_name"],
        "num_classes": len(rt["classes"]),
        "device": str(rt["device"]),
        "image_size": rt["image_size"],
        "metrics": rt["metrics"],
        "breeds": [
            {"label": label, "display_name": name}
            for label, name in zip(rt["classes"], rt["display_names"])
        ],
    }


@app.get("/api/samples")
def samples(limit: int = 12):
    df = load_frame()
    test = df[df["data set"] == "test"].copy()
    picked = test.groupby("labels", sort=True).head(1).head(max(1, min(limit, 24)))
    items = []
    for i, row in enumerate(picked.itertuples(index=False)):
        items.append(
            {
                "id": i,
                "label": row.labels,
                "display_name": display_name(row.labels),
                "path": str(row.filepaths),
                "url": f"/api/samples/{i}/image",
            }
        )
    app.state.sample_paths = [Path(p) for p in picked["abs_path"].tolist()]
    return items


@app.get("/api/samples/{sample_id}/image")
def sample_image(sample_id: int):
    paths = getattr(app.state, "sample_paths", None)
    if paths is None:
        samples(limit=12)
        paths = app.state.sample_paths
    if sample_id < 0 or sample_id >= len(paths):
        raise HTTPException(status_code=404, detail="Unknown sample")
    path = Path(paths[sample_id]).resolve()
    if DATA_DIR.resolve() not in path.parents:
        raise HTTPException(status_code=400, detail="Invalid sample path")
    return FileResponse(path)


@app.post("/api/predict")
async def predict(
    file: UploadFile = File(...),
    topk: int = Query(5, ge=1, le=10),
    explain: bool = Query(True),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    raw = await file.read()
    if len(raw) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large (max 8MB)")
    try:
        image = Image.open(BytesIO(raw))
        image.load()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read image") from exc

    rt = get_runtime()
    t0 = time.perf_counter()
    result = predict_pil(image, rt, topk=topk, explain=explain)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    result["latency_ms"] = ms
    result["model_name"] = rt["model_name"]

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    log_row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "filename": file.filename,
        "top1": result["top1"],
        "topk": result["topk"],
        "latency_ms": ms,
    }
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(log_row) + "\n")

    cam_png = result.pop("cam_png")
    payload = {**result, "has_cam": cam_png is not None}
    if cam_png is not None:
        import base64

        payload["cam_png_base64"] = base64.b64encode(cam_png).decode("ascii")
    return JSONResponse(payload)
