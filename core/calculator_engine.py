"""Calculator logic (Member 1). No PyQt imports."""
import math
import operator
from enum import Enum

from .exceptions import CalculatorError, InvalidInputError, MathDomainError
from .expression_parser import ExpressionParser
from .input_validator import validate_expression

# Conversion factors, written once so every degree <-> radian conversion uses the same numbers.
_DEG_TO_RAD = math.pi / 180.0
_RAD_TO_DEG = 180.0 / math.pi
# The parser's binary operators -> the Python function that does each one.
_OPERATIONS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


class AngleMode(Enum):
    """The unit angles are measured in. Shared by the calculator and the plotter."""
    DEGREES = "DEG"
    RADIANS = "RAD"

    def to_radians(self, value):
        """Angle in this unit -> radians."""
        return value * _DEG_TO_RAD if self is AngleMode.DEGREES else value

    def from_radians(self, value):
        """Radians -> angle in this unit."""
        return value * _RAD_TO_DEG if self is AngleMode.DEGREES else value

    def convert(self, value, target):
        """Re-express an angle measured in this unit in the ``target`` unit (via radians)."""
        return target.from_radians(self.to_radians(value))

    def toggled(self):
        """The other mode: DEG <-> RAD (used by the DEG/RAD key in the GUI)."""
        return AngleMode.RADIANS if self is AngleMode.DEGREES else AngleMode.DEGREES


class CalculatorEngine:
    """All basic and scientific operations plus degree/radian handling.

    The ExpressionParser reads the text and calls these methods for every step, so its
    operands are always finite floats and the methods only check the maths itself.
    """

    # Tolerances for floating-point noise.
    _TRIG_ZERO = 1e-12      # results smaller than this are snapped to 0 (sin(pi) etc.)
    _TAN_LIMIT = 1e-12      # |cos| below this means tan is undefined

    def __init__(self):
        # Casio calculators start in degree mode, so this one does too.
        self.angle_mode = AngleMode.DEGREES
        # Value of the Ans key (result of the last successful evaluate()).
        self._ans = 0.0
        # The parser does the reading, the engine does the maths.
        self._parser = ExpressionParser(self)

    # --------------------------------------------- whole-expression entry
    def evaluate(self, expression):
        """Evaluate a complete expression such as ``2×(3+4)²`` or ``sin(30)+√(16)``.

        Follows the usual order of operations, understands brackets (a missing ')' at the
        end is closed automatically), implicit multiplication and the Ans/π/e constants,
        and uses the current angle mode for trigonometry. Returns the result and stores
        it as Ans. Raises InvalidInputError (syntax) or MathDomainError (maths).
        """
        value = self._parser.evaluate(validate_expression(expression), self._ans)
        self._ans = self._snap(self._finite(value))
        return self._ans

    def evaluate_input(self, text, field="value"):
        """Evaluate the text of one input box (solver coefficient, plot limit ...).

        Same as evaluate(), but an empty box and every error mention the box's name, so
        the status line can say *which* box is wrong. Shared by the Solver and Plotter.
        """
        if text is None or not str(text).strip():
            raise InvalidInputError(f"Missing input: '{field}' is empty")
        try:
            return self.evaluate(str(text))
        except CalculatorError as err:
            # Any syntax or maths problem inside a box is an *input* problem for that box.
            raise InvalidInputError(f"Invalid '{field}': {err}") from None

    def function_of(self, expression, variable="x"):
        """Read an expression in ``variable`` (``sin(2x) + x^2``) once; return f(value) -> float.

        Syntax errors are raised here, before any value is computed. Each call of f then
        uses the current angle mode and raises MathDomainError only where the maths fails
        at that value. Ans is read but never changed.
        """
        return self._parser.function_of(validate_expression(expression), variable, self._ans)

    @staticmethod
    def format_result(value):
        """Text for the result line: 10 significant digits, 1.5×10^20 for huge/tiny values."""
        if value == 0:
            return "0"
        # Whole numbers print without a decimal point ("4", not "4.0").
        if float(value).is_integer() and abs(value) < 1e15:
            return str(int(value))
        text = f"{value:.10g}"
        # Python writes 1.5e+20; a calculator shows 1.5×10^20.
        if "e" in text:
            mantissa, exponent = text.split("e")
            return f"{mantissa}×10^{int(exponent)}"
        return text

    # ------------------------------------------------------------ basic
    def calculate(self, a, op, b):
        """a op b for the operators + - * /."""
        if op == "/" and b == 0:
            raise MathDomainError("Division by zero is not allowed")
        return self._finite(_OPERATIONS[op](a, b))

    @staticmethod
    def negate(x):
        # Avoid showing "-0".
        return 0.0 if x == 0 else -x

    @staticmethod
    def sqrt(x):
        # Real square roots only exist for x >= 0.
        if x < 0:
            raise MathDomainError("Square root of a negative number is not defined")
        return math.sqrt(x)

    def root(self, x, n):
        """n-th root of x."""
        # The 0th root would mean raising to the power 1/0.
        if n == 0:
            raise MathDomainError("Root degree cannot be zero")
        if x < 0:
            # Odd roots of negatives are fine: cube root of -8 is -(cube root of 8).
            if float(n).is_integer() and int(n) % 2 != 0:
                return -self.root(-x, n)
            raise MathDomainError("Even root of a negative number is not defined")
        # A negative root of 0 would divide by zero.
        if x == 0 and n < 0:
            raise MathDomainError("Division by zero: 0 has no negative root")
        return self._snap(self.power(x, 1.0 / n))

    @staticmethod
    def power(x, y):
        # math.pow raises instead of returning complex numbers, which suits a real calculator.
        try:
            return CalculatorEngine._finite(math.pow(x, y))
        except OverflowError:
            raise MathDomainError("Result is too large") from None
        except ValueError:
            raise MathDomainError(
                "Invalid power (0 to a negative power, or negative base with fractional exponent)"
            ) from None

    # ------------------------------------------------------- trigonometry
    # Python's math module works in radians, so angles are converted first.
    def sin(self, x):
        return self._snap_trig(math.sin(self.angle_mode.to_radians(x)))

    def cos(self, x):
        return self._snap_trig(math.cos(self.angle_mode.to_radians(x)))

    def tan(self, x):
        r = self.angle_mode.to_radians(x)
        # cos ~ 0 means tan = sin/cos has no value (90°, 270° ...).
        if abs(math.cos(r)) < self._TAN_LIMIT:
            raise MathDomainError("tan is undefined at this angle")
        return self._snap_trig(math.tan(r))

    def asin(self, x):
        return self._inverse_trig(math.asin, x, "asin")

    def acos(self, x):
        return self._inverse_trig(math.acos, x, "acos")

    def atan(self, x):
        return self._snap_trig(self.angle_mode.from_radians(math.atan(x)))

    def _inverse_trig(self, function, x, name):
        # asin/acos only accept [-1, 1] because sin/cos never leave that range;
        # their answer is in radians, so it is converted back to the current mode.
        if not -1.0 <= x <= 1.0:
            raise MathDomainError(f"{name} input must be between -1 and 1")
        return self._snap_trig(self.angle_mode.from_radians(function(x)))

    # --------------------------------------------------- logs / exponential
    def log10(self, x):
        return self._log(math.log10, x, "log")

    def ln(self, x):
        return self._log(math.log, x, "ln")

    def _log(self, function, x, name):
        # Logarithms are only defined for positive numbers.
        if x <= 0:
            raise MathDomainError(f"{name} is only defined for x > 0")
        return self._snap(function(x))

    @staticmethod
    def exp(x):
        try:
            return math.exp(x)
        except OverflowError:
            # e^1000 is far beyond what a float can hold.
            raise MathDomainError("Result is too large") from None

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _finite(v):
        # inf/nan mean the result left the range of a float.
        if math.isinf(v) or math.isnan(v):
            raise MathDomainError("Result is too large")
        return float(f"{v:.15g}")       # 15 digits like a calculator: 0.1 + 0.2 -> 0.3

    @staticmethod
    def _snap(v):
        """Round to 12 significant digits (64**(1/3) -> 4.0)."""
        return float(f"{v:.12g}")

    def _snap_trig(self, v):
        """Like _snap, but tiny values (sin(pi) = 1.2e-16) become exactly 0."""
        return 0.0 if abs(v) < self._TRIG_ZERO else self._snap(v)
