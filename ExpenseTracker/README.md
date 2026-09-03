# Expense Tracker with Receipt Scanner

Cross-platform expense tracker: offline SQLite on the phone, camera + OCR for receipts, and a web dashboard that runs an image classifier.

## Stack

- **Mobile:** Expo (React Native) + TypeScript, `expo-sqlite`, `expo-camera`
- **Dashboard:** Next.js + TypeScript
- **API:** FastAPI (Python) — OCR, image classification, expense sync

## Run (three terminals)

**1. API** (once: create a venv and install)

```bash
cd apps/api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**2. Dashboard** — http://localhost:3000

```bash
cd apps/web
npm run dev
```

**3. Phone app**

```bash
cd apps/mobile
npx expo start
```

Scan the QR code with **Expo Go**. Use a physical phone so the camera works. The app talks to the API at your computer’s LAN IP on port 8000 (`--host 0.0.0.0` is required).

## API

- Docs: http://127.0.0.1:8000/docs
- `POST /analyze` — OCR + image classifier
- `GET/POST /expenses` — synced expenses
