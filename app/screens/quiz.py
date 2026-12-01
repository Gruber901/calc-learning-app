"""Quiz screen: setup -> questions -> results. The questions and history are in app/quiz.py.

No right/wrong is shown until the end. Results give a score, a bar per unit and every
missed question with its feedback and a link to its lesson.
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QLabel,
                               QProgressBar, QPushButton, QRadioButton, QScrollArea,
                               QStackedWidget, QVBoxLayout, QWidget)

from app import level, quiz
from app.content import level_includes, store
from app.widgets.figure_label import FigureLabel
from app.widgets.layout import centered
from app.widgets.math_label import RichLabel

PAGE_MAX_WIDTH = 820
PAGE_MARGINS = (48, 32, 48, 48)
DEFAULT_LENGTH = 10


def _set_prop(widget, name, value):
    """Set a property the stylesheet reads, and re-apply the style."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class _Page(QScrollArea):
    """A light "paper" page (same look as a lesson) with a centered column `col`."""

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setObjectName("lessonScroll")
        column = QWidget()
        self.col = QVBoxLayout(column)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(18)
        page = centered(column, PAGE_MAX_WIDTH, PAGE_MARGINS)
        page.setObjectName("lessonPage")
        page.setAttribute(Qt.WA_StyledBackground, True)
        self.setWidget(page)

    def title(self, text):
        t = QLabel(text)
        t.setObjectName("lessonTitle")
        self.col.addWidget(t)
        return t


def _clear(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)             # gone now, not just when deleteLater runs
            widget.deleteLater()
        elif item.layout():
            _clear(item.layout())


class QuizScreen(QWidget):
    lesson_requested = Signal(str)      # a lesson id, from a missed question's link
    history_changed = Signal()          # a quiz was saved (Home refreshes its weak topics)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.questions = []             # the current quiz (app.quiz.Question)
        self.answers = []               # chosen choice index per question, or None
        self.index = 0
        self.results = []
        self._units = []                # units the current quiz was built from

        self.stack = QStackedWidget()
        self.setup_page = self._build_setup()
        self.question_page = self._build_question()
        self.results_page = _Page()
        for p in (self.setup_page, self.question_page, self.results_page):
            self.stack.addWidget(p)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        self.refresh_setup()
        level.notifier().changed.connect(lambda _lvl: self.refresh_setup())

    # --- setup ---
    def _build_setup(self):
        page = _Page()
        page.title("Quiz")
        intro = QLabel("A mixed review: questions from the lessons plus formula questions "
                       "from the flashcards. Your score and the answers come at the end.")
        intro.setWordWrap(True)
        page.col.addWidget(intro)

        box = QFrame()
        box.setObjectName("lessonCard")
        v = QVBoxLayout(box)
        v.setContentsMargins(18, 14, 18, 18)
        v.setSpacing(10)
        units_label = QLabel("Units")
        units_label.setObjectName("topicName")
        v.addWidget(units_label)
        self.unit_box = QVBoxLayout()
        v.addLayout(self.unit_box)
        self.unit_checks = {}

        v.addSpacing(6)
        length_label = QLabel("Questions")
        length_label.setObjectName("topicName")
        v.addWidget(length_label)
        length_row = QHBoxLayout()
        self.length_group = QButtonGroup(self)
        self.length_buttons = {}
        for n in quiz.LENGTHS:
            b = QPushButton(str(n))
            b.setObjectName("lengthBtn")
            b.setCheckable(True)
            b.setChecked(n == DEFAULT_LENGTH)
            b.setMinimumWidth(70)
            self.length_group.addButton(b, n)
            self.length_buttons[n] = b
            length_row.addWidget(b)
        length_row.addStretch(1)
        v.addLayout(length_row)

        v.addSpacing(6)
        self.weak_check = QCheckBox("Focus on weak topics")
        v.addWidget(self.weak_check)
        self.weak_note = QLabel()
        self.weak_note.setObjectName("quizNote")
        self.weak_note.setWordWrap(True)
        v.addWidget(self.weak_note)
        page.col.addWidget(box)
        self.setup_box = box                      # the app tour points at it

        row = QHBoxLayout()
        self.start_btn = QPushButton("Start quiz")
        self.start_btn.setObjectName("quizPrimary")
        self.start_btn.clicked.connect(self.start)
        self.available = QLabel()
        self.available.setObjectName("quizNote")
        row.addWidget(self.start_btn)
        row.addSpacing(12)
        row.addWidget(self.available, 1)
        page.col.addLayout(row)
        page.col.addStretch(1)
        return page

    def refresh_setup(self):
        """Rebuild the unit list for the current level: in-level units start checked,
        the rest are listed unchecked with their level (checking one includes it)."""
        _clear(self.unit_box)
        self.unit_checks = {}
        for unit, levels in store().unit_levels().items():
            in_level = any(level.includes(lvl) for lvl in levels)
            text = unit if in_level else f"{unit} ({' / '.join(level.label(l) for l in sorted(levels))})"
            cb = QCheckBox(text)
            cb.setChecked(in_level)
            cb.toggled.connect(self._update_available)
            self.unit_checks[unit] = cb
            self.unit_box.addWidget(cb)

        weak = quiz.weak_topics(level=level.current())
        self.weak_check.setEnabled(bool(weak))
        if not weak:
            self.weak_check.setChecked(False)
            self.weak_note.setText("Weak topics show up after a few quizzes.")
        else:
            self.weak_note.setText("Questions on these come up twice as often: "
                                   + ", ".join(w.name for w in weak))
        self._update_available()

    def chosen_units(self):
        return [u for u, cb in self.unit_checks.items() if cb.isChecked()]

    def _quiz_level(self, units):
        """The user's level, widened to "both" if they ticked an out-of-level unit."""
        levels = store().unit_levels()
        current = level.current()
        if any(not any(level_includes(current, l) for l in levels.get(u, ())) for u in units):
            return "both"
        return current

    def _update_available(self):
        units = self.chosen_units()
        lvl = self._quiz_level(units)
        n = sum(1 for q in quiz.all_questions() if q.unit in units and level_includes(lvl, q.level))
        self.available.setText(f"{n} questions to draw from" if units else "Pick at least one unit")
        self.start_btn.setEnabled(n > 0)

    def start(self):
        units = self.chosen_units()
        length = self.length_group.checkedId()
        qs = quiz.build_quiz(units, length, self._quiz_level(units),
                             weak_bias=self.weak_check.isChecked())
        self._begin(qs, units)

    def start_weak(self):
        """Home's "Quiz these": the units of the weak topics, weak focus on, 10 questions."""
        weak = quiz.weak_topics(level=level.current())
        if not weak:                       # nothing to focus on yet: let them set one up
            self.show_setup()
            return
        units = {w.unit for w in weak}
        self.refresh_setup()
        for u, cb in self.unit_checks.items():
            cb.setChecked(u in units)
        self.length_buttons[DEFAULT_LENGTH].setChecked(True)
        self.weak_check.setChecked(bool(weak))
        self.start()

    def _begin(self, questions, units):
        if not questions:
            return
        self.questions = list(questions)
        self.answers = [None] * len(self.questions)
        self.index = 0
        self._units = list(units)
        self._show_question()
        self.stack.setCurrentWidget(self.question_page)

    # --- question view ---
    def _build_question(self):
        page = _Page()
        top = QHBoxLayout()
        self.progress = QLabel()
        self.progress.setObjectName("lessonTitle")
        self.unit_label = QLabel()
        self.unit_label.setObjectName("quizNote")
        quit_btn = QPushButton("Quit")
        quit_btn.setObjectName("quizSecondary")
        quit_btn.clicked.connect(self.show_setup)
        top.addWidget(self.progress)
        top.addSpacing(12)
        top.addWidget(self.unit_label, 1)
        top.addWidget(quit_btn)
        page.col.addLayout(top)

        card = QFrame()
        card.setObjectName("lessonCard")
        self.q_layout = QVBoxLayout(card)
        self.q_layout.setContentsMargins(16, 16, 16, 16)
        self.q_layout.setSpacing(8)
        page.col.addWidget(card)

        nav = QHBoxLayout()
        self.back_btn = QPushButton("Back")
        self.back_btn.setObjectName("quizSecondary")
        self.next_btn = QPushButton("Next")
        self.next_btn.setObjectName("quizPrimary")
        self.back_btn.clicked.connect(lambda: self._go(-1))
        self.next_btn.clicked.connect(self._next_or_finish)
        nav.addWidget(self.back_btn)
        nav.addStretch(1)
        nav.addWidget(self.next_btn)
        page.col.addLayout(nav)
        page.col.addStretch(1)
        return page

    def _show_question(self):
        q = self.questions[self.index]
        n = len(self.questions)
        self.progress.setText(f"{self.index + 1} / {n}")
        self.unit_label.setText(q.unit)
        _clear(self.q_layout)
        self.q_layout.addWidget(RichLabel(q.prompt))
        if q.figure:
            self.q_layout.addWidget(FigureLabel(q.figure))
        if getattr(self, "choice_group", None) is not None:
            self.choice_group.deleteLater()
        self.choice_group = QButtonGroup(self)
        self.choice_rows = []
        for i, choice in enumerate(q.choices):
            row = QWidget()
            row.setObjectName("choiceRow")
            row.setAttribute(Qt.WA_StyledBackground, True)
            row.setProperty("selected", self.answers[self.index] == i)
            h = QHBoxLayout(row)
            h.setContentsMargins(6, 4, 6, 4)
            radio = QRadioButton(f"{chr(65 + i)}.")
            radio.setChecked(self.answers[self.index] == i)
            label = RichLabel(choice)
            label.mousePressEvent = lambda e, r=radio: r.click()     # clicking the text picks it
            h.addWidget(radio)
            h.addWidget(label, 1)
            self.choice_group.addButton(radio, i)
            self.choice_rows.append(row)
            self.q_layout.addWidget(row)
        self.choice_group.idClicked.connect(self.choose)
        self.back_btn.setEnabled(self.index > 0)
        self.next_btn.setText("Finish" if self.index == n - 1 else "Next")

    def choose(self, i):
        """Pick choice `i` for the current question (also used by tests)."""
        self.answers[self.index] = i
        button = self.choice_group.button(i)
        if button and not button.isChecked():
            button.setChecked(True)
        for j, row in enumerate(self.choice_rows):
            _set_prop(row, "selected", j == i)

    def _go(self, step):
        self.index = max(0, min(len(self.questions) - 1, self.index + step))
        self._show_question()

    def _next_or_finish(self):
        if self.index < len(self.questions) - 1:
            self._go(1)
        else:
            self.finish()

    # --- results ---
    def finish(self):
        self.results = quiz.grade(self.questions, self.answers)
        quiz.save_quiz(level.current(), self._units, self.results)
        self._show_results()
        self.stack.setCurrentWidget(self.results_page)
        self.history_changed.emit()

    def missed(self):
        return [(q, a) for q, a, r in zip(self.questions, self.answers, self.results)
                if not r["correct"]]

    def _show_results(self):
        page = _Page()
        right = sum(r["correct"] for r in self.results)
        total = len(self.results)
        page.title(f"Score: {right} / {total}  ({round(100 * right / total)}%)")

        bars = QFrame()
        bars.setObjectName("lessonCard")
        grid = QVBoxLayout(bars)
        grid.setContentsMargins(18, 14, 18, 14)
        for unit, (r, t) in quiz.unit_scores(self.results).items():
            row = QHBoxLayout()
            name = QLabel(unit)
            name.setMinimumWidth(140)
            bar = QProgressBar()
            bar.setObjectName("unitBar")
            bar.setRange(0, t)
            bar.setValue(r)
            bar.setTextVisible(False)
            bar.setFixedHeight(16)
            count = QLabel(f"{r} / {t}")
            count.setMinimumWidth(70)
            count.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(name)
            row.addWidget(bar, 1)
            row.addWidget(count)
            grid.addLayout(row)
        page.col.addWidget(bars)

        buttons = QHBoxLayout()
        self.retake_btn = QPushButton("Retake missed")
        self.retake_btn.setObjectName("quizPrimary")
        self.retake_btn.clicked.connect(self.retake_missed)
        self.new_btn = QPushButton("New quiz")
        self.new_btn.setObjectName("quizSecondary")
        self.new_btn.clicked.connect(self.show_setup)
        buttons.addWidget(self.retake_btn)
        buttons.addWidget(self.new_btn)
        buttons.addStretch(1)

        missed = self.missed()
        self.retake_btn.setEnabled(bool(missed))
        heading = RichLabel("Missed questions" if missed else "No misses. Nice work!", fontsize=22)
        heading.setObjectName("lessonHeading")
        heading.setIndent(0)
        page.col.addLayout(buttons)
        page.col.addWidget(heading)
        self.miss_cards = []
        for q, a in missed:
            card = self._miss_card(q, a)
            self.miss_cards.append(card)
            page.col.addWidget(card)
        page.col.addStretch(1)

        self.stack.removeWidget(self.results_page)
        self.results_page.deleteLater()
        self.results_page = page
        self.stack.addWidget(page)

    def _miss_card(self, q, answer):
        card = QFrame()
        card.setObjectName("lessonCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(6)
        v.addWidget(RichLabel(q.prompt))
        yours = q.choices[answer] if answer is not None else "no answer"
        mine = RichLabel(f"Your answer: {yours}")
        mine.setObjectName("missYours")
        v.addWidget(mine)
        v.addWidget(RichLabel(f"Correct: {q.choices[q.answer]}"))
        if q.feedback:
            box = QFrame()
            box.setObjectName("feedback")
            box.setProperty("state", "reveal")
            b = QVBoxLayout(box)
            b.setContentsMargins(10, 8, 10, 8)
            b.addWidget(RichLabel(q.feedback))
            v.addWidget(box)
        if q.lesson_id and store().lesson_exists(q.lesson_id):
            title = store().titles.get(q.lesson_id, q.lesson_id)
            link = QPushButton(f"Open lesson: {title}")
            link.setObjectName("quizLink")
            link.setCursor(Qt.PointingHandCursor)
            link.clicked.connect(lambda _=False, l=q.lesson_id: self.lesson_requested.emit(l))
            v.addWidget(link, 0, Qt.AlignLeft)
        card.lesson_id = q.lesson_id                    # read by tests
        return card

    def retake_missed(self):
        missed = [q for q, _a in self.missed()]
        if missed:
            self._begin(quiz.reshuffle(missed), self._units)

    def show_setup(self):
        self.refresh_setup()
        self.stack.setCurrentWidget(self.setup_page)
