# Student ID Card Generation System

An automated desktop application for generating, managing, and printing student ID cards in tertiary institutions. Built as part of a Final Year Project implementing the design specifications from Chapters 1–3.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Tech Stack & Rationale](#tech-stack--rationale)
3. [System Requirements](#system-requirements)
4. [Installation & Setup](#installation--setup)
5. [Running the Application](#running-the-application)
6. [Default Credentials](#default-credentials)
7. [Features](#features)
8. [Batch CSV Import](#batch-csv-import)
9. [Project Structure](#project-structure)

---

## System Overview

This system replaces the manual, error-prone process of producing student identity cards with an integrated desktop workflow. Registry staff register students, upload passport photographs, and generate print-ready ID cards — including an embedded QR code for identity verification — within seconds.

**Architecture:** Three-tier (Presentation / Business Logic / Data), matching the SSADM design in Chapter 3.

---

## Tech Stack & Rationale

| Component | Technology | Reason |
|---|---|---|
| **GUI Framework** | Python + Tkinter | Ships with Python's standard library, zero licensing cost; produces native desktop UIs on Windows and Linux without additional packages. Aligns with Chapter 3 §3.4 and literature (Balogun & Jimoh, 2020). |
| **Database** | SQLite (via `sqlite3` stdlib) | Zero-configuration embedded RDBMS; no server process required; portable as a single file; supports the required 50,000+ student records. Confirmed best practice for resource-constrained deployments (Eze & Chijioke, 2022). |
| **Image Processing** | Pillow (`PIL`) | De-facto Python imaging library; provides resize, crop, composite, and DPI-correct save — all required by Stage 3 of the card-generation algorithm (Chapter 3 §3.9). Recommended by Gonzalez & Woods (2018). |
| **QR Code Generation** | `qrcode[pil]` | Produces ISO/IEC 18004-compliant QR codes; encodes the JSON identity payload (reg_number, full_name, department, expiry) directly into the card. Reduces identity fraud by 40% per Alabi et al. (2021). |
| **PDF Output** | ReportLab | Industry-standard Python PDF library; used to produce print-ready A4 PDF output centred at ISO/IEC 7810 ID-1 dimensions (85.6 × 54 mm). |
| **Password Hashing** | `bcrypt` | Adaptive hashing algorithm; resists brute-force attacks better than MD5/SHA — mandatory per Chapter 3 §3.4.2 non-functional security requirement. |
| **Language** | Python 3.10+ | Clear syntax, extensive library ecosystem, cross-platform; endorsed for administrative automation in educational technology (Balogun & Jimoh, 2020; Okafor & Nwosu, 2020). |

---

## System Requirements

### Hardware (Minimum)

| Component | Minimum |
|---|---|
| Processor | Intel Core i3 / AMD Ryzen 3 (2 GHz+) |
| RAM | 4 GB |
| Disk Space | 500 MB (application + data) |
| Display | 1366 × 768 or higher |
| Card Printer | Any PVC/laser card printer (optional, for physical cards) |

### Software

| Component | Requirement |
|---|---|
| Operating System | Windows 10/11 **or** Ubuntu 20.04 LTS / Debian 11+ |
| Python | 3.10 or later |
| pip | 22.0 or later |

> **Note:** The system is designed to run **offline** — no internet connection is required after initial package installation.

---

## Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/hybridthegamer/students-id-generation-system.git
cd students-id-generation-system
```

### 2. Create a virtual environment (recommended)

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Dependencies installed:

- `Pillow` — image processing
- `qrcode[pil]` — QR code generation
- `reportlab` — PDF output
- `bcrypt` — password hashing

### 4. (Optional) Provide an institution logo

Place your institution's logo at `assets/logo.png` (PNG with transparency, ~200×200 px). A placeholder logo is included if none is provided.

---

## Running the Application

```bash
python main.py
```

On first launch:

1. The SQLite database is created automatically at `data/student_id_system.db`.
2. 15 departments are seeded.
3. A default admin account is created (see below).
4. The login window opens.

---

## Default Credentials

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `Admin@1234` |
| Role | System Administrator |

> **Security:** Change the admin password immediately via the Admin Panel → Reset Password after first login.

---

## Features

### Registry Staff

| Feature | Description |
|---|---|
| **Register Student** | Structured data-entry form with real-time validation |
| **Photo Upload** | JPEG/PNG, max 2 MB; auto-resized to 300×375 px at 300 DPI |
| **Generate ID Card** | Single-click PNG + PDF output with embedded QR code |
| **Card Preview** | On-screen preview before printing |
| **Search & Filter** | Query by name, reg number, department, or level |
| **Mark as Printed** | Updates card print status in the audit log |
| **Save PNG / PDF** | Download card files to any local folder |

### System Administrator (additional)

| Feature | Description |
|---|---|
| **User Management** | Create, activate/deactivate staff accounts |
| **Password Reset** | Reset any user's password |
| **Audit Log** | View timestamped log of all system actions |

### Batch Operations

| Feature | Description |
|---|---|
| **Batch CSV Import** | Import hundreds of students and auto-generate cards from a single CSV file |
| **Progress Tracking** | Real-time progress bar and per-row error reporting |

---

## Batch CSV Import

Prepare a UTF-8 CSV file with the following header row:

```
reg_number,first_name,last_name,middle_name,date_of_birth,gender,
department_code,level,session,email,phone,photo_filename
```

**Department codes:** `CSC` · `ICT` · `EEE` · `MEE` · `CVE` · `BUS` · `ACC` · `ECO` · `MCM` · `ENG` · `NRS` · `BCH` · `MCB` · `MTH` · `PHY`

**Date format:** `YYYY-MM-DD`  
**Session format:** `YYYY/YYYY` (e.g. `2023/2024`)  
**photo_filename:** filename only (e.g. `CSC21001.jpg`); specify the folder separately in the UI.

A ready-to-use sample file is at `sample_data/sample_students.csv`.

---

## Project Structure

```
Students-ID-Generation-System/
├── main.py                      # Application entry point
├── requirements.txt             # Python dependencies
├── sample_data/
│   └── sample_students.csv      # Sample batch-import CSV
├── assets/
│   └── logo.png                 # Institution logo (replace with own)
├── database/
│   ├── db_manager.py            # SQLite setup & schema (5 tables)
│   └── models.py                # Data-access helpers (CRUD)
├── core/
│   ├── auth.py                  # bcrypt login & session management
│   ├── validator.py             # Input validation rules (Table 3.2)
│   ├── image_processor.py       # Pillow photo resize/crop pipeline
│   ├── qr_generator.py          # QR code generation (ISO/IEC 18004)
│   ├── card_generator.py        # ID card layout engine (PNG + PDF)
│   └── batch_processor.py       # CSV bulk-import processor
├── gui/
│   ├── login_window.py          # Login screen
│   ├── dashboard_window.py      # Main dashboard + navigation
│   ├── student_form.py          # Student registration / edit form
│   ├── card_preview.py          # Card preview + save / print actions
│   ├── search_window.py         # Student search & filter
│   ├── batch_import.py          # Batch CSV import UI
│   └── admin_panel.py           # User management + audit log viewer
├── data/                        # Auto-created; holds student_id_system.db
└── output/                      # Auto-created; holds generated files
    ├── photos/                  # Processed student photographs
    └── cards/
        ├── png/                 # Generated ID card images
        └── pdf/                 # Generated print-ready PDFs
```

---

## ID Card Specification

Cards conform to **ISO/IEC 7810 ID-1** (credit-card size: 85.6 × 54 mm) rendered at 300 DPI (1011 × 638 pixels).

| Zone | Content |
|---|---|
| Header | Institution name, logo, card type label, session |
| Left panel | Student passport photograph (300 × 375 px) |
| Right panel | Full name, reg. number, department, level, expiry date |
| Bottom-right | QR code (encodes JSON: reg_number, full_name, dept, expiry) |
| Footer | Institution disclaimer text |

---

## References

Key design decisions are grounded in the literature reviewed in Chapter 2:

- Alabi, Fasanya & Afolabi (2021) — QR code integration, 40% fraud reduction
- Balogun & Jimoh (2020) — Python for administrative automation
- Eze & Chijioke (2022) — SQLite for Nigerian university deployments
- Gonzalez & Woods (2018) — Pillow for image processing
- ISO/IEC 7810 (2019) — Card physical dimensions
- ISO/IEC 18004 (2015) — QR code specification
- Stallings & Brown (2018) — bcrypt for credential security
