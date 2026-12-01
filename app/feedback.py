# app/feedback.py
"""Send in-app feedback to a Google Form.

Setup is one string: the form's *pre-filled link*, made in Google Forms with
TYPE, MESSAGE, WHERE and CONTACT typed as the answers (see README). From it we read
where to post (.../formResponse) and which `entry.<number>` field is which.

A message that can't be sent (offline, form not set up yet) is kept in an outbox file
in %LOCALAPPDATA%\\CalcLearningApp and sent the next time the app starts.
"""
import json
import logging
from urllib.parse import parse_qsl, urlencode, urlsplit

from PySide6.QtCore import QByteArray, QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from app import FEEDBACK_PREFILL_URL
from app.paths import app_data_dir

FIELDS = ("type", "message", "where", "contact")       # the answers typed in the pre-filled link
# Type and Where are multiple-choice questions in the Google Form, so these must match
# its option labels exactly (Google rejects any other value).
TYPES = ("Bug", "New Feature", "Small Change", "Other")
WHERE_CHOICES = {"home": "Home", "learn": "Learn", "flashcards": "Flashcard", "quiz": "Quiz",
                 "graphs": "Graphs"}
TIMEOUT_MS = 15000

log = logging.getLogger(__name__)


def parse_prefill_url(url):
    """(post_url, {field: "entry.123"}) from a Google Forms pre-filled link, or None.

    The link looks like .../forms/d/e/<id>/viewform?usp=pp_url&entry.111=TYPE&entry.222=MESSAGE...
    """
    url = (url or "").strip()
    if not url:
        return None
    parts = urlsplit(url)
    if "docs.google.com" not in parts.netloc or "/forms/" not in parts.path:
        return None
    entries = {}
    for key, value in parse_qsl(parts.query):
        if key.startswith("entry.") and value.strip().lower() in FIELDS:
            entries[value.strip().lower()] = key
    if "message" not in entries:
        return None                                  # the one field we can't do without
    base = parts.path.rsplit("/", 1)[0]              # drop "viewform"
    return f"{parts.scheme}://{parts.netloc}{base}/formResponse", entries


OTHER = "Other"     # the form's Type question uses Google's built-in "Other:" write-in option


def build_payload(feedback, entries):
    """Form-encoded body: each feedback field under its entry.<number> name.

    Google's "Other" option isn't a normal choice: it's sent as the special value
    __other_option__ plus the write-in text in "<entry>.other_option_response".
    """
    data = {entries[k]: feedback.get(k, "") for k in FIELDS if k in entries}
    if "type" in entries and feedback.get("type") == OTHER:
        data[entries["type"]] = "__other_option__"
        data[entries["type"] + ".other_option_response"] = OTHER
    return urlencode(data)


def quiz_question_report(question, note, version, chosen=None):
    """The feedback dict for a report sent from under a quiz question: the user's note
    first, then what they don't see on screen (question id, unit, every choice, the
    right answer and the one they had picked) so the report can be traced."""
    def letter(i):
        return "none" if i is None else f"{chr(65 + i)}. {question.choices[i]}"
    lines = [note.strip(), "", "---",
             f"Quiz question {question.id} ({question.unit}, {question.level})",
             f"Question: {question.prompt}"]
    lines += [f"{chr(65 + i)}. {c}" for i, c in enumerate(question.choices)]
    lines += [f"Correct answer: {letter(question.answer)}",
              f"User's answer: {letter(chosen)}",
              f"v{version}"]
    return {"type": "Bug", "message": "\n".join(lines)}


# --- outbox: feedback waiting to be sent ---------------------------------------
FEEDBACK_OUTBOX = "feedback_outbox.jsonl"
QUIZ_OUTBOX = "quiz_report_outbox.jsonl"      # quiz reports go to their own form, so their own outbox


def outbox_path(name=FEEDBACK_OUTBOX):
    return app_data_dir() / name


def save_to_outbox(feedback, name=FEEDBACK_OUTBOX):
    with outbox_path(name).open("a", encoding="utf-8") as f:
        f.write(json.dumps(feedback, ensure_ascii=False) + "\n")


def take_outbox(name=FEEDBACK_OUTBOX):
    """Everything waiting in the outbox; the file is emptied (failed sends re-add themselves)."""
    path = outbox_path(name)
    if not path.exists():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            log.warning("Dropped an unreadable line from the feedback outbox")
    path.unlink()
    return items


class FeedbackSender(QObject):
    """Posts feedback without freezing the window. `finished(ok, message)` after each send."""
    finished = Signal(bool, str)

    def __init__(self, prefill_url=FEEDBACK_PREFILL_URL, parent=None, outbox=FEEDBACK_OUTBOX):
        super().__init__(parent)
        self._outbox = outbox
        self._target = parse_prefill_url(prefill_url)
        self._net = QNetworkAccessManager(self)
        if prefill_url and not self._target:
            log.warning("FEEDBACK_PREFILL_URL isn't a Google Forms pre-filled link with a MESSAGE answer")

    @property
    def configured(self):
        return self._target is not None

    def send(self, feedback, quiet=False):
        """Send one feedback dict. If it can't be sent it goes to the outbox.
        quiet=True (outbox retries) skips the finished signal."""
        if not self._target:
            save_to_outbox(feedback, self._outbox)
            if not quiet:
                self.finished.emit(False, "Feedback sending isn't set up yet, so it was saved "
                                          "on this computer and will be sent once it is.")
            return
        post_url, entries = self._target
        req = QNetworkRequest(QUrl(post_url))
        req.setHeader(QNetworkRequest.ContentTypeHeader, "application/x-www-form-urlencoded")
        req.setTransferTimeout(TIMEOUT_MS)
        reply = self._net.post(req, QByteArray(build_payload(feedback, entries).encode("utf-8")))
        reply.finished.connect(lambda: self._done(reply, feedback, quiet))

    def _done(self, reply, feedback, quiet):
        status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
        ok = reply.error() == QNetworkReply.NoError and status == 200
        if ok:
            log.info("Feedback sent")
            msg = "Thanks! Your feedback was sent."
        else:
            log.warning("Feedback not sent (%s, HTTP %s); kept in the outbox",
                        reply.errorString(), status)
            save_to_outbox(feedback, self._outbox)
            msg = ("Couldn't reach the feedback form (no internet?). It was saved and "
                   "will be sent automatically next time you open the app.")
        reply.deleteLater()
        if not quiet:
            self.finished.emit(ok, msg)

    def retry_outbox(self):
        """Send anything left over from earlier (called once at startup)."""
        if not self._target:
            return
        for item in take_outbox(self._outbox):
            self.send(item, quiet=True)
