"""Difficulty level (app/level.py) and the screens that follow it, plus the Quiz screen
driven offscreen from setup to results."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app import level, quiz
from app.content import iter_leaves, store
from app.search import search


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _offscreen(widget):
    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    widget.resize(1100, 800)
    widget.show()
    return widget


# --- the setting ---
def test_level_defaults_to_calc2_and_saves(qapp):
    assert not level.is_set() and level.current() == "calc2"
    assert level.includes("calc1") and level.includes("calc2")
    seen = []
    level.notifier().changed.connect(seen.append)
    try:
        level.set("calc2")
        level.set("calc2")                         # no change, no second signal
    finally:
        level.notifier().changed.disconnect(seen.append)
    assert level.is_set() and level.current() == "calc2" and seen == ["calc2"]
    assert level.includes("calc2") and level.includes("calc1")    # Calc 2 covers Calc 1 too
    level.set("calc1")
    assert level.includes("calc1") and not level.includes("calc2")
    for bad in ("calc3", "both"):
        with pytest.raises(ValueError):
            level.set(bad)


def test_old_both_setting_reads_as_calc2(qapp):
    level._settings().setValue(level.KEY, "both")      # saved by an older version
    assert level.is_set() and level.current() == "calc2"
    assert level.includes("calc1") and level.includes("calc2")


def test_first_run_dialog_sets_the_level(qapp):
    from app.widgets.level_dialog import LevelDialog
    dialog = LevelDialog()
    dialog.buttons["calc1"].click()
    assert dialog.chosen == "calc1" and level.current() == "calc1"


def test_main_window_never_prompts_by_itself(qapp, monkeypatch):
    from app.main_window import MainWindow, NAV
    from app.widgets import level_dialog
    monkeypatch.setattr(level_dialog.LevelDialog, "exec",
                        lambda self: pytest.fail("the level prompt opened"))
    window = _offscreen(MainWindow())
    assert ("quiz", "Quiz") in NAV and "quiz" in window.screens
    level.set("calc1")
    window.ask_level_if_unset()                    # set already, so no prompt
    window.close()


# --- screens follow the level ---
def test_flashcards_filter_by_level(qapp):
    from app.screens.flashcards import FlashcardsScreen
    cards = FlashcardsScreen()
    everything = len(cards._topics)
    level.set("calc1")
    assert cards._topics and all(t["level"] == "calc1" for t in cards._topics)
    assert len(cards._topics) < everything
    assert cards.deck_buttons["derivatives"].isEnabled()
    level.set("calc2")
    assert len(cards._topics) == everything
    assert cards.deck_buttons["derivatives"].isEnabled()


def _top_items(sidebar):
    tree = sidebar.tree
    return [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]


def test_sidebar_dims_and_sorts_out_of_level_units(qapp):
    from app.widgets.lesson_sidebar import LessonSidebar
    sidebar = LessonSidebar()
    level.set("calc1")
    integrals = next(i for i in _top_items(sidebar) if i.text(0) == "Integrals")
    kids = [integrals.child(i) for i in range(integrals.childCount())]
    calc2_groups = [("Integration Techniques", "Calc 2"), ("Applications", "Calc 2")]
    assert [(k.text(0), k.text(1)) for k in kids[-2:]] == calc2_groups   # sorted last, in outline order
    for k in kids[-2:]:
        assert k.data(0, Qt.UserRole + 1) is True and not k.isExpanded()
        assert k.child(0).flags() & Qt.ItemIsSelectable              # still clickable
        assert k.child(0).text(1) == ""                               # tagged once, on the unit

    level.set("calc2")                                  # everything: outline order, nothing dimmed
    tops = [(i.text(0), i.text(1)) for i in _top_items(sidebar)]
    assert [t for t, _ in tops] == [n["title"] for n in store().outline] and all(tag == "" for _, tag in tops)
    assert sidebar.first_lesson_id() == next(iter_leaves(store().outline))["lesson"]


def test_search_still_finds_out_of_level_content(qapp):
    level.set("calc1")
    hit = search("trig sub")[0]
    assert hit.target == "trig-sub" and hit.level == "calc2" and not level.includes(hit.level)


# --- the quiz screen, offscreen ---
@pytest.fixture
def quiz_screen(qapp):
    from app.screens.quiz import QuizScreen
    screen = _offscreen(QuizScreen())
    yield screen
    screen.close()


def test_quiz_setup_checks_in_level_units(qapp, quiz_screen):
    level.set("calc1")
    checks = quiz_screen.unit_checks
    assert checks["Derivatives"].isChecked() and not checks["Techniques"].isChecked()
    assert checks["Techniques"].text() == "Techniques (Calc 2)"
    assert not quiz_screen.weak_check.isEnabled()
    checks["Techniques"].setChecked(True)          # ticking it includes it anyway
    assert quiz_screen._quiz_level(quiz_screen.chosen_units()) == "calc2"


def test_quiz_setup_all_and_none_units(qapp, quiz_screen):
    level.set("calc1")
    quiz_screen.no_units_btn.click()
    assert quiz_screen.chosen_units() == []
    assert not quiz_screen.start_btn.isEnabled()
    quiz_screen.all_units_btn.click()
    assert set(quiz_screen.chosen_units()) == set(quiz_screen.unit_checks)
    assert quiz_screen.start_btn.isEnabled()


def test_full_quiz_setup_answer_results(qapp, quiz_screen):
    level.set("calc1")
    quiz_screen.length_buttons[5].setChecked(True)
    quiz_screen.start_btn.click()
    assert quiz_screen.stack.currentWidget() is quiz_screen.question_page
    qs = quiz_screen.questions
    assert len(qs) == 5 and all(q.level == "calc1" for q in qs)

    wrong = {}
    for i, q in enumerate(qs):
        assert quiz_screen.progress.text() == f"{i + 1} / 5"
        pick = q.answer if i % 2 == 0 else (q.answer + 1) % len(q.choices)
        if i % 2:
            wrong[q.id] = pick
        quiz_screen.choice_group.button(pick).click()
        assert quiz_screen.next_btn.text() == ("Finish" if i == 4 else "Next")
        quiz_screen.next_btn.click()

    assert quiz_screen.stack.currentWidget() is quiz_screen.results_page
    missed = quiz_screen.missed()
    assert {q.id for q, _a in missed} == set(wrong)
    assert all(a == wrong[q.id] for q, a in missed)
    assert len(quiz_screen.miss_cards) == len(wrong)

    history = quiz.load_history()
    assert len(history) == 1 and history[0]["level"] == "calc1"
    assert sum(r["correct"] for r in history[0]["results"]) == 3

    opened = []
    quiz_screen.lesson_requested.connect(opened.append)
    from PySide6.QtWidgets import QPushButton
    links = [b for c in quiz_screen.miss_cards for b in c.findChildren(QPushButton)]
    links[0].click()
    assert opened and store().lesson_exists(opened[0])

    quiz_screen.retake_btn.click()
    assert {q.id for q in quiz_screen.questions} == set(wrong)


def test_back_keeps_answers(qapp, quiz_screen):
    quiz_screen.start_btn.click()
    quiz_screen.choose(1)
    quiz_screen.next_btn.click()
    quiz_screen.back_btn.click()
    assert quiz_screen.index == 0 and quiz_screen.choice_group.checkedId() == 1


def test_quiz_report_box_sends_note_with_question(qapp, quiz_screen):
    sent = []
    quiz_screen.report_sender.send = sent.append       # no network in tests
    level.set("calc1")
    quiz_screen.start()
    quiz_screen.choose(0)
    assert quiz_screen.report_box.isHidden()
    quiz_screen.report_btn.click()
    assert not quiz_screen.report_box.isHidden()
    assert not quiz_screen.report_send_btn.isEnabled()  # nothing typed yet
    quiz_screen.report_text.setPlainText("Typo in choice C")
    quiz_screen.report_send_btn.click()
    q = quiz_screen.questions[0]
    assert len(sent) == 1
    msg = sent[0]["message"]
    assert msg.startswith("Typo in choice C") and q.id in msg and "User's answer: A." in msg
    assert quiz_screen.report_box.isHidden() and quiz_screen.report_text.toPlainText() == ""
