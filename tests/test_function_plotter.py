"""Tests for core/function_plotter.py (Member 5): sampling, the y view, asymptotes and limits."""
import math

import numpy as np
import pytest

from core.calculator_engine import AngleMode
from core.exceptions import InvalidInputError, MathDomainError
from core.function_plotter import FunctionPlotter, format_pi_multiple


@pytest.fixture
def plotter():
    return FunctionPlotter()


# ------------------------------------------------------------ π formatting
@pytest.mark.parametrize("value, text", [
    (0.0, "0"), (math.pi, "π"), (-math.pi, "-π"), (2 * math.pi, "2π"), (math.pi / 2, "π/2"),
    (3 * math.pi / 4, "3π/4"), (-5 * math.pi / 6, "-5π/6"), (math.pi / 12, "π/12"),
    (1.0, None), (math.pi / 5, None),
])
def test_format_pi_multiple(value, text):
    assert format_pi_multiple(value) == text


# ----------------------------------------------------------- input handling
@pytest.mark.parametrize("typed", ["sin(x)", "f(x) = sin(x)", "y=sin(x)", "  g(x)=  sin(x) "])
def test_expression_text_removes_the_prefix(typed):
    assert FunctionPlotter.expression_text(typed) == "sin(x)"


def test_empty_function(plotter):
    with pytest.raises(InvalidInputError, match="Missing input"):
        plotter.compute("f(x) =", "0", "1")


def test_typo_in_function(plotter):
    with pytest.raises(InvalidInputError, match="Invalid function"):
        plotter.compute("sinn(x)", "0", "1")


@pytest.mark.parametrize("start, end", [("5", "1"), ("2", "2")])
def test_interval_must_increase(plotter, start, end):
    with pytest.raises(InvalidInputError, match="smaller than its end"):
        plotter.compute("x", start, end)


def test_bad_limit_names_the_box(plotter):
    with pytest.raises(InvalidInputError, match="start of interval"):
        plotter.compute("x", "", "1")


def test_limits_may_be_expressions(plotter):
    data = plotter.compute("x", "-π", "2π")
    assert (data.start, data.end) == pytest.approx((-math.pi, 2 * math.pi))


# --------------------------------------------------------------- compute()
def test_smooth_function(plotter):
    data = plotter.compute("x^2", "-3", "3")
    assert len(data.xs) == FunctionPlotter.POINTS
    assert not np.isnan(data.ys).any()
    low, high = data.y_range
    assert low < 0 <= 9 < high              # the whole curve is in view, with a margin
    assert data.label == "f(x) = x^2" and data.warning == "" and data.x_unit == ""


def test_tan_is_cut_at_both_asymptotes(plotter):
    data = plotter.compute("tan(x)", "0", "2π")
    cuts = data.xs[np.isnan(data.ys)]
    assert len(cuts) == 2
    assert cuts == pytest.approx([math.pi / 2, 3 * math.pi / 2], abs=0.01)
    # The view ignores the huge values next to the asymptotes.
    assert -30 < data.y_range[0] < -5 and 5 < data.y_range[1] < 30
    assert data.x_unit == "rad"


@pytest.mark.parametrize("function", ["1/x", "1/x^2"])
def test_pole_at_zero_is_cut_once(plotter, function):
    data = plotter.compute(function, "-2", "2")
    assert np.isnan(data.ys).sum() == 1


def test_fast_smooth_growth_is_not_cut(plotter):
    data = plotter.compute("e^x", "0", "10")
    assert not np.isnan(data.ys).any()
    assert data.y_range[1] > math.exp(10)


def test_partly_undefined_function_gives_a_warning(plotter):
    data = plotter.compute("ln(x)", "-5", "5")
    assert np.isnan(data.ys).sum() == 500
    assert "skipped" in data.warning


def test_nothing_to_draw(plotter):
    with pytest.raises(MathDomainError, match="cannot be plotted"):
        plotter.compute("ln(x)", "-5", "-1")


def test_constant_function_gets_a_view(plotter):
    low, high = plotter.compute("3", "0", "1").y_range
    assert low < 3 < high


# --------------------------------------------------------------- angle units
def test_takes_angle(plotter):
    assert plotter.takes_angle("sin(2x) + x") is True
    assert plotter.takes_angle("x^2 + ln(x)") is False
    assert plotter.takes_angle("sin(x) @") is False     # unreadable text: treated as no angle


def test_degree_mode(plotter):
    plotter.angle_mode = AngleMode.DEGREES
    data = plotter.compute("sin(x)", "0", "360")
    assert data.x_unit == "deg"
    assert data.ys.max() == pytest.approx(1, abs=1e-4)


@pytest.mark.parametrize("text, source, target, result", [
    ("2π", AngleMode.RADIANS, AngleMode.DEGREES, "360"),
    ("90", AngleMode.DEGREES, AngleMode.RADIANS, "π/2"),
    ("45", AngleMode.DEGREES, AngleMode.RADIANS, "π/4"),
    ("100", AngleMode.DEGREES, AngleMode.RADIANS, "1.745329252"),
])
def test_convert_bound(plotter, text, source, target, result):
    plotter.angle_mode = source
    assert plotter.convert_bound(text, target) == result


def test_plotter_has_its_own_engine():
    # Plotting must never change the calculator's mode or Ans.
    a, b = FunctionPlotter(), FunctionPlotter()
    a.angle_mode = AngleMode.DEGREES
    assert b.angle_mode is AngleMode.RADIANS
