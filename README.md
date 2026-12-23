# Scientific Calculator – EE202 (Final Checkpoint)

Casio-style scientific calculator with an equation solver, function plotter and unit converter.

Run: `pip install -r requirements.txt` then `python main.py`

Test: `pip install -r requirements-dev.txt` then `pytest`

Percentage 'pytest --cov=core --cov=gui'

## Structure
- `core/` – logic, no PyQt: `CalculatorEngine`, `AngleMode`, `ExpressionParser`,
  `ExpressionBuffer`, `validate_expression`, `EquationSolver`, `FunctionPlotter`,
  `UnitConverter` (metric <-> US customary), exceptions
- `gui/` – PyQt6: `MainWindow`, `CalculatorTab`, `SolverTab`, `PlotterTab`, `ConverterTab`
  - `gui/theme.py` – the one colour palette and style sheet every tab uses
  - `gui/widgets.py` – shared helpers (LCD frame, keys, keyboard table, status line, font scaling,
    error titles)

- `tests/` – pytest suite, one file per module (`test_calculator_engine.py`, `test_expression_parser.py`,
  `test_expression_buffer.py`, `test_input_validator.py`, `test_equation_solver.py`,
  `test_unit_converter.py`, `test_function_plotter.py`, `test_exceptions.py`) plus `test_gui.py`, which
  clicks keys and types on every tab with pytest-qt (no screen needed)

## Tests
- `pytest` runs everything (about 3 seconds); `pytest tests/test_equation_solver.py` runs one file;
  `pytest -k tan` runs the tests whose name contains "tan".
- GUI tests run off-screen (`QT_QPA_PLATFORM=offscreen` is set in `tests/conftest.py`).
- One test is marked `xfail` on purpose: `3ˣ√−8` (a signed number right after ˣ√ without brackets)
  is a known syntax limitation; `3ˣ√(−8)` works and is tested.

## Using it
- **Tab arrows** – the small ‹ › buttons at the right end of the tab bar step to the
  previous / next tab. They grey out on the first and last tab.
- **Plotter function** – type any expression in x in the Function box, e.g.
  `sin(2x) + x^2`, `f(x) = 1/x`, `x sin(x)`, `sqrt(x)`, `e^(-x^2)`, then press Enter or
  PLOT. The drop-down holds the seven required functions (x, x², x³, sin x, cos x, eˣ, ln x)
  plus tan x, 1/x and sin(2x) + x^2. The text is read by the calculator's
  own expression parser, so everything the calculator accepts works here (π, e, √, ², ³,
  ˣ√, log, ln, sin⁻¹ …, implicit multiplication such as `2x` or `3(x+1)`). A typo is
  reported on the status line and the previous graph stays on screen.
- **Asymptotes and jumps** – points where the maths fails (1/0, ln of a negative number)
  are left out, and the curve is cut wherever it shoots off to infinity (tan(x), 1/x,
  1/x²) or jumps, so no false vertical lines are drawn. The y view ignores the huge
  values next to an asymptote; Pan / Zoom still reach them.
- **Plotter angle unit** – the RAD / DEG switch under the interval decides whether
  trig functions read x in radians or degrees. Switching converts the limits
  (0 … 2π ⇄ 0 … 360) when the function uses sin, cos or tan, and the x-axis shows
  π or degree ticks to match.

## Team (Work Assignment)
| Member | Name | Files |
|---|---|---|
| 1 | Khalid Alghamdi | `core/calculator_engine.py`, `core/expression_buffer.py`, `core/input_validator.py` |
| 2 | Mohammed Alesayi | `gui/main_window.py`, `gui/calculator_tab.py`, `main.py` |
| 3 | Khalid Alsulami | `core/equation_solver.py`, `core/expression_parser.py` |
| 4 | Ghassan | `gui/solvertab.py`, `gui/converter_tab.py`, `gui/theme.py` |
| 5 | Faris Fallatah | `core/function_plotter.py`, `core/unit_converter.py`, `core/exceptions.py` |
| 6 | Faris Alsulami | `gui/plottertab.py`, `gui/plot_canvas.py`, `gui/widgets.py` |
