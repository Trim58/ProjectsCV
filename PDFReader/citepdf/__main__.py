"""CLI: python -m citepdf sample|serve|ask "question" """

from __future__ import annotations

import argparse
from pathlib import Path

from citepdf.config import SAMPLE_PDF
from citepdf.pdf import chunk_pages, extract_pages
from citepdf import store
from citepdf.rag import ask


def cmd_sample() -> None:
    """Write sample.pdf with known facts (CEO, Atlas-7 payload)."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Northwind Robotics - Internal Notes")
    pdf.ln(12)
    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(
        0,
        8,
        "Northwind Robotics was founded in 2019 in Oslo. "
        "The current CEO is Maya Chen. "
        "The company has 140 employees.",
    )
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Product: Atlas-7")
    pdf.ln(12)
    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(
        0,
        8,
        "Atlas-7 is a warehouse robot. "
        "Maximum payload is 1200 kilograms. "
        "Battery runtime is 14 hours.",
    )
    pdf.output(str(SAMPLE_PDF))
    print(f"Wrote {SAMPLE_PDF}")


def cmd_ingest(path: Path) -> None:
    """Index a PDF from the command line."""
    import uuid

    pages = extract_pages(path)
    n = store.add_document(uuid.uuid4().hex[:10], path.name, chunk_pages(pages))
    print(f"Indexed {path.name}: {len(pages)} pages, {n} chunks")


def cmd_ask(question: str) -> None:
    """Print a RAG answer (and page citations) in the terminal."""
    result = ask(question)
    print(result["answer"])
    if result["sources"]:
        print()
        for src in result["sources"]:
            print(f"  - {src['filename']} p.{src['page']}  (distance {src['distance']})")


def cmd_serve() -> None:
    """Start the web UI on http://127.0.0.1:8080."""
    import uvicorn

    uvicorn.run("citepdf.server:app", host="127.0.0.1", port=8080, reload=True)


def main() -> None:
    """Parse sample|serve|ingest|ask and run that command."""
    parser = argparse.ArgumentParser(prog="citepdf", description="RAG over PDFs with citations.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sample", help="Write the demo PDF")
    sub.add_parser("serve", help="Start the web UI")
    p_ask = sub.add_parser("ask", help="Ask after ingesting")
    p_ask.add_argument("question")
    p_in = sub.add_parser("ingest", help="Index a PDF")
    p_in.add_argument("pdf", type=Path)
    args = parser.parse_args()

    if args.cmd == "sample":
        cmd_sample()
    elif args.cmd == "serve":
        cmd_serve()
    elif args.cmd == "ingest":
        cmd_ingest(args.pdf)
    elif args.cmd == "ask":
        cmd_ask(args.question)


if __name__ == "__main__":
    main()
