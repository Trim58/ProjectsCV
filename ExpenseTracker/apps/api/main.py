from __future__ import annotations

import uuid
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from classifier import CATEGORIES, classify_image, classify_receipt
from database import Base, Expense, SessionLocal, engine, seed_if_empty
from ocr import read_receipt
from sample_receipt import sample_receipt_png

STORAGE_DIR = Path(__file__).resolve().parent / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Expense Tracker API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ExpenseIn(BaseModel):
    id: str | None = None
    merchant: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0)
    currency: str = "USD"
    category: str
    date: date
    note: str = ""
    receipt_filename: str | None = None
    ocr_text: str | None = None
    source: str = "mobile"


class ExpenseOut(ExpenseIn):
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


def get_db() -> Session:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    seed_if_empty()


def _to_out(row: Expense) -> ExpenseOut:
    return ExpenseOut.model_validate(row)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/categories")
def categories() -> list[str]:
    return CATEGORIES


@app.get("/demo/receipt")
def demo_receipt() -> Response:
    return Response(content=sample_receipt_png(), media_type="image/png")


@app.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(db: Session = Depends(get_db)) -> list[ExpenseOut]:
    rows = db.scalars(select(Expense).order_by(Expense.date.desc(), Expense.created_at.desc())).all()
    return [_to_out(row) for row in rows]


@app.get("/expenses/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: str, db: Session = Depends(get_db)) -> ExpenseOut:
    row = db.get(Expense, expense_id)
    if not row:
        raise HTTPException(status_code=404, detail="Expense not found")
    return _to_out(row)


@app.post("/expenses", response_model=ExpenseOut)
def upsert_expense(payload: ExpenseIn, db: Session = Depends(get_db)) -> ExpenseOut:
    if payload.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid category")
    now = datetime.utcnow()
    expense_id = payload.id or str(uuid.uuid4())
    row = db.get(Expense, expense_id)
    if row:
        row.merchant = payload.merchant
        row.amount = payload.amount
        row.currency = payload.currency
        row.category = payload.category
        row.date = payload.date
        row.note = payload.note
        row.receipt_filename = payload.receipt_filename
        row.ocr_text = payload.ocr_text
        row.source = payload.source
        row.updated_at = now
    else:
        row = Expense(
            id=expense_id,
            merchant=payload.merchant,
            amount=payload.amount,
            currency=payload.currency,
            category=payload.category,
            date=payload.date,
            note=payload.note,
            receipt_filename=payload.receipt_filename,
            ocr_text=payload.ocr_text,
            source=payload.source,
            created_at=now,
            updated_at=now,
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return _to_out(row)


@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: str, db: Session = Depends(get_db)) -> dict[str, bool]:
    row = db.get(Expense, expense_id)
    if not row:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(row)
    db.commit()
    return {"ok": True}


@app.get("/storage/{filename}")
def get_receipt(filename: str) -> FileResponse:
    path = STORAGE_DIR / Path(filename).name
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)


def _save_upload(upload: UploadFile, data: bytes) -> str:
    suffix = Path(upload.filename or "receipt.jpg").suffix or ".jpg"
    filename = f"{uuid.uuid4().hex}{suffix.lower()}"
    (STORAGE_DIR / filename).write_bytes(data)
    return filename


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)) -> dict:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        image = Image.open(BytesIO(data))
        image.load()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Could not read image: {exc}") from exc

    filename = _save_upload(file, data)
    ocr = read_receipt(image)
    vision = classify_image(image)
    category = classify_receipt(ocr.get("full_text") or "", vision.get("top") or [])
    return {
        "receipt_filename": filename,
        "ocr": ocr,
        "vision": vision,
        "category": category,
        "suggested": {
            "merchant": ocr.get("merchant") or "Unknown merchant",
            "amount": ocr.get("amount"),
            "date": ocr.get("date") or date.today().isoformat(),
            "category": category["label"],
            "note": "",
        },
    }
