# app/screens/home.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class HomeScreen(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Home"))
