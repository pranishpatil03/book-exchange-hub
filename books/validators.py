import re

from django.core.exceptions import ValidationError


def normalize_isbn(value):
    """'978-0-13-468599-1' -> '9780134685991' (upper-case X for ISBN-10)."""
    return re.sub(r"[\s-]", "", value or "").upper()


def validate_isbn(value):
    """Validate ISBN-10 and ISBN-13 formats *and* their check digits."""
    s = normalize_isbn(value)
    if re.fullmatch(r"\d{9}[\dX]", s):
        total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(s))
        valid = total % 11 == 0
    elif re.fullmatch(r"\d{13}", s):
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(s))
        valid = total % 10 == 0
    else:
        raise ValidationError("Enter a 10 or 13 digit ISBN (hyphens are fine).", code="isbn_format")
    if not valid:
        raise ValidationError("This ISBN's check digit is wrong. Re-check the number on the back cover.", code="isbn_checksum")
