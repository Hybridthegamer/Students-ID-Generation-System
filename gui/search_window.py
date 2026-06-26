"""Student search and results panel."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable

from database.models import search_students, get_all_departments


class SearchWindow(tk.Toplevel):
    def __init__(self, parent,
                 on_select: Callable[[int], None] | None = None):
        super().__init__(parent)
        self.title("Search Students")
        self.resizable(True, True)
        self.grab_set()
        self._center(860, 520)
        self.configure(bg="#f0f4f8")

        self.on_select = on_select
        self._depts = {d["name"]: d["id"] for d in get_all_departments()}
        self._build()
        self._run_search()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        # Header
        hdr = tk.Frame(self, bg="#003366")
        hdr.pack(fill="x")
        tk.Label(hdr, text="  Search Students",
                 font=("Arial", 13, "bold"),
                 bg="#003366", fg="white", pady=10).pack(side="left")

        # Filter bar
        ff = tk.Frame(self, bg="#e8edf2", pady=10, padx=14)
        ff.pack(fill="x")

        tk.Label(ff, text="Search:", bg="#e8edf2",
                 font=("Arial", 10)).grid(row=0, column=0, padx=4)
        self._q = tk.StringVar()
        tk.Entry(ff, textvariable=self._q, width=28,
                 font=("Arial", 10)).grid(row=0, column=1, padx=4)

        tk.Label(ff, text="Department:", bg="#e8edf2",
                 font=("Arial", 10)).grid(row=0, column=2, padx=4)
        self._dept_var = tk.StringVar()
        dept_cb = ttk.Combobox(ff, textvariable=self._dept_var,
                               values=["All"] + list(self._depts.keys()),
                               state="readonly", width=24)
        dept_cb.set("All")
        dept_cb.grid(row=0, column=3, padx=4)

        tk.Label(ff, text="Level:", bg="#e8edf2",
                 font=("Arial", 10)).grid(row=0, column=4, padx=4)
        self._level_var = tk.StringVar()
        level_cb = ttk.Combobox(ff, textvariable=self._level_var,
                                values=["All","100","200","300","400","500"],
                                state="readonly", width=10)
        level_cb.set("All")
        level_cb.grid(row=0, column=5, padx=4)

        tk.Button(ff, text="🔍 Search", command=self._run_search,
                  bg="#003366", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).grid(row=0, column=6, padx=8)

        self._q.trace_add("write", lambda *_: self._run_search())

        # Results table
        tbl_frame = tk.Frame(self, bg="#f0f4f8")
        tbl_frame.pack(fill="both", expand=True, padx=14, pady=10)

        cols = ("reg_number", "full_name", "department_name", "level",
                "session", "created_at")
        self._tree = ttk.Treeview(tbl_frame, columns=cols,
                                  show="headings", selectmode="browse")
        headers = {
            "reg_number":     ("Reg. Number", 130),
            "full_name":      ("Name", 200),
            "department_name":("Department", 200),
            "level":          ("Level", 70),
            "session":        ("Session", 110),
            "created_at":     ("Registered", 140),
        }
        for col, (head, width) in headers.items():
            self._tree.heading(col, text=head,
                               command=lambda c=col: self._sort(c))
            self._tree.column(col, width=width, anchor="center")

        vsb = ttk.Scrollbar(tbl_frame, orient="vertical",
                            command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self._tree.bind("<Double-1>", self._select)
        self._tree.bind("<Return>", self._select)

        self._count_label = tk.Label(self, text="", bg="#f0f4f8",
                                     font=("Arial", 9), fg="#555")
        self._count_label.pack(pady=(0, 4))

        if self.on_select:
            btn_frame = tk.Frame(self, bg="#f0f4f8", pady=6)
            btn_frame.pack(fill="x", padx=14)
            tk.Button(btn_frame, text="Select Student",
                      command=self._select,
                      bg="#003366", fg="white",
                      font=("Arial", 10, "bold"),
                      relief="flat", cursor="hand2",
                      padx=10, pady=5).pack(side="right")

        self._sort_col = ""
        self._sort_reverse = False

    def _run_search(self, *_) -> None:
        q = self._q.get().strip()
        dept_name = self._dept_var.get()
        dept_id = self._depts.get(dept_name, 0) if dept_name != "All" else 0
        level = self._level_var.get()
        if level == "All":
            level = ""

        rows = search_students(q, dept_id, level)
        self._tree.delete(*self._tree.get_children())
        for row in rows:
            self._tree.insert("", "end", iid=str(row["id"]),
                              values=(
                                  row["reg_number"],
                                  row["full_name"],
                                  row["department_name"],
                                  row["level"],
                                  row["session"],
                                  row["created_at"][:19],
                              ))
        self._count_label.config(text=f"{len(rows)} student(s) found.")

    def _sort(self, col: str) -> None:
        if self._sort_col == col:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_col = col
            self._sort_reverse = False
        rows = [(self._tree.set(iid, col), iid)
                for iid in self._tree.get_children()]
        rows.sort(reverse=self._sort_reverse)
        for idx, (_, iid) in enumerate(rows):
            self._tree.move(iid, "", idx)

    def _select(self, _event=None) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        student_id = int(sel[0])
        if self.on_select:
            self.on_select(student_id)
            self.destroy()
