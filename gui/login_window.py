"""Login screen — Presentation Layer (Tkinter)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from core.auth import login


class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student ID Card System — Login")
        self.resizable(False, False)
        self.configure(bg="#003366")
        self._center(400, 480)
        self.current_user = None
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        # Header panel
        header = tk.Frame(self, bg="#003366")
        header.pack(fill="x", pady=(30, 10))

        tk.Label(header, text="🎓", font=("Arial", 48),
                 bg="#003366", fg="#CC9900").pack()
        tk.Label(header, text="STUDENT ID CARD SYSTEM",
                 font=("Arial", 14, "bold"),
                 bg="#003366", fg="white").pack()
        tk.Label(header, text="Registry Management Portal",
                 font=("Arial", 10),
                 bg="#003366", fg="#aabbcc").pack()

        # Card frame
        card = tk.Frame(self, bg="white", bd=0, relief="flat",
                        padx=30, pady=30)
        card.pack(fill="both", expand=True, padx=30, pady=20)

        tk.Label(card, text="Sign In", font=("Arial", 16, "bold"),
                 bg="white", fg="#003366").pack(anchor="w", pady=(0, 18))

        # Username
        tk.Label(card, text="Username", font=("Arial", 10),
                 bg="white", fg="#555").pack(anchor="w")
        self._usr_var = tk.StringVar()
        usr_entry = ttk.Entry(card, textvariable=self._usr_var, width=32,
                              font=("Arial", 11))
        usr_entry.pack(fill="x", pady=(2, 12))
        usr_entry.focus()

        # Password
        tk.Label(card, text="Password", font=("Arial", 10),
                 bg="white", fg="#555").pack(anchor="w")
        self._pw_var = tk.StringVar()
        pw_entry = ttk.Entry(card, textvariable=self._pw_var, show="•",
                             width=32, font=("Arial", 11))
        pw_entry.pack(fill="x", pady=(2, 20))
        pw_entry.bind("<Return>", lambda _: self._do_login())

        # Login button
        btn = tk.Button(card, text="LOGIN", command=self._do_login,
                        bg="#003366", fg="white",
                        font=("Arial", 11, "bold"),
                        relief="flat", cursor="hand2",
                        padx=10, pady=8, bd=0)
        btn.pack(fill="x")

        # Error label
        self._err_label = tk.Label(card, text="", fg="#cc0000",
                                   bg="white", font=("Arial", 9),
                                   wraplength=300)
        self._err_label.pack(pady=(10, 0))

        # Footer hint
        tk.Label(self, text="Default credentials: admin / Admin@1234",
                 font=("Arial", 8), bg="#003366",
                 fg="#8899aa").pack(pady=(0, 6))

    def _do_login(self) -> None:
        username = self._usr_var.get().strip()
        password = self._pw_var.get().strip()
        if not username or not password:
            self._err_label.config(text="Please enter your username and password.")
            return

        user = login(username, password)
        if user:
            self.current_user = dict(user)
            self.destroy()
        else:
            self._err_label.config(text="Invalid username or password. Please try again.")
            self._pw_var.set("")
