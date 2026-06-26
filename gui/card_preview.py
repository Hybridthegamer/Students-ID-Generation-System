"""Card preview window — shows generated PNG and exposes print/download actions."""
from __future__ import annotations

import os
import subprocess
import platform
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from database.models import update_print_status, write_audit_log


class CardPreviewWindow(tk.Toplevel):
    def __init__(self, parent, current_user: dict,
                 card_id: int, png_path: str, pdf_path: str,
                 student_name: str = ""):
        super().__init__(parent)
        self.title(f"ID Card Preview — {student_name}")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg="#1a1a2e")
        self._center(780, 600)

        self.current_user = current_user
        self.card_id = card_id
        self.png_path = png_path
        self.pdf_path = pdf_path
        self.student_name = student_name
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    def _build(self) -> None:
        # Header
        hdr = tk.Frame(self, bg="#003366")
        hdr.pack(fill="x")
        tk.Label(hdr, text=f"  ID Card Preview — {self.student_name}",
                 font=("Arial", 12, "bold"),
                 bg="#003366", fg="white", pady=10).pack(side="left")

        # Image area
        img_frame = tk.Frame(self, bg="#1a1a2e", pady=20)
        img_frame.pack(fill="both", expand=True)

        if PIL_AVAILABLE and os.path.exists(self.png_path):
            img = Image.open(self.png_path)
            # Scale to fit display area (~750×473 at 75% of actual 300 DPI)
            display_w = 720
            display_h = int(display_w * img.height / img.width)
            img = img.resize((display_w, display_h), Image.LANCZOS)
            self._tk_img = ImageTk.PhotoImage(img)
            canvas = tk.Canvas(img_frame, width=display_w, height=display_h,
                               bg="#1a1a2e", highlightthickness=0)
            canvas.pack(pady=10)
            canvas.create_image(display_w//2, display_h//2, image=self._tk_img)
        else:
            tk.Label(img_frame,
                     text="Preview not available.\n(PIL/Pillow not installed or file missing)",
                     bg="#1a1a2e", fg="white",
                     font=("Arial", 12)).pack(expand=True)

        # Buttons
        btn_row = tk.Frame(self, bg="#1a1a2e", pady=12)
        btn_row.pack(fill="x", padx=30)

        for (text, cmd) in [
            ("💾  Save PNG", self._save_png),
            ("📄  Save PDF", self._save_pdf),
            ("🖨️  Mark as Printed", self._mark_printed),
            ("✕   Close", self.destroy),
        ]:
            tk.Button(btn_row, text=text, command=cmd,
                      bg="#003366", fg="white",
                      font=("Arial", 10, "bold"),
                      relief="flat", cursor="hand2",
                      padx=10, pady=6).pack(side="left", padx=6)

    def _save_png(self) -> None:
        dest = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image", "*.png")],
            initialfile=f"{Path(self.png_path).stem}.png",
        )
        if dest:
            import shutil
            shutil.copy2(self.png_path, dest)
            messagebox.showinfo("Saved", f"PNG saved to:\n{dest}", parent=self)

    def _save_pdf(self) -> None:
        dest = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF document", "*.pdf")],
            initialfile=f"{Path(self.pdf_path).stem}.pdf",
        )
        if dest:
            import shutil
            shutil.copy2(self.pdf_path, dest)
            messagebox.showinfo("Saved", f"PDF saved to:\n{dest}", parent=self)

    def _mark_printed(self) -> None:
        update_print_status(self.card_id, "Printed")
        write_audit_log(self.current_user["id"], "CARD_PRINTED",
                        self.card_id, self.student_name)
        messagebox.showinfo("Updated",
                            "Card status updated to 'Printed'.", parent=self)
