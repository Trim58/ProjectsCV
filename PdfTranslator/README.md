# PdfTranslator

French ↔ Dutch translation for text PDFs. LangChain splits each page into segments, Chroma stores a glossary and sentences you have already translated, and Gemini translates only the segments that are not saved yet. The result is a new PDF.

```
PDF → pages → segments → Chroma (terms + saved sentences)
                              ↓
                    new segments → Gemini → translated PDF
                              ↓
                    each new pair is saved in Chroma
```

**CV line:** *PdfTranslator — French↔Dutch PDF translation: LangChain page splitting, a Chroma translation memory (glossary + past segments), Gemini for new text only, and a downloadable PDF.*

---

## Run

```powershell
cd PdfTranslator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Put `GEMINI_API_KEY` in `.env`. Never commit that file.

```powershell
python -m pdftranslator sample   # sample_fr.pdf and sample_nl.pdf
python -m pdftranslator check    # glossary match, no Gemini call
python -m pdftranslator serve    # http://127.0.0.1:8091
```

The first `check` or `serve` downloads multilingual MiniLM into `data/models` (about 100 MB, once).

Terminal translation:

```powershell
python -m pdftranslator translate sample_fr.pdf --to nl
python -m pdftranslator memory
```

---

## Demo

1. Open http://127.0.0.1:8091 and wait until the status line says the glossary is loaded.
2. Leave the direction on **Detect automatically** and click **Translate sample**. The sample is French, so the target is Dutch.
3. The result lists the glossary terms that appear in the note (`réunion → vergadering`, and the others). Those lines were retrieved from Chroma and sent with the prompt.
4. Download the PDF.
5. Click **Translate sample** again. Every segment is reused. **Gemini calls** is 0.
6. **Clear saved translations** removes the segments and keeps the glossary. The next run calls Gemini again.
7. Switch the direction to **Nederlands → Français** and click **Translate sample**. That uses `sample_nl.pdf`.

A glossary CSV has columns `french,dutch`. **Add glossary CSV** stores each row both ways.

---

## What each step does

1. **Read** — `PyPDFLoader` gives one LangChain document per page. Page numbers in the UI start at 1. A scan has no text layer, so it is rejected.
2. **Split** — `RecursiveCharacterTextSplitter` breaks a page on blank lines, then spaces. `CHUNK_SIZE` is 320 characters. `CHUNK_OVERLAP` is 0 because a repeated span would be translated twice and written twice.
3. **Memory** — For each segment, Chroma is asked two things:
   - Is this exact text already saved? If yes, copy that translation and skip Gemini.
   - Which glossary terms appear in the text, and which saved segments are close (cosine distance ≤ 0.40)? Those pairs go into the prompt so the wording stays stable.
4. **Translate** — LangChain sends a batch of up to 5 new segments to Gemini. The reply uses `<<<1>>>` markers so each translation can be put back on the right segment.
5. **Save and write** — New pairs are upserted into the collection `translation_memory`. `render.py` writes one block of text per source page. The original layout (columns, images, headers) is not reconstructed.

The embedding model is `paraphrase-multilingual-MiniLM-L12-v2` (384 numbers, local ONNX via FastEmbed). French and Dutch share that space, so a later sentence with different wording can still land next to a saved one. The same English MiniLM is a poor fit here because these documents are not English.

Chroma stores the **source text** as the document and the **translation** in metadata, plus `kind` (`glossary` or `segment`) and `pair` (`fr-nl` or `nl-fr`). Search always filters on `kind` and `pair`, so a Dutch glossary row is not offered while translating into Dutch.

---

## Files

| File | Role |
| --- | --- |
| `pdftranslator/config.py` | Paths, chunk size, distance cap, Gemini key |
| `pdftranslator/documents.py` | PDF loader and splitter |
| `pdftranslator/embeddings.py` | Multilingual MiniLM |
| `pdftranslator/memory.py` | Chroma: glossary, exact reuse, similar segments |
| `pdftranslator/languages.py` | Detect French or Dutch, or honour the dropdown |
| `pdftranslator/translate.py` | LangChain prompt and Gemini |
| `pdftranslator/render.py` | Translated PDF |
| `pdftranslator/pipeline.py` | The sequence above |
| `pdftranslator/server.py` | HTTP routes and the UI |
| `pdftranslator/sample_pdf.py` | The two demo notes |
| `glossary.csv` | French, Dutch term pairs |
| `fonts/` | DejaVu Sans, so accents survive in the PDF |
| `static/` | The page |

`data/` (index, uploads, output PDFs, model weights) is gitignored.

---

## Limits

- French and Dutch text PDFs only.
- Up to 25 pages, 100 segments, 15 MB.
- The new PDF is the translated text, page by page. It is not a visual copy of the original.
- Glossary match ignores accents (`réunion` matches `reunion`) and requires the term as a whole word.
- This server is for your machine: `127.0.0.1` only.

If you change `EMBED_MODEL`, delete `data/chroma` first. Old vectors were built with the previous model.

DejaVu Sans is under `fonts/LICENSE` (Bitstream Vera, DejaVu changes in the public domain).
