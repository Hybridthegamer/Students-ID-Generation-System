#!/usr/bin/env python3
"""
Student ID Card Generation System
Entry point — bootstraps the database and launches the GUI.
"""
import sys
import os

# Ensure project root is on sys.path when run as a script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import initialise_database
from core.auth import create_default_admin


def main() -> None:
    initialise_database()
    create_default_admin()

    from gui.login_window import LoginWindow
    login = LoginWindow()
    login.mainloop()

    if login.current_user is None:
        # User closed the window without logging in
        sys.exit(0)

    from gui.dashboard_window import DashboardWindow
    app = DashboardWindow(login.current_user)
    app.mainloop()


if __name__ == "__main__":
    main()
