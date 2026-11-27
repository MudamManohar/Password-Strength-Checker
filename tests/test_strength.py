"""
Unit tests for the scoring engine.

Run from the project folder with:
    python -m unittest discover -s tests -v

These tests do not need a display, because the GUI is never imported here -
that separation is the point of the model/view split.
"""

from __future__ import annotations

import os
import sys
import unittest

# Make the project root importable when running from the tests/ folder.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from password_checker import PasswordAnalyzer, StrengthLevel  # noqa: E402


class TestCommonPasswords(unittest.TestCase):
    """The four passwords named in the project brief must be rejected."""

    def setUp(self) -> None:
        self.analyzer = PasswordAnalyzer()

    def test_required_weak_passwords_are_flagged(self) -> None:
        for password in ("123456", "password", "admin", "qwerty"):
            with self.subTest(password=password):
                report = self.analyzer.analyse(password)
                self.assertTrue(report.is_common, f"{password!r} should be on the list")
                self.assertIs(report.level, StrengthLevel.WEAK)
                self.assertLessEqual(report.score, 20)

    def test_leet_variant_is_detected(self) -> None:
        report = self.analyzer.analyse("P@ssw0rd")
        self.assertTrue(report.is_common)
        self.assertIs(report.level, StrengthLevel.WEAK)

    def test_padded_common_password_is_still_common(self) -> None:
        # "Admin" + "@" + a year is a classic guess, not a strong password.
        report = self.analyzer.analyse("Admin@2024")
        self.assertTrue(report.is_common)
        self.assertIs(report.level, StrengthLevel.WEAK)

    def test_common_root_inside_password_is_penalised(self) -> None:
        report = self.analyzer.analyse("MyAdminPanel99!")
        self.assertFalse(report.is_common)          # not dominated by the root
        self.assertGreaterEqual(report.penalty_points, 20)
        self.assertNotIn(report.level, (StrengthLevel.VERY_STRONG,))


class TestScoring(unittest.TestCase):
    """Verify the numeric score and the level thresholds."""

    def setUp(self) -> None:
        self.analyzer = PasswordAnalyzer()

    def test_short_password_is_weak(self) -> None:
        for password in ("a", "abc", "Ab1!"):
            with self.subTest(password=password):
                report = self.analyzer.analyse(password)
                self.assertIs(report.level, StrengthLevel.WEAK)
                self.assertLessEqual(report.score, 39)

    def test_lowercase_only_is_weak(self) -> None:
        report = self.analyzer.analyse("abcdefgh")
        self.assertIs(report.level, StrengthLevel.WEAK)

    def test_medium_band_is_reachable(self) -> None:
        # Mixed classes but a predictable year: lands in the middle band.
        report = self.analyzer.analyse("Btech2024")
        self.assertIs(report.level, StrengthLevel.MEDIUM)
        self.assertTrue(40 <= report.score < 60)

    def test_complex_password_is_very_strong(self) -> None:
        report = self.analyzer.analyse("Tr0ub4dor&3")
        self.assertIs(report.level, StrengthLevel.VERY_STRONG)
        self.assertGreaterEqual(report.score, 80)

    def test_long_passphrase_is_at_least_strong(self) -> None:
        report = self.analyzer.analyse("correct horse battery staple")
        self.assertIn(report.level, (StrengthLevel.STRONG, StrengthLevel.VERY_STRONG))

    def test_score_never_leaves_bounds(self) -> None:
        samples = [
            "", "a", "123456", "password", "aaaaaaa", "QWERTY!@#",
            "x" * 200, "Tr0ub4dor&3", "Admin@2024", "P@ssw0rd!",
        ]
        for password in samples:
            with self.subTest(password=password):
                score = self.analyzer.analyse(password).score
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 100)

    def test_all_four_levels_are_reachable(self) -> None:
        seen = {
            self.analyzer.analyse(p).level
            for p in ("123456", "Btech2024", "Sunflower7", "Tr0ub4dor&3")
        }
        # All four labels must be produced by real-world example passwords.
        self.assertEqual(seen, set(StrengthLevel))


class TestCriteriaAndFeedback(unittest.TestCase):
    """The checklist, suggestions and explanations must be complete and sane."""

    def setUp(self) -> None:
        self.analyzer = PasswordAnalyzer()

    def test_criteria_are_all_evaluated(self) -> None:
        report = self.analyzer.analyse("Abc123!@")
        keys = [c.key for c in report.criteria]
        self.assertEqual(keys, ["length", "uppercase", "lowercase", "digit", "special"])
        self.assertEqual(report.passed_count, 5)

    def test_missing_classes_are_reported(self) -> None:
        report = self.analyzer.analyse("abcdefgh")
        failed = {c.key for c in report.criteria if not c.passed}
        self.assertEqual(failed, {"uppercase", "digit", "special"})

    def test_suggestions_are_actionable(self) -> None:
        report = self.analyzer.analyse("abcdefgh")
        joined = " ".join(report.suggestions).lower()
        self.assertIn("uppercase", joined)
        self.assertIn("number", joined)

    def test_explanations_mention_the_verdict(self) -> None:
        report = self.analyzer.analyse("123456")
        joined = " ".join(report.explanations).lower()
        self.assertIn("weak", joined)
        self.assertIn("common", joined)

    def test_empty_password_is_handled(self) -> None:
        for value in ("", None):
            with self.subTest(value=value):
                report = self.analyzer.analyse(value)
                self.assertEqual(report.password_length, 0)
                self.assertIs(report.level, StrengthLevel.WEAK)
                self.assertTrue(report.suggestions)

    def test_entropy_grows_with_length(self) -> None:
        short = self.analyzer.analyse("Ab1!")
        long = self.analyzer.analyse("Ab1!" * 5)
        self.assertGreater(long.entropy_bits, short.entropy_bits)


class TestErrorHandling(unittest.TestCase):
    """Input hardening: bad types, huge strings."""

    def setUp(self) -> None:
        self.analyzer = PasswordAnalyzer()

    def test_non_string_raises_type_error(self) -> None:
        with self.assertRaises(TypeError):
            self.analyzer.analyse(12345)      # type: ignore[arg-type]

    def test_very_long_input_is_truncated(self) -> None:
        report = self.analyzer.analyse("A1!" * 500)   # 1500 characters
        self.assertEqual(report.password_length, 512)


if __name__ == "__main__":
    unittest.main(verbosity=2)
