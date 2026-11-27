import hashlib
import inspect
import logging
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from app import __version__
from app.content import lesson_exists
from app.graph_registry import GRAPHS
from app.paths import app_data_dir, resource_root
from app.widgets.graph_card import GraphCard

THUMB_DIR = resource_root() / "assets" / "thumbnails"   # hand-made overrides
THUMB_SIZE = (640, 420)
THUMB_VERSION = 1        # bump to throw away every cached thumbnail
GALLERY_MAX_W, DETAIL_MAX_W = 1000, 1200
log = logging.getLogger(__name__)


def centered(inner, max_width):
    """Wrap `inner` so it stretches up to max_width, then gets side padding.""" 
    inner.setMaximumWidth(max_width)
    outer = QWidget()
    row = QHBoxLayout(outer)
    row.setContentsMargins(0, 0, 0, 0)
    row.addStretch(1)
    row.addWidget(inner, 1000)
    row.addStretch(1)
    return outer


def _thumb_cache_path(entry):
    """Cached thumbnail file. The name changes whenever the widget's source file changes,
    so editing a graph's code automatically makes a fresh thumbnail."""
    try:
        src = Path(inspect.getsourcefile(entry.factory))
        stamp = f"{src.stat().st_mtime_ns}-{src.stat().st_size}"
    except (TypeError, OSError):
        stamp = "nosrc"
    key = hashlib.md5(f"{entry.id}|{stamp}|{THUMB_SIZE}|{THUMB_VERSION}|{__version__}".encode()).hexdigest()
    d = app_data_dir() / "thumbnails"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{entry.id}-{key[:12]}.png"


def make_thumbnail(entry):
    override = THUMB_DIR / f"{entry.id}.png"       # hand-made image wins
    if override.exists():
        return QPixmap(str(override))
    cached = _thumb_cache_path(entry)
    if cached.exists():
        return QPixmap(str(cached))
    w = entry.factory()
    w.setAttribute(Qt.WA_DontShowOnScreen, True)   # render for real, but invisibly
    w.resize(*THUMB_SIZE)
    w.show()
    pix = getattr(w, "canvas", w).grab()           # just the plot if the widget has one
    w.close()
    w.deleteLater()
    if not pix.save(str(cached)):
        log.warning("Couldn't save thumbnail %s", cached)
    return pix


class GraphDetail(QWidget):
    back_requested = Signal()
    learn_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.entry = None
        self.live = None

        self.back_btn = QPushButton("← Back")
        self.title = QLabel()
        self.title.setObjectName("GraphTitle")
        self.learn_btn = QPushButton("Learn more")
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.body = QVBoxLayout()

        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(24, 16, 24, 16)
        top = QHBoxLayout()
        top.addWidget(self.back_btn)
        top.addWidget(self.title)
        top.addStretch(1)
        top.addWidget(self.learn_btn)
        col.addLayout(top)
        col.addWidget(self.hint)
        col.addLayout(self.body, 1)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(centered(inner, DETAIL_MAX_W))

        self.back_btn.clicked.connect(self.back_requested)
        self.learn_btn.clicked.connect(lambda: self.learn_requested.emit(self.entry.lesson_id))

    def show_entry(self, entry):
        self.clear()
        self.entry = entry
        self.title.setText(entry.title)
        self.hint.setText(entry.hint)
        self.learn_btn.setVisible(lesson_exists(entry.lesson_id))   # hide links to unwritten lessons
        self.live = entry.factory()                # fresh widget = default state
        self.body.addWidget(self.live, 1)

    def clear(self):
        if self.live:
            self.body.removeWidget(self.live)
            self.live.deleteLater()                # frees the matplotlib figure
            self.live = None


class GraphsScreen(QWidget):
    learn_requested = Signal(str)   # a lesson id

    def __init__(self):
        super().__init__()
        self.entries = {e.id: e for e in GRAPHS}
        self.stack = QStackedWidget()
        self._gallery = None                          # built the first time the screen is shown
        self.stack.addWidget(QWidget())               # index 0: stand-in until then
        self.detail = GraphDetail()
        self.stack.addWidget(self.detail)             # index 1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        self.detail.back_requested.connect(self.show_gallery)
        self.detail.learn_requested.connect(self.learn_requested)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._on_escape)

    def showEvent(self, event):
        """Build the gallery (and its thumbnails) on first view, not at app startup."""
        if self._gallery is None:
            self._gallery = self._build_gallery()
            stand_in = self.stack.widget(0)
            showing_gallery = self.stack.currentIndex() == 0
            self.stack.insertWidget(0, self._gallery)
            self.stack.removeWidget(stand_in)
            stand_in.deleteLater()
            if showing_gallery:
                self.stack.setCurrentIndex(0)
        super().showEvent(event)

    def _build_gallery(self):
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(24, 24, 24, 24)
        grid = QGridLayout()
        grid.setSpacing(20)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        built = [e for e in GRAPHS if e.factory]       # placeholders (no widget yet) are hidden
        for i, entry in enumerate(built):
            pix = make_thumbnail(entry)
            card = GraphCard(entry, pix)
            card.clicked.connect(self.open_graph)
            grid.addWidget(card, i // 2, i % 2)       # 2 columns, scroll for more

        col.addLayout(grid)
        col.addStretch(1)                             # keep rows from stretching tall

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(centered(inner, GALLERY_MAX_W))
        return scroll

    def open_graph(self, graph_id):
        self.detail.show_entry(self.entries[graph_id])
        self.stack.setCurrentIndex(1)

    def show_gallery(self):
        self.detail.clear()
        self.stack.setCurrentIndex(0)

    def _on_escape(self):
        if self.stack.currentIndex() == 1:
            self.show_gallery()