from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QScrollArea,
                               QLabel, QFrame)

from app.content import (load_all, load_outline, load_lesson, iter_leaves,
                         topic_to_lesson)
from app.widgets.lesson_sidebar import LessonSidebar
from app.widgets.math_label import MathLabel, RichLabel
from app.widgets.question_block import QuestionBlock
from app.widgets.example_block import ExampleBlock
from app.widgets.figure_label import FigureLabel
from app.widgets.grip_splitter import GripSplitter
from app.widgets.layout import centered
from app.graph_registry import GRAPHS
from app.styles import PALETTE


BLOCK_GAP = 28            # space between lesson blocks (px)
HEADING_GAP = 20          # extra space above each heading
PAGE_MAX_WIDTH = 820      # lesson column width cap, centered on wide windows
PAGE_MARGINS = (48, 32, 48, 48)   # minimum padding around the column: left, top, right, bottom

LINK_COLOR = PALETTE["paper_link"]      # dark blue, readable on the off-white page


def _link_html(html):
    """Qt ignores QSS/palette for rich-text links here, so style them in the HTML itself."""
    return f"<style>a {{ color: {LINK_COLOR}; }}</style>{html}"


class LearnScreen(QWidget):
    lesson_shown = Signal(str)      # a lesson id, every time a lesson is drawn
    graph_requested = Signal(str)   # a graph id, from a "See it" link

    def __init__(self, parent=None):
        super().__init__(parent)
        self._topics = {t["id"]: t for t in load_all()}
        self._topic_lesson = topic_to_lesson()
        self._titles = {l["lesson"]: l["title"] for l in iter_leaves(load_outline())}
        self._graphs = {g.id: g for g in GRAPHS if g.factory}   # placeholders have nothing to open

        self.sidebar = LessonSidebar()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setObjectName("lessonScroll")          # styled in app/styles.py

        self.splitter = GripSplitter(Qt.Horizontal)
        self.splitter.setHandleWidth(10)                 # wide enough for the grip dots
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.scroll)
        self.splitter.setCollapsible(0, True)
        self.splitter.setCollapsible(1, False)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([260, 840])

        layout = QHBoxLayout(self)          # the only layout in this method
        layout.addWidget(self.splitter)

        self.sidebar.lesson_selected.connect(self._render_lesson)
        self._pending = None            # (lesson_id, topic_id, heading) to draw when the screen is shown
        self.current_lesson = None      # the lesson on the page right now
        self.see_it_row = None          # the current lesson's "See it:" label, if any
        self.show_lesson(self.sidebar.first_lesson_id(), expand=False)

    def showEvent(self, event):
        super().showEvent(event)
        if self._pending:                # drawn on first view, not at app startup
            lesson_id, topic_id, heading = self._pending
            self._pending = None
            self._render_lesson(lesson_id, topic_id, heading)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sidebar.setMaximumWidth(self.width() // 2)   # cap at 50% of window


    # --- public: other screens call these ---
    def show_topic(self, topic_id, expand=True):
        lesson_id = self._topic_lesson.get(topic_id)
        if lesson_id:
            self.show_lesson(lesson_id, topic_id, expand)
        elif topic_id in self._topics:
            self._pending = None
            self.current_lesson = None
            self._render_orphan(topic_id)
        else:
            self.show_lesson(self.sidebar.first_lesson_id(), expand=expand)

    def graphs_for(self, lesson_id):
        """Gallery graphs whose lesson is `lesson_id` (the "See it:" row)."""
        return [g for g in self._graphs.values() if g.lesson_id == lesson_id]

    def lesson_title(self, lesson_id):
        return self._titles.get(lesson_id, lesson_id)

    def show_lesson(self, lesson_id, topic_id=None, expand=True, heading=None):
        """Draw a lesson, scrolled to a topic id or to its `heading`-th heading (0-based)."""
        self.sidebar.select_lesson(lesson_id, expand)    # moves highlight silently
        if self.isVisible():
            self._pending = None
            self._render_lesson(lesson_id, topic_id, heading)
        else:
            self._pending = (lesson_id, topic_id, heading)   # drawn by showEvent

    # --- rendering ---
    def _render_lesson(self, lesson_id, topic_id=None, heading=None):
        page, col = self._new_page(self._titles.get(lesson_id, ""))
        anchors, counts = {}, {"question": 0, "example": 0}
        headings = []                                # heading widgets, for search jumps
        graphs = self.graphs_for(lesson_id)
        self.see_it_row = None                       # the app tour points at it
        if graphs:
            self.see_it_row = self._graph_link("See it: ", graphs)
            col.addWidget(self.see_it_row)

        for b in load_lesson(lesson_id)["blocks"]:
            kind = b["type"]
            if kind == "text":
                col.addWidget(RichLabel(b["text"]))
            elif kind == "heading":
                col.addSpacing(HEADING_GAP)          # spacing, not a QSS margin: Qt mis-sizes wrapped labels with margins
                h = RichLabel(b["text"], fontsize=22)
                h.setObjectName("lessonHeading")
                h.setIndent(0)                       # a bordered QLabel indents its text by default
                headings.append(h)
                col.addWidget(h)
            elif kind == "summary":
                col.addWidget(self._summary_block(b, anchors))
            elif kind == "topic":
                w = self._topic_block(b["id"])
                anchors[b["id"]] = w
                col.addWidget(w)
            elif kind == "question":
                counts["question"] += 1
                col.addWidget(QuestionBlock(b, counts["question"]))
            elif kind == "example":
                counts["example"] += 1
                col.addWidget(ExampleBlock(b, counts["example"]))
            elif kind == "figure":
                col.addWidget(FigureLabel(b["figure"], background=PALETTE["paper"]))
            elif kind == "graph":
                g = self._graphs.get(b["id"])
                if g:
                    col.addWidget(self._graph_link("▶ See it: ", [g]))

        col.addStretch()
        self.scroll.setWidget(page)                  # scroll area deletes the old page
        if heading is not None and 0 <= heading < len(headings):
            h = headings[heading]
            self._scroll_soon(h)
        elif topic_id in anchors:
            target = anchors[topic_id]
            self._scroll_soon(target)
        self.current_lesson = lesson_id
        self.lesson_shown.emit(lesson_id)

    def _scroll_soon(self, widget):
        """Scroll to `widget` once the new page is laid out, and again after math images settle."""
        for delay in (50, 300):
            QTimer.singleShot(delay, lambda w=widget: self._scroll_if_alive(w))

    def _scroll_if_alive(self, widget):
        try:
            self._scroll_to_top(widget)
        except RuntimeError:            # the page was replaced before the timer fired
            pass

    def _scroll_to_top(self, widget):
        """Scroll so `widget` sits near the top of the page (not just barely in view)."""
        if self.scroll.widget() is None or not widget.isVisible():
            return
        y = widget.mapTo(self.scroll.widget(), widget.rect().topLeft()).y()
        self.scroll.verticalScrollBar().setValue(max(0, y - 20))

    def _summary_block(self, block, anchors):
        """Recap box: one row per topic id (name link + formula). Rows are built lazily on
        click, so `anchors` only needs to be complete by the time the user clicks."""
        box = QFrame()
        box.setObjectName("lessonSummary")
        v = QVBoxLayout(box)
        title = QLabel(block.get("title", "Recap"))
        title.setObjectName("summaryTitle")
        v.addWidget(title)
        for tid in block.get("ids", []):
            topic = self._topics.get(tid)
            if topic is None:
                v.addWidget(QLabel(f"Unknown topic id: {tid}"))
                continue
            name = QLabel(_link_html(f'<a href="{tid}">{topic["name"]}</a>'))
            name.linkActivated.connect(lambda t, a=anchors: self._jump_to(t, a))
            v.addWidget(name)
            v.addWidget(MathLabel(topic.get("formula", ""), topic.get("latex")))
        return box

    def _graph_link(self, prefix, graphs):
        """One line of links ("See it: A · B") that open graphs on the Graphs screen."""
        links = " · ".join(f'<a href="{g.id}">{g.title}</a>' for g in graphs)
        label = QLabel(_link_html(prefix + links))
        label.setObjectName("graphLinks")             # styled in app/styles.py
        label.linkActivated.connect(self.graph_requested)
        return label

    def _jump_to(self, topic_id, anchors):
        if topic_id in anchors:
            self._scroll_to_top(anchors[topic_id])
        else:
            self.show_topic(topic_id)

    def _render_orphan(self, topic_id):
        page, col = self._new_page(self._topics[topic_id]["name"])
        self.see_it_row = None
        note = QLabel("This Topic isn't in a lesson yet.")
        note.setWordWrap(True)
        col.addWidget(note)
        col.addWidget(self._topic_block(topic_id, show_name=False))
        col.addStretch()
        self.scroll.setWidget(page)

    def _new_page(self, title_text):
        """A light page holding a centered column; returns (page, column layout)."""
        column = QWidget()
        col = QVBoxLayout(column)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(BLOCK_GAP)
        page = centered(column, PAGE_MAX_WIDTH, PAGE_MARGINS)
        page.setObjectName("lessonPage")             # styled light in app/styles.py
        page.setAttribute(Qt.WA_StyledBackground, True)
        title = QLabel(title_text)
        title.setObjectName("lessonTitle")
        col.addWidget(title)
        return page, col

    def _topic_block(self, topic_id, show_name=True):
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        topic = self._topics.get(topic_id)
        if topic is None:
            v.addWidget(QLabel(f"Unknown topic id: {topic_id}"))   # flags typos in lesson JSON
            return box

        if show_name:
            name = QLabel(topic["name"])
            name.setObjectName("topicName")
            v.addWidget(name)
        v.addWidget(MathLabel(topic.get("formula", ""), topic.get("latex")))

        if topic.get("explanation"):
            expl = QLabel(topic["explanation"])
            expl.setWordWrap(True)
            v.addWidget(expl)
        if topic.get("video"):
            video = QLabel(_link_html(f'<a href="{topic["video"]}">Watch video</a>'))
            video.setOpenExternalLinks(True)
            v.addWidget(video)

        related = [self._topics[r] for r in topic.get("related", []) if r in self._topics]
        if related:
            links = ", ".join(f'<a href="{r["id"]}">{r["name"]}</a>' for r in related)
            rel = QLabel(_link_html(f"Related: {links}"))
            rel.linkActivated.connect(self.show_topic)
            v.addWidget(rel)
        return box