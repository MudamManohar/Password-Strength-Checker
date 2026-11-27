# Project Report

## Password Strength Checker

**A Cybersecurity Mini Project**

| | |
|---|---|
| **Course** | B.Tech / BCA - Cybersecurity |
| **Project title** | Password Strength Checker |
| **Technology** | Python 3, Tkinter, Regular Expressions, OOP |
| **Submitted by** | ______________________ |
| **Guided by** | ______________________ |
| **Academic year** | 2026-27 |

---

## 1. Abstract

Passwords remain the primary authentication factor for most applications, yet
users habitually choose short, predictable or already-leaked strings such as
`123456` or `password`. Since a single weak credential can expose an entire
account, password-strength feedback is a practical, low-cost defence.

This project presents **Password Strength Checker**, a desktop application
developed in Python with a Tkinter graphical interface. The application evaluates
a password against five mandatory rules - minimum length of eight characters,
presence of uppercase letters, lowercase letters, digits and special
characters - using regular expressions. A weighted scoring model converts the
result into a score out of 100 and one of four levels: Weak, Medium, Strong or
Very Strong. In addition to rule compliance, the tool detects common leaked
passwords (`123456`, `password`, `admin`, `qwerty`), leetspeak variants
(`P@ssw0rd`), keyboard walks, sequential runs, character repetition and embedded
years, applying point deductions for each.

The interface updates in real time while typing, shows a colour-coded strength
meter, lists which requirements pass or fail, and explains every deduction in
plain English along with a suggestion for improvement. The analysis engine is
implemented as an independent, unit-tested module, separated from the GUI, which
makes the design verifiable and reusable. All processing happens locally; no
password is stored, logged or transmitted.

**Keywords:** password strength, entropy, regular expressions, Tkinter,
Python, security awareness, authentication.

---

## 2. Introduction

### 2.1 Background

Authentication answers the question *"are you who you claim to be?"*. Of the
three classical factors - something you know, something you have, something you
are - the password is still the most widely deployed. Attack techniques have
adapted accordingly:

* **Dictionary attacks** try common words first.
* **Rule-based attacks** mutate those words (`password` → `Password1` →
  `P@ssw0rd!2024`) following the exact patterns users believe are clever.
* **Credential stuffing** replays username/password pairs leaked from other
  breaches - effective because people reuse passwords.
* **Brute force** remains feasible against short strings regardless of
  complexity: 8 lowercase characters can be exhausted in hours on commodity
  hardware, whereas 12+ truly random characters cannot.

### 2.2 Motivation

Most sign-up forms simply reject a password with *"too weak"*. The user is not
told which rule failed or why the rule exists, so they respond by appending `1`
or `!` to the same weak word. A tool that **explains** the reasoning and
**quantifies** the improvement teaches better password habits, which is exactly
the educational objective of a cybersecurity mini project.

### 2.3 Problem statement

To design and implement a standalone Python application that measures password
strength objectively, identifies known-weak passwords and patterns, presents the
result on a visual meter with a score out of 100, and gives explainable,
actionable feedback in real time.

### 2.4 Scope

The project covers strength evaluation of a single password entered in a desktop
GUI. It does not perform authentication, store credentials, or contact any
network service. The evaluation is rule-based and deterministic; probabilistic
cracking-cost models (such as zxcvbn) are listed as future work.

---

## 3. Objectives

1. Build a graphical password checker using **Tkinter** with a clean, readable
   layout.
2. Accept input **securely**, masking the password by default and offering an
   explicit Show/Hide control.
3. Validate the five mandatory criteria - **length ≥ 8, uppercase, lowercase,
   digit, special character** - using **regular expressions**.
4. Classify each password into **Weak / Medium / Strong / Very Strong**.
5. Produce a **score out of 100** that reflects both compliance and quality.
6. Reject **common weak passwords** (`123456`, `password`, `admin`, `qwerty`)
   and their leetspeak variants.
7. Penalise **predictable patterns**: sequences, keyboard walks, repeated
   characters and years.
8. Give **real-time, prioritised suggestions** for improvement.
9. Display a **coloured strength meter** that changes colour with the level.
10. Provide **detailed comments** explaining why a password is weak or strong.
11. Handle **errors and edge cases** (empty input, non-string input, very long
    input) without crashing.
12. Organise the code into **modules** using **OOP** principles, with automated
    tests and complete documentation.

---

## 4. System Design

### 4.1 Architecture

The application follows a **model-view separation**:

```
                 +--------------------------------+
                 |         desktop.py             |
                 |  environment check + start-up  |
                 +---------------+----------------+
                                 |
                 +---------------v----------------+
                 |   gui.PasswordStrengthApp      |   VIEW
                 |  Tkinter widgets, debounce,    |
                 |  rendering of a report         |
                 +---------------+----------------+
                                 |  analyse(password)
                 +---------------v----------------+
                 |  strength.PasswordAnalyzer     |   MODEL
                 |  regex rules, scoring,         |
                 |  penalties, level, advice      |
                 +-------+---------------+--------+
                         |               |
        +----------------v---+       +---v------------------+
        | common_passwords   |       |  strength dataclasses |
        | weak list, roots,  |       |  PasswordReport,      |
        | leet translation   |       |  PasswordCriteria     |
        +--------------------+       +-----------------------+
```

Because the model has no Tkinter dependency, it is fully testable from the
command line - the 19 unit tests in `tests/test_strength.py` run without a
display.

### 4.2 Module description

| Module | Contents | Responsibility |
|--------|----------|----------------|
| `desktop.py` | `main()` | Import guard, friendly error message, start the GUI |
| `password_checker/common_passwords.py` | `WEAK_PASSWORDS`, `COMMON_ROOTS`, `LEET_TRANSLATION`, `normalise()` | Data and text normalisation only |
| `password_checker/strength.py` | `PasswordAnalyzer`, `PasswordCriteria`, `PasswordReport`, `StrengthLevel` | All evaluation logic |
| `password_checker/gui.py` | `PasswordStrengthApp`, `StrengthMeter` | All presentation logic |
| `tests/test_strength.py` | 4 test classes, 19 tests | Regression protection |
| `scripts/make_screenshots.py` | `capture()` | Optional documentation helper |

### 4.3 Class design

```
StrengthLevel (Enum)
├── WEAK / MEDIUM / STRONG / VERY_STRONG
└── property colour -> hex string used by the meter

PasswordCriteria (frozen dataclass)
├── key, label, weight, passed, comment

PasswordReport (frozen dataclass)
├── password_length, score, level, criteria, suggestions,
│   explanations, penalty_points, is_common, entropy_bits
├── property passed_count
├── property total_criteria
└── property is_acceptable

PasswordAnalyzer
├── analyse(password) -> PasswordReport      (public API)
├── _evaluate_criteria(password)             (regex rules)
├── _collect_penalties(password)             (pattern deductions)
├── _is_common_password(password)            (exact + leet + root coverage)
├── _contains_common_root(password)
├── _level_for(score, password, is_common)
├── _entropy_bits(password, criteria)
├── _build_suggestions(...)
└── _build_explanations(...)

PasswordStrengthApp(tk.Tk)
├── _build_ui() / _configure_styles()
├── _on_password_changed()   (debounce 120 ms)
├── _refresh() / _render(report)
├── _flip_visibility(), _clear(), _copy_report(), _on_close()

StrengthMeter(ttk.Frame)
└── update_display(score, level, empty)
```

`frozen=True` on the dataclasses means a report cannot be modified after it is
created, so the view can never corrupt the model's result.

### 4.4 Data flow (DFD level 1)

```
 User
  |  types characters
  v
[1.0 Password Entry] --password--> [2.0 Validate & Score] --report--> [3.0 Display]
                                          |                              |
                                          v                              v
                                 [D1 common password list]         [Strength meter,
                                  (in memory, read-only)           checklist,
                                                                   suggestions,
                                                                   explanations]
```

### 4.5 Evaluation flow (flowchart)

```
        +---------------------------+
        |      Start analysis       |
        +------------+--------------+
                     v
        +---------------------------+
        | Empty / None? -> score 0  |
        +------------+--------------+
                     v
        +---------------------------+
        | Sanitise: str check,      |
        | truncate to 512 characters|
        +------------+--------------+
                     v
        +---------------------------+
        | Evaluate 5 regex criteria |
        +------------+--------------+
                     v
        +---------------------------+
        | Positive points:          |
        | length + classes +        |
        | variety + bonuses +       |
        | uniqueness                |
        +------------+--------------+
                     v
        +---------------------------+
        | Detect patterns:          |
        | common / leet / digits    |
        | only / repeats / sequence |
        | / keyboard walk / year    |
        +------------+--------------+
                     v
        +---------------------------+
        | Subtract penalties,       |
        | clamp 0-100, apply hard   |
        | overrides (<8 chars or    |
        | common -> at most Weak)   |
        +------------+--------------+
                     v
        +---------------------------+
        | Map score to level, build |
        | suggestions + explanation |
        +------------+--------------+
                     v
        +---------------------------+
        | Return PasswordReport     |
        +---------------------------+
```

### 4.6 Scoring model

| Component | Rule | Points |
|-----------|------|--------|
| Length | 2.5 × characters, capped at 30 | 0-30 |
| Uppercase | `[A-Z]` present | 10 |
| Lowercase | `[a-z]` present | 10 |
| Digit | `[0-9]` present | 10 |
| Special | `[^A-Za-z0-9]` present | 15 |
| Variety | 3 classes / 4 classes | 5 / 10 |
| Length bonus | ≥ 12 chars / ≥ 16 chars | 5 / 5 |
| Uniqueness | unique chars ÷ length × 5 | 0-5 |

| Penalty | Points |
|---------|--------|
| Exact common / leaked password | −45 |
| Common root with predictable padding | −20 |
| Repeated single character (`aaaaaa`) | −25 |
| Digits only | −15 |
| Keyboard walk (`qwerty`, `asdf`) | −12 |
| Sequential run (`abcd`, `1234`) | −10 |
| Fewer than 6 characters | −10 |
| Tripled character (`aaa`) | −8 |
| Embedded year (19xx / 20xx) | −5 |
| Contains whitespace | −3 |

| Level | Score band |
|-------|-----------|
| Weak | 0-39 |
| Medium | 40-59 |
| Strong | 60-79 |
| Very Strong | 80-100 |

Two **hard overrides** stop the score from contradicting common sense:

* fewer than 8 characters → score capped at 39 (never above Weak);
* a password judged common/leaked → score capped at 20 (always Weak).

### 4.7 Common-password detection

Three checks are applied, cheapest first:

1. **Exact match** against the lower-cased list (`qwerty`).
2. **Leetspeak-normalised match**: `0→o, 1→i, 3→e, 4→a, 5→s, 7→t, @→a, $→s`,
   so `P@ssw0rd` becomes `password` and is rejected.
3. **Root coverage**: a known root (e.g. `admin`) that accounts for at least 60%
   of the letters in the password makes it count as common, which catches
   `Admin@2024` - a single word plus a year, the first guess of any rule-based
   attacker.

### 4.8 Entropy estimate

For comparison with the qualitative score, the tool also reports

```
H = length × log2(pool_size)
```

where `pool_size` is the sum of the character sets actually used (26 upper +
26 lower + 10 digits + 33 symbols). For `Tr0ub4dor&3`: 11 × log2(95) ≈ 72.3
bits. Entropy is shown as a secondary metric because it assumes truly random
characters; the score is more realistic for human-chosen passwords.

### 4.9 User interface layout

```
+--------------------------------------------------------------+
| Password Strength Checker                                    |
| Cybersecurity mini project | live, explained feedback        |
+--------------------------------------------------------------+
| Enter password        [ ********** ]                 [Show]  |
| ---------------------------------------------------------    |
| Very Strong                                          87/100  |
| [==================== coloured meter ===================]    |
| Entropy 72.3 bits | 5/5 requirements met                     |
+--------------------------------------------------------------+
| Requirements            | Suggestions                        |
|  ✓ 8+ characters        |  • ...                             |
|  ✓ uppercase ...        |  • ...                             |
+--------------------------------------------------------------+
| Why? (detailed analysis)                                     |
|  Very Strong - 87/100                                        |
|  Score, length, classes, PASS/FAIL lines, penalties, verdict |
+--------------------------------------------------------------+
| [Clear] [Copy report]                                  [Exit]|
| Ready. Passwords are analysed locally and never stored.      |
+--------------------------------------------------------------+
```

Design choices: a light card layout with a 1-pixel border, one accent colour per
strength level (red / amber / green / teal), monospace font for the password
field, and `clam` ttk theme so custom colours are honoured on Windows.

---

## 5. Implementation

### 5.1 Regex-based rule evaluation

All patterns are compiled once at import time, which keeps each keystroke cheap:

```python
RE_UPPER = re.compile(r"[A-Z]")
RE_LOWER = re.compile(r"[a-z]")
RE_DIGIT = re.compile(r"[0-9]")
RE_SPECIAL = re.compile(r"[^A-Za-z0-9]")
RE_REPEAT = re.compile(r"(.)\1{2,}")        # aaa, 111
RE_SEQUENCE = re.compile(r"0123|1234|...|wxyz", re.IGNORECASE)
RE_KEYBOARD_WALK = re.compile(r"(qwerty|asdf|zxcv|qazwsx|1qaz)", re.IGNORECASE)
RE_DATE = re.compile(r"(19|20)\d{2}")
```

Each rule produces a `PasswordCriteria` object, so the GUI can render the
checklist generically instead of hard-coding five labels.

### 5.2 Scoring and hard overrides

```python
score  = min(len(password) * 2.5, 30)                 # length
score += sum(c.weight for c in criteria
             if c.passed and c.key != "length")       # classes only
score += 10 if classes_present == 4 else 5 if classes_present == 3 else 0
score += 5 if len(password) >= 12 else 0
score += 5 if len(password) >= 16 else 0
score += round(len(set(password)) / len(password) * 5, 1)

score -= sum(p.points for p in penalties)
score  = max(0, min(100, round(score)))

if len(password) < 8:  score = min(score, 39)   # never above Weak
if is_common:          score = min(score, 20)   # leaked -> Weak
```

Excluding the `length` criterion from the class sum prevents length from being
counted twice - a bug found by the unit tests during development.

### 5.3 Real-time feedback without lag

```python
def _on_password_changed(self, *_args):
    if self._debounce_job is not None:
        self.after_cancel(self._debounce_job)      # drop the pending refresh
    self._debounce_job = self.after(120, self._refresh)
```

Every keystroke cancels the previous timer and schedules a new one 120 ms later,
so fast typing produces one analysis instead of one per character.

### 5.4 Rendering a report

The view is a pure function of the report:

```python
self.meter.update_display(report.score, report.level, empty)
for criterion in report.criteria:
    row = self.criteria_rows[criterion.key]
    row.configure(text=("✓ " if criterion.passed else "✗ ") + criterion.label,
                  foreground=COLOUR_GOOD if criterion.passed else COLOUR_BAD)
```

The "Why?" panel colours `[PASS]` lines green and `[FAIL]` lines red using Text
tags, and the verdict line takes the level's accent colour.

### 5.5 Error handling

| Situation | Handling |
|-----------|----------|
| Empty entry / `None` | Score 0, "Start typing..." guidance, no exception |
| Non-string argument | `TypeError` raised for programmatic misuse, caught by tests |
| Very long paste (> 512 chars) | Truncated before analysis to protect the UI |
| Unexpected exception during analysis | Caught in `_refresh`, reported in the status bar |
| Window closed while a timer is pending | Pending `after()` job cancelled in `_on_close` |
| Tkinter not installed | `desktop.py` prints an actionable message and exits with code 1 |
| Clipboard copy with empty report | Silently ignored |

### 5.6 Test harness

`unittest` was chosen so the project has no external test dependency:

```bash
python -m unittest discover -s tests -t . -v
```

---

## 6. Testing

### 6.1 Strategy

| Level | Method | Coverage |
|-------|--------|----------|
| Unit | `unittest`, 19 tests | Rules, scoring, levels, penalties, advice, error handling |
| Integration | Python smoke script driving the GUI object | Widget updates, toggling, clear, copy |
| Manual / acceptance | Typing passwords into the running application | Meter colour, layout, real-time behaviour |

### 6.2 Automated test classes

| Class | Purpose | Tests |
|-------|---------|-------|
| `TestCommonPasswords` | The four required weak passwords, leetspeak, padded words, embedded roots | 4 |
| `TestScoring` | Length caps, level bands, bounds 0-100, all four levels reachable | 6 |
| `TestCriteriaAndFeedback` | Checklist completeness, suggestions, explanations, empty input, entropy | 6 |
| `TestErrorHandling` | Non-string input, 1500-character input truncation | 2 |

All 19 tests pass:

```
Ran 19 tests in 0.002s
OK
```

### 6.3 Sample test cases

Full table with inputs, expected output and observed output is in
**`TEST_CASES.md`**. Summary:

| # | Input | Expected level | Observed score | Observed level | Result |
|---|-------|----------------|----------------|----------------|--------|
| 1 | `123456` | Weak | 0 | Weak | Pass |
| 2 | `password` | Weak | 0 | Weak | Pass |
| 3 | `admin` | Weak | 0 | Weak | Pass |
| 4 | `qwerty` | Weak | 0 | Weak | Pass |
| 5 | `` (empty) | Weak, no error | 0 | Weak | Pass |
| 6 | `abc` | Weak | 12 | Weak | Pass |
| 7 | `abcdefgh` | Weak | 25 | Weak | Pass |
| 8 | `P@ssw0rd` | Weak (leet of `password`) | 20 | Weak | Pass |
| 9 | `Admin@2024` | Weak (common root + year) | 20 | Weak | Pass |
| 10 | `Btech2024` | Medium | 57 | Medium | Pass |
| 11 | `hello_there` | Medium | 56 | Medium | Pass |
| 12 | `Sunflower7` | Strong | 65 | Strong | Pass |
| 13 | `MyAdminPanel99!` | Strong, penalty applied | 74 | Strong | Pass |
| 14 | `Tr0ub4dor&3` | Very Strong | 87 | Very Strong | Pass |
| 15 | `Blue!Sky#42` | Very Strong | 88 | Very Strong | Pass |

---

## 7. Results

### 7.1 Behaviour on representative passwords

| Password | Score | Level | Rules met | Penalties | Entropy (bits) |
|----------|-------|-------|-----------|-----------|----------------|
| `123456` | 0 | Weak | 1/5 | 70 | 19.9 |
| `admin` | 0 | Weak | 1/5 | 55 | 23.5 |
| `qwerty123` | 0 | Weak | 3/5 | 57 | 46.5 |
| `aaaaaaaa` | 0 | Weak | 2/5 | 33 | 37.6 |
| `abcdefgh` | 25 | Weak | 2/5 | 10 | 37.6 |
| `P@ssw0rd` | 20 | Weak | 5/5 | 45 | 52.6 |
| `Admin@2024` | 20 | Weak | 5/5 | 50 | 65.7 |
| `Btech2024` | 57 | Medium | 4/5 | 5 | 53.6 |
| `hello_there` | 56 | Medium | 3/5 | 0 | 64.7 |
| `Sunflower7` | 65 | Strong | 4/5 | 0 | 59.5 |
| `MyAdminPanel99!` | 74 | Strong | 5/5 | 20 | 98.5 |
| `correct horse battery staple` | 64 | Strong | 3/5 | 3 | 164.7 |
| `Tr0ub4dor&3` | 87 | Very Strong | 5/5 | 0 | 72.3 |
| `Blue!Sky#42` | 88 | Very Strong | 5/5 | 0 | 72.3 |

### 7.2 Observations

1. **Compliance is not the same as strength.** `P@ssw0rd` satisfies all five
   rules yet scores 20/100, because it is a leetspeak form of the single most
   common password. A naive checker that counts character classes would have
   labelled it *Very Strong* - a genuinely dangerous false positive.
2. **Adding a symbol does not fix a dictionary word.** `Admin@2024` also meets
   all five rules, but the root-coverage check recognises `admin` and the year
   detection recognises `2024`; the password is capped at Weak.
3. **Length dominates weak patterns.** The 28-character passphrase
   `correct horse battery staple` reaches Strong despite having no uppercase
   letter, digit or symbol, confirming that length is the highest-leverage
   property (a NIST-consistent result).
4. **Small, explainable deductions work.** `MyAdminPanel99!` keeps most of its
   points (74/100) because the common word is internal and the password is long;
   it loses 20 points and is told exactly why.
5. **Hard overrides matter.** `MyCat99` scores 39 solely because it is shorter
   than eight characters, which matches most real-world password policies.
6. **The GUI stays responsive.** Debouncing keeps the analysis at one run per
   120 ms during fast typing; the analyser itself takes well under a millisecond
   per password.

### 7.3 Discussion of limitations

* The weak-password list is a curated sample (85 passwords plus 17 root
  words), not the full Have-I-Been-Pwned corpus.
* Word recognition is not dictionary-based; `Sunflower7` is treated as a random
  string, although it is a dictionary word with a digit.
* Entropy assumes random characters and therefore overestimates human-chosen
  passwords, which is why the rule-based score, not entropy, drives the level.
* Strength is evaluated locally; a password that passes may still be present in
  a breach dump that this tool does not know about.

---

## 8. Conclusion

The project delivers a complete, working, explainable password strength checker
in Python. All twelve stated objectives are met: a Tkinter GUI with secure
masked input, five regex-validated criteria, four strength levels, a score out of
100, real-time feedback, a coloured meter, detection of common and leetspeak
passwords, pattern penalties, detailed reasoning, error handling, a modular
object-oriented codebase and automated tests.

The most instructive result is that **structural compliance alone is
insufficient**. Passwords such as `P@ssw0rd` and `Admin@2024` pass every
character-class rule yet remain trivially guessable, which the scoring model
correctly reports as Weak. Separating the analysis engine from the GUI proved
valuable in practice: it made the 19 unit tests possible, caught a double-counting
bug in the length score, and provides a component that can be reused by a future
web interface without modification.

From a cybersecurity standpoint the project reproduces, in miniature, the design
decisions made by real password-policy systems: measurable rules, weighted
scoring, blacklists, pattern detection, and - most importantly - feedback that
teaches the user instead of merely rejecting them.

---

## 9. Future Scope

1. **Breach-aware checking** - integrate the Have I Been Pwned k-anonymity API
   so the password's SHA-1 prefix is queried without ever sending the full
   password.
2. **Probabilistic strength estimation** - integrate `zxcvbn` to replace the
   dictionary heuristics with real match pattern detection and crack-time
   estimates.
3. **Passphrase generation** - offer Diceware/EFF-wordlist suggestions and a
   configurable random generator.
4. **Policy profiles** - presets for NIST SP 800-63B, PCI-DSS, or a college ERP
   so the same engine can enforce different rules.
5. **Web deployment** - expose `PasswordAnalyzer` through Flask/FastAPI with an
   HTML/CSS meter, reusing the model unchanged.
6. **Reporting** - export the analysis as PDF and keep an audit log of policy
   decisions (never the passwords themselves).
7. **Accessibility and i18n** - high-contrast theme, screen-reader labels, and
   translated feedback.
8. **Distribution** - package as a standalone executable with PyInstaller for
   offline demonstrations during the viva.
9. **Hash demonstration module** - show SHA-256 hashing with a salt to
   illustrate how applications should store passwords.
10. **Offline breach dataset** - ship a compressed top-100 000 list and use a
    Bloom filter for fast membership testing.

---

## Appendix A - How to run

```bash
cd Desktop/hari
python desktop.py                         # start the GUI
python -m unittest discover -s tests -t . -v   # run the 19 tests
```

## Appendix B - File inventory

| File | Lines (approx.) | Purpose |
|------|-----------------|---------|
| `desktop.py` | 44 | Entry point and environment check |
| `password_checker/__init__.py` | 22 | Public API and version |
| `password_checker/common_passwords.py` | 167 | Data: weak list, roots, leet table |
| `password_checker/strength.py` | 580 | Scoring engine |
| `password_checker/gui.py` | 486 | Tkinter interface |
| `tests/test_strength.py` | 166 | Unit tests |
| `scripts/make_screenshots.py` | 113 | Screenshot utility |
