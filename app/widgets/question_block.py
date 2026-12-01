from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QWidget,
                               QRadioButton, QButtonGroup, QPushButton)

from app.widgets.figure_label import FigureLabel
from app.widgets.math_label import RichLabel

TRIES_BEFORE_REVEAL = 2      # wrong answers allowed before the correct choice is shown


class QuestionBlock(QFrame):
    """Multiple-choice question. A wrong answer can be retried once; after the second
    miss the correct choice is highlighted. The question locks once it's answered
    correctly or revealed."""

    def __init__(self, data, number=1, parent=None):
        super().__init__(parent)
        self._answer = data["answer"]               # 0-based index into choices
        self._explanation = data.get("feedback", "")
        self._misses = 0

        self.setObjectName("lessonCard")             # light card, styled in app/styles.py
        self.setFocusPolicy(Qt.ClickFocus)           # can hold focus once it locks (see _lock)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.addWidget(RichLabel(f"{number}. {data['prompt']}"))
        if data.get("figure"):
            layout.addWidget(FigureLabel(data["figure"]))

        self.group = QButtonGroup(self)
        self._rows = {}                                         # choice index -> row widget
        for i, choice in enumerate(data["choices"]):
            row = QWidget()
            row.setObjectName("choiceRow")                      # styled in app/styles.py
            row.setAttribute(Qt.WA_StyledBackground, True)
            row.setProperty("selected", False)
            row.setProperty("answer", False)
            self._rows[i] = row
            h = QHBoxLayout(row)
            h.setContentsMargins(6, 4, 6, 4)
            radio = QRadioButton(f"{chr(65 + i)}.")             # A. B. C. ...
            label = RichLabel(choice)
            label.mousePressEvent = lambda e, r=radio: r.isEnabled() and r.click()  # clicking the text selects it
            h.addWidget(radio)
            h.addWidget(label, 1)
            self.group.addButton(radio, i)                      # id = index
            layout.addWidget(row)

        self.submit_btn = QPushButton("Submit")
        self.submit_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        self.submit_btn.setEnabled(False)
        layout.addWidget(self.submit_btn)

        # Colored box around the feedback text. The padding lives on this frame, not the
        # label: Qt mis-measures word-wrapped labels that have stylesheet padding.
        self.feedback_box = QFrame()
        self.feedback_box.setObjectName("feedback")             # colors come from its "state"
        box_layout = QVBoxLayout(self.feedback_box)
        box_layout.setContentsMargins(10, 8, 10, 8)
        self.feedback = RichLabel()
        box_layout.addWidget(self.feedback)
        self.feedback_box.hide()
        layout.addWidget(self.feedback_box)

        self.group.idClicked.connect(self._on_selected)
        self.submit_btn.clicked.connect(self._check)

    def _on_selected(self, chosen):
        self.submit_btn.setEnabled(True)
        for i, row in self._rows.items():                       # highlight only the picked row
            self._set_prop(row, "selected", i == chosen)

    def _check(self):
        chosen = self.group.checkedId()             # -1 if nothing selected
        if chosen == self._answer:
            self._show_feedback("right", f"Correct. {self._explanation}")
            self._lock()
            return

        self._misses += 1
        if self._misses < TRIES_BEFORE_REVEAL:
            self._show_feedback("wrong", "Not quite. Try again.")
            return

        letter = chr(65 + self._answer)
        self._show_feedback("reveal", f"The answer is {letter}. {self._explanation}")
        for i, row in self._rows.items():
            self._set_prop(row, "selected", False)
            self._set_prop(row, "answer", i == self._answer)
        self._lock()

    def _lock(self):
        # Disabling a focused button makes Qt pass focus to the next widget in the tab
        # chain, and the lesson's scroll area then jumps to show it. Park focus on this
        # card first (setFocus never scrolls), so the page stays where it is.
        self.setFocus(Qt.OtherFocusReason)
        for b in self.group.buttons():
            b.setEnabled(False)
        self.submit_btn.setEnabled(False)

    def _show_feedback(self, state, text):
        self._set_prop(self.feedback_box, "state", state)
        self.feedback.set_rich(text)
        self.feedback_box.show()

    @staticmethod
    def _set_prop(widget, name, value):
        """Set a property the stylesheet reads, and re-apply the style."""
        widget.setProperty(name, value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
