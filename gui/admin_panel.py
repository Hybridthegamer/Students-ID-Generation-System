"""Admin panel — user management, audit log (restricted to 'admin' role)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from core.auth import hash_password
from database.models import (
    get_all_users, create_user, toggle_user_active,
    update_user_password, get_audit_log, write_audit_log
)


class AdminPanel(tk.Toplevel):
    def __init__(self, parent, current_user: dict):
        super().__init__(parent)
        self.title("Admin Panel — User & Audit Management")
        self.resizable(True, True)
        self.grab_set()
        self._center(900, 600)
        self.configure(bg="#f0f4f8")
        self.current_user = current_user
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        hdr = tk.Frame(self, bg="#003366")
        hdr.pack(fill="x")
        tk.Label(hdr, text="  Admin Panel",
                 font=("Arial", 13, "bold"),
                 bg="#003366", fg="white", pady=10).pack(side="left")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        users_tab = tk.Frame(nb, bg="#f0f4f8")
        audit_tab = tk.Frame(nb, bg="#f0f4f8")
        nb.add(users_tab, text="  User Management  ")
        nb.add(audit_tab, text="  Audit Log  ")

        self._build_users_tab(users_tab)
        self._build_audit_tab(audit_tab)

    # ---- Users tab ----

    def _build_users_tab(self, parent: tk.Frame) -> None:
        toolbar = tk.Frame(parent, bg="#e8edf2", pady=6, padx=10)
        toolbar.pack(fill="x")

        tk.Button(toolbar, text="➕  Add User",
                  command=self._add_user,
                  bg="#003366", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).pack(side="left", padx=4)

        tk.Button(toolbar, text="🔑  Reset Password",
                  command=self._reset_password,
                  bg="#CC9900", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).pack(side="left", padx=4)

        tk.Button(toolbar, text="🔒  Toggle Active",
                  command=self._toggle_active,
                  bg="#555", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).pack(side="left", padx=4)

        tk.Button(toolbar, text="🔄  Refresh",
                  command=self._load_users,
                  bg="#336699", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).pack(side="right", padx=4)

        tbl = tk.Frame(parent, bg="#f0f4f8")
        tbl.pack(fill="both", expand=True, padx=10, pady=8)

        cols = ("id", "username", "full_name", "role", "email",
                "is_active", "last_login")
        self._user_tree = ttk.Treeview(tbl, columns=cols,
                                       show="headings", selectmode="browse")
        hdrs = {
            "id":("ID",50), "username":("Username",120),
            "full_name":("Full Name",200), "role":("Role",110),
            "email":("Email",200), "is_active":("Active",60),
            "last_login":("Last Login",160),
        }
        for col, (h, w) in hdrs.items():
            self._user_tree.heading(col, text=h)
            self._user_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(tbl, orient="vertical",
                            command=self._user_tree.yview)
        self._user_tree.configure(yscrollcommand=vsb.set)
        self._user_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self._load_users()

    def _load_users(self) -> None:
        self._user_tree.delete(*self._user_tree.get_children())
        for u in get_all_users():
            self._user_tree.insert("", "end", iid=str(u["id"]),
                values=(u["id"], u["username"], u["full_name"],
                        u["role"], u["email"] or "",
                        "Yes" if u["is_active"] else "No",
                        (u["last_login"] or "Never")[:19]))

    def _selected_user_id(self) -> int | None:
        sel = self._user_tree.selection()
        return int(sel[0]) if sel else None

    def _add_user(self) -> None:
        dlg = _AddUserDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            try:
                uid = create_user(**dlg.result)
                write_audit_log(self.current_user["id"], "USER_CREATED",
                                uid, dlg.result["username"])
                self._load_users()
                messagebox.showinfo("Success", "User created successfully.", parent=self)
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=self)

    def _reset_password(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            messagebox.showwarning("Select User",
                                   "Please select a user first.", parent=self)
            return
        pw = simpledialog.askstring("Reset Password",
                                    "Enter new password (min 8 chars):",
                                    show="*", parent=self)
        if pw is None:
            return
        if len(pw) < 8:
            messagebox.showerror("Error",
                                 "Password must be at least 8 characters.", parent=self)
            return
        update_user_password(uid, hash_password(pw))
        write_audit_log(self.current_user["id"], "PASSWORD_RESET",
                        uid, f"Password reset for user {uid}")
        messagebox.showinfo("Done", "Password updated successfully.", parent=self)

    def _toggle_active(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            messagebox.showwarning("Select User",
                                   "Please select a user first.", parent=self)
            return
        if uid == self.current_user["id"]:
            messagebox.showwarning("Not Allowed",
                                   "You cannot deactivate your own account.", parent=self)
            return
        sel = self._user_tree.item(str(uid))["values"]
        current_active = 1 if sel[5] == "Yes" else 0
        new_state = 0 if current_active else 1
        toggle_user_active(uid, new_state)
        write_audit_log(self.current_user["id"],
                        "USER_ACTIVATED" if new_state else "USER_DEACTIVATED",
                        uid)
        self._load_users()

    # ---- Audit tab ----

    def _build_audit_tab(self, parent: tk.Frame) -> None:
        toolbar = tk.Frame(parent, bg="#e8edf2", pady=6, padx=10)
        toolbar.pack(fill="x")
        tk.Button(toolbar, text="🔄  Refresh",
                  command=self._load_audit,
                  bg="#336699", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=8, pady=4).pack(side="right", padx=4)
        tk.Label(toolbar, text="Showing last 200 entries",
                 bg="#e8edf2", fg="#555",
                 font=("Arial", 9)).pack(side="left")

        tbl = tk.Frame(parent, bg="#f0f4f8")
        tbl.pack(fill="both", expand=True, padx=10, pady=8)

        cols = ("id","timestamp","username","action","target_id","details")
        self._audit_tree = ttk.Treeview(tbl, columns=cols,
                                        show="headings", selectmode="browse")
        hdrs = {
            "id":("ID",50), "timestamp":("Timestamp",160),
            "username":("User",120), "action":("Action",160),
            "target_id":("Target",70), "details":("Details",280),
        }
        for col, (h, w) in hdrs.items():
            self._audit_tree.heading(col, text=h)
            self._audit_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(tbl, orient="vertical",
                            command=self._audit_tree.yview)
        self._audit_tree.configure(yscrollcommand=vsb.set)
        self._audit_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self._load_audit()

    def _load_audit(self) -> None:
        self._audit_tree.delete(*self._audit_tree.get_children())
        for row in get_audit_log(limit=200):
            self._audit_tree.insert("", "end",
                values=(row["id"],
                        (row["timestamp"] or "")[:19],
                        row["username"] or "system",
                        row["action"],
                        row["target_id"] or "",
                        row["details"] or ""))


class _AddUserDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Add New User")
        self.resizable(False, False)
        self.grab_set()
        self._center(360, 360)
        self.configure(bg="#f0f4f8")
        self.result = None
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        body = tk.Frame(self, bg="#f0f4f8", padx=24, pady=20)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Add New Staff User",
                 font=("Arial", 12, "bold"), bg="#f0f4f8").pack(pady=(0,14))

        fields = [
            ("Username", "username", False),
            ("Full Name", "full_name", False),
            ("Email", "email", False),
            ("Password (min 8 chars)", "password", True),
        ]
        self._vars = {}
        for label, key, is_pw in fields:
            tk.Label(body, text=label, bg="#f0f4f8",
                     font=("Arial", 9), fg="#555").pack(anchor="w")
            v = tk.StringVar()
            e = ttk.Entry(body, textvariable=v, width=32,
                          show="•" if is_pw else "")
            e.pack(fill="x", pady=(2,8))
            self._vars[key] = v

        tk.Label(body, text="Role:", bg="#f0f4f8",
                 font=("Arial", 9), fg="#555").pack(anchor="w")
        self._role = ttk.Combobox(body, values=["registry_staff","admin"],
                                  state="readonly", width=30)
        self._role.set("registry_staff")
        self._role.pack(fill="x", pady=(2,14))

        btn_row = tk.Frame(body, bg="#f0f4f8")
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="Create User", command=self._ok,
                  bg="#003366", fg="white",
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="right", padx=4)
        tk.Button(btn_row, text="Cancel", command=self.destroy,
                  bg="#888", fg="white",
                  font=("Arial", 9),
                  relief="flat", cursor="hand2",
                  padx=10, pady=5).pack(side="right", padx=4)

    def _ok(self) -> None:
        username  = self._vars["username"].get().strip()
        full_name = self._vars["full_name"].get().strip()
        email     = self._vars["email"].get().strip()
        password  = self._vars["password"].get()
        role      = self._role.get()

        if not username or not full_name or not password:
            messagebox.showerror("Error",
                                 "Username, full name, and password are required.",
                                 parent=self)
            return
        if len(password) < 8:
            messagebox.showerror("Error",
                                 "Password must be at least 8 characters.",
                                 parent=self)
            return
        self.result = {
            "username":      username,
            "password_hash": hash_password(password),
            "full_name":     full_name,
            "role":          role,
            "email":         email,
        }
        self.destroy()
