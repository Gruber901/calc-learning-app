# app/screens/home.py
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from app import APP_TITLE, level

# (screen key, title, description) for each section card
SECTIONS = [
    ("learn", "Learn", "Short lessons with worked examples and practice questions."),
    ("flashcards", "Flashcards", "Flip through derivative, integral, trig and series rules and grade yourself."),
    ("graphs", "Graphs", "Interactive visuals: tangent lines, the unit circle, area, Riemann sums."),
    ("quiz", "Quiz", "A mixed review quiz. Your results show which topics need work."),
]


class _SectionCard(QFrame):
    """A large clickable card that opens one screen."""
    clicked = Signal(str)

    def __init__(self, key, title, description):
        super().__init__()
        self._key = key
        self.setObjectName("HomeCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(170)

        col = QVBoxLayout(self)
        col.setContentsMargins(22, 20, 22, 20)
        name = QLabel(title)
        name.setObjectName("HomeCardTitle")
        desc = QLabel(description)
        desc.setObjectName("HomeCardText")
        desc.setWordWrap(True)
        col.addWidget(name)
        col.addWidget(desc)
        col.addStretch(1)

    def mouseReleaseEvent(self, e):
        # emit only if released inside the card (so dragging off cancels the click)
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self._key)


class HomeScreen(QWidget):
    screen_requested = Signal(str)       # a screen key, e.g. "flashcards"
    lesson_requested = Signal(str)       # a lesson id, for the Continue button
    weak_quiz_requested = Signal()       # "Quiz these" on the weak-topics card
    tour_requested = Signal()            # "Take a tour" (app/widgets/tour.py)

    def __init__(self):
        super().__init__()
        self._lesson_id = None

        title = QLabel(APP_TITLE)
        title.setObjectName("HomeTitle")
        intro = QLabel("Study derivatives, integrals, trig and series.")
        intro.setObjectName("HomeIntro")

        # level toggle: Calc 1 / Calc 2 / Both (app/level.py)
        level_row = QHBoxLayout()
        level_row.setSpacing(8)
        level_label = QLabel("Level:")
        level_label.setObjectName("levelLabel")
        level_row.addWidget(level_label)
        self.level_group = QButtonGroup(self)
        self.level_buttons = {}
        for key in level.CHOICES:
            b = QPushButton(level.label(key))
            b.setObjectName("levelBtn")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: level.set(k))
            self.level_group.addButton(b)
            self.level_buttons[key] = b
            level_row.addWidget(b)
        level_row.addStretch(1)
        self.tour_btn = QPushButton("Take a tour")
        self.tour_btn.setObjectName("tourBtn")
        self.tour_btn.setCursor(Qt.PointingHandCursor)
        self.tour_btn.clicked.connect(self.tour_requested)
        level_row.addWidget(self.tour_btn)
        self._show_level(level.current())
        level.notifier().changed.connect(self._show_level)

        # weak topics from quiz history; hidden until there is history
        self.weak_card = QFrame()
        self.weak_card.setObjectName("weakCard")
        weak_row = QHBoxLayout(self.weak_card)
        weak_row.setContentsMargins(22, 14, 22, 14)
        weak_text = QVBoxLayout()
        self.weak_title = QLabel()
        self.weak_title.setObjectName("weakTitle")
        self.weak_title.setWordWrap(True)
        self.weak_note = QLabel()
        self.weak_note.setObjectName("HomeCardText")
        self.weak_note.setWordWrap(True)
        weak_text.addWidget(self.weak_title)
        weak_text.addWidget(self.weak_note)
        weak_row.addLayout(weak_text, 1)
        self.weak_btn = QPushButton("Quiz these")
        self.weak_btn.setCursor(Qt.PointingHandCursor)
        self.weak_btn.clicked.connect(self.weak_quiz_requested)
        weak_row.addWidget(self.weak_btn)
        self.weak_card.hide()

        self.continue_btn = QPushButton()
        self.continue_btn.setObjectName("continueBtn")
        self.continue_btn.setCursor(Qt.PointingHandCursor)
        self.continue_btn.clicked.connect(self._on_continue)

        cards = QHBoxLayout()
        cards.setSpacing(20)
        for key, name, desc in SECTIONS:
            card = _SectionCard(key, name, desc)
            card.clicked.connect(self.screen_requested)
            cards.addWidget(card, 1)

        inner = QWidget()
        inner.setMaximumWidth(1000)
        col = QVBoxLayout(inner)
        col.setContentsMargins(32, 48, 32, 32)
        col.setSpacing(12)
        col.addWidget(title)
        col.addWidget(intro)
        col.addSpacing(8)
        col.addLayout(level_row)
        col.addSpacing(16)
        col.addWidget(self.continue_btn, 0, Qt.AlignLeft)
        col.addSpacing(12)
        col.addWidget(self.weak_card)
        col.addSpacing(12)
        col.addLayout(cards)
        col.addStretch(1)

        root = QHBoxLayout(self)          # centers the column on wide windows
        root.addStretch(1)
        root.addWidget(inner, 1000)
        root.addStretch(1)

    def set_continue(self, lesson_id, lesson_title, started):
        """Point the button at a lesson. started=False means the user hasn't opened one yet."""
        self._lesson_id = lesson_id
        verb = "Continue" if started else "Start learning"
        self.continue_btn.setText(f"{verb}: {lesson_title}")
        self.continue_btn.setVisible(bool(lesson_id))

    def set_weak_topics(self, has_history, names):
        """Fill the weak-topics card. Hidden until the user has taken a quiz."""
        self.weak_card.setVisible(has_history)
        if names:
            self.weak_title.setText("Review: " + ", ".join(names))
            self.weak_note.setText("Your lowest scores over the last 30 days of quizzes.")
            self.weak_btn.setText("Quiz these")
        else:
            self.weak_title.setText("No weak topics yet")
            self.weak_note.setText("A topic shows up here once you've missed it in a few "
                                   "quiz questions.")
            self.weak_btn.setText("Take a quiz")
        self._weak_names = list(names)

    def _show_level(self, value):
        if value in self.level_buttons:
            self.level_buttons[value].setChecked(True)

    def _on_continue(self):
        if self._lesson_id:
            self.lesson_requested.emit(self._lesson_id)
