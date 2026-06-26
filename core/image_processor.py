"""Photograph processing using Pillow (Stage 3 of the card-generation algorithm)."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageOps

PHOTO_WIDTH = 300
PHOTO_HEIGHT = 375
PHOTO_DPI = (300, 300)


def process_photo(source_path: str, reg_number: str, output_dir: str) -> str:
    """Resize, crop, and save the student photo. Returns the saved path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    img = Image.open(source_path).convert("RGB")
    img = ImageOps.exif_transpose(img)  # correct orientation

    # Scale so the shortest dimension fits; then centre-crop
    target_ratio = PHOTO_WIDTH / PHOTO_HEIGHT
    src_ratio = img.width / img.height

    if src_ratio > target_ratio:
        new_h = PHOTO_HEIGHT
        new_w = int(new_h * src_ratio)
    else:
        new_w = PHOTO_WIDTH
        new_h = int(new_w / src_ratio)

    img = img.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - PHOTO_WIDTH) // 2
    top = (new_h - PHOTO_HEIGHT) // 2
    img = img.crop((left, top, left + PHOTO_WIDTH, top + PHOTO_HEIGHT))

    safe_reg = reg_number.replace("/", "_")
    dest = out_dir / f"{safe_reg}.jpg"
    img.save(str(dest), "JPEG", dpi=PHOTO_DPI, quality=95)
    return str(dest)


def load_photo_for_card(photo_path: str,
                        width: int = PHOTO_WIDTH,
                        height: int = PHOTO_HEIGHT) -> Image.Image:
    """Return a PIL Image ready to be composited into the card canvas."""
    img = Image.open(photo_path).convert("RGB")
    img = img.resize((width, height), Image.LANCZOS)
    return img


def create_placeholder_photo(width: int = PHOTO_WIDTH,
                             height: int = PHOTO_HEIGHT) -> Image.Image:
    """Grey placeholder when no photo is available."""
    img = Image.new("RGB", (width, height), color=(200, 200, 200))
    return img
