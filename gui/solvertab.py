"""Equation Solver tab (Member 4). GUI only: the maths lives in core.equation_solver.

Same look as the calculator: green LCD on top (live equations + result), dark keys below.
Solves   a1·x + b1·y = c1   and   a2·x + b2·y = c2.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from core.calculator_engine import CalculatorEngine
from core.equation_solver import EquationSolver, LinearEquation
from core.exceptions import CalculatorError
from gui.widgets import (caption, error_title, lcd_label, make_key, make_lcd, make_status_label,
                         mode_tag, set_pixel_size, set_status, style_page, ui_scale)

RESULT_FONT = 30         # design size of the "x = …  y = …" line (scaled with the window)
# (placeholder inside the box, text shown after it)
FIELDS = (("a₁", "x +"), ("b₁", "y ="), ("c₁", ""), ("a₂", "x +"), ("b₂", "y ="), ("c₂", ""))


class SolverTab(QWidget):
    def __init__(self):
        super().__init__()
        self._solver = EquationSolver()
        self._engine = CalculatorEngine()    # private engine: lets boxes hold 1/2, 2π ... without touching Ans
        self._edits = []                     # the six coefficient boxes, in FIELDS order
        self._build_ui()
        self._update_preview()

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        # Shared dark background and style sheet.
        style_page(self)

        # --- LCD: mode tag, the two equations, the result
        self._eq1_label = lcd_label(17)
        self._eq2_label = lcd_label(17)
        self._result_label = lcd_label(28, bold=True)
        self._result_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._result_label.setMinimumHeight(48)
        lcd = make_lcd(mode_tag("SOLVE"), self._eq1_label, self._eq2_label, self._result_label)

        # --- inputs: a title row and an input row per equation
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(10)
        for row, name in enumerate(("Equation 1", "Equation 2")):
            grid.addWidget(caption(name), row * 2, 0, 1, 6)
            # Three boxes per equation: a, b and c, each followed by its "x +" / "y =" text.
            for i in range(3):
                placeholder, suffix = FIELDS[row * 3 + i]
                edit = QLineEdit()
                edit.setAlignment(Qt.AlignmentFlag.AlignRight)
                edit.setPlaceholderText(placeholder)
                # Live preview while typing; Enter solves straight away.
                edit.textChanged.connect(self._update_preview)
                edit.returnPressed.connect(self._on_solve)
                self._edits.append(edit)
                grid.addWidget(edit, row * 2 + 1, i * 2)
                grid.addWidget(caption(suffix), row * 2 + 1, i * 2 + 1)
        # Only the box columns stretch; the suffix columns stay as narrow as their text.
        for col in (0, 2, 4):
            grid.setColumnStretch(col, 1)

        # --- keys (same roles as the calculator keys)
        solve = make_key("SOLVE", "equals", 20, min_height=54, expanding=True)
        solve.clicked.connect(self._on_solve)
        clear = make_key("AC", "clear", 16, min_height=54, expanding=True)
        clear.clicked.connect(self._on_clear)
        keys = QHBoxLayout()
        keys.addWidget(clear, 1)
        keys.addWidget(solve, 3)

        self._status = make_status_label("Enter the six coefficients")

        # The stretch pushes the keys to the bottom of the tab.
        layout = QVBoxLayout(self)
        layout.addWidget(lcd)
        layout.addSpacing(8)
        layout.addLayout(grid)
        layout.addStretch(1)
        layout.addLayout(keys)
        layout.addWidget(self._status)

    # ------------------------------------------------------------- slots
    def _update_preview(self, *_):
        """Show the equations on the LCD while typing; empty boxes count as 0."""
        for label, offset in ((self._eq1_label, 0), (self._eq2_label, 3)):
            try:
                values = [self._read(offset + i, strict=False) for i in range(3)]
                label.setText(str(LinearEquation(*values)))
            except CalculatorError:
                label.setText("…")                               # something half-typed
        # Any edit makes the old answer out of date.
        self._result_label.setText("")

    def _on_solve(self):
        """Read the six boxes, solve, show x and y (or a Casio-style error)."""
        try:
            values = [self._read(i) for i in range(6)]
            x, y = self._solver.solve(LinearEquation(*values[:3]), LinearEquation(*values[3:]))
        except CalculatorError as err:
            # "Math ERROR" for parallel lines, "Syntax ERROR" for bad box contents.
            self._result_label.setText(error_title(err))
            set_status(self._status, f"Error: {err}", error=True)
            return
        fmt = CalculatorEngine.format_result
        self._result_label.setText(f"x = {fmt(x)}   y = {fmt(y)}")
        set_status(self._status, "Solved with Cramer's rule")

    def _on_clear(self):
        # Emptying the boxes also refreshes the preview through textChanged.
        for edit in self._edits:
            edit.clear()
        self._update_preview()
        set_status(self._status, "Enter the six coefficients")

    # ----------------------------------------------------------- helpers
    def _read(self, index, strict=True):
        """Number in box ``index``. Expressions such as 1/2 are allowed; empty = 0 when not strict."""
        text = self._edits[index].text().strip()
        # The live preview treats an empty box as 0; solving needs every box filled.
        if not text and not strict:
            return 0.0
        # Shared helper: evaluates the text and names the box (a₁ ...) in any error message.
        return self._engine.evaluate_input(text, FIELDS[index][0])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Only the result line scales; the inputs keep a fixed, comfortable size.
        set_pixel_size(self._result_label, RESULT_FONT * ui_scale(self))
