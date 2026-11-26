# app/styles.py
STYLESHEET = """
/* Default text size and screen background */
QWidget {
    background-color: #1e1f29;
    color: #f0f0f5;
    font-family: "Open Sans";   /* family name inside assets/fonts/OpenSans-*.ttf */
    font-size: 22px;

}

/* Labels inherit the background instead of painting their own box */
QLabel {
    background-color: transparent;
}

/* Buttons */
QPushButton {
    background-color: #3b6ea5;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;


}
QPushButton#incorrectBtn { background-color: #c0392b; color: white; border-radius: 8px; }
QPushButton#incorrectBtn:hover { background-color: #e74c3c; }

QPushButton#almostBtn { background-color: #d68910; color: white; border-radius: 8px; }
QPushButton#almostBtn:hover { background-color: #f39c12; }

QPushButton#correctBtn { background-color: #1e8449; color: white; border-radius: 8px; }
QPushButton#correctBtn:hover { background-color: #27ae60; }

QPushButton#navBtn { background-color: #34495e; color: white; border-radius: 8px; }
QPushButton#navBtn:hover { background-color: #4a6278; }

QPushButton#incorrectBtn:disabled, QPushButton#almostBtn:disabled,
QPushButton#correctBtn:disabled, QPushButton#navBtn:disabled {
    background-color: #555; color: #999;
}
QPushButton:hover {
    background-color: #4a85c5;
}
QPushButton:pressed {
    background-color: #2d5584;
}
QPushButton:disabled {
    background-color: #444654;
    color: #888a99;
}

QPushButton:checked {
    background-color: #186bc9;
    color: white;
    border: 1px solid #1d4ed8;
}

#navBar {
    background-color: #2b2f3a;
}

/* Nav tabs: flat until hovered, the current screen stays highlighted */
QPushButton#navTab { background-color: transparent; color: #c8cad6; }
QPushButton#navTab:hover { background-color: #3a3f4d; color: white; }
QPushButton#navTab:checked { background-color: #3b6ea5; color: white; border: none; }

/* Home screen */
QLabel#HomeTitle { font-size: 36px; font-weight: bold; }
QLabel#HomeIntro { color: #b8bac8; }
QPushButton#continueBtn { padding: 12px 22px; font-weight: bold; }
#HomeCard { background: #2a2b38; border: 2px solid transparent; border-radius: 12px; }
#HomeCard:hover { border-color: #38bdf8; }
QLabel#HomeCardTitle { font-size: 26px; font-weight: bold; }
QLabel#HomeCardText { font-size: 18px; color: #b8bac8; }

/* Learn sidebar: lessons that aren't written yet */
QTreeView::item:disabled { color: #6b6d7a; }

#GraphCard { background: #2a2b38; border: 2px solid transparent; border-radius: 10px; }
#GraphCard:hover { border-color: #38bdf8; }
#GraphCard[soon="true"] { background: #23242e; color: #777; }
#GraphCard[soon="true"]:hover { border-color: transparent; }
#GraphTitle { font-size: 20px; font-weight: bold; margin-left: 12px; }

/* Learn screen: light "paper" page */
#lessonPage { background-color: #f7f5ef; }
#lessonPage QWidget { background-color: transparent; }
#lessonPage QLabel, #lessonPage QRadioButton { color: #1a1a1a; background-color: transparent; }
#lessonPage QWidget#choiceRow[selected="true"] { background-color: #53afd4; border-radius: 6px; }
#lessonPage QLabel#lessonHeading { font-size: 20px; font-weight: bold; margin-top: 14px; padding-bottom: 4px; border-bottom: 2px solid #c9c4b5; }
#lessonPage QFrame#lessonSummary { background-color: #ece8dc; border: 1px solid #c9c4b5; border-radius: 8px; }
#lessonPage QPushButton { background-color: #3b6ea5; color: white; }

QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: #3a6ea5; }

"""
