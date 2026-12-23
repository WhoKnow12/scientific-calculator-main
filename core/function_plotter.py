"""Function plotting logic (Member 5). No PyQt and no Matplotlib imports.

Turns "which function, from where, to where" into numbers ready to draw: the x values,
the matching f(x) values and a sensible y view. The function is any expression in x
(``sin(2x) + x^2`` or ``f(x) = 1/x``), read once by the calculator's own parser through a
private CalculatorEngine, so the plotter and the calculator always agree. The limits are
read by the same engine, so they may be expressions such as ``2π``. Trig functions read x
in the chosen angle unit (RAD or DEG).

Asymptotes: points where the maths fails (1/0, ln(-1)) become NaN, and so do the jumps
where the curve shoots off to infinity (tan(x), 1/x). Matplotlib draws no line through NaN.
"""
import math
import re
from dataclasses import dataclass

import numpy as np

from .calculator_engine import AngleMode, CalculatorEngine
from .exceptions import CalculatorError, InvalidInputError, MathDomainError
from .expression_parser import ExpressionParser

# Denominators tried when writing a radian value as a fraction of π (π/2, 3π/4, π/6 ...).
_PI_DENOMINATORS = (1, 2, 3, 4, 6, 8, 12)
# How close value/π must be to a fraction to count as an exact multiple of π.
_PI_TOLERANCE = 1e-9
# Optional "f(x) =", "g(x)=" or "y =" in front of the expression.
_FUNCTION_PREFIX = re.compile(r"^\s*(?:[A-Za-z]\w*\s*\(\s*x\s*\)|y)\s*=", re.IGNORECASE)
# Engine methods that read their argument as an angle: if the function uses one, x is an angle.
_ANGLE_FUNCTIONS = frozenset({"sin", "cos", "tan"})


def format_pi_multiple(value):
    """Write a radian value as a multiple of π ("π/2", "-3π/4", "2π"), or None if it is not one.

    Used both for the limit boxes (after a DEG -> RAD switch) and for the x-axis tick labels.
    """
    if abs(value) < _PI_TOLERANCE:
        return "0"
    ratio = value / math.pi
    # Try the smallest denominators first, so 2/4 is written as 1/2.
    for denominator in _PI_DENOMINATORS:
        numerator = round(ratio * denominator)
        if numerator != 0 and abs(ratio * denominator - numerator) < _PI_TOLERANCE * denominator:
            # 1π and -1π are written as π and -π.
            head = {1: "π", -1: "-π"}.get(numerator, f"{numerator}π")
            return head if denominator == 1 else f"{head}/{denominator}"
    return None


@dataclass(frozen=True, eq=False)
class PlotData:
    """Everything the canvas needs to draw one graph."""
    xs: np.ndarray
    ys: np.ndarray            # NaN where the function is undefined, too large or jumps
    label: str                # "f(x) = sin(2x) + x^2"
    start: float
    end: float
    y_range: tuple            # (bottom, top) of the initial view
    warning: str = ""         # non-empty if only part of the graph could be drawn
    x_unit: str = ""          # "rad" or "deg" when x is an angle, "" otherwise

    @property
    def interval_text(self):
        # Degree intervals get a ° sign so the unit is visible in titles and messages.
        mark = "°" if self.x_unit == "deg" else ""
        return f"{self.start:.4g}{mark} ≤ x ≤ {self.end:.4g}{mark}"


class FunctionPlotter:
    """Validates a plot request and computes the points of the graph."""

    POINTS = 1000            # x values per graph
    MAX_VALUE = 1e100        # larger |f(x)| cannot be drawn (Matplotlib's axis scaling overflows)
    # y view: values beyond the 5th..95th percentile band, widened by its own width on each
    # side, may be asymptote spikes; they are left out of the view only if they really are.
    _BAND = (5, 95)
    # A spike is this many times larger than its smaller neighbour (next to a pole |f| grows
    # like 1/distance, so the sample nearest the pole is at least 3x its neighbour).
    _SPIKE_RATIO = 1.5
    _MARGIN = 0.05           # empty space above and below the curve, as a share of its height
    # A jump (step discontinuity): one step this many times larger than the steps around it,
    # and at least this share of the view's height.
    _JUMP_RATIO = 10
    _JUMP_MIN = 0.05

    def __init__(self):
        # Own engine (radians to start): plotting must not change the calculator's Ans or mode.
        self._engine = CalculatorEngine()
        self._engine.angle_mode = AngleMode.RADIANS

    @property
    def angle_mode(self):
        """Unit trig functions read x in (AngleMode.RADIANS or AngleMode.DEGREES)."""
        return self._engine.angle_mode

    @angle_mode.setter
    def angle_mode(self, mode):
        self._engine.angle_mode = mode

    def convert_bound(self, text, target_mode):
        """Read a limit in the current unit and return it as text in ``target_mode``.

        Example: "2π" in RAD -> "360" in DEG, and "90" in DEG -> "π/2" in RAD (π fractions
        are used in RAD when exact). Raises InvalidInputError if the limit cannot be read.
        """
        value = self.angle_mode.convert(self._engine.evaluate_input(text, "limit"), target_mode)
        pi_text = format_pi_multiple(value) if target_mode is AngleMode.RADIANS else None
        return pi_text or CalculatorEngine.format_result(value)

    @staticmethod
    def expression_text(expression):
        """The expression without an "f(x) =" / "y =" prefix. Raises if nothing is left."""
        text = _FUNCTION_PREFIX.sub("", expression, count=1).strip()
        if not text:
            raise InvalidInputError("Missing input: type a function of x, e.g. sin(2x) + x^2")
        return text

    def takes_angle(self, expression):
        """True when the function feeds x to sin, cos or tan, so the RAD/DEG unit matters.

        A half-typed expression is simply treated as not taking an angle.
        """
        try:
            used = ExpressionParser.functions_used(self.expression_text(expression))
        except CalculatorError:
            return False
        return not used.isdisjoint(_ANGLE_FUNCTIONS)

    # ------------------------------------------------------------ the job
    def compute(self, expression, start, end):
        """Return PlotData for ``expression`` (a function of x) on the interval [start, end].

        Raises InvalidInputError for a function or limit that cannot be read or a
        reversed interval, and MathDomainError when nothing on the interval can be drawn
        (e.g. ln(x) for x <= 0).
        """
        text = self.expression_text(expression)
        try:
            # Read and syntax-check the expression once, before any point is computed.
            function = self._engine.function_of(text)
        except InvalidInputError as err:
            raise InvalidInputError(f"Invalid function: {err}") from None
        label = f"f(x) = {text}"
        start = self._engine.evaluate_input(start, "start of interval")
        end = self._engine.evaluate_input(end, "end of interval")
        if start >= end:
            raise InvalidInputError("The start of the interval must be smaller than its end")

        xs = np.linspace(start, end, self.POINTS)
        ys, note = self._sample(function, xs)
        if np.isnan(ys).all():
            raise MathDomainError(f"{label} cannot be plotted on this interval: {note}")
        y_range, spikes = self._y_view(ys)
        xs, ys = self._break_jumps(xs, ys, y_range, spikes)
        warning = f"Some points were skipped ({note})" if note else ""
        x_unit = ""
        if self.takes_angle(text):
            x_unit = "deg" if self.angle_mode is AngleMode.DEGREES else "rad"
        return PlotData(xs, ys, label, start, end, y_range, warning, x_unit)

    # ------------------------------------------------------------ helpers
    def _sample(self, function, xs):
        """f at every x (NaN where undefined or too large) and the first reason a point failed."""
        ys = np.empty(xs.size)
        note = ""
        for i, x in enumerate(xs.tolist()):
            try:
                ys[i] = function(x)
            except MathDomainError as err:
                ys[i] = np.nan
                note = note or str(err)
        huge = np.abs(ys) > self.MAX_VALUE
        if huge.any():
            ys[huge] = np.nan
            note = note or "Result is too large"
        return ys, note

    def _y_view(self, ys):
        """Initial (bottom, top) view and the asymptote spikes, if any, that it leaves out.

        The view holds the whole curve unless the curve has spikes: points far outside the
        bulk of the values that are a local peak of |f| and much larger than a neighbour
        (|f| grows like 1/distance next to a pole). Smooth fast growth (e^x, x^20), steep
        tails and narrow bumps change gradually from point to point, so they stay in view.
        """
        finite = ys[np.isfinite(ys)]
        low, high = finite.min(), finite.max()
        band_low, band_high = np.percentile(finite, self._BAND)
        fence_low = band_low - (band_high - band_low)
        fence_high = band_high + (band_high - band_low)
        size = np.abs(ys)
        before, after = np.r_[np.nan, size[:-1]], np.r_[size[1:], np.nan]
        with np.errstate(invalid="ignore"):
            spikes = (((ys < fence_low) | (ys > fence_high))
                      & ~(size < np.fmax(before, after))
                      & (size > self._SPIKE_RATIO * np.fmin(before, after)))
        if spikes.any():
            low, high = max(low, fence_low), min(high, fence_high)
        # A constant function still gets a view one unit above and below it.
        if high - low <= 1e-12 * max(1.0, abs(high)):
            low, high = low - 1, high + 1
        margin = (high - low) * self._MARGIN
        return (float(low - margin), float(high + margin)), spikes

    def _break_jumps(self, xs, ys, y_range, spikes):
        """Insert a NaN wherever joining two neighbouring points would draw a false line."""
        low, high = y_range
        size = np.abs(ys)
        step = np.diff(ys)
        before = np.r_[np.nan, step[:-1]]
        after = np.r_[step[1:], np.nan]
        with np.errstate(invalid="ignore"):
            outside = (ys < low) | (ys > high)
            # Odd pole (tan, 1/x): the sign flips, the curve is out of view on one side, and
            # this step runs against the steps on both sides of it (up to +∞, back from -∞).
            odd_pole = ((ys[:-1] * ys[1:] < 0) & (outside[:-1] | outside[1:])
                        & ~(step * before > 0) & ~(step * after > 0))
            # Any pole (also 1/x²): a spike's neighbour across the pole is closer to it than
            # the neighbour on its own branch, so the spike is cut from its larger neighbour.
            across_pole = ((spikes[:-1] & (size[1:] > np.r_[np.nan, size[:-2]]))
                           | (spikes[1:] & (size[:-1] > np.r_[size[2:], np.nan])))
            # Jump: inside the view, one step far bigger than the steps around it (a step
            # discontinuity). Steep steps out of view belong to an asymptote's branch and stay.
            jump = (~outside[:-1] & ~outside[1:]
                    & (np.abs(step) > self._JUMP_RATIO * np.fmax(np.abs(before), np.abs(after)))
                    & (np.abs(step) > self._JUMP_MIN * (high - low)))
        cuts = np.flatnonzero(odd_pole | across_pole | jump) + 1
        # The NaN goes half-way between the two points, so every real point is still drawn.
        return (np.insert(xs, cuts, (xs[cuts - 1] + xs[cuts]) / 2),
                np.insert(ys, cuts, np.nan))
