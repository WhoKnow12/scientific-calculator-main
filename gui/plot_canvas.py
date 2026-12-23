"""Matplotlib canvas for the plotter tab (Member 6). Draws only; calculates nothing.

Coloured like the calculator LCD: green-grey paper, dark ink. When x is an angle the
x-axis gets angle-friendly ticks: multiples of π in radians, multiples of 15°/30°/90° in degrees.
The y view comes from PlotData.y_range, so asymptote spikes do not squash the curve.
"""
import math

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import AutoLocator, FuncFormatter, Locator, ScalarFormatter

from core.function_plotter import format_pi_multiple
from gui.theme import LCD_GREEN, LCD_INK

GRID_COLOR = "#8a9a78"      # slightly darker green, so the grid stays quiet
MAX_TICKS = 7               # angle ticks are spread out so at most this many steps are shown

# Smallest tick step for each angle unit; bigger steps are this value doubled again and again.
_BASE_STEP = {"rad": math.pi / 4, "deg": 15.0}
# Axis titles for each kind of x value.
_X_TITLES = {"rad": "x (rad)", "deg": "x (°)", "": "x"}
# Tick text for each angle unit: π fractions (else a short decimal) in radians, n° in degrees.
_TICK_LABELS = {"rad": lambda value, _position: format_pi_multiple(value) or f"{value:.3g}",
                "deg": lambda value, _position: f"{value:g}°"}


class AngleLocator(Locator):
    """Places ticks on 'nice' angles, and re-chooses them whenever the view is zoomed or panned."""

    def __init__(self, unit):
        self._base = _BASE_STEP[unit]
        # Fallback for views too narrow to hold two nice angles.
        self._auto = AutoLocator()

    def set_axis(self, axis):
        # The fallback locator needs to know the axis too.
        super().set_axis(axis)
        self._auto.set_axis(axis)

    def __call__(self):
        # Matplotlib calls this to ask for tick positions in the current view.
        return self.tick_values(*self.axis.get_view_interval())

    def tick_values(self, vmin, vmax):
        low, high = sorted((vmin, vmax))
        span = high - low
        # If not even two base steps fit, ordinary decimal ticks are more useful.
        if span < 2 * self._base:
            return self._auto.tick_values(low, high)
        # Double the step until the number of ticks is small enough to read.
        step = self._base
        while span / step > MAX_TICKS:
            step *= 2
        # First and last multiples of the step inside the view.
        first = math.ceil(low / step) * step
        count = int(math.floor((high - first) / step + 1e-9)) + 1
        return first + step * np.arange(count)


class PlotCanvas(FigureCanvasQTAgg):
    """A Matplotlib figure that can be placed inside a PyQt layout like any widget.

    The axes, curve and axis lines are created and styled once; each new plot only swaps
    the curve's data, the limits, the tick style and the title, then redraws.
    """

    def __init__(self, parent=None):
        # "constrained" layout keeps labels inside the figure when the window is resized.
        figure = Figure(figsize=(6, 4), layout="constrained", facecolor=LCD_GREEN)
        super().__init__(figure)
        self.setParent(parent)
        axes = self._axes = figure.add_subplot(111)
        # LCD look: same paper colour, dark ink, thin frame (saved images get it too).
        axes.set_facecolor(LCD_GREEN)
        axes.set_ylabel("f(x)", color=LCD_INK, fontsize=10)
        axes.tick_params(colors=LCD_INK, labelsize=9)
        for spine in axes.spines.values():
            spine.set_color(LCD_INK)
        axes.grid(True, color=GRID_COLOR, linewidth=0.7)
        self._curve, = axes.plot([], [], linewidth=2.2, color=LCD_INK)   # NaN gaps are not drawn
        # The x and y axes through the origin; the view limits decide whether they are seen.
        axes.axhline(0, color=LCD_INK, linewidth=0.9)
        axes.axvline(0, color=LCD_INK, linewidth=0.9)
        self._x_unit = None
        self._set_x_unit("")

    def _set_x_unit(self, x_unit):
        """Axis title and ticks for x: π / degree ticks for angles, normal ticks otherwise."""
        if x_unit == self._x_unit:
            return
        self._x_unit = x_unit
        axis = self._axes.xaxis
        axis.set_label_text(_X_TITLES[x_unit], color=LCD_INK, fontsize=10)
        if x_unit in _BASE_STEP:
            axis.set_major_locator(AngleLocator(x_unit))
            axis.set_major_formatter(FuncFormatter(_TICK_LABELS[x_unit]))
        else:
            axis.set_major_locator(AutoLocator())
            axis.set_major_formatter(ScalarFormatter())

    def draw_plot(self, data):
        """Show a PlotData (from core.function_plotter) in place of the previous graph."""
        self._curve.set_data(data.xs, data.ys)
        self._axes.set_xlim(data.start, data.end)
        self._axes.set_ylim(*data.y_range)
        self._set_x_unit(data.x_unit)
        self._axes.set_title(f"{data.label}\nInterval: {data.interval_text}", color=LCD_INK, fontsize=10)
        self.draw_idle()
