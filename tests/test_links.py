"""Cross-screen links: Flashcards "Info" and Graphs "Learn more" open the right lesson."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.content import store, topic_to_lesson
from app.graph_registry import GRAPHS
from app.screens.flashcards import EXCLUDED_SOURCES

# Card sources whose lesson isn't written yet; Info shows the card on its own page until then.
# Remove an entry when its lesson lands (Plan D).
ALLOWED_ORPHAN_SOURCES = {
    "unit3_identities": "trig-identities lesson",
}

# Graph "Learn more" targets that are planned but not written. Plan D empties this.
PENDING_LESSONS = {"trig-unit-circle", "approximation"}


def flashcard_topics():
    return [t for t in store().topics if t["source"] not in EXCLUDED_SOURCES]


def test_every_flashcard_info_has_a_lesson_containing_it():
    t2l = topic_to_lesson()
    problems = []
    for t in flashcard_topics():
        lesson = t2l.get(t["id"])
        if lesson is None:
            if t["source"] not in ALLOWED_ORPHAN_SOURCES:
                problems.append(f"{t['id']}: no lesson includes it")
            continue
        ids = [b.get("id") for b in store().lesson(lesson)["blocks"] if b["type"] == "topic"]
        if t["id"] not in ids:
            problems.append(f"{t['id']}: mapped to {lesson} but not in its topic blocks")
    assert problems == []


def test_allowed_orphans_are_still_orphans():
    """Fails once a pending lesson is written, as a reminder to tidy the list above."""
    t2l = topic_to_lesson()
    for source in ALLOWED_ORPHAN_SOURCES:
        cards = [t for t in flashcard_topics() if t["source"] == source]
        assert cards and not all(t["id"] in t2l for t in cards), f"{source} is covered now"


def test_every_graph_learn_more_target_exists_or_is_pending():
    for g in GRAPHS:
        if g.lesson_id and g.factory:
            assert store().lesson_exists(g.lesson_id) or g.lesson_id in PENDING_LESSONS, g.id
    for lesson in PENDING_LESSONS:
        assert not store().lesson_exists(lesson), f"{lesson} is written now: remove it from PENDING_LESSONS"


@pytest.fixture(scope="module")
def learn():
    from app.screens.learn import LearnScreen
    QApplication.instance() or QApplication([])
    screen = LearnScreen()
    screen.setAttribute(Qt.WA_DontShowOnScreen, True)
    screen.show()
    yield screen
    screen.close()


def test_info_button_opens_the_cards_lesson(learn):
    from app.screens.flashcards import FlashcardsScreen
    cards = FlashcardsScreen()
    cards.info_requested.connect(learn.show_topic)
    t2l = topic_to_lesson()
    for topic in [t for t in flashcard_topics() if t["id"] in t2l][::7]:   # a spread of cards
        cards._queue = [topic]
        cards.info_btn.click()
        assert learn.current_lesson == t2l[topic["id"]], topic["id"]


def test_learn_more_opens_the_graphs_lesson(learn):
    from app.screens.graphs import GraphsScreen
    graphs = GraphsScreen()
    graphs.learn_requested.connect(learn.show_lesson)
    for g in GRAPHS:
        if g.factory and store().lesson_exists(g.lesson_id):
            graphs.open_graph(g.id)
            assert graphs.detail.learn_btn.isVisibleTo(graphs.detail)
            graphs.detail.learn_btn.click()
            assert learn.current_lesson == g.lesson_id, g.id
            graphs.show_gallery()
