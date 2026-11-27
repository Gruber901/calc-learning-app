# app/paths.py
"""Where the app's files are.

- resource_root(): read-only files that ship with the app (content, lessons, fonts, icon,
  prerendered math). The project folder when run from source; PyInstaller's unpacked
  bundle folder (sys._MEIPASS) when run as the built .exe.
- app_data_dir(): per-user files the app writes (caches, log, feedback outbox).
"""
import os
import sys
from pathlib import Path

APP_NAME = "CalcLearningApp"


def is_frozen():
    """True when running as the PyInstaller-built app."""
    return bool(getattr(sys, "frozen", False))


def resource_root():
    bundle = getattr(sys, "_MEIPASS", None)
    return Path(bundle) if bundle else Path(__file__).resolve().parent.parent


def app_data_dir():
    """%LOCALAPPDATA%\\CalcLearningApp on Windows, ~/.cache/CalcLearningApp elsewhere."""
    base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), ".cache")
    d = Path(base) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d
