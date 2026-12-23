"""Initial text check of an expression before it is parsed (Member 1). No PyQt imports."""
import re
from itertools import accumulate

from .exceptions import InvalidInputError

# Guards against huge input that would slow the parser down or overflow the display.
MAX_LENGTH = 300
# Only characters the calculator keys can produce (plus letters for typed names like 'pi').
_ALLOWED = re.compile(r"[0-9A-Za-z.+\-*/^×÷−()πe√²³⁻¹ˣ\s]+")


def validate_expression(text):
    """Reject empty text, over-long text, characters the calculator does not use and a ')'
    that has no matching '('. A missing ')' at the end is allowed (as on a Casio, the
    calculator closes open brackets itself). Returns the text without outer spaces.
    """
    text = text.strip()
    if not text:
        raise InvalidInputError("Nothing to calculate: the expression is empty")
    if len(text) > MAX_LENGTH:
        raise InvalidInputError("Expression is too long")
    # If any character is not allowed, name the first bad one.
    if not _ALLOWED.fullmatch(text):
        bad = next(ch for ch in text if not _ALLOWED.fullmatch(ch))
        raise InvalidInputError(f"Syntax error: unexpected character {bad!r}")
    # Bracket depth after each character; below zero means a ')' came before its '('.
    if min(accumulate((ch == "(") - (ch == ")") for ch in text)) < 0:
        raise InvalidInputError("Syntax error: ')' has no matching '('")
    return text
