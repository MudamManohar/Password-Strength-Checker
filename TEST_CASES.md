# Sample Test Cases and Expected Outputs

All numeric results below were produced by the shipped code
(`password_checker.strength.PasswordAnalyzer`) and are asserted by
`tests/test_strength.py` where applicable.

Legend for **Rules met**: number of the five mandatory checks passed
(length, uppercase, lowercase, digit, special).

---

## 1. Common / leaked passwords (must always be Weak)

| ID | Input | Expected output | Actual score | Actual level | Rules met | Status |
|----|-------|-----------------|--------------|--------------|-----------|--------|
| TC-01 | `123456` | Weak, flagged common | 0 | Weak | 1/5 | Pass |
| TC-02 | `password` | Weak, flagged common | 0 | Weak | 2/5 | Pass |
| TC-03 | `admin` | Weak, flagged common | 0 | Weak | 1/5 | Pass |
| TC-04 | `qwerty` | Weak, flagged common | 0 | Weak | 1/5 | Pass |
| TC-05 | `P@ssw0rd` | Weak (leetspeak of `password`) | 20 | Weak | 5/5 | Pass |
| TC-06 | `Admin@2024` | Weak (common root + year) | 20 | Weak | 5/5 | Pass |
| TC-07 | `qwerty123` | Weak (keyboard walk + digits) | 0 | Weak | 3/5 | Pass |

**Comment for TC-05 / TC-06:** both pass all five character-class rules, yet are
still scored Weak. This is the core anti-pattern the project is designed to
catch: adding `1`, `!` or a year to a dictionary word does not make it strong.

---

## 2. Length and rule failures

| ID | Input | Expected output | Actual score | Actual level | Rules met | Status |
|----|-------|-----------------|--------------|--------------|-----------|--------|
| TC-08 | *(empty string)* | No error, Weak, guidance shown | 0 | Weak | 0/5 | Pass |
| TC-09 | `a1` | Weak (too short) | 20 | Weak | 2/5 | Pass |
| TC-10 | `abc` | Weak (too short) | 12 | Weak | 1/5 | Pass |
| TC-11 | `abcdefgh` | Weak (lowercase only, sequence) | 25 | Weak | 2/5 | Pass |
| TC-12 | `aaaaaaaa` | Weak (repetition penalty) | 0 | Weak | 2/5 | Pass |
| TC-13 | `MyCat99` | Weak (7 chars, capped at 39) | 39 | Weak | 3/5 | Pass |

Expected UI feedback for TC-11: suggestions include
"Add at least one uppercase letter (A-Z).", "Add at least one number (0-9)."
and "Add a special character such as ! @ # $ % & *."

---

## 3. Medium band (40-59)

| ID | Input | Expected output | Actual score | Actual level | Rules met | Status |
|----|-------|-----------------|--------------|--------------|-----------|--------|
| TC-14 | `Btech2024` | Medium (year penalty, no special char) | 57 | Medium | 4/5 | Pass |
| TC-15 | `hello_there` | Medium (no uppercase, no digit) | 56 | Medium | 3/5 | Pass |

---

## 4. Strong band (60-79)

| ID | Input | Expected output | Actual score | Actual level | Rules met | Status |
|----|-------|-----------------|--------------|--------------|-----------|--------|
| TC-16 | `Sunflower7` | Strong (no special character) | 65 | Strong | 4/5 | Pass |
| TC-17 | `MyAdminPanel99!` | Strong, −20 for embedded root `admin` | 74 | Strong | 5/5 | Pass |
| TC-18 | `correct horse battery staple` | Strong (long passphrase, no classes) | 64 | Strong | 3/5 | Pass |

---

## 5. Very Strong band (80-100)

| ID | Input | Expected output | Actual score | Actual level | Rules met | Status |
|----|-------|-----------------|--------------|--------------|-----------|--------|
| TC-19 | `Tr0ub4dor&3` | Very Strong, all rules met | 87 | Very Strong | 5/5 | Pass |
| TC-20 | `Blue!Sky#42` | Very Strong, no penalties | 88 | Very Strong | 5/5 | Pass |

---

## 6. Error handling and edge cases

| ID | Scenario | Expected behaviour | Observed | Status |
|----|----------|--------------------|----------|--------|
| TC-21 | `analyse(None)` | Treated as empty, no exception | Score 0, Weak, guidance suggestion | Pass |
| TC-22 | `analyse(12345)` | `TypeError` for programmatic misuse | `TypeError` raised | Pass |
| TC-23 | 1500-character password | Truncated, no freeze | Length reported as 512 | Pass |
| TC-24 | Tkinter not installed | Friendly message, exit code 1 | Message printed to stderr | Pass |
| TC-25 | Window closed during debounce | Pending `after()` cancelled | No TclError on exit | Pass |

---

## 7. GUI acceptance tests (manual)

| ID | Action | Expected result | Status |
|----|--------|-----------------|--------|
| TC-26 | Type `123456` | Meter turns red, 0/100, level "Weak", 5 checklist rows update | Pass |
| TC-27 | Type `Tr0ub4dor&3` | Meter turns teal, 87/100, level "Very Strong", all rows ✓ | Pass |
| TC-28 | Press **Show** | Password becomes readable, button text changes to **Hide** | Pass |
| TC-29 | Press **Hide** | Password is masked with `•` again | Pass |
| TC-30 | Type quickly | Feedback updates smoothly (120 ms debounce, no lag) | Pass |
| TC-31 | Press **Clear** | Field empties, meter resets to 0/100, "Waiting for input..." | Pass |
| TC-32 | Press **Copy report** | Full analysis text is placed on the clipboard | Pass |
| TC-33 | Press **Exit** | Window closes without an error dialog | Pass |
| TC-34 | Resize window to minimum | All panels remain visible and readable | Pass |

---

## 8. How to reproduce

```bash
cd Desktop/hari

# Interactive: type each password from the tables and compare
python main/webapp.py

# Automated: the same logic is verified by the unit tests
python -m unittest discover -s tests -t . -v
```

Expected console output of the test run:

```
...................................................
----------------------------------------------------------------------
Ran 19 tests in 0.002s

OK
```
