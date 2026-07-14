"""
app.py — the sample application the orchestrator tests end-to-end.

A password validator with a requirement:
    "Passwords must be at least 8 characters, contain a digit, and contain an
     uppercase letter."

It contains ONE subtle, realistic bug — an off-by-one on the length check
(`> 8` instead of `>= 8`) — so a password of exactly 8 characters is wrongly
rejected. The orchestrator's boundary check is designed to catch exactly this.
"""


def validate_password(password: str):
    """Return (is_valid, errors)."""
    errors = []
    if len(password) > 8:            # BUG: should be >= 8 (min length is 8)
        pass
    else:
        errors.append("Password must be at least 8 characters.")
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain a digit.")
    if not any(c.isupper() for c in password):
        errors.append("Password must contain an uppercase letter.")
    return (len(errors) == 0, errors)
