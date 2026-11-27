"""
main
====
Web (deployment) package for the Password Strength Checker.

``main.webapp`` holds the Flask application object (``app``) that Vercel's
Python runtime serves. The desktop Tkinter application lives in ``desktop.py``
at the project root; the shared scoring logic stays in ``password_checker``.
"""

__all__ = ["webapp"]
