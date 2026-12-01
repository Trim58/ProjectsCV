"""Write the two demo PDFs: the same internal note in French and in Dutch."""

from __future__ import annotations

from fpdf import FPDF

from pdftranslator.config import FONT, FONT_BOLD, SAMPLE_FR, SAMPLE_NL

FRENCH = [
    {
        "title": "Note interne",
        "paragraphs": [
            "La réunion du comité se tiendra le 12 mars à 14 heures dans la salle Atlas. Merci de confirmer votre présence avant vendredi.",
            "L'ordre du jour comprend trois points : le budget prévisionnel, le calendrier, et les prochaines étapes. Chaque point sera présenté en dix minutes.",
            "Aucune décision finale ne sera prise sans validation du responsable.",
        ],
    },
    {
        "title": "Compte rendu et suite",
        "paragraphs": [
            "Le compte rendu sera envoyé lundi. Chaque responsable doit préparer un court résumé de son équipe.",
            "Le budget prévisionnel reste de 25000 euros. Le calendrier définitif sera joint au compte rendu.",
            "Les prochaines étapes seront confirmées à la fin de la réunion.",
        ],
    },
]

DUTCH = [
    {
        "title": "Interne nota",
        "paragraphs": [
            "De vergadering van de commissie vindt plaats op 12 maart om 14 uur in zaal Atlas. Bevestig uw aanwezigheid vóór vrijdag.",
            "De agenda bevat drie punten: de prognosebegroting, het tijdschema en de volgende stappen. Elk punt wordt in tien minuten voorgesteld.",
            "Er wordt geen eindbeslissing genomen zonder goedkeuring van de verantwoordelijke.",
        ],
    },
    {
        "title": "Verslag en vervolg",
        "paragraphs": [
            "Het verslag wordt maandag verstuurd. Elke verantwoordelijke bereidt een korte samenvatting van het team voor.",
            "De prognosebegroting blijft 25000 euro. Het definitieve tijdschema wordt bij het verslag gevoegd.",
            "De volgende stappen worden aan het einde van de vergadering bevestigd.",
        ],
    },
]


def write_samples() -> tuple:
    """Overwrite sample_fr.pdf and sample_nl.pdf. Returns the two paths."""
    if not FONT.exists() or not FONT_BOLD.exists():
        raise FileNotFoundError("Missing fonts/DejaVuSans.ttf or fonts/DejaVuSans-Bold.ttf")
    _write(SAMPLE_FR, FRENCH)
    _write(SAMPLE_NL, DUTCH)
    return SAMPLE_FR, SAMPLE_NL


def _write(path, pages: list[dict]) -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_left_margin(18)
    pdf.set_right_margin(18)
    pdf.add_font("DejaVu", "", str(FONT))
    pdf.add_font("DejaVu", "B", str(FONT_BOLD))
    for page in pages:
        pdf.add_page()
        pdf.set_font("DejaVu", "B", 16)
        pdf.multi_cell(0, 10, page["title"])
        pdf.ln(2)
        pdf.set_font("DejaVu", "", 12)
        pdf.multi_cell(0, 7, "\n\n".join(page["paragraphs"]))
    pdf.output(str(path))
