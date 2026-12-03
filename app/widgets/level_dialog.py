"""First-run prompt: pick Calc 1 or Calc 2. Shown once by main.py (through
MainWindow.ask_level_if_unset) while the setting in app/level.py is unset."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

from app import level

OPTIONS = [
    ("calc1", "Calc 1", "Trig, derivatives, basic integrals, the FTC and trig integrals."),
    ("calc2", "Calc 2", "Everything in Calc 1, plus integration techniques, approximation, "
                        "improper integrals, applications, sequences and series."),
]


class LevelDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choose your level")
        self.setModal(True)
        self.setMinimumWidth(520)
        self.chosen = None

        col = QVBoxLayout(self)
        col.setContentsMargins(28, 24, 28, 24)
        col.setSpacing(14)
        heading = QLabel("Which class are you studying for?")
        heading.setObjectName("dialogHeading")
        note = QLabel("Material outside your level is dimmed in Learn and left out of "
                      "flashcards and quizzes. You can change this any time on Home.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        col.addWidget(heading)
        col.addWidget(note)
        self.buttons = {}
        for key, title, desc in OPTIONS:
            b = QPushButton(f"{title}\n{desc}")
            b.setObjectName("levelChoice")
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(72)
            b.clicked.connect(lambda _=False, k=key: self._choose(k))
            self.buttons[key] = b
            col.addWidget(b)

    def _choose(self, key):
        self.chosen = key
        level.set(key)
        self.accept()
