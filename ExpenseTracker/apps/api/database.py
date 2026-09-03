from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import Date, DateTime, Float, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DATA_DIR / 'expenses.db'}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    merchant: Mapped[str] = mapped_column(String(200))
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    category: Mapped[str] = mapped_column(String(40))
    date: Mapped[date] = mapped_column(Date)
    note: Mapped[str] = mapped_column(Text, default="")
    receipt_filename: Mapped[str | None] = mapped_column(String(260), nullable=True)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(40), default="dashboard")
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime)


SEED = [
    ("Trader Joe's", 54.23, "groceries", 2, "Oat milk, produce, bread"),
    ("Shell", 41.10, "transport", 3, "Fill-up"),
    ("Starbucks", 6.45, "dining", 3, "Iced latte"),
    ("Amazon", 29.99, "shopping", 5, "USB-C cable"),
    ("Chipotle", 14.80, "dining", 6, "Burrito bowl"),
    ("CVS", 18.47, "health", 8, "Vitamins"),
    ("Uber", 12.30, "transport", 8, "Ride downtown"),
    ("Whole Foods", 72.14, "groceries", 10, "Weekly shop"),
    ("Netflix", 15.99, "entertainment", 12, "Monthly"),
    ("IKEA", 48.00, "shopping", 14, "Desk lamp"),
    ("Sweetgreen", 16.25, "dining", 15, "Salad"),
    ("BP", 38.90, "transport", 17, "Gas"),
    ("Aldi", 33.41, "groceries", 20, "Staples"),
    ("AMC", 27.50, "entertainment", 22, "Movie tickets"),
    ("Pharmacy Plus", 9.80, "health", 24, "Ibuprofen"),
]


def seed_if_empty() -> None:
    with SessionLocal() as session:
        if session.scalar(select(Expense.id).limit(1)):
            return
        today = date.today()
        now = datetime.utcnow()
        for index, (merchant, amount, category, days_ago, note) in enumerate(SEED):
            session.add(
                Expense(
                    id=f"seed-{index + 1:02d}",
                    merchant=merchant,
                    amount=amount,
                    currency="USD",
                    category=category,
                    date=today - timedelta(days=days_ago),
                    note=note,
                    receipt_filename=None,
                    ocr_text=None,
                    source="seed",
                    created_at=now,
                    updated_at=now,
                )
            )
        session.commit()
