"""Small widget helpers shared by every tab (Member 6).

Keeping one copy of these helpers (status line, LCD labels, keys, captions, keyboard
table, font scaling, error titles) means a style change is made once for every tab.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QLabel, QLayout, QPushButton, QSizePolicy, QVBoxLayout

from core.exceptions import MathDomainError, NoUniqueSolutionError
from gui.theme import LCD_INK, STYLE

# Text scales with the window: at BASE_SIZE x BASE_SIZE pixels fonts use their design size.
BASE_SIZE = 660
# Fonts never shrink below 80 % of their design size, so small windows stay readable.
MIN_SCALE = 0.8


# ------------------------------------------------------------------- page / theme
def style_page(widget):
    """Give a tab the dark calculator background and the shared style sheet."""
    # The object name "calc" is what the style sheet's QWidget#calc rule looks for.
    widget.setObjectName("calc")
    # Plain QWidgets ignore background rules unless this attribute is switched on.
    widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    widget.setStyleSheet(STYLE)


# ------------------------------------------------------------------- labels
def _named_label(text, name):
    # The style sheet styles labels by their object name (QLabel#caption ...).
    label = QLabel(text)
    label.setObjectName(name)
    return label


def caption(text):
    """Light-grey caption text used next to inputs ("From x =", "Category" ...)."""
    return _named_label(text, "caption")


def mode_tag(text):
    """Small boxed tag in the LCD corner ("DEG", "SOLVE", "PLOT" ...)."""
    label = _named_label(text, "modeLabel")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def lcd_label(size, bold=False):
    """Text line drawn on the green LCD in the dark 'ink' colour."""
    label = QLabel()
    label.setFont(QFont("Consolas", size, QFont.Weight.Bold if bold else QFont.Weight.Normal))
    # Transparent background lets the LCD green show through.
    label.setStyleSheet(f"color: {LCD_INK}; background: transparent;")
    return label


def make_lcd(header, *widgets, stretch=None):
    """Build the green LCD frame: ``header`` (tag or layout) on top, then ``widgets``.

    ``stretch`` is the one widget (if any) that should take all spare height, e.g. the graph.
    """
    lcd = QFrame()
    # "lcd" is the object name the style sheet uses for the green frame.
    lcd.setObjectName("lcd")
    layout = QVBoxLayout(lcd)
    layout.setContentsMargins(10, 6, 10, 6)
    layout.setSpacing(2)
    # The header can be a single tag or a row of several tags.
    if isinstance(header, QLayout):
        layout.addLayout(header)
    else:
        layout.addWidget(header, 0, Qt.AlignmentFlag.AlignLeft)
    for widget in widgets:
        layout.addWidget(widget, 1 if widget is stretch else 0)
    return lcd


def make_status_label(text="Ready"):
    """Status line under the keys; turns red when ``set_status(..., error=True)``."""
    label = _named_label(text, "status")
    label.setProperty("error", False)
    return label


def set_status(label, message, error=False):
    """Show ``message`` on a status label, in red when it is an error."""
    label.setText(message)
    label.setProperty("error", error)
    # Qt only re-reads [error="true"] style rules after an unpolish/polish cycle.
    label.style().unpolish(label)
    label.style().polish(label)


def error_title(err, input_title="Syntax ERROR"):
    """Casio-style headline for an error: maths problems vs. typing problems."""
    return "Math ERROR" if isinstance(err, (MathDomainError, NoUniqueSolutionError)) else input_title


# ------------------------------------------------------------------- keys
def keyboard_map(keys):
    """PC keyboard table for a tab: {Qt.Key: key label} -> {event.key() code: key label}.

    The digit keys 0-9 are always included, so tabs only list their special keys.
    """
    # event.key() is a plain int, so the table is keyed by each Qt.Key's integer value.
    table = {getattr(Qt.Key, f"Key_{digit}").value: digit for digit in "0123456789"}
    table.update({key.value: label for key, label in keys.items()})
    return table


def make_key(text, role, size=None, min_height=None, checkable=False, expanding=False):
    """Create a themed key. ``role`` picks the colour (num, op, func, clear, equals, mode)."""
    button = QPushButton(text)
    # The style sheet colours keys by this "role" property.
    button.setProperty("role", role)
    button.setCheckable(checkable)
    # Keys never take keyboard focus, so typed keys keep going to the tab itself.
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    if min_height is not None:
        button.setMinimumHeight(min_height)
    if expanding:
        # Expanding keys grow with the window, like a real keypad.
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    if size is not None:
        set_pixel_size(button, size)
    return button


# ------------------------------------------------------------------- scaling
def ui_scale(widget):
    """How much bigger (or smaller) than the design size ``widget`` currently is."""
    # The smaller side decides, so text never overflows in a tall-thin or wide-flat window.
    return max(min(widget.width(), widget.height()) / BASE_SIZE, MIN_SCALE)


def set_pixel_size(widget, size):
    """Change only the font size of ``widget`` (in pixels), keeping family and weight."""
    font = widget.font()
    font.setPixelSize(round(size))
    widget.setFont(font)
