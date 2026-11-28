"""Submitting a lesson question must not scroll the page (a disabled, focused Submit button
used to hand focus to a widget further down, and the scroll area jumped to show it)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.widgets.question_block import QuestionBlock


def _settle(app):
    for _ in range(20):
        app.processEvents()


def _submit_keeps_scroll(choice):
    from app.screens.learn import LearnScreen
    app = QApplication.instance() or QApplication([])
    learn = LearnScreen()
    learn.setAttribute(Qt.WA_DontShowOnScreen, True)
    learn.resize(1100, 700)
    learn.show()
    learn.show_lesson("trig-foundations")
    _settle(app)
    blocks = learn.scroll.widget().findChildren(QuestionBlock)
    q = blocks[len(blocks) // 2]                       # a question in the middle of the page
    learn._scroll_to_top(q)
    _settle(app)
    bar = learn.scroll.verticalScrollBar()
    before = bar.value()

    pick = q._answer if choice == "right" else (q._answer + 1) % len(q._rows)
    q.group.button(pick).click()
    for _ in range(2):                                 # a wrong answer twice reveals and locks
        q.submit_btn.setFocus()                        # as after a mouse click on Submit
        q.submit_btn.click()
        _settle(app)
        if not q.submit_btn.isEnabled():
            break
    assert not q.submit_btn.isEnabled()                # the question is locked now
    assert bar.value() == before
    learn.close()


def test_right_answer_keeps_scroll():
    _submit_keeps_scroll("right")


def test_revealed_answer_keeps_scroll():
    _submit_keeps_scroll("wrong")
