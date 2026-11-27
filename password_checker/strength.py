"""
strength.py
===========
Core analysis engine for the Password Strength Checker.

Design
------
The whole scoring model lives in one place so the GUI stays a thin view layer.
Two classes are used:

* ``PasswordCriteria`` - a tiny value object holding the result of one rule
  (name, weight, whether it passed, and a human-readable reason).
* ``PasswordAnalyzer`` - runs every rule with regular expressions, applies
  bonuses/penalties, and returns an immutable ``PasswordReport``.

Scoring model (max 100 points)
------------------------------
    Length  (0-30) : 2.5 pts per character, capped at 30
    Classes (0-45) : uppercase 10, lowercase 10, digit 10, special 15
    Variety (0-10) : +5 for three character classes, +10 for all four
    Length bonus   : +5 for >= 12 chars, +5 more for >= 16 chars
    Uniqueness     : up to +5 for character diversity
    Penalties      : weak/known patterns, sequences, repetition, dates...

Levels
------
    0-39  -> Weak
    40-59 -> Medium
    60-79 -> Strong
    80+   -> Very Strong

Hard overrides keep the advice honest:
    * A password shorter than 8 characters can never exceed "Weak".
    * An exact match with a common password is always "Weak".
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from enum import Enum

from .common_passwords import COMMON_ROOTS, WEAK_PASSWORDS, normalise

# ---------------------------------------------------------------------------
# Configuration constants (kept at module level so they are easy to tweak)
# ---------------------------------------------------------------------------
MIN_LENGTH = 8          # project requirement
SCORE_PER_CHAR = 2.5    # points earned per character typed
MAX_LENGTH_SCORE = 30   # cap so very long passwords cannot farm points

# Regular expressions compiled once at import time: compiled patterns are
# faster and make the intent of each rule explicit.
RE_UPPER = re.compile(r"[A-Z]")
RE_LOWER = re.compile(r"[a-z]")
RE_DIGIT = re.compile(r"[0-9]")
RE_SPECIAL = re.compile(r"[^A-Za-z0-9]")
RE_REPEAT = re.compile(r"(.)\1{2,}")            # "aaa", "111"
RE_SEQUENCE = re.compile(                        # "abcd", "4321", "1234"
    r"(?:0123|1234|2345|3456|4567|5678|6789|7890"
    r"|abcd|bcde|cdef|defg|efgh|fghi|ghij|hijk|ijkl|jklm|klmn|lmno|mnop"
    r"|nopq|opqr|pqrs|qrst|rstu|stuv|tuvw|uvwx|vwxy|wxyz)",
    re.IGNORECASE,
)
RE_KEYBOARD_WALK = re.compile(r"(qwerty|asdf|zxcv|qazwsx|1qaz)", re.IGNORECASE)
RE_DATE = re.compile(r"(19|20)\d{2}")           # birth / anniversary year
RE_WHITESPACE = re.compile(r"\s")

# A known weak word must cover this share of the letters in a password before
# the password is treated as "common" rather than merely "containing a root".
COMMON_ROOT_COVERAGE = 0.6


class StrengthLevel(Enum):
    """Enumeration of the four user-facing strength labels."""

    WEAK = "Weak"
    MEDIUM = "Medium"
    STRONG = "Strong"
    VERY_STRONG = "Very Strong"

    @property
    def colour(self) -> str:
        """Hex colour used by the GUI strength meter."""
        return {
            StrengthLevel.WEAK: "#e74c3c",          # red
            StrengthLevel.MEDIUM: "#f39c12",        # amber
            StrengthLevel.STRONG: "#2ecc71",        # green
            StrengthLevel.VERY_STRONG: "#1abc9c",   # teal
        }[self]


@dataclass(frozen=True)
class PasswordCriteria:
    """Result of a single rule check."""

    key: str            # machine-readable identifier, e.g. "length"
    label: str          # text shown in the checklist, e.g. "At least 8 characters"
    weight: int         # points awarded when the rule passes
    passed: bool        # did the password satisfy the rule?
    comment: str        # why this matters, in plain English


@dataclass(frozen=True)
class PasswordReport:
    """Immutable snapshot returned by :meth:`PasswordAnalyzer.analyse`."""

    password_length: int
    score: int                              # final 0-100 score
    level: StrengthLevel
    criteria: tuple[PasswordCriteria, ...]  # every rule that was evaluated
    suggestions: tuple[str, ...]            # ordered "do this next" advice
    explanations: tuple[str, ...]           # "why is it weak/strong" detail
    penalty_points: int                     # total points deducted
    is_common: bool                         # exact match on the weak list
    entropy_bits: float                     # rough guessing-entropy estimate

    # Convenience views used by the GUI -------------------------------
    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.criteria if c.passed)

    @property
    def total_criteria(self) -> int:
        return len(self.criteria)

    @property
    def is_acceptable(self) -> bool:
        """True only for Strong / Very Strong passwords."""
        return self.level in (StrengthLevel.STRONG, StrengthLevel.VERY_STRONG)


@dataclass
class _Penalty:
    """Internal helper: one deduction with its reason and suggestion."""

    points: int
    reason: str
    suggestion: str
    key: str = ""          # identifier, used to de-duplicate advice in the GUI


class PasswordAnalyzer:
    """Stateless analyser that converts a password into a :class:`PasswordReport`.

    Usage::

        report = PasswordAnalyzer().analyse("Tr0ub4dor&3")
        print(report.score, report.level.value)
    """

    # Character-pool sizes used for the entropy estimate.
    _POOL_SIZES = {"upper": 26, "lower": 26, "digit": 10, "special": 33}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def analyse(self, password: str | None) -> PasswordReport:
        """Analyse *password* and return a complete report.

        ``None`` and empty strings are handled gracefully instead of raising,
        because the GUI calls this on every keystroke (including deletions).
        """
        # -------- input hardening / error handling --------
        if password is None:
            password = ""
        if not isinstance(password, str):
            raise TypeError("password must be a string or None")
        # Guard against pathological paste events: a 10 000-char password would
        # freeze the UI and is pointless to analyse character by character.
        if len(password) > 512:
            password = password[:512]

        # -------- 1. evaluate the five mandatory rules --------
        criteria = self._evaluate_criteria(password)
        criteria_by_key = {c.key: c for c in criteria}

        # -------- 2. positive points --------
        score = 0.0
        score += min(len(password) * SCORE_PER_CHAR, MAX_LENGTH_SCORE)   # length
        # Class points only: the "length" criterion is already paid for above,
        # so including its weight again would double-count length.
        score += sum(c.weight for c in criteria if c.passed and c.key != "length")

        classes_present = sum(
            1
            for key in ("uppercase", "lowercase", "digit", "special")
            if criteria_by_key[key].passed
        )
        # Variety bonus: mixing classes is more valuable than repeating one.
        if classes_present == 4:
            score += 10
        elif classes_present == 3:
            score += 5

        # Length bonus for genuinely long passphrases.
        if len(password) >= 12:
            score += 5
        if len(password) >= 16:
            score += 5

        # Uniqueness bonus: reward characters that do not repeat themselves.
        if password:
            unique_ratio = len(set(password)) / len(password)
            score += round(unique_ratio * 5, 1)

        # -------- 3. negative points (patterns attackers try first) --------
        penalties = self._collect_penalties(password)
        penalty_total = sum(p.points for p in penalties)
        score -= penalty_total

        # -------- 4. hard overrides, clamp, classify --------
        is_common = self._is_common_password(password)
        score = max(0, min(100, round(score)))

        # A short password is never better than "Weak", no matter how varied.
        if len(password) < MIN_LENGTH:
            score = min(score, 39)
        # A leaked/default password is always "Weak".
        if is_common:
            score = min(score, 20)

        level = self._level_for(score, password, is_common)

        # -------- 5. human-readable output --------
        suggestions = self._build_suggestions(password, criteria, penalties, is_common)
        explanations = self._build_explanations(
            password, score, level, criteria, penalties, is_common
        )

        return PasswordReport(
            password_length=len(password),
            score=score,
            level=level,
            criteria=tuple(criteria),
            suggestions=tuple(suggestions),
            explanations=tuple(explanations),
            penalty_points=penalty_total,
            is_common=is_common,
            entropy_bits=self._entropy_bits(password, criteria_by_key),
        )

    # ------------------------------------------------------------------
    # Rule evaluation
    # ------------------------------------------------------------------
    def _evaluate_criteria(self, password: str) -> list[PasswordCriteria]:
        """Run each regex-based rule and build the checklist."""
        length_ok = len(password) >= MIN_LENGTH
        return [
            PasswordCriteria(
                key="length",
                label=f"At least {MIN_LENGTH} characters",
                weight=25,                      # covered separately by length score
                passed=length_ok,
                comment=(
                    f"Length is {len(password)}; {MIN_LENGTH}+ is required."
                    if not length_ok
                    else f"Length is {len(password)}, which meets the minimum."
                ),
            ),
            PasswordCriteria(
                key="uppercase",
                label="Contains an uppercase letter (A-Z)",
                weight=10,
                passed=bool(RE_UPPER.search(password)),
                comment="Uppercase letters expand the search space by 26 symbols.",
            ),
            PasswordCriteria(
                key="lowercase",
                label="Contains a lowercase letter (a-z)",
                weight=10,
                passed=bool(RE_LOWER.search(password)),
                comment="Lowercase letters are the most common class; combine them with others.",
            ),
            PasswordCriteria(
                key="digit",
                label="Contains a number (0-9)",
                weight=10,
                passed=bool(RE_DIGIT.search(password)),
                comment="Digits add 10 more possible symbols per position.",
            ),
            PasswordCriteria(
                key="special",
                label="Contains a special character (!@#$...)",
                weight=15,
                passed=bool(RE_SPECIAL.search(password)),
                comment="Special characters are the highest-value class: 33 extra symbols.",
            ),
        ]

    # ------------------------------------------------------------------
    # Penalties
    # ------------------------------------------------------------------
    def _collect_penalties(self, password: str) -> list[_Penalty]:
        """Return every weakness that costs points, with its explanation."""
        penalties: list[_Penalty] = []
        lowered = password.lower()

        # (a) Exact match with a known/leaked password.
        if self._is_common_password(password):
            penalties.append(
                _Penalty(
                    45,
                    "This is one of the most commonly used (and already leaked) passwords.",
                    "Do not use dictionary words or defaults; pick a unique passphrase.",
                    key="common",
                )
            )

        # (b) A predictable root buried inside an otherwise "complex" password.
        #     e.g. "Admin@2024", "MyPassword99" - the leet trick is not enough.
        elif self._contains_common_root(password):
            penalties.append(
                _Penalty(
                    20,
                    "The password contains a well-known word (admin, password, qwerty...) "
                    "with predictable padding around it.",
                    "Avoid common words entirely; attackers try 'word + year + symbol' first.",
                )
            )

        # (c) All digits - fast to brute-force with a numeric mask.
        if password.isdigit() and len(password) >= 4:
            penalties.append(
                _Penalty(
                    15,
                    "The password is made of digits only, so only 10 symbols per position "
                    "need to be guessed.",
                    "Add letters and symbols to multiply the number of possibilities.",
                )
            )

        # (d) Only one repeated character, e.g. "aaaaaaaa".
        if len(set(password)) <= 2 and len(password) >= 6:
            penalties.append(
                _Penalty(
                    25,
                    "The password barely uses any distinct characters.",
                    "Use a wider variety of characters across the whole password.",
                )
            )

        # (e) Straight sequences ("abcd", "1234", "4321"-style).
        if RE_SEQUENCE.search(password):
            penalties.append(
                _Penalty(
                    10,
                    "It contains a sequential run (abcd, 1234...), which cracking tools "
                    "check immediately.",
                    "Break up runs; do not use alphabetic or numeric order.",
                )
            )

        # (f) Keyboard walks ("qwerty", "asdf", "zxcv").
        if RE_KEYBOARD_WALK.search(password):
            penalties.append(
                _Penalty(
                    12,
                    "It follows a keyboard pattern (qwerty / asdf / zxcv).",
                    "Choose characters that are not physically adjacent on the keyboard.",
                )
            )

        # (g) Tripled characters ("aaa", "111").
        if RE_REPEAT.search(password):
            penalties.append(
                _Penalty(
                    8,
                    "It repeats the same character three or more times in a row.",
                    "Avoid repeating a character more than twice.",
                )
            )

        # (h) A birth year / common year range.
        if RE_DATE.search(password):
            penalties.append(
                _Penalty(
                    5,
                    "It contains a year (19xx / 20xx), typically a birth year or PIN.",
                    "Years are among the first things attackers append to a word.",
                )
            )

        # (i) Whitespace is legal but often mangled by forms and shells.
        if RE_WHITESPACE.search(password):
            penalties.append(
                _Penalty(
                    3,
                    "It contains whitespace, which some systems trim or reject.",
                    "Prefer a symbol instead of spaces unless the system supports them.",
                )
            )

        # (j) Very short passwords get an extra nudge (beyond the length cap).
        if 0 < len(password) < 6:
            penalties.append(
                _Penalty(
                    10,
                    "Fewer than 6 characters can be brute-forced almost instantly.",
                    "Use at least 8 characters, ideally 12 or more.",
                )
            )

        return penalties

    # ------------------------------------------------------------------
    # Detection helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _is_common_password(password: str) -> bool:
        """True when the password is essentially a known/leaked password.

        Three checks, cheapest first:
        1. exact (case-insensitive) match with the list;
        2. exact match after folding leetspeak, so ``P@ssw0rd`` is caught;
        3. a common root that covers most of the alphabetic part of the
           password, so ``P@ssw0rd!`` or ``Admin@2024`` are still rejected -
           attackers add a symbol and a year to a weak word, nothing more.
        """
        if not password:
            return False

        lowered = password.lower()
        if lowered in WEAK_PASSWORDS:
            return True

        folded = normalise(password)
        if folded in WEAK_PASSWORDS:
            return True

        # Coverage heuristic: how much of the letter content is a known word?
        alpha_count = sum(1 for ch in folded if ch.isalpha())
        if alpha_count == 0:
            return False
        for root in COMMON_ROOTS:
            if root in folded and len(root) >= alpha_count * COMMON_ROOT_COVERAGE:
                return True
        return False

    @staticmethod
    def _contains_common_root(password: str) -> bool:
        """True when a known weak word appears inside the password."""
        if not password:
            return False
        haystack = normalise(password)
        return any(root in haystack for root in COMMON_ROOTS)

    @staticmethod
    def _level_for(score: int, password: str, is_common: bool) -> StrengthLevel:
        """Map a numeric score onto a strength label."""
        if not password or is_common or score < 40:
            return StrengthLevel.WEAK
        if score < 60:
            return StrengthLevel.MEDIUM
        if score < 80:
            return StrengthLevel.STRONG
        return StrengthLevel.VERY_STRONG

    @staticmethod
    def _entropy_bits(password: str, criteria_by_key: dict[str, PasswordCriteria]) -> float:
        """Estimate Shannon entropy as ``length * log2(pool_size)``.

        This is a rough upper bound on attacker effort, shown next to the score
        so students can compare "score" with the mathematical view.
        """
        if not password:
            return 0.0
        pool = 0
        if criteria_by_key["uppercase"].passed:
            pool += PasswordAnalyzer._POOL_SIZES["upper"]
        if criteria_by_key["lowercase"].passed:
            pool += PasswordAnalyzer._POOL_SIZES["lower"]
        if criteria_by_key["digit"].passed:
            pool += PasswordAnalyzer._POOL_SIZES["digit"]
        if criteria_by_key["special"].passed:
            pool += PasswordAnalyzer._POOL_SIZES["special"]
        if pool == 0:
            return 0.0
        return round(len(password) * math.log2(pool), 1)

    # ------------------------------------------------------------------
    # Output builders
    # ------------------------------------------------------------------
    def _build_suggestions(
        self,
        password: str,
        criteria: list[PasswordCriteria],
        penalties: list[_Penalty],
        is_common: bool,
    ) -> list[str]:
        """Return an ordered list of concrete improvements, most important first."""
        suggestions: list[str] = []

        if not password:
            return ["Start typing a password to see live feedback."]

        # Rule failures first - they are the most actionable.
        for criterion in criteria:
            if criterion.passed:
                continue
            if criterion.key == "length":
                missing = MIN_LENGTH - len(password)
                suggestions.append(f"Add {missing} more character(s) to reach {MIN_LENGTH}.")
            elif criterion.key == "uppercase":
                suggestions.append("Add at least one uppercase letter (A-Z).")
            elif criterion.key == "lowercase":
                suggestions.append("Add at least one lowercase letter (a-z).")
            elif criterion.key == "digit":
                suggestions.append("Add at least one number (0-9).")
            elif criterion.key == "special":
                suggestions.append("Add a special character such as ! @ # $ % & *.")

        # Then the pattern problems, sorted by how many points they cost.
        # The "common password" penalty is skipped here because it is already
        # covered by the message inserted above.
        for penalty in sorted(penalties, key=lambda p: p.points, reverse=True):
            if penalty.key == "common":
                continue
            if penalty.suggestion not in suggestions:
                suggestions.append(penalty.suggestion)

        # Final nudge for anything sitting in the middle band.
        if is_common:
            suggestions.insert(0, "Choose a password that is not a common default or dictionary word.")
        elif not suggestions:
            suggestions.append("Excellent! This password has no obvious weaknesses.")

        return suggestions

    def _build_explanations(
        self,
        password: str,
        score: int,
        level: StrengthLevel,
        criteria: list[PasswordCriteria],
        penalties: list[_Penalty],
        is_common: bool,
    ) -> list[str]:
        """Return the detailed "why" comments shown in the report panel."""
        if not password:
            return ["No password entered yet."]

        lines: list[str] = [
            f"Score: {score}/100 -> {level.value}.",
            f"Length: {len(password)} characters "
            f"({'meets' if len(password) >= MIN_LENGTH else 'below'} the {MIN_LENGTH}-character minimum).",
            f"Character classes present: {sum(1 for c in criteria[1:] if c.passed)} of 4 "
            "(uppercase, lowercase, digits, special).",
        ]

        if is_common:
            lines.append("Verdict: this exact password is on the common/leaked list, so it is "
                         "guessable in seconds regardless of its length.")

        # Explain every rule that passed, so students see the positive side too.
        for criterion in criteria:
            if criterion.passed:
                lines.append(f"[PASS] {criterion.label} - {criterion.comment}")
            else:
                lines.append(f"[FAIL] {criterion.label} - {criterion.comment}")

        if penalties:
            lines.append(f"Pattern penalties applied: -{sum(p.points for p in penalties)} points.")
            for penalty in penalties:
                lines.append(f"  - {penalty.reason}")
        else:
            lines.append("No weak patterns detected (no sequences, repeats or common words).")

        # A single-sentence summary that a viva examiner can read out loud.
        if level is StrengthLevel.WEAK:
            lines.append("Summary: too weak - do not use this password.")
        elif level is StrengthLevel.MEDIUM:
            lines.append("Summary: acceptable for low-risk accounts, but easy to improve.")
        elif level is StrengthLevel.STRONG:
            lines.append("Summary: strong password, suitable for most accounts.")
        else:
            lines.append("Summary: very strong - appropriate for high-value accounts.")

        return lines
