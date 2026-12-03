"""App tour: coach marks over the real screens (Plan L).

`TourOverlay` is a child widget covering the whole MainWindow (nav bar and screens). It
dims everything, cuts a hole around the widget being explained and shows a callout
bubble with Back / Next / Skip. It eats every click, wheel turn and key press, so nothing
underneath can be changed while the tour runs; Esc is Skip, ← / → step back and forward.

A step can also open a dialog (the Custom deck picker, then the new-card editor on top of
it). The dialog is shown without being modal and gets its own shade with the bubble on
it; it's never accepted, so the saved Custom deck and your own cards don't change. The
tour closes it when a step no longer needs it.

The steps are data (`Step`): which screen to show, the dialog to open (if any), an
optional `prepare` that sets things up, a callable returning the target widget(s) or
None, and the text. `prepare` and `target` get the step's host: the dialog for a dialog
step, else the MainWindow. MainWindow owns the other side effects (`start_tour` /
`_end_tour`): it keeps the tour from saving the last lesson and puts the screens back the
way they were afterwards.
"""
from dataclasses import dataclass
from typing import Callable, Optional

from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app import APP_TITLE
from app.styles import PALETTE

HOLE_PAD = 8          # space between the target and the edge of its cut-out (px)
HOLE_RADIUS = 10
BUBBLE_WIDTH = 420
GAP = 14              # between the cut-out and the bubble
MARGIN = 12           # keep the bubble this far inside the window
DIM = QColor(PALETTE["bg"])
DIM.setAlpha(190)
FALLBACK_LESSON = "basic-derivatives"     # has a "See it:" row

# the example the tour types into the new-card editor (never saved)
EXAMPLE_CARD = ("Derivative of sinh x", r"\cosh x",
                "sinh and cosh are the hyperbolic functions.")


@dataclass
class Step:
    screen: str                                   # MainWindow screen key
    target: Optional[Callable] = None             # host -> widget, list of widgets, or None
    title: str = ""
    text: str = ""
    prepare: Optional[Callable] = None            # host -> None, run once the step is shown
    dialog: Optional[str] = None                  # a DIALOGS key: open it and point inside


def targets(step, host):
    """The step's target widgets that exist and are on screen (maybe empty)."""
    if step.target is None:
        return []
    found = step.target(host)
    if found is None:
        return []
    if not isinstance(found, (list, tuple)):
        found = [found]
    return [w for w in found if w is not None and w.isVisible()]


# --- dialogs the tour opens ----------------------------------------------------------
def _make_picker(window, _parent):
    from app.widgets import deck_picker
    fc = window.screens["flashcards"]
    return deck_picker.DeckPicker(fc._builtin, deck_picker.load_selection(), window)


def _make_editor(_window, parent):
    from app.widgets.card_editor import CardEditor
    dlg = CardEditor(parent=parent)
    front, answer, note = EXAMPLE_CARD
    dlg.front.setText(front)
    dlg.answer.setText(answer)
    dlg.is_math.setChecked(True)
    dlg.note.setPlainText(note)
    return dlg


# name -> (the dialog it opens on top of, or None; factory(window, parent dialog))
DIALOGS = {
    "picker": (None, _make_picker),
    "editor": ("picker", _make_editor),
}


def dialog_chain(name):
    """["picker", "editor"] for "editor": every dialog that has to be open, bottom first."""
    chain = []
    while name:
        chain.insert(0, name)
        name = DIALOGS[name][0]
    return chain


# --- the steps -----------------------------------------------------------------------
def tour_lesson(window):
    """The lesson for the "See it:" step: the Continue lesson if it has graphs."""
    saved = window.last_lesson()
    if saved and window.screens["learn"].graphs_for(saved):
        return saved
    return FALLBACK_LESSON


def _open_tour_lesson(window):
    window.screens["learn"].show_lesson(tour_lesson(window), expand=True)


def _show_quiz_setup(window):
    quiz = window.screens["quiz"]
    quiz.stack.setCurrentWidget(quiz.setup_page)


def _show_gallery(window):
    graphs = window.screens["graphs"]
    graphs.stack.setCurrentIndex(0)               # the gallery; an open graph stays underneath


def _show_my_cards(picker):
    """Fold the categories so "My cards" (the last group) shows near the top, clear of
    the bubble. The tour's picker is thrown away afterwards, so this changes nothing."""
    tree = picker.tree
    tree.collapseAll()
    root = tree.invisibleRootItem()
    mine = root.child(root.childCount() - 1)
    mine.setExpanded(True)
    tree.scrollToTop()


def _show_back(editor):
    if not editor.preview.showing_back():
        editor.preview.flip()


STEPS = [
    Step("home", None, f"Welcome to {APP_TITLE}",
         "This quick tour shows where everything is. Use Next and Back (or the arrow "
         "keys), and Skip or Esc to leave at any time."),
    Step("home", lambda w: list(w.screens["home"].level_buttons.values()), "Your level",
         "Pick Calc 1 or Calc 2 (which includes Calc 1). Material outside your level is dimmed in Learn and "
         "left out of flashcards and quizzes. You can change it here any time."),
    Step("home", lambda w: w.screens["home"].continue_btn, "Pick up where you left off",
         "This button reopens the last lesson you read. Before you've opened one, it "
         "starts you at the first lesson."),
    Step("learn", lambda w: w.screens["learn"].sidebar, "Lessons",
         "Learn has short lessons with worked examples and practice questions. Units "
         "outside your level are dimmed and listed last. Drag the dots on the divider to "
         "resize the sidebar."),
    Step("learn", lambda w: w.screens["learn"].see_it_row, "See it in a graph",
         "When a lesson has an interactive graph, a link to it sits right under the title. "
         "Back on the graph returns you to the lesson.", prepare=_open_tour_lesson),
    Step("flashcards", lambda w: list(w.screens["flashcards"].deck_buttons.values()),
         "Flashcard decks",
         "Practice the rules by deck: derivatives, integrals, trig, series or all of them. "
         "Space flips a card, then grade yourself Incorrect, Almost or Correct; missed "
         "cards come back."),
    Step("flashcards", lambda w: w.screens["flashcards"].deck_buttons["custom"],
         "Your own deck",
         "Custom plays only the cards you choose. Clicking it the first time (or Edit… "
         "next to it later) opens the picker. Let's look inside."),
    Step("flashcards", lambda d: d.tree, "Pick your cards",
         "Tick a whole category, a unit, or single cards. Cards outside your level are "
         "dimmed and locked, but stay in your deck for when you change level.",
         dialog="picker"),
    Step("flashcards", lambda d: [d.new_btn, d.edit_card_btn, d.delete_btn], "My cards",
         "Write your own cards with + New card. They're listed under \"My cards\" in the "
         "list; select one to Edit or Delete it.", prepare=_show_my_cards, dialog="picker"),
    Step("flashcards", lambda d: [d.front, d.answer, d.symbols, d.is_math],
         "Write a card",
         "Type the front and the back. The symbol buttons insert π, Σ, fractions, powers "
         "and more at the cursor; tick the box to show the answer as math.",
         dialog="editor"),
    Step("flashcards", lambda d: [d.preview, d.flip_btn], "Live preview",
         "The card redraws as you type, turned to the side you're filling in. Save adds it "
         "to My cards and your Custom deck. (The tour won't save this example.)",
         prepare=_show_back, dialog="editor"),
    Step("quiz", lambda w: w.screens["quiz"].setup_box, "Quiz",
         "Choose units and a length for a mixed review. Your score and the answers come at "
         "the end, and topics you keep missing show up on Home as weak topics.",
         prepare=_show_quiz_setup),
    Step("graphs", lambda w: w.screens["graphs"].stack.widget(0), "Graphs",
         "Interactive graphs: drag points and move sliders to watch the ideas change. "
         "Each one links back to its lesson with Learn more.", prepare=_show_gallery),
    Step("home", lambda w: w.search_bar, "Search everything",
         "Find any lesson, section, rule or graph. Press Ctrl+K on any screen to jump "
         "here."),
    Step("home", lambda w: w.about_btn, "About and feedback",
         "See the app's version and links, and send feedback, a suggestion or a bug "
         "report straight from here."),
    Step("home", None, "You're all set",
         "Take the tour again any time with Take a tour on Home."),
]


# --- the bubble and the shades -------------------------------------------------------
class _Bubble(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("tourBubble")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(BUBBLE_WIDTH)
        col = QVBoxLayout(self)
        col.setContentsMargins(20, 16, 20, 16)
        col.setSpacing(10)
        self.title = QLabel()
        self.title.setObjectName("tourTitle")
        self.title.setWordWrap(True)
        self.text = QLabel()
        self.text.setObjectName("tourText")
        self.text.setWordWrap(True)
        row = QHBoxLayout()
        self.count = QLabel()
        self.count.setObjectName("tourCount")
        self.skip_btn = QPushButton("Skip")
        self.back_btn = QPushButton("Back")
        self.next_btn = QPushButton("Next")
        self.next_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        self.skip_btn.setObjectName("tourSkip")
        self.back_btn.setObjectName("navBtn")
        row.addWidget(self.count)
        row.addStretch(1)
        for b in (self.skip_btn, self.back_btn, self.next_btn):
            b.setFocusPolicy(Qt.NoFocus)          # keys stay with the shade
            b.setCursor(Qt.PointingHandCursor)
            row.addWidget(b)
        col.addWidget(self.title)
        col.addWidget(self.text)
        col.addLayout(row)


class _Shade(QWidget):
    """Dims its host (the main window or a dialog), cuts out the target and swallows
    every click and key; keys go to the tour."""

    def __init__(self, host, tour):
        super().__init__(host)
        self.host = host
        self.tour = tour or self
        self._hole = None            # QRect of the cut-out, or None
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_NoMousePropagation, True)
        host.installEventFilter(self)

    def cover(self):
        self.setGeometry(self.host.rect())
        self.show()
        self.raise_()

    def place(self, widgets, bubble=None):
        """Cut out around `widgets` (in the host) and, if given, put `bubble` beside them."""
        self.setGeometry(self.host.rect())
        rect = QRect()
        for w in widgets:
            top_left = w.mapTo(self.host, w.rect().topLeft())
            rect = rect.united(QRect(top_left, w.size()))
        if rect.isNull():
            self._hole = None
        else:
            self._hole = rect.adjusted(-HOLE_PAD, -HOLE_PAD, HOLE_PAD, HOLE_PAD) \
                             .intersected(self.rect())
        if bubble is not None:
            # word-wrapped labels: ask the layout how tall it is at the fixed width
            bubble.setFixedHeight(bubble.layout().totalHeightForWidth(BUBBLE_WIDTH))
            bubble.move(self._bubble_pos(bubble.size()))
            bubble.raise_()
        self.update()

    def _bubble_pos(self, size):
        """Below the cut-out if it fits, else above, right, left; centered without one."""
        area = self.rect().adjusted(MARGIN, MARGIN, -MARGIN, -MARGIN)
        w, h = size.width(), size.height()
        hole = self._hole
        if hole is None:
            return area.center() - QRect(0, 0, w, h).center()

        def clamp_x(x):
            return max(area.left(), min(x, area.right() - w))

        def clamp_y(y):
            return max(area.top(), min(y, area.bottom() - h))

        cx = clamp_x(hole.center().x() - w // 2)
        cy = clamp_y(hole.center().y() - h // 2)
        if hole.bottom() + GAP + h <= area.bottom():
            return QPoint(cx, hole.bottom() + GAP)
        if hole.top() - GAP - h >= area.top():
            return QPoint(cx, hole.top() - GAP - h)
        if hole.right() + GAP + w <= area.right():
            return QPoint(hole.right() + GAP, cy)
        if hole.left() - GAP - w >= area.left():
            return QPoint(hole.left() - GAP - w, cy)
        # the target fills the host: sit inside it, at the bottom
        return QPoint(cx, area.bottom() - h)

    def hole_rect(self):
        return self._hole

    # --- painting and input ---
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        shade = QPainterPath()
        shade.addRect(QRectF(self.rect()))
        if self._hole is not None:
            hole = QPainterPath()
            hole.addRoundedRect(QRectF(self._hole), HOLE_RADIUS, HOLE_RADIUS)
            shade = shade.subtracted(hole)
        p.fillPath(shade, DIM)
        if self._hole is not None:
            p.setPen(QPen(QColor(PALETTE["focus"]), 2))
            p.drawRoundedRect(QRectF(self._hole), HOLE_RADIUS, HOLE_RADIUS)

    def eventFilter(self, obj, event):
        if obj is self.host and event.type() == QEvent.Resize:
            self.tour.relayout()
        return False

    def event(self, event):
        if event.type() == QEvent.ShortcutOverride:
            event.accept()                        # no app shortcuts (Space, Ctrl+K, …) underneath
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Escape:
            self.tour.skip()
        elif key in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.tour.next()
        elif key == Qt.Key_Left:
            self.tour.back()
        event.accept()                            # never passed on to the screen or dialog

    def mousePressEvent(self, event):
        self.setFocus()
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()

    def mouseDoubleClickEvent(self, event):
        event.accept()

    def wheelEvent(self, event):
        event.accept()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        # keep the keyboard: Tab or a stray click must not reach what's underneath
        QTimer.singleShot(0, self._refocus)

    def _refocus(self):
        try:
            if self.isVisible() and self.host.isActiveWindow() and self.tour.shade() is self:
                self.setFocus()
        except RuntimeError:
            pass

    def focusNextPrevChild(self, _next):
        return False                              # Tab doesn't leave the shade


# --- the tour ------------------------------------------------------------------------
class TourOverlay(_Shade):
    """The main window's shade, and the tour itself."""
    finished = Signal(bool)          # True = Done on the last step, False = skipped
    step_changed = Signal(int)

    def __init__(self, window, steps=STEPS):
        super().__init__(window, None)
        self.window_ = window
        self.steps = steps
        self.index = -1
        self.dialogs = {}            # name -> (dialog, its shade), bottom first

        self.bubble = _Bubble(self)
        self.bubble.skip_btn.clicked.connect(self.skip)
        self.bubble.back_btn.clicked.connect(self.back)
        self.bubble.next_btn.clicked.connect(self.next)

    # --- control ---
    def start(self):
        self.cover()
        self.go(0)

    def go(self, index):
        self.index = index
        step = self.steps[index]
        self.window_.show_screen(step.screen)
        self._open_dialogs(dialog_chain(step.dialog) if step.dialog else [])
        shade = self.shade()
        if self.bubble.parent() is not shade:
            self.bubble.setParent(shade)
        self.bubble.show()                        # setParent hides a widget, wherever it moved
        if step.prepare:
            step.prepare(self.host_for_step())
        b = self.bubble
        b.title.setText(step.title)
        b.text.setText(step.text)
        b.count.setText(f"{index + 1} / {len(self.steps)}")
        b.back_btn.setEnabled(index > 0)
        last = index == len(self.steps) - 1
        b.next_btn.setText("Done" if last else "Next")
        b.skip_btn.setVisible(not last)
        self.raise_()
        if shade is not self:
            shade.host.raise_()
            shade.host.activateWindow()
        shade.setFocus()
        self.relayout()
        for delay in (0, 80, 300):               # again once new pages are laid out
            QTimer.singleShot(delay, self._relayout_if_alive)
        self.step_changed.emit(index)

    def next(self):
        if self.index >= len(self.steps) - 1:
            self._finish(True)
        else:
            self.go(self.index + 1)

    def back(self):
        if self.index > 0:
            self.go(self.index - 1)

    def skip(self):
        self._finish(False)

    def _finish(self, completed):
        if self.index < 0:
            return                                # already finished
        self.index = -1
        self.bubble.setParent(self)               # survives the dialogs closing
        self._open_dialogs([])
        self.window_.removeEventFilter(self)
        self.hide()
        self.finished.emit(completed)
        self.deleteLater()

    # --- dialogs ---
    def _open_dialogs(self, wanted):
        """Close the open dialogs that aren't in `wanted`, then open the missing ones."""
        for name in reversed(list(self.dialogs)):
            if name not in wanted:
                dlg, shade = self.dialogs.pop(name)
                if self.bubble.parent() is shade:
                    self.bubble.setParent(self)
                dlg.removeEventFilter(self)
                dlg.hide()
                dlg.deleteLater()
        for name in wanted:
            if name in self.dialogs:
                continue
            parent_name, factory = DIALOGS[name]
            parent = self.dialogs[parent_name][0] if parent_name else None
            dlg = factory(self.window_, parent)
            dlg.setModal(False)                   # the shades do the blocking
            dlg.installEventFilter(self)          # its title-bar X is Skip
            dlg.show()
            shade = _Shade(dlg, self)
            shade.cover()
            self.dialogs[name] = (dlg, shade)

    def shade(self):
        """The shade the bubble sits on: the top dialog's, else the main window's."""
        if self.dialogs:
            return list(self.dialogs.values())[-1][1]
        return self

    def host_for_step(self):
        return self.shade().host

    # --- layout ---
    def current_targets(self):
        if self.index < 0:
            return []
        return targets(self.steps[self.index], self.host_for_step())

    def relayout(self):
        active = self.shade()
        found = self.current_targets()
        for shade in [self] + [s for _d, s in self.dialogs.values()]:
            if shade is active:
                shade.place(found, self.bubble)
            else:
                shade.place([])
        self.raise_()

    def _relayout_if_alive(self):
        try:
            if self.isVisible() and self.index >= 0:
                self.relayout()
        except RuntimeError:                       # deleted before the timer fired
            pass

    def bubble_rect(self):
        return self.bubble.geometry()

    def hole_rect(self):
        """The current step's cut-out, in its host's coordinates."""
        shade = self.shade()
        return shade._hole if shade is not self else self._hole

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Close and any(obj is d for d, _s in self.dialogs.values()):
            event.ignore()                         # closing a tour dialog ends the tour
            QTimer.singleShot(0, self.skip)
            return True
        return super().eventFilter(obj, event)
