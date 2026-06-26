"""Data-access helpers — thin wrappers around raw SQL."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional
from datetime import datetime

from database.db_manager import get_connection


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def create_user(username: str, password_hash: str, full_name: str,
                role: str, email: str = "") -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO users(username, password_hash, full_name, role, email)
               VALUES (?,?,?,?,?)""",
            (username, password_hash, full_name, role, email),
        )
        return cur.lastrowid


def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE username=? AND is_active=1", (username,)
        ).fetchone()


def update_last_login(user_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET last_login=datetime('now') WHERE id=?", (user_id,)
        )


def get_all_users() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT id,username,full_name,role,email,is_active,created_at,last_login FROM users"
        ).fetchall()


def toggle_user_active(user_id: int, active: int) -> None:
    with get_connection() as conn:
        conn.execute("UPDATE users SET is_active=? WHERE id=?", (active, user_id))


def update_user_password(user_id: int, password_hash: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET password_hash=? WHERE id=?", (password_hash, user_id)
        )


# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------

def get_all_departments() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM departments ORDER BY name"
        ).fetchall()


def get_department_by_id(dept_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM departments WHERE id=?", (dept_id,)
        ).fetchone()


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

def create_student(data: dict[str, Any]) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO students
               (reg_number, first_name, last_name, middle_name, date_of_birth,
                gender, department_id, level, session, email, phone, photo_path)
               VALUES (:reg_number,:first_name,:last_name,:middle_name,
                       :date_of_birth,:gender,:department_id,:level,:session,
                       :email,:phone,:photo_path)""",
            data,
        )
        return cur.lastrowid


def update_student(student_id: int, data: dict[str, Any]) -> None:
    data["id"] = student_id
    data["updated_at"] = datetime.now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """UPDATE students SET
               first_name=:first_name, last_name=:last_name,
               middle_name=:middle_name, date_of_birth=:date_of_birth,
               gender=:gender, department_id=:department_id,
               level=:level, session=:session,
               email=:email, phone=:phone, photo_path=:photo_path,
               updated_at=:updated_at
               WHERE id=:id""",
            data,
        )


def get_student_by_id(student_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT s.*, d.name AS department_name, d.faculty, d.code
               FROM students s JOIN departments d ON s.department_id=d.id
               WHERE s.id=?""",
            (student_id,),
        ).fetchone()


def get_student_by_reg(reg_number: str) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT s.*, d.name AS department_name, d.faculty, d.code
               FROM students s JOIN departments d ON s.department_id=d.id
               WHERE s.reg_number=?""",
            (reg_number,),
        ).fetchone()


def search_students(query: str = "", dept_id: int = 0,
                    level: str = "") -> list[sqlite3.Row]:
    sql = """SELECT s.id, s.reg_number,
                    s.first_name || ' ' || s.last_name AS full_name,
                    d.name AS department_name, s.level, s.session,
                    s.created_at
             FROM students s JOIN departments d ON s.department_id=d.id
             WHERE 1=1"""
    params: list[Any] = []
    if query:
        sql += " AND (s.reg_number LIKE ? OR s.first_name LIKE ? OR s.last_name LIKE ?)"
        like = f"%{query}%"
        params += [like, like, like]
    if dept_id:
        sql += " AND s.department_id=?"
        params.append(dept_id)
    if level:
        sql += " AND s.level=?"
        params.append(level)
    sql += " ORDER BY s.created_at DESC"
    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


def get_student_count() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]


# ---------------------------------------------------------------------------
# ID Cards
# ---------------------------------------------------------------------------

def create_id_card(data: dict[str, Any]) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO id_cards
               (student_id, generated_by, expiry_date, qr_payload,
                card_png_path, card_pdf_path, print_status)
               VALUES (:student_id,:generated_by,:expiry_date,:qr_payload,
                       :card_png_path,:card_pdf_path,:print_status)""",
            data,
        )
        return cur.lastrowid


def get_cards_for_student(student_id: int) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT c.*, u.full_name AS generated_by_name
               FROM id_cards c JOIN users u ON c.generated_by=u.id
               WHERE c.student_id=? ORDER BY c.generation_date DESC""",
            (student_id,),
        ).fetchall()


def get_latest_card(student_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT * FROM id_cards WHERE student_id=?
               ORDER BY generation_date DESC LIMIT 1""",
            (student_id,),
        ).fetchone()


def update_print_status(card_id: int, status: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE id_cards SET print_status=? WHERE id=?", (status, card_id)
        )


def get_card_count() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM id_cards").fetchone()[0]


def get_pending_card_count() -> int:
    with get_connection() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM id_cards WHERE print_status='Pending'"
        ).fetchone()[0]


def get_recent_activity(limit: int = 10) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT a.*, u.username
               FROM audit_log a LEFT JOIN users u ON a.user_id=u.id
               ORDER BY a.timestamp DESC LIMIT ?""",
            (limit,),
        ).fetchall()


# ---------------------------------------------------------------------------
# Audit Log
# ---------------------------------------------------------------------------

def write_audit_log(user_id: int, action: str,
                    target_id: int = None, details: str = "") -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO audit_log(user_id, action, target_id, details)
               VALUES (?,?,?,?)""",
            (user_id, action, target_id, details),
        )


def get_audit_log(limit: int = 100, offset: int = 0) -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            """SELECT a.*, u.username
               FROM audit_log a LEFT JOIN users u ON a.user_id=u.id
               ORDER BY a.timestamp DESC LIMIT ? OFFSET ?""",
            (limit, offset),
        ).fetchall()
