"""The app tour (app/widgets/tour.py): every step finds its widget, the controls work,
and the tour leaves the user's settings alone."""
import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app import level
from app.widgets import deck_picker, tour


@pytest.fixture
def window(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    from app import main_window
    ini = str(tmp_path / "window.ini")        # MainWindow's own settings: last lesson, geometry
    monkeypatch.setattr(main_window, "QSettings", lambda *_: QSettings(ini, QSettings.IniFormat))
    w = main_window.MainWindow()
    w.resize(1100, 700)
    w.show()
    QApplication.processEvents()
    yield w
    if w.tour is not None:
        w.tour.skip()
    w.close()
    w.deleteLater()
    QApplication.processEvents()


def settle():
    for _ in range(5):
        QApplication.processEvents()


def current_key(w):
    return next(k for k, s in w.screens.items() if s is w.stack.currentWidget())


def step_index(name):
    return next(i for i, s in enumerate(tour.STEPS) if s.title == name)


def test_every_step_shows_its_target(window):
    t = window.start_tour()
    for i, step in enumerate(tour.STEPS):
        assert t.index == i
        settle()
        assert current_key(window) == step.screen
        host = t.host_for_step()
        if step.dialog:
            assert host is t.dialogs[step.dialog][0] and host.isVisible()
            assert t.bubble.parent() is t.dialogs[step.dialog][1]
        else:
            assert host is window and not t.dialogs
        found = t.current_targets()
        if step.target is None:
            assert t.hole_rect() is None
        else:
            assert found, f"step {i + 1} ({step.title}) has no visible target"
            hole = t.hole_rect()
            assert hole is not None
            for w in found:                          # the cut-out surrounds every target
                top_left = w.mapTo(host, w.rect().topLeft())
                assert hole.contains(top_left)
        assert t.bubble.isVisible(), f"step {i + 1} ({step.title}) has no bubble"
        assert host.rect().contains(t.bubble_rect())
        t.next()
    assert window.tour is None
    assert current_key(window) == "home"


def test_custom_steps_open_picker_then_editor(window):
    from app.widgets.card_editor import CardEditor
    from app.widgets.deck_picker import DeckPicker
    t = window.start_tour()
    t.go(step_index("Pick your cards"))
    picker = t.dialogs["picker"][0]
    assert isinstance(picker, DeckPicker) and not picker.isModal()
    t.go(step_index("Write a card"))
    editor = t.dialogs["editor"][0]
    assert isinstance(editor, CardEditor) and editor.parent() is picker
    assert editor.front.text() == tour.EXAMPLE_CARD[0]
    t.back()                                       # back to the picker: the editor closes
    settle()
    assert list(t.dialogs) == ["picker"] and not editor.isVisible()
    t.go(step_index("Quiz"))                       # off the dialogs: both close
    assert not t.dialogs and not picker.isVisible()


def test_skip_inside_a_dialog(window):
    t = window.start_tour()
    t.go(step_index("Live preview"))
    shade = t.dialogs["editor"][1]
    picker = t.dialogs["picker"][0]
    QTest.keyClick(shade, Qt.Key_Escape)           # Esc in the dialog is Skip, not Cancel
    assert window.tour is None and current_key(window) == "home"
    assert not picker.isVisible()


def test_closing_a_tour_dialog_ends_the_tour(window):
    t = window.start_tour()
    t.go(step_index("Pick your cards"))
    t.dialogs["picker"][0].close()
    settle()
    assert window.tour is None


def test_next_back_and_labels(window):
    t = window.start_tour()
    b = t.bubble
    assert not b.back_btn.isEnabled()
    assert b.count.text() == f"1 / {len(tour.STEPS)}"
    b.next_btn.click()
    assert t.index == 1 and b.back_btn.isEnabled()
    b.back_btn.click()
    assert t.index == 0
    QTest.keyClick(t, Qt.Key_Right)
    assert t.index == 1
    QTest.keyClick(t, Qt.Key_Left)
    assert t.index == 0
    t.go(len(tour.STEPS) - 1)
    assert b.next_btn.text() == "Done"
    b.next_btn.click()
    assert window.tour is None


def test_skip_and_escape_return_home(window):
    t = window.start_tour()
    t.go(step_index("Flashcard decks"))
    t.bubble.skip_btn.click()
    assert window.tour is None and current_key(window) == "home"

    t = window.start_tour()
    t.go(step_index("Graphs"))
    QTest.keyClick(t, Qt.Key_Escape)
    assert window.tour is None and current_key(window) == "home"


def test_overlay_blocks_screen_shortcuts(window):
    t = window.start_tour()
    i = step_index("Flashcard decks")             # flashcards: Space would flip the card
    t.go(i)
    fc = window.screens["flashcards"]
    before = fc.card.showing_back()
    QTest.keyClick(t, Qt.Key_Space)               # the tour takes it as Next
    assert t.index == i + 1
    assert fc.card.showing_back() == before


def test_settings_untouched(window):
    window.settings.setValue("learn/last_lesson", "ftc")
    from app.content import store
    picked = set(sorted(store().topics_by_id)[:2])
    deck_picker.save_selection(picked)
    level.set("calc1")
    t = window.start_tour()
    while window.tour is not None:
        settle()
        t.next()
    assert window.settings.value("learn/last_lesson") == "ftc"
    assert deck_picker.load_selection() == picked
    assert level.current() == "calc1"
    from app import user_cards
    assert user_cards.load() == []                # the example card was never saved
    assert window.screens["flashcards"]._category != "custom"


def test_see_it_uses_continue_lesson_with_graphs(window):
    window.settings.setValue("learn/last_lesson", "ftc")          # has graphs
    assert tour.tour_lesson(window) == "ftc"
    window.settings.setValue("learn/last_lesson", "partial-fractions")   # has none
    assert not window.screens["learn"].graphs_for("partial-fractions")
    assert tour.tour_lesson(window) == tour.FALLBACK_LESSON


def test_learn_and_quiz_put_back(window):
    window.open_learn_lesson("ftc")
    quiz_screen = window.screens["quiz"]
    quiz_screen.start()
    page = quiz_screen.stack.currentIndex()
    window.show_screen("home")
    t = window.start_tour()
    t.skip()
    t = window.start_tour()
    while window.tour is not None:
        t.next()
    assert quiz_screen.stack.currentIndex() == page
    window.show_screen("learn")
    settle()
    assert window.screens["learn"].current_lesson == "ftc"


def test_home_button_starts_tour(window):
    window.screens["home"].tour_btn.click()
    assert window.tour is not None and window.tour.index == 0


def test_no_offer_when_level_set(window, monkeypatch):
    calls = []
    monkeypatch.setattr(window, "offer_tour", lambda: calls.append(1) or False)
    level.set("calc2")
    window.ask_level_if_unset()
    assert calls == []
    assert window.tour is None


def test_offer_after_level_dialog(window, monkeypatch):
    from app import main_window
    monkeypatch.setattr(main_window.LevelDialog, "exec", lambda self: 0)
    monkeypatch.setattr(window, "offer_tour", lambda: True)
    window.ask_level_if_unset()                   # level unset in every test (conftest)
    assert window.tour is not None
