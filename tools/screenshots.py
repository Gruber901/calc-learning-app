"""Capture the screenshots for the download page into site/screenshots/.

Run from the project root:  python -m tools.screenshots

Like tests/conftest.py, the level, Custom deck, window/last-lesson settings, quiz history
and your own cards are pointed at a temp folder first, so your real settings are never
read or changed and everything shows at the Calc 2 level (which includes Calc 1).
"""
import random
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from app import level, quiz, user_cards
from app.paths import resource_root
from app.styles import STYLESHEET
from app.widgets import deck_picker

OUT = resource_root() / "site" / "screenshots"
SIZE = (1280, 800)


def isolate(tmp):
    from app import main_window                      # its own QSettings: last lesson, geometry
    ini = str(tmp / "settings.ini")
    main_window.QSettings = lambda *_: QSettings(ini, QSettings.IniFormat)
    level._settings = lambda: QSettings(ini, QSettings.IniFormat)
    deck_picker._settings = lambda: QSettings(ini, QSettings.IniFormat)
    quiz.history_path = lambda: tmp / "quiz_history.json"
    user_cards.cards_path = lambda: tmp / "user_cards.json"


def pump(seconds=0.6):
    """Let layouts settle, math render and animations finish."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        time.sleep(0.02)


def main():
    random.seed(4)                                   # same flashcard/quiz picks every run
    isolate(Path(tempfile.mkdtemp(prefix="calc_shots_")))

    import main as app_main                          # its helpers: fonts and icon
    app = QApplication(sys.argv)
    app_main.load_icon(app)
    app_main.load_fonts()
    app.setStyleSheet(STYLESHEET)

    from app.main_window import MainWindow
    win = MainWindow()
    win.resize(*SIZE)
    win.show()
    pump(1.5)
    OUT.mkdir(parents=True, exist_ok=True)

    def shot(name):
        pump()
        win.grab().save(str(OUT / f"{name}.png"))
        print("saved", OUT / f"{name}.png")

    win.show_screen("home")
    shot("home")

    win.open_learn_lesson("taylor-series")
    pump(2)
    _scroll_lesson_to_figure(win.screens["learn"])
    shot("learn")

    win.show_screen("flashcards")
    pump()
    win.screens["flashcards"].card.flip()
    pump(1.2)                                        # let the flip animation finish
    shot("flashcards")

    win.show_screen("quiz")
    pump()
    quiz = win.screens["quiz"]
    quiz.start()
    pump()
    _answer_and_finish(quiz)
    pump(1.5)
    shot("quiz")

    win.open_graph_from_lesson("volume-revolution")
    pump(1.5)
    shot("graph")
    win.close()


def _scroll_lesson_to_figure(learn):
    """Scroll the lesson so its first worked example (with its graph) is in view."""
    from PySide6.QtWidgets import QScrollArea
    for area in learn.findChildren(QScrollArea):
        if area.isVisible() and area.widget() and area.widget().height() > area.height():
            area.verticalScrollBar().setValue(int(area.widget().height() * 0.22))


def _answer_and_finish(quiz):
    """Answer every question, missing the 1st and 4th, so the top of the results shows the
    score, the unit bars and a wrong pick in red next to the right answer in green."""
    for i, q in enumerate(quiz.questions):
        wrong = i in (0, 3)
        # a wrong pick just above the right one, so both fit on screen
        quiz.answers[i] = (q.answer - 1) % len(q.choices) if wrong else q.answer
    quiz.finish()


if __name__ == "__main__":
    main()
