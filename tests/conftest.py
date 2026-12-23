"""Shared pytest setup for every test file."""
import os

# GUI tests run without opening real windows (also works on CI servers with no screen).
# Set before PyQt6 is imported anywhere.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
