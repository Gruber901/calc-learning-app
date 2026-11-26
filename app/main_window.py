# app/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
                               QPushButton, QStackedWidget)
from PySide6.QtCore import Qt


from app.screens.home import HomeScreen
from app.screens.learn import LearnScreen
from app.screens.flashcards import FlashcardsScreen
from app.screens.graphs import GraphsScreen
from app.screens.quiz import QuizScreen


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calc Learning App")
        self.resize(1100, 700)

        # --- screens ---
        self.stack = QStackedWidget()
        self.screens = {
            "home": HomeScreen(),
            "learn": LearnScreen(),
            "flashcards": FlashcardsScreen(),
            "graphs": GraphsScreen(),
            "quiz": QuizScreen(),
        }
        for screen in self.screens.values():
            self.stack.addWidget(screen)

        # --- top navigation ---
        nav_bar = QHBoxLayout()
        nav_bar.setContentsMargins(12, 12, 12, 12)
        nav_bar.setSpacing(25)
        for key, label in [("home", "Home"), ("learn", "Learn"),
                           ("flashcards", "Flashcards"), ("graphs", "Graphs"),
                           ("quiz", "Quiz")]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda checked=False, k=key: self.show_screen(k))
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
        self.screens["flashcards"].info_requested.connect(self.open_learn)
        self.screens["graphs"].learn_requested.connect(self.open_learn_lesson)

        self.show_screen("home")

    def show_screen(self, key):
        self.stack.setCurrentWidget(self.screens[key])

    def open_learn(self, topic_id):
        self.screens["learn"].show_topic(topic_id)   # sets sidebar and page
        self.show_screen("learn")

    def open_learn_lesson(self, lesson_id):         # used by Graphs (lesson ids)
        self.screens["learn"].show_lesson(lesson_id)
        self.show_screen("learn")
