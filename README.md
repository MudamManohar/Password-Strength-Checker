# Password Strength Checker

A **cybersecurity mini project** built with Python and Tkinter that analyses a
password in real time, scores it out of 100, and explains *why* it is weak or
strong.

![Very Strong example](screenshots/very_strong.png)

---

## Project Overview

Weak passwords are the most common cause of account compromise. This project
demonstrates, in a single desktop tool, how a password policy can be enforced
*and* explained to the user:

* the password is typed into a masked entry box (nothing is stored or sent);
* five mandatory rules are checked with regular expressions;
* a numeric score (0-100) and a strength label (Weak / Medium / Strong / Very
  Strong) are shown on a coloured meter;
* known leaked passwords (`123456`, `password`, `admin`, `qwerty`, ...) are
  rejected outright, including common leetspeak variants such as `P@ssw0rd`;
* every deduction comes with a plain-English explanation and a concrete
  suggestion for improvement.

The analysis engine is completely independent of the GUI, so it can be unit
tested without a display and reused in a web backend later.

---

## Features

| # | Feature |
|---|---------|
| 1 | Tkinter GUI with a clean, card-based layout |
| 2 | Secure password entry (masked by default, Show/Hide toggle) |
| 3 | Checks: minimum length 8, uppercase, lowercase, digit, special character |
| 4 | Four strength levels: Weak, Medium, Strong, Very Strong |
| 5 | Numeric score out of 100 |
| 6 | Real-time feedback while typing (debounced, no lag) |
| 7 | Coloured strength meter that changes colour with the level |
| 8 | Detection of common passwords (`123456`, `password`, `admin`, `qwerty`, ...) |
| 9 | Detection of leetspeak variants and padded words (`P@ssw0rd`, `Admin@2024`) |
| 10 | Pattern penalties: sequences, keyboard walks, repeats, years, digits-only |
| 11 | Detailed "Why?" panel explaining every pass and fail |
| 12 | Ordered improvement suggestions |
| 13 | Estimated entropy (bits) alongside the score |
| 14 | `Copy report` button to paste the analysis into a project report |
| 15 | Error handling for empty input, non-string input and very long input |

### Scoring model (100 points)

| Component | Points |
|-----------|--------|
| Length (2.5 per character, capped) | 0-30 |
| Uppercase letter | 10 |
| Lowercase letter | 10 |
| Digit | 10 |
| Special character | 15 |
| Character-class variety (3 / 4 classes) | 5 / 10 |
| Length bonus (12+ / 16+ characters) | 5 / 5 |
| Character uniqueness | 0-5 |
| **Penalties** | **-3 to -70** |

Thresholds: `0-39` Weak, `40-59` Medium, `60-79` Strong, `80-100` Very Strong.
Hard rules keep the advice honest: shorter than 8 characters can never exceed
Weak, and a known/common password is always capped at Weak.

---

## Technologies Used

| Technology | Purpose |
|------------|---------|
| Python 3.10+ | Core language (works on 3.9 and above) |
| Tkinter / ttk | Desktop GUI, widgets and theming |
| `re` (regular expressions) | Rule matching for character classes and patterns |
| `dataclasses` / `enum` | Immutable report objects and strength levels |
| `math` | Entropy estimation |
| `unittest` | Automated testing of the analyser |
| Flask *(optional)* | Browser front-end (`webapp.py`) that reuses the same engine |
| HTML / CSS / JavaScript *(optional)* | Web interface in `templates/` and `static/` |
| Pillow *(optional)* | Only used by `scripts/make_screenshots.py` |

No third-party runtime dependency is required - Tkinter ships with the standard
python.org installer.

---

## Installation Steps

### 1. Check Python and Tkinter

```bash
python --version
python -c "import tkinter; print('Tkinter OK', tkinter.TkVersion)"
```

If Tkinter is missing (Linux only), install it:

```bash
sudo apt install python3-tk        # Debian / Ubuntu
```

### 2. Get the project

```bash
cd Desktop/hari
```

### 3. Run the application

```bash
python main.py
```

No `pip install` step is needed. On Windows you can also double-click
`main.py`, or run it from any IDE (VS Code, PyCharm, IDLE).

### 4. Run the tests

```bash
python -m unittest discover -s tests -t . -v
```

### 5. (Optional) Run the browser version

```bash
pip install flask
python webapp.py
```

Then open <http://127.0.0.1:5000>. It uses the same scoring engine and the same
weak-password list as the desktop application.

### 6. (Optional) Regenerate the screenshots

```bash
pip install pillow
python scripts/make_screenshots.py
```

---

## Screenshots

**Weak password (`123456`)** - instant rejection of a leaked password, with the
reason spelled out:

![Weak password](screenshots/weak.png)

**Medium password (`Btech2024`)** - mixed classes but a predictable year:

![Medium password](screenshots/medium.png)

**Strong password (`Sunflower7`)** - one requirement still missing:

![Strong password](screenshots/strong.png)

**Very strong password (`Tr0ub4dor&3`)** - all five requirements met:

![Very strong password](screenshots/very_strong.png)

**Empty state** - the rules are shown before typing starts:

![Empty state](screenshots/empty.png)

**Browser version** (`python webapp.py` → <http://127.0.0.1:5000>):

![Web interface](screenshots/web_ui.png)

---

## Project Structure

```
hari/
│
├── main.py                          # entry point: python main.py (desktop GUI)
├── webapp.py                        # optional browser version: python webapp.py
├── README.md                        # this file
├── REPORT.md                        # complete project report
├── TEST_CASES.md                    # sample test cases and outputs
├── requirements.txt                 # dependencies (standard library only)
│
├── password_checker/                # application package
│   ├── __init__.py                  # public API
│   ├── common_passwords.py          # weak-password dataset + leet helper
│   ├── strength.py                  # PasswordAnalyzer (scoring engine)
│   └── gui.py                       # PasswordStrengthApp (Tkinter view)
│
├── templates/
│   └── index.html                   # web page (Flask template)
├── static/
│   ├── style.css                    # web styling (same palette as the GUI)
│   └── app.js                       # live analysis via fetch()
│
├── tests/
│   ├── __init__.py
│   └── test_strength.py             # 19 unit tests
│
├── scripts/
│   └── make_screenshots.py          # optional screenshot utility
│
└── screenshots/                     # images used in this README
```

### Module responsibilities

| Module | Responsibility |
|--------|----------------|
| `common_passwords.py` | Data only: the weak-password list, common roots, leetspeak table |
| `strength.py` | All rules, scoring, level mapping, suggestions and explanations |
| `gui.py` | Widgets, real-time input handling and rendering of a report |
| `main.py` | Environment checks and application start-up |

### Design notes

* **OOP separation** - `PasswordAnalyzer` (model) is independent from
  `PasswordStrengthApp` (view); `PasswordReport` / `PasswordCriteria` are frozen
  dataclasses, so a report cannot be mutated after analysis.
* **Regex-driven rules** - every pattern (`[A-Z]`, `(.)\1{2,}`, sequences,
  years) is a compiled `re` object created once at import time.
* **Debounced live updates** - a 120 ms `after()` timer keeps typing smooth
  instead of analysing on every keystroke.
* **No data leaves the machine** - the password is never written to disk, logged
  or sent over a network.

---

## Future Enhancements

* Use the full **Have I Been Pwned** k-anonymity API to check real breach data.
* Integrate **zxcvbn** for dictionary and l33t-aware strength estimation.
* Generate a **memorable passphrase** suggestion (Diceware word lists).
* Add a **password generator** with a configurable length and symbol set.
* Export the report as **PDF** for project documentation.
* Add **multi-language support** for the feedback messages.
* Provide a **web version** (Flask/FastAPI + HTML/CSS) reusing `strength.py`.
* Store a **SHA-256 hash** to demonstrate that only hashes should be persisted.
* Add a **password policy profile** mode (NIST, PCI-DSS, college portal).
* Package as a **standalone .exe** with PyInstaller for offline demos.

---

## Author

**Name:** ______________________  
**Course:** B.Tech / BCA - Cybersecurity  
**Academic year:** 2026-27

## License

Released for academic use.
