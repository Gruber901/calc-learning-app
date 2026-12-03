# app/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                               QPushButton, QStackedWidget, QButtonGroup, QMessageBox)
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QKeySequence, QShortcut

from app import APP_TITLE
from app.widgets.search_bar import SearchBar
from app.feedback import FeedbackSender
from app.widgets.about_dialog import AboutFeedbackDialog
from app import level, quiz
from app.content import lesson_exists
from app.screens.home import HomeScreen
from app.screens.learn import LearnScreen
from app.screens.flashcards import FlashcardsScreen
from app.screens.graphs import GraphsScreen
from app.screens.quiz import QuizScreen
from app.widgets.level_dialog import LevelDialog
from app.widgets.tour import TourOverlay

# (screen key, nav label)
NAV = [("home", "Home"), ("learn", "Learn"), ("flashcards", "Flashcards"),
       ("quiz", "Quiz"), ("graphs", "Graphs")]

LAST_LESSON_KEY = "learn/last_lesson"
GEOMETRY_KEY = "window/geometry"
SCREEN_KEY = "window/screen"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1100, 700)
        self.setMinimumSize(900, 600)
        self.settings = QSettings("CalcLearningApp", "CalcLearningApp")
        self.tour = None                 # the TourOverlay while the app tour runs

        # --- screens ---
        self.stack = QStackedWidget()
        # Clicking anywhere on a screen moves focus here (Qt walks up to the first parent
        # that takes click focus), so focus never stays stuck in the search box.
        self.stack.setFocusPolicy(Qt.ClickFocus)
        self.screens = {
            "home": HomeScreen(),
            "learn": LearnScreen(),
            "flashcards": FlashcardsScreen(),
            "quiz": QuizScreen(),
            "graphs": GraphsScreen(),
        }
        for screen in self.screens.values():
            self.stack.addWidget(screen)

        # --- top navigation: one checked button = the current screen ---
        nav_bar = QHBoxLayout()
        nav_bar.setContentsMargins(20, 8, 20, 0)   # no bottom margin: the tab underline sits on the bar's edge
        nav_bar.setSpacing(28)
        self.nav_group = QButtonGroup(self)          # exclusive by default
        self.nav_buttons = {}
        for key, label in NAV:
            btn = QPushButton(label)
            btn.setObjectName("navTab")
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.NoFocus)           # keeps screen shortcuts (Space etc.) working
            btn.clicked.connect(lambda checked=False, k=key: self.show_screen(k))
            self.nav_group.addButton(btn)
            self.nav_buttons[key] = btn
            nav_bar.addWidget(btn)
        nav_bar.addStretch()
        self.search_bar = SearchBar()
        self.search_bar.hit_chosen.connect(self.open_hit)
        nav_bar.addWidget(self.search_bar)
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self.search_bar.focus_search)
        self.about_btn = about_btn = QPushButton("About / Feedback")
        about_btn.setObjectName("navLink")
        about_btn.setFocusPolicy(Qt.NoFocus)
        about_btn.clicked.connect(self.show_about)
        nav_bar.addWidget(about_btn)

        # wrap the layout in a widget so it has a surface to paint
        nav_container = QWidget()
        nav_container.setObjectName("navBar")
        nav_container.setAttribute(Qt.WA_StyledBackground, True)
        nav_container.setLayout(nav_bar)

        # --- assemble ---
        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(nav_container)
        root.addWidget(self.stack, stretch=1)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

        # --- cross-screen links ---
        home, learn = self.screens["home"], self.screens["learn"]
        home.screen_requested.connect(self.show_screen)
        home.lesson_requested.connect(self.open_learn_lesson)
        learn.lesson_shown.connect(self._remember_lesson)
        learn.graph_requested.connect(self.open_graph_from_lesson)
        self.screens["graphs"].lesson_back_requested.connect(lambda: self.show_screen("learn"))
        self.screens["flashcards"].info_requested.connect(self.open_learn)
        self.screens["graphs"].learn_requested.connect(self.open_learn_lesson)
        self.screens["quiz"].lesson_requested.connect(self.open_learn_lesson)
        self.screens["quiz"].history_changed.connect(self._update_weak_topics)
        home.weak_quiz_requested.connect(self.quiz_weak_topics)
        home.tour_requested.connect(self.start_tour)
        level.notifier().changed.connect(lambda _lvl: self._update_home())

        self._update_home()
        self._restore_state()

        # feedback: anything that couldn't be sent last time goes out now
        self.feedback = FeedbackSender(parent=self)
        self.feedback.retry_outbox()
        self.screens["quiz"].report_sender.retry_outbox()   # quiz reports have their own form

    # --- remembered between launches: window size/position and the open screen ---
    def _restore_state(self):
        geometry = self.settings.value(GEOMETRY_KEY)
        if geometry is not None:
            self.restoreGeometry(geometry)      # Qt keeps it on a visible screen
        screen = self.settings.value(SCREEN_KEY, "home", type=str)
        if screen not in self.screens:
            screen = "home"
        saved_lesson = self.settings.value(LAST_LESSON_KEY, "", type=str)
        if screen == "learn" and lesson_exists(saved_lesson):
            self.screens["learn"].show_lesson(saved_lesson)   # reopen the lesson, not lesson 1
        self.show_screen(screen)

    def closeEvent(self, event):
        self.settings.setValue(GEOMETRY_KEY, self.saveGeometry())
        current = next(k for k, w in self.screens.items() if w is self.stack.currentWidget())
        self.settings.setValue(SCREEN_KEY, current)
        super().closeEvent(event)

    def ask_level_if_unset(self):
        """First-run prompt for Calc 1 / Calc 2. main.py calls this after the window
        is shown; tests and offscreen runs never do, so they're never blocked by it."""
        if not level.is_set():
            LevelDialog(self).exec()
            if self.offer_tour():
                self.start_tour()

    def offer_tour(self):
        """First run only, right after the level dialog: "Take a quick tour?"."""
        box = QMessageBox(QMessageBox.Question, "Welcome", "Take a quick tour of the app?",
                          parent=self)
        yes = box.addButton("Yes", QMessageBox.YesRole)
        box.addButton("Not now", QMessageBox.NoRole)
        box.setDefaultButton(yes)
        box.exec()
        return box.clickedButton() is yes

    # --- app tour (app/widgets/tour.py) ---
    def start_tour(self):
        if self.tour is not None:
            return self.tour
        learn, quiz_screen, graphs = (self.screens[k] for k in ("learn", "quiz", "graphs"))
        # put back afterwards: the lesson Learn shows, the Quiz page, an open graph
        self._tour_restore = {
            "lesson": learn.current_lesson or (learn._pending[0] if learn._pending else None),
            "quiz": quiz_screen.stack.currentIndex(),
            "graphs": graphs.stack.currentIndex(),
        }
        self.tour = TourOverlay(self)
        self.tour.finished.connect(self._end_tour)
        self.tour.start()
        return self.tour

    def _end_tour(self, _completed):
        self.tour = None
        saved = self._tour_restore
        learn = self.screens["learn"]
        self.show_screen("home")              # first, so Learn redraws only when next shown
        if saved["lesson"] and saved["lesson"] != learn.current_lesson:
            learn.show_lesson(saved["lesson"], expand=False)
        self.screens["quiz"].stack.setCurrentIndex(saved["quiz"])
        self.screens["graphs"].stack.setCurrentIndex(saved["graphs"])
        self.stack.setFocus()

    def last_lesson(self):
        """The saved "Continue" lesson id, or "" if there's none (or it's gone)."""
        saved = self.settings.value(LAST_LESSON_KEY, "", type=str)
        return saved if lesson_exists(saved) else ""

    def show_screen(self, key):
        self.stack.setCurrentWidget(self.screens[key])
        self.nav_buttons[key].setChecked(True)
        if self.search_bar.hasFocus():           # nav tabs take no focus: hand it to the screen
            self.stack.setFocus()

    def show_about(self):
        AboutFeedbackDialog(self.feedback, *self.where_am_i(), parent=self).exec()

    def where_am_i(self):
        """(screen key, detail) for feedback: e.g. ("learn", "Trig Substitution")."""
        key = next(k for k, w in self.screens.items() if w is self.stack.currentWidget())
        detail = ""
        if key == "learn" and self.screens["learn"].current_lesson:
            detail = self.screens["learn"].lesson_title(self.screens["learn"].current_lesson)
        elif key == "graphs":
            graphs = self.screens["graphs"]
            if graphs.stack.currentWidget() is graphs.detail and graphs.detail.entry:
                detail = graphs.detail.entry.title
        return key, detail

    def open_learn(self, topic_id):
        self.screens["learn"].show_topic(topic_id)   # sets sidebar and page
        self.show_screen("learn")

    def open_learn_lesson(self, lesson_id):         # used by Home and Graphs (lesson ids)
        self.screens["learn"].show_lesson(lesson_id)
        self.show_screen("learn")

    def open_graph_from_lesson(self, graph_id):
        """A lesson's "See it" link. Back on the graph returns to the lesson, still scrolled
        where it was (the lesson isn't redrawn)."""
        self.show_screen("graphs")                   # builds the gallery on first view
        self.screens["graphs"].open_graph(graph_id, return_to_lesson=True)

    def open_hit(self, hit):
        """Go to a search result (an app.search.SearchHit)."""
        if hit.kind == "lesson":
            self.open_learn_lesson(hit.target)
        elif hit.kind == "section":
            lesson_id, heading = hit.target
            self.screens["learn"].show_lesson(lesson_id, heading=heading)
            self.show_screen("learn")
        elif hit.kind == "topic":
            self.open_learn(hit.target)
        elif hit.kind == "graph":
            self.show_screen("graphs")               # builds the gallery on first view
            self.screens["graphs"].open_graph(hit.target)

    # --- Home: Continue button and weak topics ---
    def _update_home(self):
        self._update_continue()
        self._update_weak_topics()

    def _update_weak_topics(self):
        weak = quiz.weak_topics(level=level.current())
        self.screens["home"].set_weak_topics(bool(quiz.load_history()), [w.name for w in weak])

    def quiz_weak_topics(self):
        """Home's "Quiz these": start a weak-topic quiz right away."""
        self.screens["quiz"].start_weak()
        self.show_screen("quiz")

    # --- "Continue where you left off" ---
    def _remember_lesson(self, lesson_id):
        if self.tour is not None:                 # lessons the tour opens aren't the user's
            return
        if lesson_exists(lesson_id):
            self.settings.setValue(LAST_LESSON_KEY, lesson_id)
            self._update_continue()

    def _update_continue(self):
        learn = self.screens["learn"]
        saved = self.settings.value(LAST_LESSON_KEY, "", type=str)
        if lesson_exists(saved):
            self.screens["home"].set_continue(saved, learn.lesson_title(saved), True)
        else:
            first = learn.sidebar.first_lesson_id()
            self.screens["home"].set_continue(first, learn.lesson_title(first), False)
