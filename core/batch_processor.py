"""Batch CSV import processor (Stage 2 bulk path)."""
from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Callable

from core.validator import validate_csv_row
from core.image_processor import process_photo
from core.card_generator import generate_id_card
from database.models import (
    create_student, get_student_by_reg, get_department_by_id,
    create_id_card, write_audit_log, get_all_departments
)


OUTPUT_PHOTOS = Path(__file__).parent.parent / "output" / "photos"


def process_batch_csv(
    csv_path: str,
    generated_by_id: int,
    photo_base_dir: str = "",
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> tuple[list[dict], list[dict]]:
    """
    Process a CSV file of students and generate ID cards.

    CSV columns (header row required):
        reg_number, first_name, last_name, middle_name, date_of_birth,
        gender, department_code, level, session, email, phone, photo_filename

    Returns (successes, failures) as lists of dicts.
    """
    departments = {d["code"].upper(): d for d in get_all_departments()}
    successes: list[dict] = []
    failures:  list[dict] = []

    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = list(csv.DictReader(f))

    total = len(reader)

    for idx, row in enumerate(reader, start=1):
        row_num = idx
        msg = f"Processing row {row_num}/{total}: {row.get('reg_number','?')}"
        if progress_callback:
            progress_callback(idx, total, msg)

        # Map department code → id
        dept_code = (row.get("department_code") or "").strip().upper()
        dept = departments.get(dept_code)
        if not dept:
            failures.append({"row": row_num, "reg": row.get("reg_number", ""),
                             "error": f"Unknown department code '{dept_code}'"})
            continue

        data = {
            "reg_number":    (row.get("reg_number") or "").strip(),
            "first_name":    (row.get("first_name") or "").strip(),
            "last_name":     (row.get("last_name") or "").strip(),
            "middle_name":   (row.get("middle_name") or "").strip(),
            "date_of_birth": (row.get("date_of_birth") or "").strip(),
            "gender":        (row.get("gender") or "").strip(),
            "department_id": dept["id"],
            "level":         (row.get("level") or "").strip(),
            "session":       (row.get("session") or "").strip(),
            "email":         (row.get("email") or "").strip(),
            "phone":         (row.get("phone") or "").strip(),
            "photo_path":    None,
        }

        errs = validate_csv_row(data, row_num)
        if errs:
            failures.append({"row": row_num, "reg": data["reg_number"],
                             "error": "; ".join(errs)})
            continue

        # Handle optional photo
        photo_filename = (row.get("photo_filename") or "").strip()
        processed_photo = None
        if photo_filename and photo_base_dir:
            src = os.path.join(photo_base_dir, photo_filename)
            if os.path.exists(src):
                try:
                    processed_photo = process_photo(src, data["reg_number"],
                                                    str(OUTPUT_PHOTOS))
                    data["photo_path"] = processed_photo
                except Exception as e:
                    failures.append({"row": row_num, "reg": data["reg_number"],
                                    "error": f"Photo error: {e}"})
                    continue

        # Skip duplicates
        existing = get_student_by_reg(data["reg_number"])
        if existing:
            failures.append({"row": row_num, "reg": data["reg_number"],
                             "error": "Registration number already exists"})
            continue

        try:
            student_id = create_student(data)
        except Exception as e:
            failures.append({"row": row_num, "reg": data["reg_number"],
                             "error": f"DB error: {e}"})
            continue

        # Generate ID card
        try:
            student_data = dict(data)
            student_data["department_name"] = dept["name"]
            png, pdf, qr = generate_id_card(student_data, processed_photo,
                                             generated_by_id)
            card_id = create_id_card({
                "student_id":   student_id,
                "generated_by": generated_by_id,
                "expiry_date":  "",
                "qr_payload":   qr,
                "card_png_path": png,
                "card_pdf_path": pdf,
                "print_status": "Pending",
            })
            write_audit_log(generated_by_id, "CARD_GENERATED", card_id,
                            f"Batch: {data['reg_number']}")
            successes.append({"reg": data["reg_number"], "png": png, "pdf": pdf})
        except Exception as e:
            failures.append({"row": row_num, "reg": data["reg_number"],
                             "error": f"Card generation error: {e}"})

    return successes, failures
