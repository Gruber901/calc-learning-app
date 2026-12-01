"""Template dialog for writing (or editing) one of your own flashcards.

    dlg = CardEditor()                    # empty, for a new card
    dlg = CardEditor(card)                # filled in, for Edit
    if dlg.exec():
        front, answer, is_math, note = dlg.values()

The preview is a real FlipCard, so it shows exactly what Flashcards will draw.
"""
import re

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                               QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout)

from app.math_symbols import tex_insert
from app.user_cards import front_latex
from app.widgets.flip_card import FlipCard
from app.widgets.symbol_bar import SymbolBar
from app.widgets.math_cache import bad_tex

PREVIEW_DELAY_MS = 300        # redraw the preview once typing pauses (math renders aren't free)


class CardEditor(QDialog):
    def __init__(self, card=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit your card" if card else "New card")
        self.setModal(True)
        self.setMinimumWidth(560)

        col = QVBoxLayout(self)
        col.setContentsMargins(28, 24, 28, 24)
        col.setSpacing(10)
        heading = QLabel("Fill in your card")
        heading.setObjectName("dialogHeading")
        col.addWidget(heading)

        col.addWidget(self._label("Front", "The question, or the name of the rule."))
        self.front = QLineEdit()
        self.front.setPlaceholderText("e.g. Derivative of sinh x")
        col.addWidget(self.front)

        col.addSpacing(6)
        col.addWidget(self._label("Back: answer", "What you want to remember. Shown big."))
        self.answer = QLineEdit()
        self.answer.setPlaceholderText("e.g. cosh x")
        col.addWidget(self.answer)
        self.symbols = SymbolBar()                         # inserts where the cursor was
        col.addWidget(self.symbols)
        self.is_math = QCheckBox("Show my answer as a math equation")
        self.is_math.setObjectName("mathToggle")           # box style in app/styles.py
        col.addWidget(self.is_math)
        self.math_help = QLabel(r"Click the symbols above, or type it: x^2 for a power, "
                                r"\frac{1}{x} for a fraction, \sqrt{x} for a root, \sin x, \pi. "
                                "Watch the preview.")
        self.math_help.setObjectName("hint")
        self.math_help.setWordWrap(True)
        self.math_help.hide()                              # only while the box is ticked
        col.addWidget(self.math_help)
        self.math_error = QLabel()
        self.math_error.setObjectName("mathError")
        self.math_error.setWordWrap(True)
        self.math_error.hide()
        col.addWidget(self.math_error)

        col.addSpacing(6)
        col.addWidget(self._label("Back: note (optional)", "Shown smaller, under the answer."))
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("When to use it, a hint, an example…")
        self.note.setFixedHeight(70)
        col.addWidget(self.note)

        col.addSpacing(6)
        preview_row = QHBoxLayout()
        preview_row.addWidget(self._label("Preview", "Click the card or Flip to see the back."))
        preview_row.addStretch()
        self.flip_btn = QPushButton("Flip")
        preview_row.addWidget(self.flip_btn)
        col.addLayout(preview_row)
        self.preview = FlipCard()
        self.preview.setMinimumSize(420, 240)
        col.addWidget(self.preview, 1)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.save_btn = self.buttons.button(QDialogButtonBox.Save)
        self.save_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        col.addWidget(self.buttons)

        if card:
            self.front.setText(card.get("name", ""))
            self.answer.setText(card.get("latex") or card.get("formula", ""))
            self.is_math.setChecked(bool(card.get("latex")))
            self.note.setPlainText(card.get("explanation", ""))

        self._timer = QTimer(self, singleShot=True, interval=PREVIEW_DELAY_MS)
        self._timer.timeout.connect(self._update_preview)
        for signal in (self.front.textChanged, self.answer.textChanged,
                       self.note.textChanged, self.is_math.toggled):
            signal.connect(self._changed)
        self.flip_btn.clicked.connect(self.preview.flip)
        for field in (self.front, self.answer, self.note):
            field.installEventFilter(self)                 # focus turns the preview (eventFilter)
        self._target = self.answer                         # where a symbol goes: the last field used
        self.symbols.chosen.connect(self._insert_symbol)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self._check()
        self._update_preview()

    def eventFilter(self, obj, event):
        """Show the side of the preview you're filling in: Front → front, answer/note → back."""
        if event.type() == QEvent.FocusIn and obj in (self.front, self.answer, self.note):
            if self.preview.showing_back() != (obj is not self.front):
                self.preview.flip()
            self._target = obj
            self.symbols.set_templates_enabled(obj is self.answer)
        return super().eventFilter(obj, event)

    def _insert_symbol(self, symbol):
        """Put a symbol at the cursor of the last field used. The answer gets the math
        command and turns into a math equation; Front and note get the character itself
        (the Front still draws it as math, through user_cards.front_latex)."""
        field = self._target
        if field is self.answer:
            if not self.is_math.isChecked():
                self.is_math.setChecked(True)
            self.answer.insert(tex_insert(symbol))
            for _ in range(symbol.back):                   # into the first blank: \frac{|}{}
                self.answer.cursorBackward(False)
        elif symbol.template:
            return                                         # disabled outside the answer anyway
        elif field is self.note:
            self.note.insertPlainText(symbol.text)
        else:
            field.insert(symbol.text)
        field.setFocus()

    @staticmethod
    def _label(title, hint):
        label = QLabel(f"<b>{title}</b>&nbsp;&nbsp;<span style='font-size: 13px'>{hint}</span>")
        return label

    def values(self):
        """(front, answer, is_math, note), trimmed."""
        return (self.front.text().strip(), self.answer.text().strip(),
                self.is_math.isChecked(), self.note.toPlainText().strip())

    def _problem(self):
        """Why the card can't be saved yet, or None."""
        front, answer, is_math, _ = self.values()
        if not front:
            return "front"
        if not answer:
            return "answer"
        if is_math:
            return bad_tex(answer) and "math"
        return None

    def _check(self):
        front, answer, is_math, _ = self.values()
        error = bad_tex(answer) if is_math and answer else None
        if error:      # "ParseFatalException: Expected '}', found end of text  (at char 28), (line:1, col:29)"
            error = re.sub(r"^\w+Exception:\s*|\s*\(at char.*$", "", error) or "check the brackets"
        self.math_error.setText(f"This equation can't be drawn yet: {error}." if error else "")
        self.math_error.setVisible(bool(error))
        self.math_help.setVisible(is_math)
        self.save_btn.setEnabled(self._problem() is None)

    def _changed(self, *_):
        self._check()
        self._timer.start()

    def _update_preview(self):
        front, answer, is_math, note = self.values()
        latex = answer if is_math and answer and not bad_tex(answer) else ""
        self.preview.set_card(front or "Front", answer or "Answer", note, latex,
                              front_latex(front or "Front"),            # math font, like every card
                              show_back=self.preview.showing_back())   # stay on the same side


if __name__ == "__main__":      # python -m app.widgets.card_editor
    import sys
    from PySide6.QtWidgets import QApplication
    from app.styles import STYLESHEET
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    dlg = CardEditor()
    if dlg.exec():
        print(dlg.values())
