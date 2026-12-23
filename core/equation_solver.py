"""Equation solver logic (Member 3). Plain Python: no PyQt imports."""
from dataclasses import dataclass

from core.exceptions import NoUniqueSolutionError


@dataclass
class LinearEquation:
    """One linear equation a*x + b*y = c."""
    a: float
    b: float
    c: float

    @staticmethod
    def _term(coef, var, first):
        """Format one term, e.g. '2x', '- y', '+ 3y'. Zero terms are skipped by the caller."""
        # A coefficient of 1 is not written: "x", not "1x".
        body = var if abs(coef) == 1 else f"{abs(coef):g}{var}"
        # The first term has no leading "+" and its minus sign is attached ("-2x").
        if first:
            return f"-{body}" if coef < 0 else body
        return f"{'-' if coef < 0 else '+'} {body}"

    def __str__(self):
        # Build the left side from the non-zero terms only.
        parts = []
        for coef, var in ((self.a, "x"), (self.b, "y")):
            if coef != 0:
                parts.append(self._term(coef, var, first=not parts))
        # With both coefficients zero the left side is simply "0".
        left = " ".join(parts) if parts else "0"
        return f"{left} = {self.c:g}"


class EquationSolver:
    """Solves a 2x2 linear system with Cramer's rule."""

    # A determinant smaller than this counts as zero (float rounding never gives exactly 0).
    EPSILON = 1e-12

    def solve(self, eq1, eq2):
        """Return (x, y). Raise NoUniqueSolutionError if the determinant is ~0."""
        # |a1 b1; a2 b2| = a1*b2 - a2*b1; 0 means parallel or identical lines (no single crossing).
        det = eq1.a * eq2.b - eq2.a * eq1.b
        if abs(det) < self.EPSILON:
            raise NoUniqueSolutionError(
                "The system has no unique solution (the lines are parallel or identical).")
        # Cramer's rule: replace one column by the constants and divide by det.
        return (eq1.c * eq2.b - eq2.c * eq1.b) / det, (eq1.a * eq2.c - eq2.a * eq1.c) / det
