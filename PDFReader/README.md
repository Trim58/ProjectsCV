# CitePDF — study notes

A **RAG** (retrieval-augmented generation) app: upload a PDF, ask a question, get an answer **only from that PDF**, with **page citations**. If the file does not contain the answer, the app **refuses** instead of guessing.

This README is the recap of the project. Read it when something slips. Then open the file named in each section.

---

## How to run

```bash
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey). Never commit `.env`.

```bash
python -m citepdf sample          # writes sample.pdf
python -m citepdf serve           # UI at http://127.0.0.1:8080
python -m citepdf ingest sample.pdf
python -m citepdf ask "Who is the CEO?"
```

Demo questions on `sample.pdf` (Northwind Robotics):

| Question | Should happen |
| --- | --- |
| Who is the CEO? | Maya Chen, page 1 |
| What is the payload of Atlas-7? | 1200 kilograms, page 2 |
| What is the capital of France? | Refusal — not in the PDF |

---

## The one idea

A **language model (Gemini)** does **not** search your PDF. It predicts the next words from whatever text you give it, plus patterns in its **weights** (training data). It does not open a browser unless you add a search tool (we do not).

If you only ask “Who is the CEO?”, it may invent a name. If you paste the **wrong** pages, a bigger model cannot “save” the answer — it never saw Maya Chen.

**RAG** inserts a search step:

1. Turn the PDF into text (pages).
2. Cut text into **chunks** (small passages, with **overlap**).
3. Turn each chunk into a **vector** (MiniLM).
4. Store vectors in **Chroma**.
5. Turn the **question** into a vector with the **same** MiniLM.
6. Keep the **nearest** chunks (`top_k`), drop ones that are too far (`MAX_DISTANCE`).
7. Send **only those excerpts** to Gemini, with rules: answer from this, or say you don’t know; cite `[p.2]`.

MiniLM **selects** text. Gemini **writes** the sentence. Mixing those two jobs is the usual interview mistake.

---

## Embeddings (MiniLM) — if you forget the maths

**Model we use:** `all-MiniLM-L6-v2` (Chroma’s default). Local, no API. Output: **384 numbers**, L2 length **1**.

**Not** a thesaurus of word pairs. Not one “degree” per phrase.

**What happens to a sentence**

1. **Tokens** — split against a **fixed vocab** (~30,522 pieces). Not always 1 word = 1 token. Unknown pieces → subwords or `[UNK]`. `[CLS]` / `[SEP]` are markers. `[PAD]` fills length and is ignored.
2. **Lookup** — each token id is a row in a learned table (384-D). Those rows were **not** hand-picked; training nudged them.
3. **Position** — where the token sits in the sentence is added.
4. **Transformer (6 layers)** — tokens mix via **attention**. Same word, two sentences → two different hidden vectors (**contextual**).
5. **Mean pool** — average token vectors → **one** 384-D point for the whole **chunk**.
6. **Normalize** — unit arrow. We search **chunk** arrows, not word arrows.

**Comparing two texts:** there is no angle for one phrase alone. Take question vector **Q** and chunk vector **C**.

```text
cosine similarity = (Q · C) / (|Q| |C|)
```

Because MiniLM already sets `|Q| = |C| = 1`, cosine = **dot product** (multiply matching slots, add). Range **-1 to 1**. **1** = same direction, **0** = unrelated, **-1** = opposite.

We do **not** assign each phrase a degree and subtract. We rank **pairwise** cosines.

**Chroma “distance”** (what the code prints): **smaller is closer**. For cosine space this is roughly `1 - similarity`.

**Same model always.** Chunks embedded with MiniLM-384 and a question embedded with another model = two different maps. Nearest neighbour is meaningless.

**Not perfect.** Paraphrases usually land close. Negation, numbers, jargon, mixed topics in one chunk can fail. That is why we chunk, use `top_k`, a distance cap, and a strict Gemini prompt.

---

## Chroma

**Chroma** is a **vector database** installed as a **Python library** (`import chromadb`). It runs **on your machine**. “API” here means its functions (`add`, `query`), not a website.

- **Ingest (once):** embed chunk **texts**, save vectors + page metadata under `data/chroma/`.
- **Query (every question):** embed the question, return nearest rows.

The collection **name** is `pdf_chunks`. That is a table name inside `data/chroma/chroma.sqlite3`, not a file called `pdf_chunks`. UUID folders next to it hold the index. Do not edit those files by hand.

`include=["documents", "metadatas", "distances"]` — those strings are **keys Chroma understands**, not variables we defined. The result is a dict we store in `result`.

---

## Gemini vs MiniLM

| | MiniLM | Gemini |
| --- | --- | --- |
| Job | Meaning → 384-D vector | Write the answer |
| Where | Your PC | Google API |
| Sees | Each chunk / the question | Only the retrieved excerpts + rules |

`SYSTEM_RULES` stop Gemini from using **parametric memory** (training weights) when the excerpts are about the wrong topic.

---

## Folders (ignore `.venv` internals)

| Path | Role | GitHub? |
| --- | --- | --- |
| `citepdf/` | All Python logic | Yes |
| `static/` | HTML/CSS/JS for the browser | Yes |
| `sample.pdf` | Demo handbook | Yes |
| `requirements.txt` | pip packages | Yes |
| `.env.example` | Key names, no secrets | Yes |
| `.env` | Real `GEMINI_API_KEY` | **No** |
| `.venv/` | Isolated Python + libraries | **No** |
| `data/` | Chroma index + uploads | **No** |

**`.venv`:** private interpreter so this project’s `pypdf` / `chromadb` / `google-genai` do not fight other projects. Run `.\.venv\Scripts\python.exe` (or `activate` first).

---

## Files — map for later

Read these in this order when you review:

1. `citepdf/config.py` — knobs and `.env`
2. `citepdf/pdf.py` — pages + chunks
3. `citepdf/store.py` — Chroma save/search
4. `citepdf/llm.py` — Gemini
5. `citepdf/rag.py` — the loop (retrieve → filter → generate)
6. `citepdf/server.py` — HTTP routes
7. `citepdf/__main__.py` — `python -m citepdf ...`
8. `citepdf/__init__.py` — package marker
9. `static/index.html`, `app.css`, `app.js` — UI
10. `requirements.txt`, `.gitignore`, `.env.example`

### `citepdf/config.py`

Loads `.env`. Sets folders (`data/chroma`, uploads). **CHUNK_SIZE** 500, **CHUNK_OVERLAP** 80 (overlap so a split sentence still exists in one chunk). **TOP_K** 3 (never 100 pages). **MAX_DISTANCE** 0.75 (Chroma cosine distance; above this we refuse). **SYSTEM_RULES** for Gemini.

### `citepdf/pdf.py`

`extract_pages` — PDF is layout, not `.txt`. `pypdf` rebuilds text **per page** (page 1, not 0) for citations. Empty/scan PDFs error.

`chunk_pages` — never merges two pages. Break on spaces. Step forward by `size - overlap`.

### `citepdf/store.py`

`DefaultEmbeddingFunction()` = MiniLM. `add_document` stores text; Chroma embeds it. `query` embeds the question the same way. `reset` wipes the collection. Metadata keeps `filename` and `page`.

### `citepdf/llm.py`

`generate` — system instruction = rules; user message = excerpts + question. `temperature=0.1` = less random. No MiniLM here.

### `citepdf/rag.py`

`ask` — `store.query` → keep hits with `distance <= MAX_DISTANCE` → if none, return refusal **without calling Gemini** → else `llm.generate`. Sources are unique filename+page for the UI.

### `citepdf/server.py`

FastAPI. `/api/upload`, `/api/sample`, `/api/ask`, `/api/reset`, `/api/health`. Then mounts `static/` as the website. Logic stays in `rag.py`.

### `citepdf/__main__.py`

CLI: `sample`, `serve`, `ingest`, `ask`.

### `static/`

Browser: upload, load sample, ask, show citations + “retrieved chunks” (so you can **show** RAG in an interview).

---

## Interview / CV

**Line:** *CitePDF — Python RAG assistant: PDF chunking, MiniLM embeddings, Chroma retrieval, grounded Gemini answers with page citations and refusal on out-of-document questions.*

**If they ask “why not dump the whole PDF?”** — tokens, cost, lost-in-the-middle, privacy.

**If they ask “why not LangChain?”** — every step is a small file you can debug and explain.

**If search is wrong, can GPT-4 still be right?** — Only if it cheats with weights or the web. A grounded RAG app should not.

---

## Security

Never paste API keys in chat or GitHub. If a key leaked, delete it in AI Studio and put a new one in `.env` only.
