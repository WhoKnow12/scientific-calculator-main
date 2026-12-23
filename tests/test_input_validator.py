"""Tests for core/input_validator.py (Member 1): the first text check before parsing."""
import pytest

from core.exceptions import InvalidInputError
from core.input_validator import MAX_LENGTH, validate_expression


def test_returns_text_without_outer_spaces():
    assert validate_expression("  2+3 ") == "2+3"


def test_allows_a_missing_closing_bracket():
    assert validate_expression("sin(30") == "sin(30"


@pytest.mark.parametrize("text, message", [
    ("", "empty"),
    ("   ", "empty"),
    ("1" * (MAX_LENGTH + 1), "too long"),
    ("2@3", "unexpected character '@'"),
    ("2#", "unexpected character '#'"),
    ("(1))", "no matching"),
    (")(", "no matching"),
])
def test_rejects(text, message):
    with pytest.raises(InvalidInputError, match=message):
        validate_expression(text)


def test_accepts_every_calculator_symbol():
    assert validate_expression("2×3÷4−1+√(9)²³^2ˣ√8 π e sin⁻¹(1)")
