# app/widgets/about_dialog.py
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
                               QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout)

from app import APP_TITLE, AUTHOR, REPO_URL, __version__
from app.feedback import TYPES, WHERE_CHOICES


class AboutFeedbackDialog(QDialog):
    """About the app on top, a feedback / suggestion form below.

    `screen` (a nav key like "learn") becomes the form's Where choice; `detail` (e.g. the
    lesson or graph name) and the version are added to the end of the message, so a bug
    report says exactly where it happened.
    """

    def __init__(self, sender, screen, detail="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"About / Feedback: {APP_TITLE}")
        self.setMinimumWidth(620)
        self._sender = sender
        self._where = WHERE_CHOICES.get(screen, "Home")
        self._detail = " > ".join(p for p in (self._where, detail) if p)

        # --- about
        title = QLabel(APP_TITLE)
        title.setObjectName("HomeTitle")
        about = QLabel(f"Version {__version__} · Made by {AUTHOR} · "
                       f'<a href="{REPO_URL}" style="color:#7fb4ff;">Source on GitHub</a>')
        about.setOpenExternalLinks(True)
        about.setTextFormat(Qt.RichText)
        blurb = QLabel("Study derivatives, integrals and trig with lessons, flashcards "
                       "and interactive graphs.")
        blurb.setWordWrap(True)
        blurb.setObjectName("hint")

        line = QFrame()
        line.setFrameShape(QFrame.HLine)

        # --- feedback form
        heading = QLabel("Send feedback or a suggestion")
        heading.setObjectName("dialogHeading")
        self.type_box = QComboBox()
        self.type_box.addItems(TYPES)
        self.message = QPlainTextEdit()
        self.message.setPlaceholderText("What's confusing, broken, or missing? Ideas welcome.")
        self.message.setMinimumHeight(140)
        self.contact = QLineEdit()
        self.contact.setPlaceholderText("Name or email, only if you'd like a reply")

        form = QFormLayout()
        form.addRow("Type", self.type_box)
        form.addRow("Message", self.message)
        form.addRow("Contact (optional)", self.contact)

        context = QLabel(f"Also sent: {self._detail} · version {__version__}")
        context.setObjectName("hint")
        context.setWordWrap(True)

        self.status = QLabel()
        self.status.setWordWrap(True)
        if not sender.configured:
            self.status.setText("Feedback isn't connected to a form yet. Messages are "
                                "saved on this computer for now.")

        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        self.send_btn.setEnabled(False)
        close_btn = QPushButton("Close")
        close_btn.setObjectName("navBtn")
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(close_btn)
        buttons.addWidget(self.send_btn)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)
        for w in (title, about, blurb, line, heading):
            root.addWidget(w)
        root.addLayout(form)
        root.addWidget(context)
        root.addWidget(self.status)
        root.addLayout(buttons)

        self.message.textChanged.connect(self._update_send)
        self.send_btn.clicked.connect(self._send)
        close_btn.clicked.connect(self.reject)
        sender.finished.connect(self._on_finished)

    def _update_send(self):
        self.send_btn.setEnabled(bool(self.message.toPlainText().strip()))

    def _send(self):
        self.send_btn.setEnabled(False)
        self.status.setText("Sending...")
        self._sender.send({
            "type": self.type_box.currentText(),
            "message": f"{self.message.toPlainText().strip()}\n\n[{self._detail} | v{__version__}]",
            "where": self._where,
            "contact": self.contact.text().strip(),
        })

    def _on_finished(self, ok, message):
        self.status.setText(message)
        self.message.clear()        # either sent or safely in the outbox: ready for the next one
        self._update_send()

    def done(self, result):
        self._sender.finished.disconnect(self._on_finished)   # the sender outlives the dialog
        super().done(result)
