"""Tests for core/exceptions.py (Member 5): every project error is a CalculatorError."""
import pytest

from core.exceptions import CalculatorError, InvalidInputError, MathDomainError, NoUniqueSolutionError


@pytest.mark.parametrize("error", [InvalidInputError, MathDomainError, NoUniqueSolutionError])
def test_all_errors_share_one_base(error):
    assert issubclass(error, CalculatorError)
    with pytest.raises(CalculatorError):
        raise error("x")


def test_base_is_a_normal_exception():
    assert issubclass(CalculatorError, Exception)
