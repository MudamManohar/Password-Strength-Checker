"""
make_screenshots.py
===================
Developer utility that captures the README screenshots from the real GUI.

It is not needed to run the project - it only exists so the screenshots can be
regenerated after a UI change:

    python scripts/make_screenshots.py

Requires Pillow (``pip install pillow``). Output goes to ``screenshots/``.
"""

from __future__ import annotations

import os
import sys
import time

# Allow running this file directly from the scripts/ folder.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from PIL import ImageGrab                                   # noqa: E402

from password_checker.gui import PasswordStrengthApp        # noqa: E402


def client_bbox(app: PasswordStrengthApp) -> tuple[int, int, int, int]:
    """Return the window's client area in *physical* screen pixels.

    Tk geometry is in logical pixels, which differs from the screen grab on
    scaled displays, so the rectangle is read straight from the OS instead.
    Falls back to Tk's own coordinates if the Windows API is unavailable.
    """
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        hwnd = app.winfo_id()

        rect = wintypes.RECT()
        origin = wintypes.POINT(0, 0)
        user32.GetClientRect(hwnd, ctypes.byref(rect))
        user32.ClientToScreen(hwnd, ctypes.byref(origin))
        return (
            origin.x,
            origin.y,
            origin.x + rect.right,
            origin.y + rect.bottom,
        )
    except Exception:                                  # noqa: BLE001 - non-Windows
        x, y = app.winfo_rootx(), app.winfo_rooty()
        return x, y, x + app.winfo_width(), y + app.winfo_height()


def capture(app: PasswordStrengthApp, password: str, filename: str) -> None:
    """Show *password* in the app and save a screenshot of the window."""
    app.password_var.set(password)
    app._refresh()                       # render immediately, skip the debounce

    app.lift()
    app.attributes("-topmost", True)
    app.update_idletasks()
    app.update()
    time.sleep(0.6)                      # give the compositor time to paint
    app.update()

    image = ImageGrab.grab(bbox=client_bbox(app))

    out_dir = os.path.join(PROJECT_ROOT, "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    image.save(path)
    print("saved", path)


def enable_dpi_awareness() -> None:
    """Opt into real physical pixels so the capture is not blurred/rescaled."""
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor aware
    except Exception:                                    # noqa: BLE001
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:                                # noqa: BLE001 - non-Windows
            pass


def main() -> None:
    enable_dpi_awareness()          # must happen before Tk creates windows
    app = PasswordStrengthApp()
    app.update()

    shots = [
        ("123456", "weak.png"),
        ("Btech2024", "medium.png"),
        ("Sunflower7", "strong.png"),
        ("Tr0ub4dor&3", "very_strong.png"),
        ("", "empty.png"),
    ]
    for password, filename in shots:
        capture(app, password, filename)

    app._on_close()


if __name__ == "__main__":
    main()
