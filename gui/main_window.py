"""Main window with a tab widget (Member 2)."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QTabWidget, QToolButton, QWidget

from gui.calculator_tab import CalculatorTab
from gui.converter_tab import ConverterTab
from gui.plottertab import PlotterTab
from gui.solvertab import SolverTab
from gui.theme import TAB_NAV_STYLE


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Scientific Calculator")
        self.resize(660, 745)   # same size the calculator was designed for
        self.setMinimumSize(600, 665)
        # Each tab is a self-contained widget with its own logic object; the tab widget keeps
        # them alive, so only the calculator (whose signals feed the status bar) is stored.
        self._tabs = QTabWidget()
        self._calculator_tab = CalculatorTab()
        for tab, title in ((self._calculator_tab, "Scientific Calculator"),
                           (SolverTab(), "Equation Solver"), (PlotterTab(), "Function Plotter"),
                           (ConverterTab(), "Unit Converter")):
            self._tabs.addTab(tab, title)
        self._build_tab_arrows()
        self.setCentralWidget(self._tabs)
        # Status bar: calculator error messages on the left, angle mode on the right.
        self.statusBar().setSizeGripEnabled(False)
        angle_label = QLabel(self._calculator_tab.angle_mode)
        self.statusBar().addPermanentWidget(angle_label)
        self._calculator_tab.angle_mode_changed.connect(angle_label.setText)
        self._calculator_tab.status_message.connect(self.statusBar().showMessage)

    def _build_tab_arrows(self):
        """Small ‹ › buttons in the tab bar's right corner; they grey out at the first and last tab."""
        self._prev_tab_button = self._arrow("‹", "Previous tab", -1)
        self._next_tab_button = self._arrow("›", "Next tab", +1)
        corner = QWidget()
        corner.setStyleSheet(TAB_NAV_STYLE)
        row = QHBoxLayout(corner)
        # A little margin keeps the arrows from touching the window edge and the tabs.
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(3)
        row.addWidget(self._prev_tab_button)
        row.addWidget(self._next_tab_button)
        self._tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        # Whenever the tab changes (by arrow, click or Ctrl+Tab) the arrows are re-checked.
        self._tabs.currentChanged.connect(self._update_tab_arrows)
        self._update_tab_arrows()

    def _arrow(self, text, tip, step):
        # QToolButton is the small button type Qt uses for toolbars.
        button = QToolButton()
        button.setObjectName("tabNav")           # matched by TAB_NAV_STYLE
        button.setText(text)
        button.setToolTip(tip)
        # The arrows must not steal keyboard focus from the calculator.
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: self._step_tab(step))
        return button

    def _step_tab(self, step):
        """Move ``step`` tabs to the left (-1) or right (+1), stopping at the ends."""
        # Qt ignores an index outside the tabs (the arrow there is disabled anyway).
        self._tabs.setCurrentIndex(self._tabs.currentIndex() + step)
        # Give the new tab keyboard focus so typing works right away.
        self._tabs.currentWidget().setFocus()

    def _update_tab_arrows(self, *_):
        # Disable an arrow when there is no tab in its direction.
        index = self._tabs.currentIndex()
        self._prev_tab_button.setEnabled(index > 0)
        self._next_tab_button.setEnabled(index < self._tabs.count() - 1)
