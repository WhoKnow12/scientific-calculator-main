"""Shared look for every tab (Member 4): the dark Casio-style theme in one place.

Colours are defined once and substituted into the Qt style sheets, so the calculator,
solver, plotter, converter and the tab-navigation arrows always match.
"""
from string import Template

# --- palette: placeholder name used in the style sheets -> colour ------------------------
_COLOURS = dict(
    page="#2b2d31",         # background behind the keys
    lcd="#c9d6b8",          # display background (the green-grey LCD)
    ink="#1a1a1a",          # display text colour
    lcd_border="#1c1d20",   # frame around the LCD
    key_border="#111",      # thin outline of every key
    key_dark="#3b3e44",     # function / navigation keys
    key_hover="#55595f",    # dark key under the mouse or pressed
    key_op="#5d6168",       # operator keys (+ − × ÷)
    key_mode="#4a4d54",     # small mode keys (DEG ⇄ RAD, RAD / DEG)
    blue="#2f6fd6",         # '=' / SOLVE / PLOT and checked keys
    orange="#e8872a",       # AC / DEL / Save
    light="#e8e8e8",        # text on dark keys
    muted="#d8d8d8",        # captions and the status line
    disabled="#6b6f76",     # greyed-out text on a disabled key
    error="#ff8a80",        # error messages
)
# The two colours Python code needs (the LCD paper and ink of the graph and caret).
LCD_GREEN, LCD_INK = _COLOURS["lcd"], _COLOURS["ink"]

# Template uses $name placeholders, so the CSS braces { } need no escaping.
_STYLE_TEMPLATE = Template("""
QWidget#calc { background: $page; }
QFrame#lcd { background: $lcd; border: 3px solid $lcd_border; border-radius: 6px; }
QLabel#modeLabel { color: $ink; font-weight: bold; font-size: 12px;
                   border: 1px solid $ink; padding: 0px 6px; background: transparent; }
QLabel#status { color: $muted; padding: 2px 4px; }
QLabel#status[error="true"] { color: $error; font-weight: bold; }
QLabel#caption { color: $muted; }
QLabel#lcdCaption { color: $ink; background: transparent; }
QPushButton { border: 1px solid $key_border; border-radius: 6px; padding: 6px;
              min-height: 34px; min-width: 52px; }
QPushButton:pressed { padding-top: 8px; }
QPushButton[role="num"]    { background: #f2f2f2; color: #111; font-weight: bold; }
QPushButton[role="num"]:pressed    { background: #d4d4d4; }
QPushButton[role="op"]     { background: $key_op; color: #fff; font-weight: bold; }
QPushButton[role="op"]:pressed     { background: #7a7f87; }
QPushButton[role="func"]   { background: $key_dark; color: $light; }
QPushButton[role="func"]:pressed   { background: $key_hover; }
QPushButton[role="nav"]    { background: $key_dark; color: $light; }
QPushButton[role="clear"]  { background: $orange; color: #111; font-weight: bold; }
QPushButton[role="clear"]:pressed  { background: #f0a459; }
QPushButton[role="equals"] { background: $blue; color: #fff; font-weight: bold; }
QPushButton[role="equals"]:pressed { background: #5390ef; }
QPushButton[role="mode"]   { background: $key_mode; color: #fff; min-height: 26px; }
QPushButton:checked { background: $blue; color: #fff; }
QLineEdit { background: #f2f2f2; color: #111; border: 1px solid $key_border; border-radius: 6px;
            padding: 4px 8px; min-height: 28px; font-weight: bold; font-size: 15px; }
QLineEdit:focus { border: 2px solid $blue; }
QComboBox { background: $key_dark; color: $light; border: 1px solid $key_border; border-radius: 6px;
            padding: 4px 8px; min-height: 28px; }
QComboBox QAbstractItemView { background: $key_dark; color: $light;
                              selection-background-color: $blue; }
""")

# Small ‹ › buttons beside the tab bar: dark keys that light up on hover, dim when disabled.
_TAB_NAV_TEMPLATE = Template("""
QToolButton#tabNav { background: $key_dark; color: $light; border: 1px solid $key_border;
                     border-radius: 4px; min-width: 22px; min-height: 20px;
                     padding: 0px 4px; font-weight: bold; font-size: 15px; }
QToolButton#tabNav:hover { background: $key_hover; }
QToolButton#tabNav:pressed { background: $blue; color: #fff; }
QToolButton#tabNav:disabled { background: $page; color: $disabled; border-color: $page; }
""")

# The finished style sheets that widgets actually use.
STYLE = _STYLE_TEMPLATE.substitute(_COLOURS)
TAB_NAV_STYLE = _TAB_NAV_TEMPLATE.substitute(_COLOURS)
