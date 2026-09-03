from __future__ import annotations

from datetime import date
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\calibri.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def render_sample_receipt() -> Image.Image:
    image = Image.new("RGB", (480, 720), "#fffdf8")
    draw = ImageDraw.Draw(image)
    title = _font(32)
    body = _font(22)
    muted = _font(18)

    draw.text((40, 36), "STARBUCKS", font=title, fill="#1a1a1a")
    draw.text((40, 78), "123 Market Street", font=muted, fill="#555555")
    draw.text((40, 104), date.today().strftime("%m/%d/%Y  08:41 AM"), font=muted, fill="#555555")
    draw.line((40, 140, 440, 140), fill="#222222", width=2)

    items = [("Caffe Latte", "4.50"), ("Butter Croissant", "3.25"), ("Tax", "0.70")]
    y = 160
    for name, price in items:
        draw.text((40, y), name, font=body, fill="#222222")
        draw.text((360, y), price, font=body, fill="#222222")
        y += 36

    draw.line((40, y + 8, 440, y + 8), fill="#222222", width=2)
    draw.text((40, y + 24), "TOTAL", font=title, fill="#111111")
    draw.text((340, y + 24), "8.45", font=title, fill="#111111")
    draw.text((40, y + 80), "Visa **** 4242", font=muted, fill="#666666")
    draw.text((40, y + 112), "Thank you", font=muted, fill="#666666")
    return image


def sample_receipt_png() -> bytes:
    buffer = BytesIO()
    render_sample_receipt().save(buffer, format="PNG")
    return buffer.getvalue()
