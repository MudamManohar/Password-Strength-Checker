"""
password_checker
================
A Password Strength Checker for a B.Tech/BCA Cybersecurity mini project.

Modules
-------
common_passwords : curated list of weak/leaked passwords and leet helpers
strength         : PasswordAnalyzer - regex rules, scoring, levels, advice
gui              : PasswordStrengthApp - Tkinter interface with live feedback
"""

from .strength import PasswordAnalyzer, PasswordCriteria, PasswordReport, StrengthLevel

__all__ = [
    "PasswordAnalyzer",
    "PasswordCriteria",
    "PasswordReport",
    "StrengthLevel",
]

__version__ = "1.0.0"
