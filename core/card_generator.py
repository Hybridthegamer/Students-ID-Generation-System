"""
ID card generation engine.

Card spec (ISO/IEC 7810 ID-1): 85.6 mm × 54 mm at 300 DPI
→ pixels: 1011 × 638

Layout:
  Header  : institution name + logo  (full width, top 120 px)
  Left    : student photo 300×375, scaled to fit left panel
  Right   : text fields (name, reg, dept, level, session, expiry)
  Footer-R: QR code
"""
from __future__ import annotations

import os
from pathlib import Path
from datetime import date, timedelta

from PIL import Image, ImageDraw, ImageFont

from core.qr_generator import generate_qr_code, get_qr_payload
from core.image_processor import load_photo_for_card, create_placeholder_photo

# Card canvas dimensions (300 DPI → 85.6 mm × 54 mm)
CARD_W = 1011
CARD_H = 638

# Colours  (R,G,B)
COLOUR_PRIMARY   = (0, 51, 102)    # dark navy
COLOUR_ACCENT    = (204, 153, 0)   # gold
COLOUR_WHITE     = (255, 255, 255)
COLOUR_LIGHT_BG  = (240, 244, 248)
COLOUR_TEXT_DARK = (20, 20, 50)
COLOUR_TEXT_MID  = (80, 80, 100)

ASSETS_DIR = Path(__file__).parent.parent / "assets"
OUTPUT_PNG  = Path(__file__).parent.parent / "output" / "cards" / "png"
OUTPUT_PDF  = Path(__file__).parent.parent / "output" / "cards" / "pdf"


def _load_font(size: int, bold: bool = False):
    """Load a font, falling back to the PIL default."""
    try:
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        for d in ["/usr/share/fonts/truetype/dejavu/",
                  "/usr/share/fonts/truetype/",
                  "/usr/share/fonts/"]:
            p = Path(d) / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    except Exception:
        pass
    return ImageFont.load_default()


def _default_expiry() -> str:
    """4-year expiry from today (typical undergraduate programme)."""
    return (date.today() + timedelta(days=4 * 365)).strftime("%Y-%m-%d")


def _draw_rounded_rect(draw: ImageDraw.ImageDraw, xy, radius: int,
                       fill=None, outline=None, width: int = 1):
    x0, y0, x1, y1 = xy
    draw.rectangle([x0 + radius, y0, x1 - radius, y1], fill=fill)
    draw.rectangle([x0, y0 + radius, x1, y1 - radius], fill=fill)
    draw.ellipse([x0, y0, x0 + 2*radius, y0 + 2*radius], fill=fill)
    draw.ellipse([x1 - 2*radius, y0, x1, y0 + 2*radius], fill=fill)
    draw.ellipse([x0, y1 - 2*radius, x0 + 2*radius, y1], fill=fill)
    draw.ellipse([x1 - 2*radius, y1 - 2*radius, x1, y1], fill=fill)
    if outline:
        draw.arc([x0, y0, x0+2*radius, y0+2*radius], 180, 270, fill=outline, width=width)
        draw.arc([x1-2*radius, y0, x1, y0+2*radius], 270, 360, fill=outline, width=width)
        draw.arc([x0, y1-2*radius, x0+2*radius, y1], 90, 180, fill=outline, width=width)
        draw.arc([x1-2*radius, y1-2*radius, x1, y1], 0, 90, fill=outline, width=width)
        draw.line([x0+radius, y0, x1-radius, y0], fill=outline, width=width)
        draw.line([x0+radius, y1, x1-radius, y1], fill=outline, width=width)
        draw.line([x0, y0+radius, x0, y1-radius], fill=outline, width=width)
        draw.line([x1, y0+radius, x1, y1-radius], fill=outline, width=width)


def generate_id_card(
    student_data: dict,
    photo_path: str | None,
    generated_by_id: int,
    institution_name: str = "Federal University of Technology",
    expiry_date: str | None = None,
) -> tuple[str, str, str]:
    """
    Build the ID card image and PDF.

    Returns (card_png_path, card_pdf_path, qr_payload).
    """
    if expiry_date is None:
        expiry_date = _default_expiry()

    reg_number   = student_data["reg_number"]
    full_name    = f"{student_data['first_name']} {student_data.get('middle_name', '') or ''} {student_data['last_name']}".strip()
    department   = student_data.get("department_name", student_data.get("department", ""))
    level        = student_data.get("level", "")
    session      = student_data.get("session", "")

    qr_payload = get_qr_payload(reg_number, full_name, department, expiry_date)

    # --- Canvas ---
    card = Image.new("RGB", (CARD_W, CARD_H), COLOUR_WHITE)
    draw = ImageDraw.Draw(card)

    # Background gradient band (top header)
    for y in range(130):
        r = int(COLOUR_PRIMARY[0] + (y / 130) * 20)
        g = int(COLOUR_PRIMARY[1] + (y / 130) * 20)
        b = int(COLOUR_PRIMARY[2] + (y / 130) * 20)
        draw.line([(0, y), (CARD_W, y)], fill=(r, g, b))

    # Accent stripe below header
    draw.rectangle([0, 128, CARD_W, 138], fill=COLOUR_ACCENT)

    # Light background for body
    draw.rectangle([0, 138, CARD_W, CARD_H], fill=COLOUR_LIGHT_BG)

    # --- HEADER text ---
    font_inst_name = _load_font(36, bold=True)
    font_sub       = _load_font(20)

    # Try to load the institution logo
    logo_path = ASSETS_DIR / "logo.png"
    logo_x = 18
    if logo_path.exists():
        try:
            logo = Image.open(str(logo_path)).convert("RGBA")
            logo.thumbnail((90, 90), Image.LANCZOS)
            card.paste(logo, (logo_x, 20), logo)
            text_start_x = logo_x + 100
        except Exception:
            text_start_x = logo_x
    else:
        text_start_x = logo_x

    draw.text((text_start_x, 18), institution_name,
              font=font_inst_name, fill=COLOUR_WHITE)
    draw.text((text_start_x, 62), "STUDENT IDENTITY CARD",
              font=font_sub, fill=COLOUR_ACCENT)
    draw.text((text_start_x, 90), f"Session: {session}",
              font=_load_font(18), fill=COLOUR_WHITE)

    # --- PHOTO (left panel) ---
    PHOTO_DEST_W = 240
    PHOTO_DEST_H = 300
    PHOTO_X = 24
    PHOTO_Y = 158

    if photo_path and os.path.exists(photo_path):
        photo_img = load_photo_for_card(photo_path, PHOTO_DEST_W, PHOTO_DEST_H)
    else:
        photo_img = create_placeholder_photo(PHOTO_DEST_W, PHOTO_DEST_H)

    # Border around photo
    draw.rectangle(
        [PHOTO_X - 3, PHOTO_Y - 3,
         PHOTO_X + PHOTO_DEST_W + 3, PHOTO_Y + PHOTO_DEST_H + 3],
        outline=COLOUR_PRIMARY, width=3,
    )
    card.paste(photo_img, (PHOTO_X, PHOTO_Y))

    # --- TEXT FIELDS (right panel) ---
    TEXT_X = PHOTO_X + PHOTO_DEST_W + 30
    TEXT_Y = 155
    LINE_H = 52

    font_label = _load_font(18)
    font_value = _load_font(22, bold=True)
    font_small  = _load_font(16)

    fields = [
        ("NAME",           full_name.upper()),
        ("REG. NUMBER",    reg_number.upper()),
        ("DEPARTMENT",     department),
        ("LEVEL",          f"{level} LEVEL"),
        ("EXPIRY DATE",    expiry_date),
    ]

    for label, value in fields:
        draw.text((TEXT_X, TEXT_Y), label, font=font_label, fill=COLOUR_TEXT_MID)
        # truncate long values to avoid overflow
        max_w = CARD_W - TEXT_X - 20
        display_val = value
        while font_value.getlength(display_val) > max_w and len(display_val) > 4:
            display_val = display_val[:-1]
        if display_val != value:
            display_val = display_val[:-1] + "…"
        draw.text((TEXT_X, TEXT_Y + 20), display_val,
                  font=font_value, fill=COLOUR_TEXT_DARK)
        TEXT_Y += LINE_H

    # --- QR CODE (bottom-right) ---
    QR_SIZE = 130
    qr_img = generate_qr_code(reg_number, full_name, department,
                               expiry_date, size_px=QR_SIZE)
    QR_X = CARD_W - QR_SIZE - 18
    QR_Y = CARD_H - QR_SIZE - 18
    card.paste(qr_img, (QR_X, QR_Y))

    # Small "Scan to verify" label
    draw.text((QR_X, QR_Y - 18), "Scan to verify",
              font=font_small, fill=COLOUR_TEXT_MID)

    # Footer bar
    draw.rectangle([0, CARD_H - 22, CARD_W, CARD_H], fill=COLOUR_PRIMARY)
    draw.text((8, CARD_H - 19),
              "This card is the property of the institution. Report loss immediately.",
              font=_load_font(14), fill=COLOUR_WHITE)

    # --- Save outputs ---
    OUTPUT_PNG.mkdir(parents=True, exist_ok=True)
    OUTPUT_PDF.mkdir(parents=True, exist_ok=True)

    safe_reg = reg_number.replace("/", "_")
    png_path = str(OUTPUT_PNG / f"{safe_reg}.png")
    pdf_path = str(OUTPUT_PDF / f"{safe_reg}.pdf")

    card.save(png_path, "PNG", dpi=(300, 300))
    _export_pdf(card, pdf_path)

    return png_path, pdf_path, qr_payload


def _export_pdf(card_image: Image.Image, pdf_path: str) -> None:
    """Embed the card image in an A4 PDF (centred, actual card size)."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Image as RLImage, Spacer
        from reportlab.lib.units import mm
        import io

        buf = io.BytesIO()
        card_image.save(buf, format="PNG")
        buf.seek(0)

        doc = SimpleDocTemplate(
            pdf_path, pagesize=A4,
            leftMargin=0, rightMargin=0,
            topMargin=0, bottomMargin=0,
        )
        img = RLImage(buf, width=85.6*mm, height=54*mm)
        doc.build([
            Spacer(1, 100*mm),
            img,
        ])
    except Exception:
        # Fallback: save card as PDF via Pillow
        card_image.save(pdf_path, "PDF", resolution=300)
