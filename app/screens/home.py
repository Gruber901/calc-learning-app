# app/screens/home.py
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

# (screen key, title, description) for each section card
SECTIONS = [
    ("learn", "Learn", "Short lessons with worked examples and practice questions."),
    ("flashcards", "Flashcards", "Flip through derivative, integral and trig rules and grade yourself."),
    ("graphs", "Graphs", "Interactive visuals: tangent lines, the unit circle, area, Riemann sums."),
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

    def __init__(self):
        super().__init__()
        self._lesson_id = None

        title = QLabel("Calc Learning App")
        title.setObjectName("HomeTitle")
        intro = QLabel("Study derivatives, integrals and trig.")
        intro.setObjectName("HomeIntro")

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
        col.addSpacing(24)
        col.addWidget(self.continue_btn, 0, Qt.AlignLeft)
        col.addSpacing(24)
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

    def _on_continue(self):
        if self._lesson_id:
            self.lesson_requested.emit(self._lesson_id)
