"""Calculator tab (Member 2). GUI only: every calculation is delegated to CalculatorEngine.

Casio-style behaviour: the whole expression (with brackets) is shown on the upper line of
the display while it is typed, and the result appears on the lower line after '='.
"""
import html

from PyQt6.QtCore import QEvent, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor, QTextOption
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QTextEdit, QVBoxLayout, QWidget

from core.calculator_engine import CalculatorEngine
from core.exceptions import CalculatorError
from core.expression_buffer import ExpressionBuffer
from gui.theme import LCD_GREEN, LCD_INK
from gui.widgets import (caption, error_title, keyboard_map, lcd_label, make_key, make_lcd,
                         make_status_label, mode_tag, set_pixel_size, set_status, style_page,
                         ui_scale)

# Keys that continue from Ans when pressed right after '=' ("= then +" means "Ans+").
CHAIN_KEYS = {"+", "−", "×", "÷", "xʸ", "x²", "ˣ√"}
# Text a key inserts when it differs from its label; function keys also open a bracket.
KEY_TEXT = {"xʸ": "^", "x²": "²", "(−)": "−", "eˣ": "e^(", "10ˣ": "10^(",
            **{name: name + "(" for name in ("sin", "cos", "tan", "sin⁻¹", "cos⁻¹", "tan⁻¹",
                                             "log", "ln", "√")}}

# Left block: scientific functions, one string per row (all dark "func" keys).
SCIENTIFIC_ROWS = ("sin cos tan", "sin⁻¹ cos⁻¹ tan⁻¹", "log ln eˣ", "√ x² xʸ", "ˣ√ 10ˣ π", "( ) e")
# Right block: editing keys, numbers and operators; '=' spans the last three columns.
KEYPAD_ROWS = ("◀ ▶ DEL AC", "7 8 9 ÷", "4 5 6 ×", "1 2 3 −", "0 . (−) +", "Ans =")
# Colour role of each keypad key (the style sheet colours keys by role); the rest are "num".
KEYPAD_ROLES = {"◀": "nav", "▶": "nav", "DEL": "clear", "AC": "clear", "÷": "op", "×": "op",
                "−": "op", "+": "op", "Ans": "func", "=": "equals"}

# PC key -> calculator key (the digit keys are added by keyboard_map).
KEYBOARD = keyboard_map({
    Qt.Key.Key_Return: "=", Qt.Key.Key_Enter: "=", Qt.Key.Key_Backspace: "DEL",
    Qt.Key.Key_Escape: "AC", Qt.Key.Key_Delete: "AC", Qt.Key.Key_Left: "◀", Qt.Key.Key_Right: "▶",
    Qt.Key.Key_Plus: "+", Qt.Key.Key_Minus: "−", Qt.Key.Key_Asterisk: "×", Qt.Key.Key_Slash: "÷",
    Qt.Key.Key_AsciiCircum: "xʸ", Qt.Key.Key_ParenLeft: "(", Qt.Key.Key_ParenRight: ")",
    Qt.Key.Key_Period: ".", Qt.Key.Key_Comma: ".", Qt.Key.Key_P: "π", Qt.Key.Key_E: "e",
})

# Design font sizes in pixels by key role (15 for the rest); resizeEvent scales them.
BUTTON_FONT = {"func": 14, "equals": 20, "mode": 13}
RESULT_FONT = 37


class CalculatorTab(QWidget):
    angle_mode_changed = pyqtSignal(str)    # "DEG" / "RAD"; the main window shows it in its status bar
    status_message = pyqtSignal(str)        # error text ("" when there is nothing to report)

    def __init__(self):
        super().__init__()
        self._engine = CalculatorEngine()
        self._buffer = ExpressionBuffer()
        self._showing_result = False        # True between '=' and the next key press
        self._caret_on = True               # blink state of the drawn cursor
        self._buttons = []                  # every key, for font scaling
        # Keys that act on the line instead of typing into it; every other key inserts text.
        self._commands = {"=": self._on_equals,
                          "AC": lambda: self._edit(self._buffer.clear),
                          "DEL": lambda: self._edit(self._buffer.delete),
                          "◀": lambda: self._edit(lambda: self._buffer.move(-1)),
                          "▶": lambda: self._edit(lambda: self._buffer.move(+1))}
        self._build_ui()
        self._refresh()
        # StrongFocus lets the tab receive PC keyboard input.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        # A timer toggles the caret every 550 ms to make it blink.
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._blink)
        self._timer.start(550)

    @property
    def angle_mode(self):
        """Current angle mode as text ("DEG" / "RAD")."""
        return self._engine.angle_mode.value

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        # Shared dark background and style sheet.
        style_page(self)

        # --- LCD: mode indicator, expression line, result line
        self._mode_label = mode_tag(self.angle_mode)

        # A read-only QTextEdit wraps long expressions over two lines.
        self._expression_view = QTextEdit()
        self._expression_view.setReadOnly(True)
        self._expression_view.setFrameStyle(QFrame.Shape.NoFrame)
        self._expression_view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._expression_view.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self._expression_view.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self._expression_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._expression_view.setFont(QFont("Consolas", 17))
        self._expression_view.setStyleSheet(f"background: transparent; color: {LCD_INK};")
        # Clicking in the expression moves the cursor there, like in a normal text box.
        self._expression_view.viewport().installEventFilter(self)
        self._expression_view.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        self._expression_view.setMinimumHeight(74)
        self._expression_view.setMaximumHeight(90)

        # Big bold result line, right-aligned like a real calculator (size set in resizeEvent).
        self._result_label = lcd_label(28, bold=True)
        self._result_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._result_label.setMinimumHeight(48)

        lcd = make_lcd(self._mode_label, self._expression_view, self._result_label)

        # DEG ⇄ RAD key with its caption on one row.
        toggle = make_key("DEG ⇄ RAD", "mode")
        toggle.clicked.connect(self._on_toggle_mode)
        self._buttons.append(toggle)
        mode_row = QHBoxLayout()
        mode_row.addWidget(caption("Angle mode:"))
        mode_row.addWidget(toggle)
        mode_row.addStretch(1)

        # --- keys: scientific block on the left, keypad on the right
        scientific, keypad = QGridLayout(), QGridLayout()
        for grid, rows in ((scientific, SCIENTIFIC_ROWS), (keypad, KEYPAD_ROWS)):
            for row, labels in enumerate(rows):
                for col, label in enumerate(labels.split()):
                    role = "func" if grid is scientific else KEYPAD_ROLES.get(label, "num")
                    # Expanding keys fill their grid cell; the font is sized in resizeEvent.
                    button = make_key(label, role, expanding=True)
                    # name=label freezes the current label inside the lambda (a loop pitfall).
                    button.clicked.connect(lambda _=False, name=label: self._on_key(name))
                    grid.addWidget(button, row, col, 1, 3 if label == "=" else 1)
                    self._buttons.append(button)
        keys = QHBoxLayout()
        # 3 : 4 width ratio keeps both blocks' keys about the same size.
        keys.addLayout(scientific, 3)
        keys.addSpacing(10)
        keys.addLayout(keypad, 4)

        self._status = make_status_label()

        # Stack everything top to bottom; the keys take the spare height.
        layout = QVBoxLayout(self)
        layout.addWidget(lcd)
        layout.addLayout(mode_row)
        layout.addLayout(keys, 1)
        layout.addWidget(self._status)

    # ------------------------------------------------------------- slots
    def _on_key(self, label):
        """Single slot for every button: look up what the key does and do it."""
        command = self._commands.get(label)
        if command is not None:
            command()
        else:
            self._on_insert(KEY_TEXT.get(label, label), label in CHAIN_KEYS)

    def _on_insert(self, token, chain):
        try:
            if self._showing_result:
                # After '=', typing starts a fresh expression...
                self._buffer.clear()
                if chain:                       # ...unless it is an operator: "= then +" continues from Ans
                    self._buffer.insert("Ans")
                self._showing_result = False
            self._buffer.insert(token)
            self._set_status("Ready")
        except CalculatorError as err:
            self._show_error(err)
        self._refresh()

    def _on_equals(self):
        # Nothing to do on an empty line or when the result is already shown.
        if self._buffer.is_empty or self._showing_result:
            return
        try:
            # All maths is done by the engine.
            value = self._engine.evaluate(self._buffer.text)
        except CalculatorError as err:
            self._show_error(err)
            return
        self._showing_result = True
        self._buffer.move_to_end()
        self._result_label.setText(CalculatorEngine.format_result(value))
        self._set_status("Ready")
        self._refresh(keep_result=True)

    def _edit(self, action):
        """AC, DEL, ◀, ▶ and mouse clicks: change the line, then go back to editing it.

        AC empties the line (Ans survives), DEL removes the key before the cursor.
        """
        self._showing_result = False
        action()
        self._set_status("Ready")
        self._refresh()

    def _on_toggle_mode(self):
        # Flip DEG <-> RAD using the shared AngleMode helper.
        self._engine.angle_mode = self._engine.angle_mode.toggled()
        mode = self.angle_mode
        self._mode_label.setText(mode)
        # Tell the main window so its status bar shows the new mode.
        self.angle_mode_changed.emit(mode)
        self._set_status(f"Angle mode: {mode}")

    # ------------------------------------------------------------- mouse
    def eventFilter(self, watched, event):
        """Left click on the expression line -> move the cursor to where you clicked."""
        if (watched is self._expression_view.viewport()
                and event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton):
            self._on_expression_clicked(event.position().toPoint())
            return True                         # handled: the text view must not react
        return super().eventFilter(watched, event)

    def _on_expression_clicked(self, point):
        # Character position under the mouse inside the drawn text.
        position = self._expression_view.cursorForPosition(point).position()
        if not self._showing_result and position > len(self._buffer.before_cursor):
            position -= 1                       # the drawn caret '│' is one extra character
        self._edit(lambda: self._buffer.move_to_offset(position))
        self.setFocus()                         # so the keyboard keeps working

    # ---------------------------------------------------------- keyboard
    def keyPressEvent(self, event):
        # Translate PC keys into the matching calculator keys.
        label = KEYBOARD.get(event.key())
        if label is not None:
            self._on_key(label)
        else:
            # Unknown keys go to Qt's default handling (e.g. Ctrl+Tab for the tab widget).
            super().keyPressEvent(event)

    # ------------------------------------------------------ resize scaling
    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Fonts follow the window size.
        scale = ui_scale(self)
        set_pixel_size(self._result_label, RESULT_FONT * scale)
        for button in self._buttons:
            set_pixel_size(button, BUTTON_FONT.get(button.property("role"), 15) * scale)

    # ----------------------------------------------------------- helpers
    def _show_error(self, err):
        """Casio-style: 'Math ERROR' / 'Syntax ERROR' on the result line, details below."""
        self._showing_result = False
        self._result_label.setText(error_title(err))
        self._set_status(f"Error: {err}", error=True)
        self._refresh(keep_result=True)

    def _set_status(self, message, error=False):
        # Own status line, plus the main window's status bar (errors only).
        set_status(self._status, message, error)
        self.status_message.emit(message if error else "")

    def _refresh(self, keep_result=False):
        """Redraw the expression line (with cursor); reset the result line when editing."""
        if not keep_result:
            self._result_label.setText("0" if self._buffer.is_empty else "")
        # Show the caret immediately after any change, then let it blink again.
        self._caret_on = True
        self._draw_expression()

    def _blink(self):
        # No caret while a result is shown.
        if not self._showing_result:
            self._caret_on = not self._caret_on
            self._draw_expression()

    def _draw_expression(self):
        # Escape the text so symbols like '<' cannot be read as HTML tags.
        before = html.escape(self._buffer.before_cursor)
        after = html.escape(self._buffer.after_cursor)
        if self._showing_result:
            body = before + after
        else:
            # The caret is "hidden" by drawing it in the LCD background colour.
            caret_color = LCD_INK if self._caret_on else LCD_GREEN
            body = f'{before}<span style="color:{caret_color};">│</span>{after}'
        self._expression_view.setHtml(f'<div style="color:{LCD_INK};">{body}</div>')
        # Keep the end of a long expression in view.
        self._expression_view.moveCursor(QTextCursor.MoveOperation.End)
