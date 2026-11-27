"""
desktop.py
==========
Entry point for the Password Strength Checker desktop (Tkinter) application.

Run with:
    python desktop.py

The file is intentionally tiny: it only checks the runtime environment and
hands control to the GUI module, so that ``password_checker`` stays importable
and testable on machines without a display server.

The web version used for Vercel deployment lives in ``main/webapp.py``.
"""

from __future__ import annotations

import sys


def main() -> int:
    """Start the Tkinter application and return a process exit code."""
    try:
        from password_checker.gui import run
    except ImportError as exc:          # tkinter missing / wrong working dir
        print("Could not start the application:", exc, file=sys.stderr)
        print(
            "\nMake sure you are running this file from the project folder "
            "and that Tkinter is installed (it ships with the standard "
            "python.org installer on Windows).",
            file=sys.stderr,
        )
        return 1

    try:
        run()
    except KeyboardInterrupt:
        # Ctrl+C in the console should close the window quietly.
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
