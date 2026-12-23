"""Tests for core/expression_parser.py (Member 3): tokens, grammar, names and functions of x."""
import math

import pytest

from core.calculator_engine import AngleMode, CalculatorEngine
from core.exceptions import InvalidInputError, MathDomainError
from core.expression_parser import ExpressionParser


@pytest.fixture
def parser():
    # The parser needs an engine for the maths; radians keep the trig checks simple.
    engine = CalculatorEngine()
    engine.angle_mode = AngleMode.RADIANS
    return ExpressionParser(engine)


# ------------------------------------------------------------------ tokenizer
def test_tokenize_converts_display_symbols():
    assert ExpressionParser._tokenize("2×sin(30)+(4−1)²", 0.0) == [
        ("num", 2.0), ("op", "*"), ("func", "sin"), ("lpar", "("), ("num", 30.0), ("rpar", ")"),
        ("op", "+"), ("lpar", "("), ("num", 4.0), ("op", "-"), ("num", 1.0), ("rpar", ")"),
        ("post", 2),
    ]


def test_tokenize_replaces_constants_and_ans_with_values():
    assert ExpressionParser._tokenize("π+Ans", 7.0) == [("const", math.pi), ("op", "+"), ("const", 7.0)]


def test_glued_letters_are_split_in_functions():
    tokens = ExpressionParser._tokenize("2xsin(x)", 0.0, "x")
    assert tokens == [("num", 2.0), ("var", None), ("func", "sin"), ("lpar", "("),
                      ("var", None), ("rpar", ")")]


def test_glued_letters_are_not_split_outside_functions():
    with pytest.raises(InvalidInputError, match="unknown name"):
        ExpressionParser._tokenize("pie", 0.0)


# -------------------------------------------------------------------- grammar
@pytest.mark.parametrize("text, expected", [
    ("2+3*4", 14), ("(2+3)*4", 20), ("2*3^2", 18), ("-3²", -9), ("--5", 5), ("+5", 5),
    ("2π", 2 * math.pi), ("3(1+1)(2)", 12), ("2^3^2", 512), ("8/2/2", 2),
    ("SIN(π/2)", 1), ("sqrt(9)", 3), ("asin(1)", math.pi / 2),
])
def test_evaluate(parser, text, expected):
    assert parser.evaluate(text) == pytest.approx(expected)


def test_missing_closing_brackets_are_closed_at_the_end(parser):
    assert parser.evaluate("2*(3+(1") == 8


def test_stray_closing_bracket(parser):
    with pytest.raises(InvalidInputError, match="no matching"):
        parser.evaluate("(1))")


def test_incomplete_expression(parser):
    with pytest.raises(InvalidInputError, match="incomplete"):
        parser.evaluate("2*")


def test_deep_nesting_is_reported_not_crashed(parser):
    # Thousands of brackets would overflow Python's call stack.
    with pytest.raises(InvalidInputError, match="too complex"):
        parser.evaluate("(" * 3000 + "1")


@pytest.mark.xfail(reason="Known limitation: after ˣ√ the radicand cannot start with a sign; "
                          "write 3ˣ√(−8) instead.", strict=True)
def test_root_of_signed_number_without_brackets(parser):
    assert parser.evaluate("3ˣ√−8") == -2


# ------------------------------------------------------------- function_of()
def test_function_of_evaluates_many_points(parser):
    f = parser.function_of("x^2 - 2x + 1")
    assert [f(0), f(1), f(3)] == [1, 0, 4]


def test_function_of_syntax_error_is_immediate(parser):
    with pytest.raises(InvalidInputError):
        parser.function_of("x +* 2")


def test_function_of_maths_error_only_at_bad_points(parser):
    f = parser.function_of("ln(x)")      # no error yet: ln(x) is valid syntax
    assert f(math.e) == pytest.approx(1)
    with pytest.raises(MathDomainError):
        f(-1)


def test_functions_used():
    assert ExpressionParser.functions_used("sin(2x) + log(x) + √x") == {"sin", "log10", "sqrt"}
    assert ExpressionParser.functions_used("x^2") == set()
