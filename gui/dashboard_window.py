"""Main application dashboard (post-login hub)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from database.models import (
    get_student_count, get_card_count, get_pending_card_count,
    get_recent_activity, get_student_by_id, get_department_by_id,
    create_id_card, write_audit_log, get_cards_for_student, get_latest_card
)
from core.card_generator import generate_id_card


class DashboardWindow(tk.Tk):
    def __init__(self, current_user: dict):
        super().__init__()
        self.current_user = current_user
        self.title("Student ID Card Generation System")
        self.state("zoomed" if self._is_windows() else "normal")
        self.minsize(1024, 680)
        self.configure(bg="#f0f4f8")
        self._build()
        self._refresh_stats()
        self.after(30000, self._auto_refresh)

    @staticmethod
    def _is_windows() -> bool:
        import platform
        return platform.system() == "Windows"

    def _build(self) -> None:
        self._build_sidebar()
        self._build_main()

    # ------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------

    def _build_sidebar(self) -> None:
        sb = tk.Frame(self, bg="#003366", width=220)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)

        # Logo / title
        tk.Label(sb, text="🎓", font=("Arial", 36),
                 bg="#003366", fg="#CC9900").pack(pady=(24, 4))
        tk.Label(sb, text="ID CARD SYSTEM",
                 font=("Arial", 11, "bold"),
                 bg="#003366", fg="white").pack()
        tk.Label(sb, text="Registry Portal",
                 font=("Arial", 9), bg="#003366",
                 fg="#8899cc").pack(pady=(0, 20))

        ttk.Separator(sb, orient="horizontal").pack(fill="x", padx=10)

        nav = [
            ("🏠  Dashboard",        self._show_dashboard),
            ("➕  Register Student", self._open_register),
            ("🔍  Search Students",  self._open_search),
            ("🪪  Generate ID Card", self._open_generate),
            ("📋  Batch Import",     self._open_batch),
        ]
        if self.current_user["role"] == "admin":
            nav.append(("⚙️  Admin Panel", self._open_admin))

        for text, cmd in nav:
            btn = tk.Button(sb, text=text, command=cmd,
                            bg="#003366", fg="white",
                            font=("Arial", 10),
                            relief="flat", cursor="hand2",
                            padx=14, pady=10, anchor="w",
                            activebackground="#0055aa",
                            activeforeground="white")
            btn.pack(fill="x")

        # User info at bottom
        ttk.Separator(sb, orient="horizontal").pack(fill="x", padx=10, pady=(20,0))
        tk.Label(sb, text=self.current_user["full_name"],
                 font=("Arial", 9, "bold"),
                 bg="#003366", fg="white",
                 wraplength=190).pack(pady=(10, 2))
        tk.Label(sb, text=self.current_user["role"].replace("_", " ").title(),
                 font=("Arial", 8),
                 bg="#003366", fg="#aabbcc").pack()
        tk.Button(sb, text="Logout", command=self._logout,
                  bg="#cc2200", fg="white",
                  font=("Arial", 9), relief="flat",
                  cursor="hand2", pady=6).pack(pady=14, padx=20, fill="x")

    # ------------------------------------------------------------------
    # Main content area
    # ------------------------------------------------------------------

    def _build_main(self) -> None:
        self._main = tk.Frame(self, bg="#f0f4f8")
        self._main.pack(side="left", fill="both", expand=True)
        self._show_dashboard()

    def _clear_main(self) -> None:
        for w in self._main.winfo_children():
            w.destroy()

    def _page_header(self, title: str) -> None:
        hdr = tk.Frame(self._main, bg="#003366")
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"  {title}",
                 font=("Arial", 14, "bold"),
                 bg="#003366", fg="white",
                 pady=12).pack(side="left")
        now = datetime.now().strftime("%A, %d %B %Y  %H:%M")
        tk.Label(hdr, text=now,
                 font=("Arial", 9), bg="#003366",
                 fg="#aabbcc").pack(side="right", padx=14)

    # ------------------------------------------------------------------
    # Dashboard view
    # ------------------------------------------------------------------

    def _show_dashboard(self) -> None:
        self._clear_main()
        self._page_header("Dashboard")

        # Stats row
        stats_row = tk.Frame(self._main, bg="#f0f4f8", pady=20)
        stats_row.pack(fill="x", padx=20)

        student_count  = get_student_count()
        card_count     = get_card_count()
        pending_count  = get_pending_card_count()
        printed_count  = card_count - pending_count

        for (label, value, colour) in [
            ("Total Students",    student_count,  "#003366"),
            ("ID Cards Generated",card_count,     "#006633"),
            ("Pending Print",     pending_count,  "#CC7700"),
            ("Printed",           printed_count,  "#336699"),
        ]:
            self._stat_card(stats_row, label, str(value), colour)

        # Recent activity
        act_frame = tk.LabelFrame(self._main,
                                  text="  Recent Activity",
                                  bg="#f0f4f8",
                                  font=("Arial", 10, "bold"),
                                  fg="#003366", pady=10, padx=10)
        act_frame.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        cols = ("timestamp", "user", "action", "details")
        tree = ttk.Treeview(act_frame, columns=cols,
                            show="headings", height=12)
        tree.heading("timestamp", text="Timestamp")
        tree.heading("user",      text="User")
        tree.heading("action",    text="Action")
        tree.heading("details",   text="Details")
        tree.column("timestamp", width=160, anchor="center")
        tree.column("user",      width=120, anchor="center")
        tree.column("action",    width=180, anchor="center")
        tree.column("details",   width=400)

        for row in get_recent_activity(15):
            tree.insert("", "end",
                values=(
                    (row["timestamp"] or "")[:19],
                    row["username"] or "system",
                    row["action"],
                    row["details"] or "",
                ))
        tree.pack(fill="both", expand=True)
        ttk.Scrollbar(act_frame, orient="vertical",
                      command=tree.yview).pack(side="right", fill="y")
        tree.configure(yscrollcommand=lambda *a: None)

    def _stat_card(self, parent, label: str, value: str, colour: str) -> None:
        f = tk.Frame(parent, bg=colour, padx=20, pady=16,
                     relief="flat", bd=0)
        f.pack(side="left", padx=10, expand=True, fill="both")
        tk.Label(f, text=value, font=("Arial", 28, "bold"),
                 bg=colour, fg="white").pack()
        tk.Label(f, text=label, font=("Arial", 9),
                 bg=colour, fg="#ccddee").pack()

    def _refresh_stats(self) -> None:
        pass  # Stats are rebuilt on _show_dashboard(); auto-refresh pulls them

    def _auto_refresh(self) -> None:
        self.after(30000, self._auto_refresh)

    # ------------------------------------------------------------------
    # Navigation handlers
    # ------------------------------------------------------------------

    def _open_register(self) -> None:
        from gui.student_form import StudentForm
        StudentForm(self, self.current_user,
                    on_saved=self._after_student_saved)

    def _after_student_saved(self, student_id: int, data: dict) -> None:
        if messagebox.askyesno("Generate ID Card",
                               "Student saved. Generate ID card now?",
                               parent=self):
            self._generate_for_student(student_id)

    def _open_search(self) -> None:
        from gui.search_window import SearchWindow
        SearchWindow(self,
                     on_select=lambda sid: self._generate_for_student(sid))

    def _open_generate(self) -> None:
        from gui.search_window import SearchWindow
        SearchWindow(self,
                     on_select=lambda sid: self._generate_for_student(sid))

    def _open_batch(self) -> None:
        from gui.batch_import import BatchImportWindow
        BatchImportWindow(self, self.current_user)

    def _open_admin(self) -> None:
        if self.current_user["role"] != "admin":
            messagebox.showerror("Access Denied",
                                 "Administrator privileges required.", parent=self)
            return
        from gui.admin_panel import AdminPanel
        AdminPanel(self, self.current_user)

    def _generate_for_student(self, student_id: int) -> None:
        student = get_student_by_id(student_id)
        if not student:
            messagebox.showerror("Error", "Student not found.", parent=self)
            return

        try:
            student_dict = dict(student)
            png_path, pdf_path, qr_payload = generate_id_card(
                student_dict,
                student_dict.get("photo_path"),
                self.current_user["id"],
            )
        except Exception as exc:
            messagebox.showerror("Card Generation Error", str(exc), parent=self)
            return

        from datetime import date, timedelta
        expiry = (date.today() + timedelta(days=4*365)).strftime("%Y-%m-%d")

        card_id = create_id_card({
            "student_id":    student_id,
            "generated_by":  self.current_user["id"],
            "expiry_date":   expiry,
            "qr_payload":    qr_payload,
            "card_png_path": png_path,
            "card_pdf_path": pdf_path,
            "print_status":  "Pending",
        })
        write_audit_log(self.current_user["id"], "CARD_GENERATED",
                        card_id, student_dict.get("reg_number", ""))

        full_name = (f"{student_dict['first_name']} "
                     f"{student_dict.get('middle_name','') or ''} "
                     f"{student_dict['last_name']}").strip()

        from gui.card_preview import CardPreviewWindow
        CardPreviewWindow(self, self.current_user,
                          card_id, png_path, pdf_path,
                          student_name=full_name)
        self._show_dashboard()

    def _logout(self) -> None:
        if messagebox.askyesno("Logout", "Are you sure you want to log out?",
                               parent=self):
            from database.models import write_audit_log
            write_audit_log(self.current_user["id"], "LOGOUT",
                            details=f"User '{self.current_user['username']}' logged out")
            self.destroy()
