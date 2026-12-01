"""In-app feedback: reading the Google Forms link, the outbox, and a real POST to a local server."""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from app import feedback as fb

PREFILL = ("https://docs.google.com/forms/d/e/1FAIpQLSabc123/viewform?usp=pp_url"
           "&entry.1111=TYPE&entry.2222=MESSAGE&entry.3333=WHERE&entry.4444=CONTACT")


@pytest.fixture(autouse=True)
def temp_app_data(tmp_path, monkeypatch):
    """Keep the outbox out of the real %LOCALAPPDATA%."""
    monkeypatch.setattr(fb, "app_data_dir", lambda: tmp_path)


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


_KEEP = []          # senders live for the whole run, as in the app (where MainWindow owns one)


def new_sender():
    sender = fb.FeedbackSender(prefill_url="")
    _KEEP.append(sender)
    return sender


def test_parse_prefill_url():
    post_url, entries = fb.parse_prefill_url(PREFILL)
    assert post_url == "https://docs.google.com/forms/d/e/1FAIpQLSabc123/formResponse"
    assert entries == {"type": "entry.1111", "message": "entry.2222",
                       "where": "entry.3333", "contact": "entry.4444"}


@pytest.mark.parametrize("bad", ["", "https://example.com/form?entry.1=MESSAGE",
                                 PREFILL.replace("MESSAGE", "something")])
def test_parse_rejects_unusable_links(bad):
    assert fb.parse_prefill_url(bad) is None


def test_build_payload_maps_fields():
    _, entries = fb.parse_prefill_url(PREFILL)
    body = parse_qs(fb.build_payload({"type": "Bug", "message": "x & y = 2",
                                      "where": "Learn > FTC", "contact": ""}, entries),
                    keep_blank_values=True)
    assert body == {"entry.1111": ["Bug"], "entry.2222": ["x & y = 2"],
                    "entry.3333": ["Learn > FTC"], "entry.4444": [""]}


def test_other_type_uses_google_write_in_fields():
    _, entries = fb.parse_prefill_url(PREFILL)
    body = parse_qs(fb.build_payload({"type": "Other", "message": "m"}, entries))
    assert body["entry.1111"] == ["__other_option__"]
    assert body["entry.1111.other_option_response"] == ["Other"]


def test_outbox_round_trip():
    fb.save_to_outbox({"message": "one"})
    fb.save_to_outbox({"message": "twó"})
    assert [i["message"] for i in fb.take_outbox()] == ["one", "twó"]
    assert fb.take_outbox() == []                      # emptied


def _wait_for(signal, timeout_ms=10000):
    loop, result = QEventLoop(), []
    signal.connect(lambda *args: (result.append(args), loop.quit()))
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()
    return result[0] if result else None


def test_unconfigured_sender_saves_locally(qapp):
    sender = new_sender()
    sender.send({"message": "hello"})                  # emits right away
    assert [i["message"] for i in fb.take_outbox()] == ["hello"]


def test_send_posts_form_fields(qapp):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"])).decode()
            received.append(parse_qs(body))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        sender = new_sender()
        _, entries = fb.parse_prefill_url(PREFILL)
        sender._target = (f"http://127.0.0.1:{server.server_port}/formResponse", entries)
        sender.send({"type": "Suggestion", "message": "More trig!", "where": "Home", "contact": ""})
        ok, msg = _wait_for(sender.finished)
    finally:
        server.shutdown()
    assert ok and "Thanks" in msg
    assert received[0]["entry.2222"] == ["More trig!"]
    assert fb.take_outbox() == []                      # nothing left behind


def test_failed_send_goes_to_outbox(qapp):
    sender = new_sender()
    _, entries = fb.parse_prefill_url(PREFILL)
    sender._target = ("http://127.0.0.1:9/formResponse", entries)   # nothing listens on port 9
    sender.send({"message": "offline note"})
    ok, msg = _wait_for(sender.finished)
    assert not ok and "saved" in msg
    assert [i["message"] for i in fb.take_outbox()] == ["offline note"]


def test_quiz_question_report_adds_hidden_details():
    from app.quiz import Question
    q = Question(id="limits#2", unit="Derivatives", level="calc1",
                 prompt=r"What is $\lim x$?", choices=("0", "1"), answer=1)
    msg = fb.quiz_question_report(q, "  B looks wrong  ", "9.9", chosen=0)["message"]
    assert msg.startswith("B looks wrong\n")            # the user's note comes first
    assert "limits#2" in msg and "Derivatives" in msg and r"What is $\lim x$?" in msg
    assert "Correct answer: B. 1" in msg and "User's answer: A. 0" in msg and "v9.9" in msg
    assert "User's answer: none" in fb.quiz_question_report(q, "x", "9.9")["message"]


def test_senders_keep_separate_outboxes(qapp):
    general = fb.FeedbackSender(prefill_url="")
    quiz_reports = fb.FeedbackSender(prefill_url="", outbox=fb.QUIZ_OUTBOX)
    _KEEP.extend([general, quiz_reports])
    general.send({"message": "about"})
    quiz_reports.send({"message": "quiz"})
    assert [i["message"] for i in fb.take_outbox()] == ["about"]
    assert [i["message"] for i in fb.take_outbox(fb.QUIZ_OUTBOX)] == ["quiz"]
