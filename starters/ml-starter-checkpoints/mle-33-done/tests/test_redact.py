"""The redaction catches what has a shape and leaves the lessons' own numbers alone."""

import pytest

from ml_starter.redact import redact

CAUGHT = [
    ("Write to ana@example.org about LEFT JOIN", "Write to [email] about LEFT JOIN"),
    ("my number is +84 912 345 678, where is CTEs taught?", "my number is [phone], where is CTEs taught?"),
    ("call (415) 555-0132 or 415.555.0199", "call [phone] or [phone]"),
    ("My phone is +84 912 345 678. Which lesson teaches CTEs?", "My phone is [phone]. Which lesson teaches CTEs?"),  # a full stop after the number is not part of it
    ("card 4111 1111 1111 1111 was charged", "card [card] was charged"),
    ("my key is hf_abcdefghijklmnopqrstuvwxyz0123 for the course", "my key is [key] for the course"),
]
LEFT_ALONE = [
    "Where is the LEFT JOIN taught, and what must I know first?",
    "Which lesson teaches the 2026 budget forecast?",  # a year
    "Is there a lesson on the 80/20 rule in 12 steps?",
    "Which lesson covers sales of 1,250,000 rows?",  # a number with commas
    "What is taught in lesson 31 and lesson 33?",
]


@pytest.mark.parametrize("text, expected", CAUGHT)
def test_what_has_a_shape_is_replaced(text, expected):
    assert redact(text) == expected


@pytest.mark.parametrize("text", LEFT_ALONE)
def test_questions_about_lessons_are_unchanged(text):
    assert redact(text) == text


def test_a_name_has_no_shape_and_stays():
    assert redact("my manager Dana earns a lot, which lesson teaches pay bands?") == "my manager Dana earns a lot, which lesson teaches pay bands?"
