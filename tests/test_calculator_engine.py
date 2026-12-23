"""Tests for core/calculator_engine.py (Member 1): operations, angle modes, Ans and formatting."""
import math

import pytest

from core.calculator_engine import AngleMode, CalculatorEngine
from core.exceptions import InvalidInputError, MathDomainError


@pytest.fixture
def engine():
    # A new engine for every test, so Ans and the angle mode never leak between tests.
    return CalculatorEngine()


# ------------------------------------------------------------------ evaluate()
@pytest.mark.parametrize("expression, expected", [
    ("2+3×4", 14),            # × before +
    ("10-3-2", 5),            # left to right
    ("2^3^2", 512),           # ^ is right-associative
    ("-2^2", -4),             # unary minus is below ^
    ("(-2)^2", 4),
    ("2(3+4)", 14),           # implicit multiplication
    ("2^-1", 0.5),            # signed exponent
    ("(4−1)²", 9),            # display symbols and superscripts
    ("2³", 8),
    ("12÷4", 3),
    ("√(16)", 4),
    ("√16", 4),               # function without brackets
    ("3ˣ√(8)", 2),
    ("3ˣ√(−8)", -2),          # odd root of a negative number
    ("log(1000)", 3),
    ("ln(e)", 1),
    ("e^0", 1),
    ("10^(2", 100),           # a missing ')' at the end is closed automatically
])
def test_evaluate(engine, expression, expected):
    assert engine.evaluate(expression) == pytest.approx(expected)


def test_floating_point_noise_is_cleaned(engine):
    # Plain Python gives 0.30000000000000004 and 3.9999999999999996.
    assert engine.evaluate("0.1+0.2") == 0.3
    assert engine.evaluate("64^(1/3)") == 4.0


@pytest.mark.parametrize("expression", [
    "1/0", "√(−4)", "2ˣ√(−8)", "0ˣ√(8)", "(−2)ˣ√(0)", "0^-1", "(−8)^0.5",
    "10^400", "e^1000", "ln(0)", "log(−1)", "sin⁻¹(2)", "cos⁻¹(−1.5)", "tan(90)", "tan(270)",
])
def test_math_errors(engine, expression):
    with pytest.raises(MathDomainError):
        engine.evaluate(expression)


@pytest.mark.parametrize("expression", ["", "   ", "5+", "(2))", "2@3", "foo(2)", "1.2.3", "*5"])
def test_syntax_errors(engine, expression):
    with pytest.raises(InvalidInputError):
        engine.evaluate(expression)


# ------------------------------------------------------------- trigonometry
def test_starts_in_degrees(engine):
    assert engine.angle_mode is AngleMode.DEGREES


@pytest.mark.parametrize("expression, expected", [
    ("sin(30)", 0.5), ("cos(60)", 0.5), ("tan(45)", 1), ("sin(180)", 0), ("cos(90)", 0),
    ("sin⁻¹(1)", 90), ("cos⁻¹(0)", 90), ("tan⁻¹(1)", 45),
])
def test_trig_in_degrees(engine, expression, expected):
    assert engine.evaluate(expression) == pytest.approx(expected)


@pytest.mark.parametrize("expression, expected", [
    ("sin(π/2)", 1), ("cos(π)", -1), ("tan(π/4)", 1), ("sin(π)", 0), ("sin⁻¹(1)", math.pi / 2),
])
def test_trig_in_radians(engine, expression, expected):
    engine.angle_mode = AngleMode.RADIANS
    assert engine.evaluate(expression) == pytest.approx(expected)


def test_tiny_trig_results_become_exact_zero(engine):
    # sin(180°) is 1.2e-16 in plain Python; the engine shows exactly 0.
    assert engine.evaluate("sin(180)") == 0.0


# -------------------------------------------------------------------- Ans
def test_ans_holds_the_last_result(engine):
    assert engine.evaluate("5+3") == 8
    assert engine.evaluate("Ans×2") == 16


def test_a_failed_expression_keeps_ans(engine):
    engine.evaluate("7")
    with pytest.raises(MathDomainError):
        engine.evaluate("1/0")
    assert engine.evaluate("Ans") == 7


# ---------------------------------------------------------- evaluate_input()
def test_evaluate_input_accepts_expressions(engine):
    assert engine.evaluate_input("1/2", "a₁") == 0.5


def test_evaluate_input_names_an_empty_box(engine):
    with pytest.raises(InvalidInputError, match="Missing input: 'a₁' is empty"):
        engine.evaluate_input("  ", "a₁")


def test_evaluate_input_names_a_bad_box(engine):
    # Even a maths error inside a box is reported as an input problem of that box.
    with pytest.raises(InvalidInputError, match="Invalid 'b₂'"):
        engine.evaluate_input("1/0", "b₂")


# ------------------------------------------------------------- function_of()
def test_function_of_returns_a_reusable_function(engine):
    f = engine.function_of("x^2+1")
    assert [f(0), f(2), f(-3)] == [1, 5, 10]


def test_function_of_reports_typos_before_any_point(engine):
    with pytest.raises(InvalidInputError):
        engine.function_of("sinn(x)")


def test_function_of_reads_ans_but_does_not_change_it(engine):
    engine.evaluate("7")
    f = engine.function_of("Ans+x")
    assert f(1) == 8
    assert engine.evaluate("Ans") == 7


# ---------------------------------------------------------- format_result()
@pytest.mark.parametrize("value, text", [
    (0, "0"), (2.0, "2"), (-4.0, "-4"), (1 / 3, "0.3333333333"),
    (1.5e20, "1.5×10^20"), (1e-7, "1×10^-7"), (123456.789, "123456.789"),
])
def test_format_result(value, text):
    assert CalculatorEngine.format_result(value) == text


def test_negate_never_gives_minus_zero(engine):
    assert math.copysign(1, engine.negate(0.0)) == 1


# --------------------------------------------------------------- AngleMode
def test_angle_mode_conversions():
    assert AngleMode.DEGREES.to_radians(180) == pytest.approx(math.pi)
    assert AngleMode.RADIANS.from_radians(1.5) == 1.5
    assert AngleMode.DEGREES.convert(90, AngleMode.RADIANS) == pytest.approx(math.pi / 2)
    assert AngleMode.DEGREES.toggled() is AngleMode.RADIANS
    assert AngleMode.RADIANS.toggled() is AngleMode.DEGREES
