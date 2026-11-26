# app/paths.py
"""Where the app keeps per-user files (math cache, log)."""
import os
from pathlib import Path

APP_NAME = "CalcLearningApp"


def app_data_dir():
    """%LOCALAPPDATA%\\CalcLearningApp on Windows, ~/.cache/CalcLearningApp elsewhere."""
    base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), ".cache")
    d = Path(base) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d
