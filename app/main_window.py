# app/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                               QPushButton, QStackedWidget, QButtonGroup)
from PySide6.QtCore import Qt, QSettings

from app.content import lesson_exists
from app.screens.home import HomeScreen
from app.screens.learn import LearnScreen
from app.screens.flashcards import FlashcardsScreen
from app.screens.graphs import GraphsScreen

# (screen key, nav label). Quiz is left out until app/screens/quiz.py is built.
NAV = [("home", "Home"), ("learn", "Learn"),
       ("flashcards", "Flashcards"), ("graphs", "Graphs")]

LAST_LESSON_KEY = "learn/last_lesson"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calc Learning App")
        self.resize(1100, 700)
        self.settings = QSettings("CalcLearningApp", "CalcLearningApp")

        # --- screens ---
        self.stack = QStackedWidget()
        self.screens = {
            "home": HomeScreen(),
            "learn": LearnScreen(),
            "flashcards": FlashcardsScreen(),
            "graphs": GraphsScreen(),
        }
        for screen in self.screens.values():
            self.stack.addWidget(screen)

        # --- top navigation: one checked button = the current screen ---
        nav_bar = QHBoxLayout()
        nav_bar.setContentsMargins(12, 12, 12, 12)
        nav_bar.setSpacing(25)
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
        self.screens["flashcards"].info_requested.connect(self.open_learn)
        self.screens["graphs"].learn_requested.connect(self.open_learn_lesson)

        self._update_continue()
        self.show_screen("home")

    def show_screen(self, key):
        self.stack.setCurrentWidget(self.screens[key])
        self.nav_buttons[key].setChecked(True)

    def open_learn(self, topic_id):
        self.screens["learn"].show_topic(topic_id)   # sets sidebar and page
        self.show_screen("learn")

    def open_learn_lesson(self, lesson_id):         # used by Home and Graphs (lesson ids)
        self.screens["learn"].show_lesson(lesson_id)
        self.show_screen("learn")

    # --- "Continue where you left off" ---
    def _remember_lesson(self, lesson_id):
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
