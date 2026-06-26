import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "student_id_system.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def initialise_database() -> None:
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS departments (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT    NOT NULL UNIQUE,
                faculty   TEXT    NOT NULL,
                code      TEXT    NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT    NOT NULL UNIQUE,
                password_hash TEXT    NOT NULL,
                full_name     TEXT    NOT NULL,
                role          TEXT    NOT NULL CHECK(role IN ('admin','registry_staff')),
                email         TEXT,
                is_active     INTEGER NOT NULL DEFAULT 1,
                created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
                last_login    TEXT
            );

            CREATE TABLE IF NOT EXISTS students (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                reg_number        TEXT    NOT NULL UNIQUE,
                first_name        TEXT    NOT NULL,
                last_name         TEXT    NOT NULL,
                middle_name       TEXT,
                date_of_birth     TEXT    NOT NULL,
                gender            TEXT    NOT NULL CHECK(gender IN ('Male','Female','Other')),
                department_id     INTEGER NOT NULL REFERENCES departments(id),
                level             TEXT    NOT NULL CHECK(level IN ('100','200','300','400','500')),
                session           TEXT    NOT NULL,
                email             TEXT,
                phone             TEXT,
                photo_path        TEXT,
                created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at        TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS id_cards (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id      INTEGER NOT NULL REFERENCES students(id),
                generated_by    INTEGER NOT NULL REFERENCES users(id),
                generation_date TEXT    NOT NULL DEFAULT (datetime('now')),
                expiry_date     TEXT    NOT NULL,
                qr_payload      TEXT    NOT NULL,
                card_png_path   TEXT,
                card_pdf_path   TEXT,
                print_status    TEXT    NOT NULL DEFAULT 'Pending'
                                CHECK(print_status IN ('Pending','Printed','Reprinted')),
                is_active       INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER REFERENCES users(id),
                action      TEXT    NOT NULL,
                target_id   INTEGER,
                details     TEXT,
                timestamp   TEXT    NOT NULL DEFAULT (datetime('now')),
                ip_address  TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_students_reg     ON students(reg_number);
            CREATE INDEX IF NOT EXISTS idx_students_dept    ON students(department_id);
            CREATE INDEX IF NOT EXISTS idx_id_cards_student ON id_cards(student_id);
            CREATE INDEX IF NOT EXISTS idx_audit_user       ON audit_log(user_id);
            CREATE INDEX IF NOT EXISTS idx_audit_timestamp  ON audit_log(timestamp);
        """)
        _seed_departments(conn)


def _seed_departments(conn: sqlite3.Connection) -> None:
    departments = [
        ("Computer Science", "Science & Technology", "CSC"),
        ("Information Technology", "Science & Technology", "ICT"),
        ("Electrical Engineering", "Engineering", "EEE"),
        ("Mechanical Engineering", "Engineering", "MEE"),
        ("Civil Engineering", "Engineering", "CVE"),
        ("Business Administration", "Management Sciences", "BUS"),
        ("Accounting", "Management Sciences", "ACC"),
        ("Economics", "Social Sciences", "ECO"),
        ("Mass Communication", "Arts & Humanities", "MCM"),
        ("English Language", "Arts & Humanities", "ENG"),
        ("Nursing Science", "Health Sciences", "NRS"),
        ("Biochemistry", "Sciences", "BCH"),
        ("Microbiology", "Sciences", "MCB"),
        ("Mathematics", "Sciences", "MTH"),
        ("Physics", "Sciences", "PHY"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO departments(name, faculty, code) VALUES (?,?,?)",
        departments,
    )
