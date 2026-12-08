"""PII redaction applied to prompt/response text before storage."""

import re

# order matters: iban before card/phone (a spaced IBAN tail looks like a card)
PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "iban": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,6}(?: ?[A-Z0-9]{1,4})\b"),
    "card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "phone": re.compile(r"\b\+?\d[\d .()-]{7,}\d\b"),
}


def redact(text: str, kinds: tuple = ("email", "iban", "card", "phone")) -> str:
    out = text
    for kind in kinds:
        out = PATTERNS[kind].sub(f"[{kind.upper()}-REDACTED]", out)
    return out
