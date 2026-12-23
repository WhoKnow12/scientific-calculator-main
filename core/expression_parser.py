"""Expression parser (Member 3). No PyQt imports.

Turns a Casio-style text such as ``2×sin(30)+(4−1)²`` into a number. It only reads the
text and decides the order of operations; every calculation is delegated to the
CalculatorEngine passed in, so degree/radian handling and error checks stay in one place.

The same grammar also reads functions of one variable for the plotter: function_of()
reads ``sin(2x) + x^2`` once and returns a callable that evaluates it for any x.

Grammar (lowest to highest precedence)::

    expr    := term (('+' | '-') term)*
    term    := unary (('*' | '/') unary | unary)*          # 2(3), 2π, 3sin(30)
    unary   := ('+' | '-') unary | power
    power   := postfix ('ˣ√' postfix)* ('^' exponent)?     # 3ˣ√8 = cube root of 8
    postfix := primary ('²' | '³')*
    primary := NUMBER | CONSTANT | Ans | VARIABLE | '(' expr ')'
             | FUNCTION '(' expr ')'                       # FUNCTION includes √

A closing ')' may be left out at the very end of the expression.
"""
import math
import re

from .exceptions import InvalidInputError

# One regular expression with a named group per kind of token; the first group that
# matches tells the tokenizer what it found. 'ˣ√' starts with 'ˣ', so it is never read as '√'.
_TOKEN_RE = re.compile(
    r"""
    (?P<space>\s+)
  | (?P<num>[0-9.]+)
  | (?P<name>sin⁻¹|cos⁻¹|tan⁻¹|[A-Za-z]+|π|√)
  | (?P<root>ˣ√)
  | (?P<post>[²³])
  | (?P<op>[+\-*/^×÷−])
  | (?P<lpar>\()
  | (?P<rpar>\))
    """,
    re.VERBOSE,
)

def _number(text):
    # float() refuses texts such as "1.2.3" or "." that the tokenizer reads as one number.
    try:
        return float(text)
    except ValueError:
        raise InvalidInputError(f"Non-numeric input in 'number': {text!r}") from None


# Display symbols -> plain operators.
_OP_ALIASES = {"×": "*", "÷": "/", "−": "-"}
# How the text of a token becomes its value; other kinds (brackets, ˣ√) keep their text.
_TOKEN_VALUES = {
    "num": _number,
    "op": lambda text: _OP_ALIASES.get(text, text),
    "post": {"²": 2, "³": 3}.get,            # superscripts are powers with a fixed exponent
}

# Written name -> CalculatorEngine method that does the maths.
_FUNCTIONS = {
    "sin": "sin", "cos": "cos", "tan": "tan",
    "asin": "asin", "acos": "acos", "atan": "atan",
    "sin⁻¹": "asin", "cos⁻¹": "acos", "tan⁻¹": "atan",
    "log": "log10", "ln": "ln", "exp": "exp", "sqrt": "sqrt", "√": "sqrt",
}
# Named constants (Ans is handled separately because its value changes).
_CONSTANTS = {"e": math.e, "pi": math.pi, "π": math.pi}


class _SyntaxProbe:
    """Stand-in engine whose every operation returns 1.0.

    Walking the grammar with it checks an expression's syntax without doing (or failing)
    any maths, so function_of() can report a syntax error before evaluating any point.
    """

    def __getattr__(self, _name):
        return lambda *_args: 1.0


class ExpressionParser:
    """Recursive-descent parser that evaluates an expression with a CalculatorEngine."""

    def __init__(self, engine):
        # The engine performs every operation, so the parser never does maths itself.
        self._engine = engine
        # Current token list and the index of the next token to read.
        self._tokens = []
        self._pos = 0
        # Value of the variable (x) while function_of()'s callable is evaluating a point.
        self._x = 0.0

    # ------------------------------------------------------------- public
    def evaluate(self, text, ans=0.0):
        """Return the value of ``text``. ``ans`` is the value of the Ans key."""
        return self._run(self._tokenize(text, ans))

    def function_of(self, text, variable="x", ans=0.0):
        """Read ``text`` as a function of ``variable`` and return ``f(value) -> float``.

        The text is tokenized and syntax-checked once, here, so a typo raises
        InvalidInputError before any point is computed. Each call of ``f`` then only
        walks the grammar for its value and raises MathDomainError where the maths
        fails (ln of a negative number, division by zero ...).
        """
        tokens = self._tokenize(text, ans, variable)
        ExpressionParser(_SyntaxProbe())._run(tokens)

        def f(value):
            self._x = value
            return self._run(tokens)
        return f

    @staticmethod
    def functions_used(text, variable="x"):
        """Engine method names called by ``text`` (e.g. {"sin", "log10"})."""
        return {value for kind, value in ExpressionParser._tokenize(text, 0.0, variable)
                if kind == "func"}

    def _run(self, tokens):
        # Walk the grammar from the top over an already tokenized expression.
        self._tokens = tokens
        self._pos = 0
        try:
            # Start at the lowest-precedence rule; it calls the higher ones as needed.
            value = self._expr()
        except RecursionError:
            # Thousands of nested brackets would exhaust Python's call stack.
            raise InvalidInputError("Expression is too complex") from None
        if self._peek() is not None:        # only a stray ')' can be left over
            raise InvalidInputError("Syntax error: ')' has no matching '('")
        return value

    # ---------------------------------------------------------- tokenizer
    @staticmethod
    def _tokenize(text, ans, variable=None):
        tokens, pos = [], 0
        # Repeatedly match one token at the current position until the text is used up.
        while pos < len(text):
            match = _TOKEN_RE.match(text, pos)
            if match is None:
                raise InvalidInputError(f"Syntax error: unexpected character {text[pos]!r}")
            pos = match.end()
            kind, value = match.lastgroup, match.group()
            # Each kind becomes a (kind, value) pair the grammar methods understand;
            # spaces only separate tokens and carry no meaning.
            if kind == "name":
                tokens.extend(ExpressionParser._name_tokens(value, ans, variable))
            elif kind != "space":
                tokens.append((kind, _TOKEN_VALUES.get(kind, str)(value)))
        return tokens

    @staticmethod
    def _name_tokens(name, ans, variable):
        # ASCII names are case-insensitive (SIN == sin); names with ⁻¹ are kept as typed.
        key = name.lower() if name.isascii() else name
        token = ExpressionParser._known_name(key, ans, variable)
        if token is not None:
            return [token]
        # In a function, letters written together are split into known names, longest
        # first, as graphing calculators do: "xsin(x)" = x·sin(x), "pix" = π·x, "ex" = e·x.
        if variable is not None and key.isascii():
            names = sorted({*_FUNCTIONS, *_CONSTANTS, "ans", variable}, key=len, reverse=True)
            parts = re.findall("|".join(names), key)
            if "".join(parts) == key:
                return [ExpressionParser._known_name(part, ans, variable) for part in parts]
        raise InvalidInputError(f"Syntax error: unknown name {name!r}")

    @staticmethod
    def _known_name(key, ans, variable):
        # Token for one complete name, or None. Constants are replaced by their values.
        if key == variable:
            return ("var", None)
        if key in _FUNCTIONS:
            return ("func", _FUNCTIONS[key])
        if key in _CONSTANTS:
            return ("const", _CONSTANTS[key])
        return ("const", ans) if key == "ans" else None

    # ------------------------------------------------------------ helpers
    def _peek(self):
        # Look at the next token without using it up (None at the end).
        return self._tokens[self._pos] if self._pos < len(self._tokens) else None

    def _next(self):
        # Return the next token and move past it.
        token = self._peek()
        self._pos += 1
        return token

    def _peek_is(self, kind, values=None):
        # True when the next token has this kind (and, if given, one of these values: "+-").
        token = self._peek()
        return token is not None and token[0] == kind and (values is None or token[1] in values)

    def _starts_primary(self):
        # Tokens that can begin a new operand; used to detect implicit multiplication.
        token = self._peek()
        return token is not None and token[0] in ("num", "const", "var", "lpar", "func")

    def _close_paren(self):
        if self._peek_is("rpar"):
            self._pos += 1
        elif self._peek() is not None:
            raise InvalidInputError("Syntax error: expected ')'")
        # End of input: the missing ')' is closed automatically.

    # ------------------------------------------------------------ grammar
    # Each method handles one precedence level and calls the next-higher level for its operands.
    def _expr(self):
        # Addition and subtraction, evaluated left to right.
        value = self._term()
        while self._peek_is("op", "+-"):
            value = self._engine.calculate(value, self._next()[1], self._term())
        return value

    def _term(self):
        # Multiplication and division, including "2π" style implicit multiplication.
        value = self._unary()
        while True:
            if self._peek_is("op", "*/"):
                op = self._next()[1]
            elif self._starts_primary():            # implicit multiplication
                op = "*"
            else:
                return value
            value = self._engine.calculate(value, op, self._unary())

    def _unary(self):
        # Leading signs: "+5" stays 5, "-5" is negated (and "--5" works too).
        if self._peek_is("op", "+"):
            self._pos += 1
            return self._unary()
        if self._peek_is("op", "-"):
            self._pos += 1
            return self._engine.negate(self._unary())
        return self._power()

    def _power(self):
        base = self._postfix()
        # "n ˣ√ x" means the n-th root of x.
        while self._peek_is("root"):
            self._pos += 1
            base = self._engine.root(self._postfix(), base)
        if self._peek_is("op", "^"):
            self._pos += 1
            return self._engine.power(base, self._exponent())
        return base

    def _exponent(self):
        # An exponent may carry its own sign: 2^-1 = 0.5.
        if self._peek_is("op", "-"):
            self._pos += 1
            return self._engine.negate(self._exponent())
        if self._peek_is("op", "+"):
            self._pos += 1
        return self._power()                        # right-associative: 2^3^2 = 2^9

    def _postfix(self):
        value = self._primary()
        while self._peek_is("post"):
            # ² and ³ are powers applied to the value just read.
            value = self._engine.power(value, self._next()[1])
        return value

    def _primary(self):
        # The smallest building blocks: numbers, constants, brackets and function calls.
        token = self._next()
        if token is None:
            raise InvalidInputError("Syntax error: the expression is incomplete")
        kind, value = token
        if kind in ("num", "const"):
            return value
        if kind == "var":
            return self._x
        if kind == "lpar":
            result = self._expr()
            self._close_paren()
            return result
        if kind == "func":
            # Argument: a bracket (read like any other) or, without brackets, a plain operand.
            argument = self._primary() if self._peek_is("lpar") else self._unary()
            # Call the engine method named by the function (e.g. engine.sin(argument)).
            return getattr(self._engine, value)(argument)
        raise InvalidInputError(f"Syntax error: unexpected {value!r}")
