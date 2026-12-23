"""Editable expression line of the calculator (Member 1). No PyQt imports.

Holds what the user has typed as a list of tokens (a token is one key press such as
'7', '×', 'sin(' or 'Ans') plus a cursor, like the entry line of a Casio calculator.
It contains no math: the text is evaluated later by CalculatorEngine.evaluate().
"""
from itertools import accumulate

from .exceptions import InvalidInputError


class ExpressionBuffer:
    # Limit so the display cannot overflow.
    MAX_TOKENS = 120

    def __init__(self):
        # Tokens are stored separately so DEL removes a whole key such as 'sin(' at once.
        self._tokens = []
        # Cursor = index of the gap between tokens (0 = before the first token).
        self._cursor = 0

    # ---------------------------------------------------------- editing
    def insert(self, token):
        """Insert a token at the cursor."""
        if len(self._tokens) >= self.MAX_TOKENS:
            raise InvalidInputError("Expression is too long")
        # Insert at the cursor, then step past it so typing continues to the right.
        self._tokens.insert(self._cursor, token)
        self._cursor += 1

    def delete(self):
        """Delete the token before the cursor (does nothing at the start)."""
        if self._cursor > 0:
            self._cursor -= 1
            del self._tokens[self._cursor]

    def move(self, step):
        """Move the cursor ``step`` tokens (-1 = left, +1 = right), never off the token list."""
        self._cursor = min(max(0, self._cursor + step), len(self._tokens))

    def move_to_end(self):
        self._cursor = len(self._tokens)

    def move_to_offset(self, offset):
        """Put the cursor at the token boundary nearest to a character offset in `text`.

        Used for mouse clicks: a click lands on a character position, but the cursor can
        only sit between tokens (so a key like 'sin(' is never split in half).
        """
        # Character position of every token boundary; the nearest one wins (the first on a tie).
        boundaries = list(accumulate(map(len, self._tokens), initial=0))
        self._cursor = min(range(len(boundaries)), key=lambda i: abs(offset - boundaries[i]))

    def clear(self):
        # Empty expression with the cursor back at the start.
        self._tokens = []
        self._cursor = 0

    # ---------------------------------------------------------- queries
    @property
    def text(self):
        """The whole expression as one string."""
        return "".join(self._tokens)

    # The two halves are used by the GUI to draw the blinking caret between them.
    @property
    def before_cursor(self):
        return "".join(self._tokens[:self._cursor])

    @property
    def after_cursor(self):
        return "".join(self._tokens[self._cursor:])

    @property
    def is_empty(self):
        return not self._tokens
