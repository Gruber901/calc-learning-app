"""Keep tests away from the user's real settings, quiz history and flashcards.

The level (app/level.py) and the Custom flashcard deck are read from a throwaway .ini
file; quiz history and the user's own flashcards go to a temp folder. Before each test
all of it is reset: the level is unset (so it reads "calc2", which is everything, and nothing is filtered), no
Custom deck is saved, and there is no history and no card of the user's own.
Session-scoped, so module-scoped fixtures that build screens are covered too.

There is one QApplication for the whole run, held here. (Test files that call
`QApplication.instance() or QApplication([])` get this one.) Leftover widgets are
deleted at the end, while it's still alive: otherwise Python can destroy the app
before the widgets at exit, and Qt aborts with 0xC0000409 after every test has passed.
"""
import gc

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QSettings
from PySide6.QtWidgets import QApplication

from app import feedback, level, quiz, user_cards
from app.widgets import deck_picker

_APP = QApplication.instance() or QApplication([])


def pytest_sessionfinish(session, exitstatus):
    for w in QApplication.topLevelWidgets():
        w.close()
        w.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    QApplication.processEvents()
    gc.collect()


@pytest.fixture(scope="session", autouse=True)
def _isolated_files(tmp_path_factory):
    d = tmp_path_factory.mktemp("app_data")
    ini = str(d / "settings.ini")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(level, "_settings", lambda: QSettings(ini, QSettings.IniFormat))
        mp.setattr(deck_picker, "_settings", lambda: QSettings(ini, QSettings.IniFormat))
        mp.setattr(quiz, "history_path", lambda: d / "quiz_history.json")
        mp.setattr(user_cards, "cards_path", lambda: d / "user_cards.json")
        mp.setattr(feedback, "app_data_dir", lambda: d)         # feedback outboxes
        yield d


@pytest.fixture(autouse=True)
def fresh_state(_isolated_files):
    """Unset level and empty history at the start of every test."""
    level._settings().remove(level.KEY)
    level._settings().remove(deck_picker.KEY)       # no saved Custom deck
    level._settings().sync()
    quiz.history_path().unlink(missing_ok=True)
    user_cards.cards_path().unlink(missing_ok=True)
    yield _isolated_files
