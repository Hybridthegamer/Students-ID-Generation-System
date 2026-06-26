"""QR code generation encoding student identity as a JSON payload."""
from __future__ import annotations

import json
import qrcode
from PIL import Image


def generate_qr_code(reg_number: str, full_name: str,
                     department: str, expiry_date: str,
                     size_px: int = 150) -> Image.Image:
    """Return a PIL Image of the QR code for the given student data."""
    payload = json.dumps({
        "reg_number": reg_number,
        "full_name": full_name,
        "department": department,
        "expiry_date": expiry_date,
    }, ensure_ascii=False)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img = img.resize((size_px, size_px), Image.LANCZOS)
    return img


def get_qr_payload(reg_number: str, full_name: str,
                   department: str, expiry_date: str) -> str:
    return json.dumps({
        "reg_number": reg_number,
        "full_name": full_name,
        "department": department,
        "expiry_date": expiry_date,
    }, ensure_ascii=False)
