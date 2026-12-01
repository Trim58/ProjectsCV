"""Write the translated text to a new PDF. Layout of the original is not kept."""

from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from pdftranslator.config import FONT, FONT_BOLD, LANG_NAMES


def render_pdf(
    path: Path,
    pages: list[dict],
    filename: str,
    source_lang: str,
    target_lang: str,
) -> None:
    """One output page per source page, plus extra pages if the translation is longer."""
    _require_fonts()
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_left_margin(18)
    pdf.set_right_margin(18)
    pdf.add_font("DejaVu", "", str(FONT))
    pdf.add_font("DejaVu", "B", str(FONT_BOLD))
    direction = f"{LANG_NAMES[source_lang]} → {LANG_NAMES[target_lang]}"
    pdf.set_title(f"{filename} · {direction}")

    for page in pages:
        pdf.add_page()
        pdf.set_text_color(90, 98, 108)
        pdf.set_font("DejaVu", "", 10)
        pdf.multi_cell(0, 6, f"{filename}   ·   {direction}   ·   page {page['page']}")
        pdf.ln(3)
        pdf.set_text_color(20, 24, 28)
        pdf.set_font("DejaVu", "", 12)
        pdf.multi_cell(0, 7, page["target"] or "")

    pdf.output(str(path))


def _require_fonts() -> None:
    if not FONT.exists() or not FONT_BOLD.exists():
        raise FileNotFoundError("Missing fonts/DejaVuSans.ttf or fonts/DejaVuSans-Bold.ttf")
