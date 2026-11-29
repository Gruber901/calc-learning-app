"""Keep tests away from the user's real settings and quiz history.

The level (app/level.py) and the Custom flashcard deck are read from a throwaway .ini file and quiz history goes to a
temp folder. Before each test both are reset: the level is unset (so it reads "both"
and nothing is filtered), no Custom deck is saved, and there is no history.
Session-scoped, so module-scoped fixtures that build screens are covered too.
"""
import pytest
from PySide6.QtCore import QSettings

from app import level, quiz
from app.widgets import deck_picker


@pytest.fixture(scope="session", autouse=True)
def _isolated_files(tmp_path_factory):
    d = tmp_path_factory.mktemp("app_data")
    ini = str(d / "settings.ini")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(level, "_settings", lambda: QSettings(ini, QSettings.IniFormat))
        mp.setattr(deck_picker, "_settings", lambda: QSettings(ini, QSettings.IniFormat))
        mp.setattr(quiz, "history_path", lambda: d / "quiz_history.json")
        yield d


@pytest.fixture(autouse=True)
def fresh_state(_isolated_files):
    """Unset level and empty history at the start of every test."""
    level._settings().remove(level.KEY)
    level._settings().remove(deck_picker.KEY)       # no saved Custom deck
    level._settings().sync()
    quiz.history_path().unlink(missing_ok=True)
    yield _isolated_files
