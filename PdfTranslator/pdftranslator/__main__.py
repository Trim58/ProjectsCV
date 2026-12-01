"""CLI: python -m pdftranslator sample|check|serve|translate|memory"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _utf8() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def cmd_sample() -> None:
    from pdftranslator.sample_pdf import write_samples

    french, dutch = write_samples()
    print(f"Wrote {french}")
    print(f"Wrote {dutch}")


def cmd_check() -> None:
    """Build the samples, load the glossary, and show which terms match. No Gemini call."""
    from pdftranslator.documents import load_pages, split_pages
    from pdftranslator.embeddings import get_embedder
    from pdftranslator import memory
    from pdftranslator.sample_pdf import write_samples

    write_samples()
    memory.warmup()
    print("embedding dim", len(get_embedder().embed_query("réunion")))

    from pdftranslator.config import SAMPLE_FR

    pages = load_pages(SAMPLE_FR)
    segments = split_pages(pages)
    print(f"{SAMPLE_FR.name}: {len(pages)} pages, {len(segments)} segments")
    found = {}
    for segment in segments:
        print(f"  p{segment['page']}: {segment['text'][:90]}")
        for hint in memory.hints(segment["text"], "fr-nl"):
            if hint["via"] == "glossary":
                found[hint["source"]] = hint["target"]
    print("glossary hits:")
    for source, target in sorted(found.items()):
        print(f"  {source} → {target}")
    if len(found) < 4:
        print("EXTRACTED:")
        for page in pages:
            print("---", page["page"])
            print(page["text"])
        raise SystemExit("Expected at least 4 glossary hits on the French sample.")
    print("ok")


def cmd_serve() -> None:
    import uvicorn

    from pdftranslator.config import HOST, PORT
    from pdftranslator.server import app

    print(f"http://{HOST}:{PORT}")
    uvicorn.run(app, host=HOST, port=PORT)


def cmd_translate(path: Path, target: str | None) -> None:
    from pdftranslator import memory
    from pdftranslator.pipeline import translate_pdf

    memory.warmup()
    if target == "nl":
        direction = "fr-nl"
    elif target == "fr":
        direction = "nl-fr"
    else:
        direction = "auto"
    result = translate_pdf(path, direction, filename=path.name)
    stats = result["stats"]
    print(result["direction_label"])
    print(
        f"{stats['segments']} segments, {stats['reused']} reused, "
        f"{stats['model_calls']} Gemini calls"
    )
    print(f"PDF: data/out/{result['job_id']}.pdf")
    for page in result["pages"]:
        print()
        print(f"--- page {page['page']} ---")
        print(page["target"])


def cmd_memory() -> None:
    from pdftranslator import memory

    memory.warmup()
    view = memory.summary()
    print(f"{view['glossary_count']} glossary terms, {view['segment_count']} saved segments")
    for row in view["recent"]:
        print(f"  [{row['pair']}] {row['source']} → {row['target']}")


def main() -> None:
    _utf8()
    parser = argparse.ArgumentParser(
        prog="pdftranslator",
        description="Translate French and Dutch PDFs with a Chroma translation memory.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sample", help="Write sample_fr.pdf and sample_nl.pdf")
    sub.add_parser("check", help="Match the French sample against the glossary")
    sub.add_parser("serve", help="Start the web UI")
    sub.add_parser("memory", help="Print glossary size and recent segments")
    translate = sub.add_parser("translate", help="Translate a PDF from the terminal")
    translate.add_argument("pdf", type=Path)
    translate.add_argument("--to", choices=["fr", "nl"], help="Target language. Omit to detect.")
    args = parser.parse_args()

    if args.cmd == "sample":
        cmd_sample()
    elif args.cmd == "check":
        cmd_check()
    elif args.cmd == "serve":
        cmd_serve()
    elif args.cmd == "memory":
        cmd_memory()
    elif args.cmd == "translate":
        cmd_translate(args.pdf, args.to)


if __name__ == "__main__":
    main()
