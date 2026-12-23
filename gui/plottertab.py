"""Function Plotter tab (Member 6). GUI only: numbers come from FunctionPlotter,
drawing is done by PlotCanvas.

Same look as the calculator: the graph sits inside the green LCD frame and the controls
are dark keys. The Function box takes any expression in x (``sin(2x) + x^2``,
``f(x) = 1/x`` ...) and keeps a few quick-fill presets in its drop-down; Enter or PLOT
draws it. Zoom / pan / home / save-image still use Matplotlib's own toolbar logic,
which is kept hidden and driven by our keys. A RAD / DEG switch chooses the unit that
trig functions read x in; switching converts the limits so the same curve stays on screen.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QButtonGroup, QComboBox, QGridLayout, QHBoxLayout, QLineEdit,
                             QSizePolicy, QVBoxLayout, QWidget)
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT

from core.calculator_engine import AngleMode
from core.exceptions import CalculatorError
from core.function_plotter import FunctionPlotter
from gui.plot_canvas import PlotCanvas
from gui.widgets import (caption, error_title, lcd_label, make_key, make_lcd, make_status_label,
                         mode_tag, set_status, style_page)

# Words used in status messages for each angle unit.
_UNIT_WORDS = {AngleMode.RADIANS: "radians", AngleMode.DEGREES: "degrees"}
# Quick-fill entries in the Function box's drop-down; anything else can be typed.
PRESETS = ("f(x) = x", "f(x) = x^2", "f(x) = x^3", "f(x) = sin(x)", "f(x) = cos(x)", "f(x) = e^x",
           "f(x) = ln(x)", "f(x) = tan(x)", "f(x) = 1/x", "f(x) = sin(2x) + x^2")


class PlotterTab(QWidget):
    def __init__(self):
        super().__init__()
        self._plotter = FunctionPlotter()    # starts in radians
        self._build_ui()
        self._on_plot()                      # start with a graph instead of an empty tab

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        # Shared dark background and style sheet.
        style_page(self)

        # --- LCD: mode tags, function/interval line, and the graph itself
        self._unit_tag = mode_tag(self._plotter.angle_mode.value)    # shows RAD or DEG
        tags = QHBoxLayout()
        tags.setSpacing(6)
        tags.addWidget(mode_tag("PLOT"))
        tags.addWidget(self._unit_tag)
        tags.addStretch(1)
        self._info_label = lcd_label(14)
        self._canvas = PlotCanvas(self)
        self._canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # Hidden Matplotlib toolbar: we only borrow its zoom / pan / home / save logic.
        self._toolbar = NavigationToolbar2QT(self._canvas, self)
        self._toolbar.setVisible(False)
        # The graph gets all the spare height inside the LCD.
        lcd = make_lcd(tags, self._info_label, self._canvas, stretch=self._canvas)

        # --- inputs: function, interval, angle unit
        # Editable: type any function of x, or pick a preset from the drop-down.
        self._function_box = QComboBox()
        self._function_box.setEditable(True)
        self._function_box.addItems(PRESETS)
        self._function_box.setCurrentText("f(x) = sin(x)")
        # Typed text never becomes a new list entry, and is never auto-completed to a preset
        # (typing "f(x) = x" must not turn into "f(x) = x^2" when Enter is pressed).
        self._function_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self._function_box.setCompleter(None)
        # With duplicates allowed Qt does not also emit 'activated' when Enter is pressed on
        # a preset's text, so returnPressed alone handles Enter and each plot is drawn once.
        self._function_box.setDuplicatesEnabled(True)
        self._function_box.lineEdit().setPlaceholderText("f(x) = sin(2x) + x^2")
        self._start_edit = QLineEdit("0")
        self._end_edit = QLineEdit("2π")
        for edit in (self._start_edit, self._end_edit):
            edit.setAlignment(Qt.AlignmentFlag.AlignRight)

        # RAD / DEG work like a two-position switch: a button group keeps exactly one checked.
        self._rad_button = make_key("RAD", "mode", 13, min_height=30, checkable=True)
        self._deg_button = make_key("DEG", "mode", 13, min_height=30, checkable=True)
        self._rad_button.setToolTip("Trig functions read x in radians")
        self._deg_button.setToolTip("Trig functions read x in degrees")
        self._rad_button.setChecked(True)        # the plotter starts in radians
        self._unit_group = QButtonGroup(self)
        unit_row = QHBoxLayout()
        unit_row.setSpacing(4)
        for button in (self._rad_button, self._deg_button):
            self._unit_group.addButton(button)
            unit_row.addWidget(button)
        unit_row.addStretch(1)

        # Grid: captions in columns 0 and 2, inputs in columns 1 and 3.
        controls = QGridLayout()
        controls.setHorizontalSpacing(8)
        controls.addWidget(caption("Function"), 0, 0)
        controls.addWidget(self._function_box, 0, 1, 1, 3)
        controls.addWidget(caption("From x ="), 1, 0)
        controls.addWidget(self._start_edit, 1, 1)
        controls.addWidget(caption("to x ="), 1, 2)
        controls.addWidget(self._end_edit, 1, 3)
        controls.addWidget(caption("Angle unit"), 2, 0)
        controls.addLayout(unit_row, 2, 1, 1, 3)
        controls.setColumnStretch(1, 1)
        controls.setColumnStretch(3, 1)

        # --- keys: view tools (dark), Save image (orange), Plot (blue, twice as wide)
        home = make_key("Home", "func", 14, min_height=44)
        self._pan_button = make_key("Pan", "func", 14, min_height=44, checkable=True)
        self._zoom_button = make_key("Zoom", "func", 14, min_height=44, checkable=True)
        save = make_key("📷 Save", "clear", 14, min_height=44)
        plot = make_key("PLOT", "equals", 18, min_height=44)
        keys = QHBoxLayout()
        for button in (home, self._pan_button, self._zoom_button, save, plot):
            keys.addWidget(button, 2 if button is plot else 1)

        hint = caption("Type any function of x, e.g. sin(2x) + x^2, 1/x or e^x, then press Enter "
                       "or PLOT. Limits can be numbers or expressions such as 2π or π/2. "
                       "Trig functions read x in the chosen angle unit; switching it converts the limits.")
        hint.setWordWrap(True)
        self._status = make_status_label()

        # The LCD (with the graph) takes all spare height.
        layout = QVBoxLayout(self)
        layout.addWidget(lcd, 1)
        layout.addLayout(controls)
        layout.addWidget(hint)
        layout.addLayout(keys)
        layout.addWidget(self._status)

        # Signals -> slots. Enter in any of the three boxes plots, like the PLOT key.
        plot.clicked.connect(self._on_plot)
        for edit in (self._function_box.lineEdit(), self._start_edit, self._end_edit):
            edit.returnPressed.connect(self._on_plot)
        self._function_box.activated.connect(self._on_plot)          # preset picked from the list
        self._unit_group.buttonClicked.connect(self._on_angle_unit)
        home.clicked.connect(self._toolbar.home)
        # Pan and Zoom are toggles inside Matplotlib's toolbar.
        self._pan_button.clicked.connect(lambda: self._use_tool(self._toolbar.pan))
        self._zoom_button.clicked.connect(lambda: self._use_tool(self._toolbar.zoom))
        # Matplotlib's save dialog (PNG, PDF, SVG ...): the 'take a picture' function.
        save.clicked.connect(self._toolbar.save_figure)

    # ------------------------------------------------------------- slots
    def _on_plot(self, *_):
        """Read the inputs, ask the plotter for the points, draw them. Returns True on success."""
        try:
            data = self._plotter.compute(self._function_box.currentText(),
                                         self._start_edit.text(), self._end_edit.text())
        except CalculatorError as err:
            # The previous graph stays visible; only the status line reports the problem.
            set_status(self._status, f"{error_title(err, 'Input ERROR')}: {err}", error=True)
            return False
        self._canvas.draw_plot(data)
        self._toolbar.update()               # forget the old zoom history for the new graph
        self._info_label.setText(f"{data.label}   {data.interval_text}")
        set_status(self._status, f"Note: {data.warning}" if data.warning
                   else f"Plotted {data.label} for {data.interval_text}")
        return True

    def _on_angle_unit(self, button):
        """RAD or DEG clicked: switch the unit, convert the limits for trig functions, redraw."""
        mode = AngleMode.DEGREES if button is self._deg_button else AngleMode.RADIANS
        # Clicking the already-active unit changes nothing.
        if mode is self._plotter.angle_mode:
            return
        # Only functions that feed x to sin/cos/tan treat it as an angle, so only their limits change.
        converted = self._plotter.takes_angle(self._function_box.currentText())
        if converted:
            try:
                start = self._plotter.convert_bound(self._start_edit.text(), mode)
                end = self._plotter.convert_bound(self._end_edit.text(), mode)
            except CalculatorError:
                # A half-typed limit cannot be converted; it is left exactly as typed.
                converted = False
        # Switch the unit first, so the new limit text is read in the new unit.
        self._plotter.angle_mode = mode
        self._unit_tag.setText(mode.value)
        if converted:
            self._start_edit.setText(start)
            self._end_edit.setText(end)
        # Redraw, then explain what the switch did (unless plotting reported an error).
        if self._on_plot():
            detail = (f"limits converted to {_UNIT_WORDS[mode]}" if converted
                      else f"trig functions now read x in {_UNIT_WORDS[mode]}")
            set_status(self._status, f"Angle unit: {mode.value} – {detail}")

    def _use_tool(self, toggle):
        """Pan or Zoom clicked: toggle it in the toolbar, then show which one is active
        (they exclude each other)."""
        toggle()
        mode = self._toolbar.mode.name
        self._pan_button.setChecked(mode == "PAN")
        self._zoom_button.setChecked(mode == "ZOOM")
