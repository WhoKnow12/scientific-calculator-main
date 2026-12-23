"""Unit Converter tab (Member 4): metric <-> US units. GUI only; maths is in core.unit_converter.

Same look as the calculator: the typed value is on the LCD's upper line, the converted
value on the lower line, and a numeric keypad (plus the PC keyboard) types the number.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QGridLayout, QVBoxLayout, QWidget

from core.calculator_engine import CalculatorEngine
from core.exceptions import CalculatorError
from core.unit_converter import UnitConverter
from gui.widgets import (caption, error_title, keyboard_map, lcd_label, make_key, make_lcd,
                         make_status_label, mode_tag, set_pixel_size, set_status, style_page,
                         ui_scale)

RESULT_FONT = 34         # design size of the converted value (scaled with the window)
MAX_DIGITS = 15          # longest number that can be typed

# Sensible metric -> US pair shown when a category is opened.
DEFAULT_UNITS = {"Length": ("cm", "in"), "Mass": ("kg", "lb"), "Volume": ("L", "gal"),
                 "Area": ("m²", "ft²"), "Speed": ("km/h", "mph"), "Temperature": ("°C", "°F")}

# Editing keys: label -> the typed text after the key (digits and '.' are appended instead).
EDITS = {
    "AC": lambda text: "",
    "DEL": lambda text: text[:-1],
    "(−)": lambda text: text[1:] if text.startswith("-") else "-" + text,   # toggles the sign
}

# PC key -> keypad key (the digit keys are added by keyboard_map).
KEYBOARD = keyboard_map({
    Qt.Key.Key_Backspace: "DEL", Qt.Key.Key_Escape: "AC", Qt.Key.Key_Delete: "AC",
    Qt.Key.Key_Minus: "(−)", Qt.Key.Key_Period: ".", Qt.Key.Key_Comma: ".",
})

# Keypad, one string per row; the ⇄ (swap units) key is two rows tall.
KEYPAD_ROWS = ("7 8 9 DEL", "4 5 6 AC", "1 2 3 ⇄", "0 . (−)")
# Colour role of the non-number keys.
KEYPAD_ROLES = {"DEL": "clear", "AC": "clear", "⇄": "equals"}


class ConverterTab(QWidget):
    def __init__(self):
        super().__init__()
        self._converter = UnitConverter()
        self._text = "1"                     # what the user has typed (plain text number)
        self._build_ui()
        # Fill the unit boxes for the first category and show the first conversion.
        self._on_category_changed()
        # StrongFocus lets the tab receive PC keyboard input.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        # Shared dark background and style sheet.
        style_page(self)

        # --- LCD: mode tag, input line (with unit), result line (with unit)
        self._input_label = lcd_label(24)
        self._input_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._result_label = lcd_label(34, bold=True)
        self._result_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._result_label.setMinimumHeight(60)
        lcd = make_lcd(mode_tag("CONV"), self._input_label, self._result_label)

        # --- pickers: category, from-unit, to-unit (caption above each box)
        self._category_box = QComboBox()
        self._category_box.addItems(self._converter.categories)
        self._from_box = QComboBox()
        self._to_box = QComboBox()
        pickers = QGridLayout()
        pickers.setHorizontalSpacing(8)
        for col, (text, box) in enumerate((("Category", self._category_box),
                                           ("From", self._from_box), ("To", self._to_box))):
            pickers.addWidget(caption(text), 0, col)
            pickers.addWidget(box, 1, col)
            pickers.setColumnStretch(col, 1)

        # --- keypad: expanding keys so it fills the lower half of the tab
        keypad = QGridLayout()
        for row, labels in enumerate(KEYPAD_ROWS):
            for col, label in enumerate(labels.split()):
                role = KEYPAD_ROLES.get(label, "num")
                button = make_key(label, role, 26 if role == "equals" else 20, expanding=True)
                # name=label freezes the current label inside the lambda.
                button.clicked.connect(self._swap_units if label == "⇄"
                                       else lambda _=False, name=label: self._on_key(name))
                keypad.addWidget(button, row, col, 2 if label == "⇄" else 1, 1)

        self._status = make_status_label()

        layout = QVBoxLayout(self)
        layout.addWidget(lcd)
        layout.addSpacing(6)
        layout.addLayout(pickers)
        layout.addSpacing(6)
        layout.addLayout(keypad, 1)
        layout.addWidget(self._status)

        # Signals -> slots.
        self._category_box.currentIndexChanged.connect(self._on_category_changed)
        self._from_box.currentIndexChanged.connect(self._refresh)
        self._to_box.currentIndexChanged.connect(self._refresh)

    # ------------------------------------------------------------- slots
    def _on_category_changed(self, *_):
        """New category -> its sensible metric -> US pair of units."""
        self._show_units(*DEFAULT_UNITS[self._category_box.currentText()])

    def _swap_units(self):
        """Exchange the From and To units."""
        self._show_units(self._to_box.currentText(), self._from_box.currentText())

    def _show_units(self, from_unit, to_unit):
        """Refill both unit boxes for the current category, select the two units, convert."""
        units = self._converter.units(self._category_box.currentText())
        for box, unit in ((self._from_box, from_unit), (self._to_box, to_unit)):
            # Signals are blocked so the value is converted once, not after every change.
            box.blockSignals(True)
            box.clear()
            box.addItems(units)
            box.setCurrentText(unit)
            box.blockSignals(False)
        self._refresh()

    def _on_key(self, label):
        """Slot for every keypad key except ⇄: edit the typed number, then convert it."""
        edit = EDITS.get(label)
        self._text = edit(self._text) if edit else self._appended(self._text, label)
        self._refresh()

    @staticmethod
    def _appended(text, char):
        """``text`` with a digit or '.' added: one decimal point, at most MAX_DIGITS digits."""
        if (char == "." and "." in text) or len(text.replace("-", "").replace(".", "")) >= MAX_DIGITS:
            return text
        return text + char

    def keyPressEvent(self, event):
        """PC keyboard: digits, '.', ',', '-' (sign), Backspace, Delete/Esc."""
        label = KEYBOARD.get(event.key())
        if label is not None:
            self._on_key(label)
        else:
            # Anything else goes to Qt's default handling.
            super().keyPressEvent(event)

    # ----------------------------------------------------------- helpers
    def _refresh(self, *_):
        """Redraw both LCD lines from the typed text and the chosen units."""
        from_unit, to_unit = self._from_box.currentText(), self._to_box.currentText()
        # An empty entry is shown (and converted) as 0.
        self._input_label.setText(f"{self._text or '0'} {from_unit}")
        try:
            result = self._converter.convert(float(self._text or "0"),
                                             self._category_box.currentText(), from_unit, to_unit)
        except ValueError:                                   # e.g. a lone '-' or '.' while typing
            self._result_label.setText("")
            set_status(self._status, "Ready")
            return
        except CalculatorError as err:
            # e.g. a temperature below absolute zero.
            self._result_label.setText(error_title(err))
            set_status(self._status, f"Error: {err}", error=True)
            return
        self._result_label.setText(f"{CalculatorEngine.format_result(result)} {to_unit}")
        set_status(self._status, f"{from_unit} → {to_unit}")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Only the result line scales; the keypad keys grow on their own.
        set_pixel_size(self._result_label, RESULT_FONT * ui_scale(self))
