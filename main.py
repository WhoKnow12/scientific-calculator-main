"""Program entry point (Member 2): run `python main.py` to open the calculator window."""
import sys

from PyQt6.QtWidgets import QApplication

from gui.main_window import MainWindow


def main():
    # One Qt application per program; it owns the event loop.
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Same look on every desktop, whatever the system theme is.
    # Build and show the tabbed main window.
    window = MainWindow()
    window.show()
    # Start the event loop; its exit code goes back to the operating system.
    sys.exit(app.exec())


# Only start the app when this file is run directly, not when it is imported (e.g. by tests).
if __name__ == "__main__":
    main()
