"""Custom exception hierarchy (Member 5). Tabs catch CalculatorError only."""


# Every error the program expects to happen inherits from this one class,
# so a GUI tab needs a single `except CalculatorError` to handle all of them.
class CalculatorError(Exception):
    """Base class for every expected project error."""


# Raised when the *text* the user typed is wrong (a "Syntax ERROR" on the display).
class InvalidInputError(CalculatorError):
    """Empty input, non-numeric text, or an expression with a syntax error
    (incomplete expression, unmatched parenthesis, unknown name...)."""


# Raised when the text is fine but the *maths* is impossible (a "Math ERROR").
class MathDomainError(CalculatorError):
    """Division by zero, sqrt/log of invalid value, asin outside [-1, 1], tan(90 deg), overflow..."""


# Raised by the equation solver when two lines never cross, or are the same line.
class NoUniqueSolutionError(CalculatorError):
    """Determinant is 0: no solution or infinitely many solutions."""
