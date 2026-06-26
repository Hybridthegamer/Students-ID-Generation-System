"""Input validation rules for student registration (Table 3.2 from Chapter 3)."""
from __future__ import annotations

import re
import os
from datetime import datetime
from pathlib import Path


MAX_PHOTO_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_PHOTO_FORMATS = {".jpg", ".jpeg", ".png"}
REG_NUMBER_PATTERN = re.compile(r"^[A-Z]{2,4}/\d{2}/\d{4,6}$", re.IGNORECASE)


def validate_student_data(data: dict) -> list[str]:
    errors: list[str] = []

    reg = (data.get("reg_number") or "").strip()
    if not reg:
        errors.append("Registration number is required.")
    elif not REG_NUMBER_PATTERN.match(reg):
        errors.append("Registration number format must be e.g. CSC/21/0001.")

    if not (data.get("first_name") or "").strip():
        errors.append("First name is required.")
    elif len(data["first_name"].strip()) > 60:
        errors.append("First name must not exceed 60 characters.")

    if not (data.get("last_name") or "").strip():
        errors.append("Last name is required.")
    elif len(data["last_name"].strip()) > 60:
        errors.append("Last name must not exceed 60 characters.")

    dob = (data.get("date_of_birth") or "").strip()
    if not dob:
        errors.append("Date of birth is required.")
    else:
        try:
            parsed = datetime.strptime(dob, "%Y-%m-%d")
            if parsed.year < 1960 or parsed > datetime.now():
                errors.append("Date of birth must be between 1960 and today.")
        except ValueError:
            errors.append("Date of birth must be in YYYY-MM-DD format.")

    if data.get("gender") not in ("Male", "Female", "Other"):
        errors.append("Gender must be Male, Female, or Other.")

    if not data.get("department_id"):
        errors.append("Department is required.")

    if str(data.get("level", "")) not in ("100", "200", "300", "400", "500"):
        errors.append("Level must be 100, 200, 300, 400, or 500.")

    session = (data.get("session") or "").strip()
    if not session:
        errors.append("Session is required (e.g. 2023/2024).")
    elif not re.match(r"^\d{4}/\d{4}$", session):
        errors.append("Session format must be YYYY/YYYY (e.g. 2023/2024).")

    email = (data.get("email") or "").strip()
    if email and not re.match(r"^[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}$", email):
        errors.append("Email address is not valid.")

    phone = (data.get("phone") or "").strip()
    if phone and not re.match(r"^\+?[\d\s\-]{7,15}$", phone):
        errors.append("Phone number is not valid.")

    return errors


def validate_photo(file_path: str) -> list[str]:
    errors: list[str] = []
    path = Path(file_path)

    if not path.exists():
        errors.append("Photo file does not exist.")
        return errors

    if path.suffix.lower() not in ALLOWED_PHOTO_FORMATS:
        errors.append("Photo must be a JPEG or PNG file.")

    size = os.path.getsize(file_path)
    if size > MAX_PHOTO_BYTES:
        errors.append(f"Photo file must not exceed 2 MB (current: {size/1024/1024:.1f} MB).")

    return errors


def validate_csv_row(row: dict, row_num: int) -> list[str]:
    errors = validate_student_data(row)
    return [f"Row {row_num}: {e}" for e in errors]
