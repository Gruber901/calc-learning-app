from PySide6.QtWidgets import QFrame, QVBoxLayout, QPushButton

from app.widgets.figure_label import FigureLabel
from app.widgets.math_label import RichLabel


class ExampleBlock(QFrame):
    def __init__(self, data, number=1, parent=None):
        super().__init__(parent)

        self.setObjectName("lessonCard")             # light card, styled in app/styles.py
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 14, 14, 14)
        self._solution_text = data["solution"]

        self._layout.addWidget(RichLabel(f"Example {number}: {data['problem']}"))
        if data.get("figure"):
            self._layout.addWidget(FigureLabel(data["figure"]))

        self.toggle_btn = QPushButton("Show solution")
        self.toggle_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        self.toggle_btn.setCheckable(True)
        self._layout.addWidget(self.toggle_btn)

        self.solution = None            # built on first "Show solution", so its math
                                        # isn't rendered while the lesson opens
        self.toggle_btn.toggled.connect(self._on_toggled)

    def _on_toggled(self, checked):
        if self.solution is None:
            self.solution = RichLabel(self._solution_text)
            self._layout.addWidget(self.solution)
        self.solution.setVisible(checked)
        self.toggle_btn.setText("Hide solution" if checked else "Show solution")