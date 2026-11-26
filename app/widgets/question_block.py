from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QWidget,
                               QRadioButton, QButtonGroup, QPushButton)

from app.widgets.math_label import RichLabel

GREEN = "background:#dff0d8; border:1px solid #b6d7a8; padding:10px;"
RED = "background:#f8d7da; border:1px solid #e6a8ae; padding:10px;"


class QuestionBlock(QFrame):
    def __init__(self, data, number=1, parent=None):
        super().__init__(parent)
        self._answer = data["answer"]               # 0-based index into choices
        self._explanation = data.get("feedback", "")

        layout = QVBoxLayout(self)

        layout.addWidget(RichLabel(f"{number}. {data['prompt']}"))

        self.group = QButtonGroup(self)
        self._rows = {}                                         # choice index -> row widget
        for i, choice in enumerate(data["choices"]):
            row = QWidget()
            row.setObjectName("choiceRow")                      # styled in app/styles.py
            row.setAttribute(Qt.WA_StyledBackground, True)
            row.setProperty("selected", False)
            self._rows[i] = row
            h = QHBoxLayout(row)
            h.setContentsMargins(6, 4, 6, 4)
            radio = QRadioButton(f"{chr(65 + i)}.")             # A. B. C. ...
            label = RichLabel(choice)
            label.mousePressEvent = lambda e, r=radio: r.click()  # clicking the text selects it
            h.addWidget(radio)
            h.addWidget(label, 1)
            self.group.addButton(radio, i)                      # id = index
            layout.addWidget(row)

        self.submit_btn = QPushButton("Submit")
        self.submit_btn.setEnabled(False)
        layout.addWidget(self.submit_btn)

        self.feedback = RichLabel()
        self.feedback.hide()
        layout.addWidget(self.feedback)

        self.group.idClicked.connect(self._on_selected)
        self.submit_btn.clicked.connect(self._check)

    def _on_selected(self, chosen):
        self.submit_btn.setEnabled(True)
        for i, row in self._rows.items():                       # highlight only the picked row
            row.setProperty("selected", i == chosen)
            row.style().unpolish(row)
            row.style().polish(row)

    def _check(self):
        chosen = self.group.checkedId()             # -1 if nothing selected
        if chosen == self._answer:
            text = f"Correct. {self._explanation}"
            style = GREEN
        else:
            text = "Incorrect. Try again."
            style = RED
        self.feedback.set_rich(text)
        self.feedback.setStyleSheet(style)
        self.feedback.show()