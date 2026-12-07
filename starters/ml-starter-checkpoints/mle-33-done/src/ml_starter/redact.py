"""Take personal data out of a question before it reaches the model, the trace or the log.

    >>> redact("I am ana@example.org, call 0912 345 678")
    'I am [email], call [phone]'

Four patterns, applied in this order: an email address, a key or token that starts with a well-known prefix, a run of 13 to 19 digits (a card number), and a phone
number (an optional plus, then 8 to 15 digits that may be split by spaces, dots, hyphens or brackets). Regular expressions catch what has a shape. They do not
catch a name, a home address or a sentence that says "my manager Dana earns 90,000": a name has no shape. The memo of the capstone lists that as a risk that stays.
"""

import re

PATTERNS = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("key", re.compile(r"\b(?:sk-|hf_|ghp_|AKIA)[A-Za-z0-9_-]{16,}")),
    ("card", re.compile(r"\b\d(?:[ -]?\d){12,18}\b")),
    ("phone", re.compile(r"(?<![\w.])\+?\(?\d(?:[\s.()-]{0,2}\d){7,14}(?!\w|\.\d)")),
]


def redact(text):
    """The text with each match replaced by its kind in square brackets."""
    for kind, pattern in PATTERNS:
        text = pattern.sub(f"[{kind}]", text)
    return text
