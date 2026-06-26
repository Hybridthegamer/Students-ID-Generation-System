"""Batch CSV import window."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from core.batch_processor import process_batch_csv


class BatchImportWindow(tk.Toplevel):
    def __init__(self, parent, current_user: dict):
        super().__init__(parent)
        self.title("Batch Import Students from CSV")
        self.resizable(False, False)
        self.grab_set()
        self._center(640, 520)
        self.configure(bg="#f0f4f8")

        self.current_user = current_user
        self._csv_path = None
        self._photo_dir = None
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        hdr = tk.Frame(self, bg="#003366")
        hdr.pack(fill="x")
        tk.Label(hdr, text="  Batch Import Students",
                 font=("Arial", 13, "bold"),
                 bg="#003366", fg="white", pady=10).pack(side="left")

        body = tk.Frame(self, bg="#f0f4f8", padx=20, pady=16)
        body.pack(fill="both", expand=True)

        # CSV instructions
        info_box = tk.Text(body, height=7, bg="#eef2f7", fg="#333",
                           font=("Courier", 9), relief="groove",
                           state="normal", wrap="word")
        info_box.insert("1.0",
            "CSV file must have a header row with these columns:\n\n"
            "  reg_number, first_name, last_name, middle_name,\n"
            "  date_of_birth (YYYY-MM-DD), gender, department_code,\n"
            "  level, session (YYYY/YYYY), email, phone, photo_filename\n\n"
            "Department codes: CSC, ICT, EEE, MEE, CVE, BUS, ACC, ECO ...\n"
            "photo_filename is optional (leave blank if no photos)."
        )
        info_box.config(state="disabled")
        info_box.pack(fill="x", pady=(0, 12))

        # CSV file selector
        csv_row = tk.Frame(body, bg="#f0f4f8")
        csv_row.pack(fill="x", pady=4)
        tk.Label(csv_row, text="CSV File:", bg="#f0f4f8",
                 width=14, anchor="w").pack(side="left")
        self._csv_label = tk.Label(csv_row, text="Not selected",
                                   bg="#f0f4f8", fg="#888",
                                   font=("Arial", 9))
        self._csv_label.pack(side="left", padx=6)
        tk.Button(csv_row, text="Browse…",
                  command=self._browse_csv,
                  bg="#003366", fg="white",
                  font=("Arial", 9), relief="flat",
                  cursor="hand2", padx=6, pady=3).pack(side="right")

        # Photo directory selector
        ph_row = tk.Frame(body, bg="#f0f4f8")
        ph_row.pack(fill="x", pady=4)
        tk.Label(ph_row, text="Photos Folder:", bg="#f0f4f8",
                 width=14, anchor="w").pack(side="left")
        self._ph_label = tk.Label(ph_row, text="Not selected (optional)",
                                  bg="#f0f4f8", fg="#888",
                                  font=("Arial", 9))
        self._ph_label.pack(side="left", padx=6)
        tk.Button(ph_row, text="Browse…",
                  command=self._browse_photo_dir,
                  bg="#555", fg="white",
                  font=("Arial", 9), relief="flat",
                  cursor="hand2", padx=6, pady=3).pack(side="right")

        # Progress
        self._progress = ttk.Progressbar(body, mode="determinate", length=580)
        self._progress.pack(pady=(14, 4))
        self._prog_label = tk.Label(body, text="", bg="#f0f4f8",
                                    font=("Arial", 9), fg="#555")
        self._prog_label.pack()

        # Log area
        self._log = tk.Text(body, height=8, bg="#1a1a2e", fg="#00ff88",
                            font=("Courier", 9), state="disabled",
                            relief="flat")
        self._log.pack(fill="x", pady=(10, 0))

        # Buttons
        btn_row = tk.Frame(self, bg="#f0f4f8", pady=10)
        btn_row.pack(fill="x", padx=20)
        self._import_btn = tk.Button(btn_row, text="▶  Start Import",
                                     command=self._start_import,
                                     bg="#003366", fg="white",
                                     font=("Arial", 10, "bold"),
                                     relief="flat", cursor="hand2",
                                     padx=12, pady=6)
        self._import_btn.pack(side="right", padx=4)
        tk.Button(btn_row, text="Close",
                  command=self.destroy,
                  bg="#888", fg="white",
                  font=("Arial", 10),
                  relief="flat", cursor="hand2",
                  padx=12, pady=6).pack(side="right", padx=4)

    def _browse_csv(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            self._csv_path = path
            self._csv_label.config(text=Path(path).name, fg="#003366")

    def _browse_photo_dir(self) -> None:
        path = filedialog.askdirectory(title="Select Photos Folder")
        if path:
            self._photo_dir = path
            self._ph_label.config(text=path, fg="#003366")

    def _log_msg(self, msg: str) -> None:
        self._log.config(state="normal")
        self._log.insert("end", msg + "\n")
        self._log.see("end")
        self._log.config(state="disabled")

    def _start_import(self) -> None:
        if not self._csv_path:
            messagebox.showwarning("No File", "Please select a CSV file.", parent=self)
            return
        self._import_btn.config(state="disabled")
        self._progress["value"] = 0
        self._log.config(state="normal")
        self._log.delete("1.0", "end")
        self._log.config(state="disabled")

        def run():
            def progress_cb(done, total, msg):
                pct = int((done / total) * 100) if total else 0
                self._progress["value"] = pct
                self._prog_label.config(text=f"{done}/{total} — {msg}")
                self._log_msg(f"[{done:04d}/{total:04d}] {msg}")
                self.update_idletasks()

            ok, fail = process_batch_csv(
                self._csv_path,
                self.current_user["id"],
                photo_base_dir=self._photo_dir or "",
                progress_callback=progress_cb,
            )
            self._log_msg(f"\n✅ Imported: {len(ok)}   ❌ Failed: {len(fail)}")
            for f in fail:
                self._log_msg(f"  Row {f['row']} ({f['reg']}): {f['error']}")
            self._import_btn.config(state="normal")
            self._progress["value"] = 100

        threading.Thread(target=run, daemon=True).start()
