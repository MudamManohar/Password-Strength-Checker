"""
common_passwords.py
===================
Static data used to flag passwords that are widely known / already leaked.

Keeping this list in its own module means the dataset can be extended (or
swapped for a file-backed list) without touching the scoring logic.

Note: A real product would pull the full Have-I-Been-Pwned list (~600 MB).
For a mini project a curated top-N sample is enough to demonstrate the idea.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Weak passwords that must ALWAYS be rejected, regardless of how they score.
# These are the classic first guesses of every credential-stuffing script.
# ---------------------------------------------------------------------------
WEAK_PASSWORDS: frozenset[str] = frozenset(
    {
        # --- explicitly required by the project brief ---
        "123456",
        "password",
        "admin",
        "qwerty",
        # --- numeric sequences ---
        "12345678",
        "123456789",
        "1234567890",
        "111111",
        "000000",
        "123123",
        "121212",
        "654321",
        "12345",
        "1234567",
        "666666",
        "112233",
        "1q2w3e4r",
        # --- English dictionary words ---
        "password1",
        "password123",
        "passw0rd",
        "p@ssw0rd",
        "letmein",
        "welcome",
        "welcome1",
        "monkey",
        "dragon",
        "football",
        "baseball",
        "superman",
        "batman",
        "iloveyou",
        "sunshine",
        "princess",
        "shadow",
        "master",
        "hello",
        "hello123",
        "freedom",
        "whatever",
        "trustno1",
        "starwars",
        "computer",
        "internet",
        "samsung",
        "google",
        "facebook",
        "instagram",
        "linkedin",
        "twitter",
        # --- admin / infrastructure defaults ---
        "administrator",
        "root",
        "toor",
        "guest",
        "test",
        "test123",
        "demo",
        "default",
        "changeme",
        "secret",
        "login",
        "user",
        "system",
        "manager",
        "operator",
        "mysql",
        "oracle",
        "postgres",
        "cisco",
        "ubnt",
        # --- keyboard walks ---
        "qwertyuiop",
        "qwerty123",
        "asdfgh",
        "asdfghjkl",
        "zxcvbn",
        "zxcvbnm",
        "1qaz2wsx",
        "qazwsx",
        # --- Indian-context favourites (common in local datasets) ---
        "india123",
        "krishna",
        "ganesh",
        "shiva",
        "cricket",
        "sachin",
        "virat",
        "bollywood",
    }
)

# ---------------------------------------------------------------------------
# Short "root" words. If one of these appears anywhere inside the password we
# deduct points even when the password is not an exact match (e.g. "Admin@2024"
# is still trivially guessable because of the predictable "admin" core).
# ---------------------------------------------------------------------------
COMMON_ROOTS: tuple[str, ...] = (
    "password",
    "passw0rd",
    "admin",
    "qwerty",
    "welcome",
    "letmein",
    "iloveyou",
    "monkey",
    "dragon",
    "master",
    "shadow",
    "secret",
    "login",
    "root",
    "guest",
    "test",
    "user",
)

# ---------------------------------------------------------------------------
# Leetspeak translation table.
# Attackers try these substitutions first, so we normalise the input before
# matching it against WEAK_PASSWORDS ("P@ssw0rd!" -> "password").
# ---------------------------------------------------------------------------
LEET_TRANSLATION: dict[str, str] = {
    "0": "o",
    "1": "i",
    "3": "e",
    "4": "a",
    "5": "s",
    "7": "t",
    "@": "a",
    "$": "s",
    "!": "i",
    "|": "l",
}


def normalise(text: str) -> str:
    """Lower-case *text* and fold common leetspeak substitutions.

    >>> normalise("P@ssw0rd!")
    'passwordi'
    """
    lowered = text.lower()
    # str.translate is faster and safer than a chain of .replace() calls.
    return lowered.translate(str.maketrans(LEET_TRANSLATION))
