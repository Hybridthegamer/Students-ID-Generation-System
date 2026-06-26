"""Student registration / edit form."""
from __future__ import annotations

import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import datetime

from core.validator import validate_student_data, validate_photo
from core.image_processor import process_photo
from database.models import (
    get_all_departments, create_student, update_student,
    get_student_by_id, write_audit_log
)

OUTPUT_PHOTOS = Path(__file__).parent.parent / "output" / "photos"


class StudentForm(tk.Toplevel):
    def __init__(self, parent, current_user: dict,
                 student_id: int | None = None,
                 on_saved=None):
        super().__init__(parent)
        self.title("Register Student" if student_id is None else "Edit Student")
        self.resizable(False, False)
        self.grab_set()
        self._center(700, 660)
        self.configure(bg="#f0f4f8")

        self.current_user = current_user
        self.student_id = student_id
        self.on_saved = on_saved
        self._photo_src = None
        self._existing_photo = None

        self._depts = {d["name"]: d["id"] for d in get_all_departments()}
        self._build()

        if student_id:
            self._populate(student_id)

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        # Title bar
        hdr = tk.Frame(self, bg="#003366")
        hdr.pack(fill="x")
        action = "Edit" if self.student_id else "Register New"
        tk.Label(hdr, text=f"  {action} Student",
                 font=("Arial", 13, "bold"),
                 bg="#003366", fg="white",
                 pady=10).pack(side="left")

        # Scrollable body
        body = tk.Frame(self, bg="#f0f4f8", padx=20, pady=16)
        body.pack(fill="both", expand=True)

        # ---- Personal info ----
        self._section(body, "Personal Information")
        pf = tk.Frame(body, bg="#f0f4f8")
        pf.pack(fill="x", pady=(0, 6))

        self._reg   = self._field(pf, "Registration Number *", 0, 0)
        self._fname = self._field(pf, "First Name *", 0, 1)
        self._lname = self._field(pf, "Last Name *", 1, 0)
        self._mname = self._field(pf, "Middle Name", 1, 1)
        self._dob   = self._field(pf, "Date of Birth * (YYYY-MM-DD)", 2, 0)

        gf = tk.Frame(pf, bg="#f0f4f8")
        gf.grid(row=2, column=1, sticky="w", padx=6, pady=4)
        tk.Label(gf, text="Gender *", bg="#f0f4f8",
                 font=("Arial", 9), fg="#555").pack(anchor="w")
        self._gender = ttk.Combobox(gf, values=["Male", "Female", "Other"],
                                    state="readonly", width=20)
        self._gender.pack()

        # ---- Academic info ----
        self._section(body, "Academic Information")
        af = tk.Frame(body, bg="#f0f4f8")
        af.pack(fill="x", pady=(0, 6))

        dk = tk.Frame(af, bg="#f0f4f8")
        dk.grid(row=0, column=0, sticky="w", padx=6, pady=4)
        tk.Label(dk, text="Department *", bg="#f0f4f8",
                 font=("Arial", 9), fg="#555").pack(anchor="w")
        self._dept = ttk.Combobox(dk, values=list(self._depts.keys()),
                                  state="readonly", width=28)
        self._dept.pack()

        lk = tk.Frame(af, bg="#f0f4f8")
        lk.grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Label(lk, text="Level *", bg="#f0f4f8",
                 font=("Arial", 9), fg="#555").pack(anchor="w")
        self._level = ttk.Combobox(lk, values=["100","200","300","400","500"],
                                   state="readonly", width=20)
        self._level.pack()

        self._session = self._field(af, "Session * (e.g. 2023/2024)", 1, 0)

        # ---- Contact info ----
        self._section(body, "Contact Information (Optional)")
        cf = tk.Frame(body, bg="#f0f4f8")
        cf.pack(fill="x", pady=(0, 6))
        self._email = self._field(cf, "Email", 0, 0)
        self._phone = self._field(cf, "Phone", 0, 1)

        # ---- Photo ----
        self._section(body, "Passport Photograph")
        ph_frame = tk.Frame(body, bg="#f0f4f8")
        ph_frame.pack(fill="x", pady=(0, 6))

        self._photo_label = tk.Label(ph_frame,
                                     text="No photo selected",
                                     bg="#e8edf2", fg="#777",
                                     width=30, height=3,
                                     relief="groove")
        self._photo_label.pack(side="left", padx=(6, 12))
        btn_ph = tk.Button(ph_frame, text="📷  Browse Photo",
                           command=self._browse_photo,
                           bg="#003366", fg="white",
                           font=("Arial", 9, "bold"),
                           relief="flat", cursor="hand2",
                           padx=8, pady=5)
        btn_ph.pack(side="left")

        tk.Label(ph_frame,
                 text="JPEG or PNG, max 2 MB.\nWill be resized to 300×375 px.",
                 bg="#f0f4f8", fg="#888",
                 font=("Arial", 8), justify="left").pack(side="left", padx=10)

        # ---- Buttons ----
        btn_row = tk.Frame(self, bg="#f0f4f8", pady=10)
        btn_row.pack(fill="x", padx=20)
        tk.Button(btn_row, text="Save & Generate ID Card",
                  command=self._save,
                  bg="#003366", fg="white",
                  font=("Arial", 10, "bold"),
                  relief="flat", cursor="hand2",
                  padx=12, pady=7).pack(side="right", padx=4)
        tk.Button(btn_row, text="Cancel",
                  command=self.destroy,
                  bg="#888", fg="white",
                  font=("Arial", 10),
                  relief="flat", cursor="hand2",
                  padx=12, pady=7).pack(side="right", padx=4)

    def _section(self, parent, title: str) -> None:
        f = tk.Frame(parent, bg="#f0f4f8")
        f.pack(fill="x", pady=(10, 2))
        tk.Label(f, text=title, font=("Arial", 10, "bold"),
                 bg="#f0f4f8", fg="#003366").pack(side="left")
        ttk.Separator(f, orient="horizontal").pack(
            side="left", fill="x", expand=True, padx=6)

    def _field(self, parent, label: str, row: int, col: int) -> ttk.Entry:
        f = tk.Frame(parent, bg="#f0f4f8")
        f.grid(row=row, column=col, sticky="w", padx=6, pady=4)
        tk.Label(f, text=label, bg="#f0f4f8",
                 font=("Arial", 9), fg="#555").pack(anchor="w")
        var = tk.StringVar()
        e = ttk.Entry(f, textvariable=var, width=28)
        e.pack()
        e._var = var
        return e

    def _browse_photo(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Passport Photograph",
            filetypes=[("Images", "*.jpg *.jpeg *.png"), ("All files", "*.*")],
        )
        if not path:
            return
        errs = validate_photo(path)
        if errs:
            messagebox.showerror("Photo Error", "\n".join(errs), parent=self)
            return
        self._photo_src = path
        fname = os.path.basename(path)
        self._photo_label.config(text=f"Selected:\n{fname}", fg="#003366")

    def _populate(self, student_id: int) -> None:
        student = get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Error", "Student not found.", parent=self)
            self.destroy()
            return
        self._reg._var.set(student["reg_number"])
        self._fname._var.set(student["first_name"])
        self._lname._var.set(student["last_name"])
        self._mname._var.set(student["middle_name"] or "")
        self._dob._var.set(student["date_of_birth"])
        self._gender.set(student["gender"])
        self._dept.set(student["department_name"])
        self._level.set(student["level"])
        self._session._var.set(student["session"])
        self._email._var.set(student["email"] or "")
        self._phone._var.set(student["phone"] or "")
        if student["photo_path"]:
            self._existing_photo = student["photo_path"]
            self._photo_label.config(
                text=f"Current:\n{os.path.basename(student['photo_path'])}",
                fg="#003366")

    def _collect(self) -> dict:
        dept_name = self._dept.get()
        return {
            "reg_number":    self._reg._var.get().strip(),
            "first_name":    self._fname._var.get().strip(),
            "last_name":     self._lname._var.get().strip(),
            "middle_name":   self._mname._var.get().strip(),
            "date_of_birth": self._dob._var.get().strip(),
            "gender":        self._gender.get(),
            "department_id": self._depts.get(dept_name, 0),
            "level":         self._level.get(),
            "session":       self._session._var.get().strip(),
            "email":         self._email._var.get().strip(),
            "phone":         self._phone._var.get().strip(),
            "photo_path":    self._existing_photo,
            "department_name": dept_name,
        }

    def _save(self) -> None:
        data = self._collect()
        errs = validate_student_data(data)
        if errs:
            messagebox.showerror("Validation Error",
                                 "\n".join(f"• {e}" for e in errs), parent=self)
            return

        # Process photo if newly selected
        if self._photo_src:
            try:
                processed = process_photo(self._photo_src,
                                          data["reg_number"],
                                          str(OUTPUT_PHOTOS))
                data["photo_path"] = processed
            except Exception as exc:
                messagebox.showerror("Photo Error",
                                     f"Could not process photo:\n{exc}", parent=self)
                return

        try:
            if self.student_id:
                update_student(self.student_id, data)
                write_audit_log(self.current_user["id"], "STUDENT_UPDATED",
                                self.student_id, data["reg_number"])
                saved_id = self.student_id
            else:
                saved_id = create_student(data)
                write_audit_log(self.current_user["id"], "STUDENT_REGISTERED",
                                saved_id, data["reg_number"])
        except Exception as exc:
            messagebox.showerror("Database Error", str(exc), parent=self)
            return

        messagebox.showinfo("Success",
                            "Student record saved successfully!", parent=self)
        if self.on_saved:
            self.on_saved(saved_id, data)
        self.destroy()
