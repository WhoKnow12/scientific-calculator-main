"""GUI tests (pytest-qt): real clicks and key presses on each tab, run without a screen.
Each tab's tests belong to its owner: calculator and window Member 2, solver and converter Member 4,
plotter Member 6."""
import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QPushButton, QToolButton

from gui.calculator_tab import CalculatorTab
from gui.converter_tab import ConverterTab
from gui.main_window import MainWindow
from gui.plottertab import PlotterTab
from gui.solvertab import SolverTab


def key(widget, text):
    """The key (QPushButton) of ``widget`` whose label is ``text``."""
    return next(b for b in widget.findChildren(QPushButton) if b.text() == text)


def press(qtbot, widget, *labels):
    """Click the keys with these labels, in order."""
    for label in labels:
        qtbot.mouseClick(key(widget, label), Qt.MouseButton.LeftButton)


# ------------------------------------------------------------- calculator tab
@pytest.fixture
def calc(qtbot):
    tab = CalculatorTab()
    qtbot.addWidget(tab)
    return tab


def test_calculator_clicks(qtbot, calc):
    press(qtbot, calc, "2", "+", "3", "×", "4", "=")
    assert calc._result_label.text() == "14"


def test_calculator_pc_keyboard(qtbot, calc):
    for k in (Qt.Key.Key_2, Qt.Key.Key_AsciiCircum, Qt.Key.Key_1, Qt.Key.Key_0, Qt.Key.Key_Return):
        qtbot.keyClick(calc, k)
    assert calc._result_label.text() == "1024"


def test_operator_after_equals_continues_from_ans(qtbot, calc):
    press(qtbot, calc, "5", "+", "3", "=", "×", "2")
    assert calc._buffer.text == "Ans×2"
    press(qtbot, calc, "=")
    assert calc._result_label.text() == "16"


def test_digit_after_equals_starts_a_new_line(qtbot, calc):
    press(qtbot, calc, "5", "=", "7")
    assert calc._buffer.text == "7"


def test_ac_clears_the_line_but_keeps_ans(qtbot, calc):
    press(qtbot, calc, "9", "=", "AC", "Ans", "+", "1", "=")
    assert calc._result_label.text() == "10"


def test_del_and_cursor_keys(qtbot, calc):
    press(qtbot, calc, "1", "2", "3", "◀", "DEL")
    assert calc._buffer.text == "13"


def test_function_key_opens_a_bracket(qtbot, calc):
    press(qtbot, calc, "sin", "3", "0", "=")          # sin(30 = 0.5 in degree mode
    assert calc._buffer.text == "sin(30" and calc._result_label.text() == "0.5"


def test_math_error_is_shown_casio_style(qtbot, calc):
    press(qtbot, calc, "1", "÷", "0", "=")
    assert calc._result_label.text() == "Math ERROR"
    assert calc._status.text() == "Error: Division by zero is not allowed"


def test_syntax_error(qtbot, calc):
    press(qtbot, calc, "5", "+", "=")
    assert calc._result_label.text() == "Syntax ERROR"


def test_angle_mode_key_emits_signal(qtbot, calc):
    with qtbot.waitSignal(calc.angle_mode_changed) as signal:
        press(qtbot, calc, "DEG ⇄ RAD")
    assert signal.args == ["RAD"] and calc.angle_mode == "RAD"


# ---------------------------------------------------------------- solver tab
@pytest.fixture
def solver(qtbot):
    tab = SolverTab()
    qtbot.addWidget(tab)
    return tab


def fill(tab, *values):
    for box, value in zip(tab._edits, values):
        box.setText(value)


def test_solver_solves(qtbot, solver):
    fill(solver, "2", "1", "5", "1", "-1", "1")
    assert solver._eq1_label.text() == "2x + y = 5"       # live preview
    press(qtbot, solver, "SOLVE")
    assert solver._result_label.text() == "x = 2   y = 1"


def test_solver_accepts_expressions_in_boxes(qtbot, solver):
    fill(solver, "1/2", "0", "1", "0", "2π", "π")
    press(qtbot, solver, "SOLVE")
    assert solver._result_label.text() == "x = 2   y = 0.5"


def test_solver_parallel_lines(qtbot, solver):
    fill(solver, "1", "2", "3", "2", "4", "7")
    press(qtbot, solver, "SOLVE")
    assert solver._result_label.text() == "Math ERROR"


def test_solver_names_an_empty_box(qtbot, solver):
    fill(solver, "2", "1", "", "1", "-1", "1")
    press(qtbot, solver, "SOLVE")
    assert solver._result_label.text() == "Syntax ERROR"
    assert "'c₁' is empty" in solver._status.text()


def test_solver_ac_clears_everything(qtbot, solver):
    fill(solver, "2", "1", "5", "1", "-1", "1")
    press(qtbot, solver, "AC")
    assert all(box.text() == "" for box in solver._edits)


# ------------------------------------------------------------- converter tab
@pytest.fixture
def converter(qtbot):
    tab = ConverterTab()
    qtbot.addWidget(tab)
    return tab


def test_converter_starts_with_one_cm_in_inches(converter):
    assert converter._input_label.text() == "1 cm"
    assert converter._result_label.text() == "0.3937007874 in"


def test_converter_keypad_and_rules(qtbot, converter):
    press(qtbot, converter, "AC", "2", ".", "5", ".", "4")       # second '.' is ignored
    assert converter._input_label.text() == "2.54 cm"
    assert converter._result_label.text() == "1 in"


def test_converter_pc_keyboard(qtbot, converter):
    for k in (Qt.Key.Key_Escape, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_Backspace, Qt.Key.Key_Minus):
        qtbot.keyClick(converter, k)
    assert converter._input_label.text() == "-1 cm"


def test_converter_swap(qtbot, converter):
    press(qtbot, converter, "⇄")
    assert (converter._from_box.currentText(), converter._to_box.currentText()) == ("in", "cm")


def test_converter_category_change_and_absolute_zero(qtbot, converter):
    converter._category_box.setCurrentText("Temperature")
    assert (converter._from_box.currentText(), converter._to_box.currentText()) == ("°C", "°F")
    press(qtbot, converter, "AC", "1", "0", "0")
    assert converter._result_label.text() == "212 °F"
    press(qtbot, converter, "AC", "3", "0", "0", "(−)")
    assert converter._result_label.text() == "Math ERROR"


# --------------------------------------------------------------- plotter tab
@pytest.fixture
def plotter(qtbot):
    tab = PlotterTab()
    qtbot.addWidget(tab)
    return tab


def test_plotter_draws_on_start(plotter):
    assert plotter._status.text().startswith("Plotted f(x) = sin(x)")
    assert len(plotter._canvas._curve.get_xdata()) >= 1000


REQUIRED_FUNCTIONS = ["f(x) = x", "f(x) = x^2", "f(x) = x^3", "f(x) = sin(x)", "f(x) = cos(x)",
                      "f(x) = e^x", "f(x) = ln(x)"]          # the seven plots the project handout requires


@pytest.mark.parametrize("function", REQUIRED_FUNCTIONS)
def test_every_required_function_is_a_preset_and_plots(qtbot, plotter, function):
    box = plotter._function_box
    assert function in [box.itemText(i) for i in range(box.count())]
    box.setCurrentText(function)
    press(qtbot, plotter, "PLOT")
    assert plotter._info_label.text().startswith(function)     # the new graph is on screen
    assert not plotter._status.text().startswith("Input ERROR")


def test_plotter_deg_switch_converts_trig_limits(qtbot, plotter):
    press(qtbot, plotter, "DEG")
    assert (plotter._start_edit.text(), plotter._end_edit.text()) == ("0", "360")
    assert "limits converted to degrees" in plotter._status.text()
    press(qtbot, plotter, "RAD")
    assert (plotter._start_edit.text(), plotter._end_edit.text()) == ("0", "2π")


def test_plotter_deg_switch_keeps_non_trig_limits(qtbot, plotter):
    plotter._function_box.setCurrentText("f(x) = x^2")
    press(qtbot, plotter, "PLOT", "DEG")
    assert (plotter._start_edit.text(), plotter._end_edit.text()) == ("0", "2π")


def test_plotter_typo_keeps_the_previous_graph(qtbot, plotter):
    before = plotter._info_label.text()
    plotter._function_box.setCurrentText("sinn(x)")
    qtbot.keyClick(plotter._function_box.lineEdit(), Qt.Key.Key_Return)
    assert plotter._status.text().startswith("Input ERROR")
    assert plotter._info_label.text() == before


def test_plotter_enter_does_not_autocomplete_to_a_preset(qtbot, plotter):
    plotter._function_box.setCurrentText("f(x) = x")
    qtbot.keyClick(plotter._function_box.lineEdit(), Qt.Key.Key_Return)
    assert plotter._info_label.text().startswith("f(x) = x ")


# ---------------------------------------------------------------- main window
@pytest.fixture
def window(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    return win


def arrows(win):
    found = {b.text(): b for b in win.findChildren(QToolButton) if b.objectName() == "tabNav"}
    return found["‹"], found["›"]


def test_window_has_four_tabs(window):
    titles = [window._tabs.tabText(i) for i in range(window._tabs.count())]
    assert titles == ["Scientific Calculator", "Equation Solver", "Function Plotter", "Unit Converter"]


def test_tab_arrows(qtbot, window):
    prev, nxt = arrows(window)
    assert not prev.isEnabled() and nxt.isEnabled()
    for _ in range(3):
        qtbot.mouseClick(nxt, Qt.MouseButton.LeftButton)
    assert window._tabs.currentIndex() == 3
    assert prev.isEnabled() and not nxt.isEnabled()


def test_status_bar_follows_the_angle_mode(qtbot, window):
    press(qtbot, window._calculator_tab, "DEG ⇄ RAD")
    labels = [w.text() for w in window.statusBar().findChildren(QLabel)]
    assert "RAD" in labels


# ---------------------------------------------------------------- main.py
def test_main_builds_and_shows_the_window(qapp, monkeypatch):
    import main
    # Reuse pytest-qt's application and skip the blocking event loop.
    monkeypatch.setattr(main, "QApplication", lambda argv: qapp)
    monkeypatch.setattr(qapp, "exec", lambda: 0)
    with pytest.raises(SystemExit) as stop:
        main.main()
    assert stop.value.code == 0
    assert any(isinstance(w, MainWindow) and w.isVisible() for w in qapp.topLevelWidgets())
