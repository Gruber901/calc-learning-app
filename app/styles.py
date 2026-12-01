# app/styles.py
"""The app's colors and font sizes, and the global Qt stylesheet built from them.

Change a color here and every screen that uses it follows. Widgets that paint
themselves (FlipCard, FormulaView, GripSplitter) import PALETTE too.
Plot colors inside individual graphs (e.g. sin = red on the unit circle) stay in
those widgets, because they carry meaning there.
No Qt import here, so math_cache (which runs without Qt) can use it as well.
"""
from string import Template

PALETTE = {
    # dark app chrome
    "bg": "#1e1f29",              # screen background
    "surface": "#2a2b38",         # cards on the dark background
    "surface_muted": "#23242e",
    "nav_bg": "#2b2f3a",
    "nav_hover": "#3a3f4d",
    "text": "#f0f0f5",
    "text_muted": "#b8bac8",
    "text_nav": "#c8cad6",
    "text_disabled": "#6b6d7a",
    "out_of_level": "#8a8c9b",    # Learn sidebar units outside the user's level
    "accent": "#3b6ea5",          # buttons, current nav tab
    "accent_hover": "#4a85c5",
    "accent_pressed": "#2d5584",
    "accent_checked": "#186bc9",
    "accent_checked_border": "#1d4ed8",
    "focus": "#38bdf8",           # card hover outline
    "disabled_bg": "#444654",
    "disabled_text": "#888a99",
    "splitter_line": "#4a4f5c",
    "splitter_grip": "#9aa0ae",
    # flashcard grading
    "incorrect": "#c0392b", "incorrect_hover": "#e74c3c",
    "almost": "#d68910", "almost_hover": "#f39c12",
    "correct": "#1e8449", "correct_hover": "#27ae60",
    "secondary": "#34495e", "secondary_hover": "#4a6278",
    "grade_disabled_bg": "#555555", "grade_disabled_text": "#999999",
    # light "paper" surfaces: lesson page, flashcards, formula cards
    "paper": "#f7f5ef",
    "paper_box": "#ece8dc",
    "paper_rule": "#c9c4b5",
    "paper_text": "#1a1a1a",
    "paper_link": "#0b4f9e",
    "paper_choice": "#53afd4",
    "figure_fill": "#dce8f4",     # inside of lesson triangle figures
    "figure_axis": "#8a8778",     # axes and grid in lesson figures
    "figure_ray": "#2f5fb3",      # unit-circle angle ray, point and arc
    "figure_sin": "#d1453b",      # sin x in lesson graphs (red, like the Unit Circle graph)
    "figure_cos": "#2f6fed",      # cos x in lesson graphs (blue)
    "card": "#ffffff",
    "card_border": "#d0d5dd",
    "card_ink": "#1d2939",
    # answer feedback on the paper page
    "right_bg": "#dff0d8", "right_border": "#b6d7a8",
    "wrong_bg": "#f8d7da", "wrong_border": "#e6a8ae",
    "reveal_bg": "#fff3cd", "reveal_border": "#e6d28a",
}

BASE_FONT_PX = 18       # buttons, nav, sidebar, graph controls
LESSON_FONT_PX = 22     # body text on the lesson page

_QSS = Template("""
/* Default text size and screen background */
QWidget {
    background-color: $bg;
    color: $text;
    font-family: "Open Sans";   /* family name inside assets/fonts/OpenSans-*.ttf */
    font-size: ${base_px}px;
}

/* Labels inherit the background instead of painting their own box */
QLabel { background-color: transparent; }

/* Buttons */
QPushButton {
    background-color: $accent;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
}
QPushButton#incorrectBtn { background-color: $incorrect; color: white; border-radius: 8px; }
QPushButton#incorrectBtn:hover { background-color: $incorrect_hover; }
QPushButton#almostBtn { background-color: $almost; color: white; border-radius: 8px; }
QPushButton#almostBtn:hover { background-color: $almost_hover; }
QPushButton#correctBtn { background-color: $correct; color: white; border-radius: 8px; }
QPushButton#correctBtn:hover { background-color: $correct_hover; }
QPushButton#navBtn { background-color: $secondary; color: white; border-radius: 8px; }
QPushButton#navBtn:hover { background-color: $secondary_hover; }
QPushButton#incorrectBtn:disabled, QPushButton#almostBtn:disabled,
QPushButton#correctBtn:disabled, QPushButton#navBtn:disabled {
    background-color: $grade_disabled_bg; color: $grade_disabled_text;
}
QPushButton:hover { background-color: $accent_hover; }
QPushButton:pressed { background-color: $accent_pressed; }
QPushButton:disabled { background-color: $disabled_bg; color: $disabled_text; }
QPushButton:checked {
    background-color: $accent_checked;
    color: white;
    border: 1px solid $accent_checked_border;
}

#navBar { background-color: $nav_bg; }

/* Nav tabs: flat until hovered, the current screen stays highlighted */
QPushButton#navTab { background-color: transparent; color: $text_nav; }
QPushButton#navTab:hover { background-color: $nav_hover; color: white; }
QPushButton#navTab:checked { background-color: $accent; color: white; border: none; }

/* Global search box in the nav bar (its popup is styled in app/widgets/search_bar.py) */
QLineEdit#searchBox {
    background-color: $surface; color: $text;
    border: 1px solid $splitter_line; border-radius: 6px;
    padding: 5px 8px; font-size: 16px;
}
QLineEdit#searchBox:focus { border-color: $focus; }

/* Home screen */
QLabel#HomeTitle { font-size: 36px; font-weight: bold; }
QLabel#HomeIntro { color: $text_muted; }
QPushButton#continueBtn { padding: 12px 22px; font-weight: bold; }
#HomeCard { background: $surface; border: 2px solid transparent; border-radius: 12px; }
#HomeCard:hover { border-color: $focus; }
QLabel#HomeCardTitle { font-size: 26px; font-weight: bold; }
QLabel#HomeCardText { color: $text_muted; }
QLabel#levelLabel { color: $text_muted; }
QPushButton#levelBtn { background-color: $surface; color: $text_nav; padding: 6px 18px; }
QPushButton#levelBtn:hover { background-color: $nav_hover; color: white; }
QPushButton#levelBtn:checked { background-color: $accent; color: white; border: none; }
QPushButton#levelChoice { text-align: left; padding: 12px 18px; background-color: $surface; }
QPushButton#levelChoice:hover { background-color: $accent; }
QPushButton#tourBtn { background-color: $surface; color: $text_nav; padding: 6px 18px; }
QPushButton#tourBtn:hover { background-color: $nav_hover; color: white; }

/* App tour (app/widgets/tour.py) */
#tourBubble { background: $surface; border: 2px solid $focus; border-radius: 12px; }
QLabel#tourTitle { font-size: 20px; font-weight: bold; color: $text; }
QLabel#tourText { color: $text; }
QLabel#tourCount { color: $text_muted; font-size: 15px; }
QPushButton#tourSkip { background: transparent; color: $text_muted; padding: 6px 10px; }
QPushButton#tourSkip:hover { color: white; background: $nav_hover; }
#weakCard { background: $surface; border-radius: 12px; }
QLabel#weakTitle { font-size: 20px; font-weight: bold; }

/* Small grey hint lines (keyboard shortcuts etc.) */
QLabel#hint { color: $text_muted; font-size: 15px; }

/* Learn sidebar: lessons that aren't written yet */
QTreeView::item:disabled { color: $text_disabled; }

#GraphCard { background: $surface; border: 2px solid transparent; border-radius: 10px; }
#GraphCard:hover { border-color: $focus; }
#GraphCard[soon="true"] { background: $surface_muted; color: #777; }
#GraphCard[soon="true"]:hover { border-color: transparent; }
#GraphTitle { font-size: 20px; font-weight: bold; margin-left: 12px; }
QLabel#dialogHeading { font-size: 20px; font-weight: bold; }
QLabel#mathError { color: $incorrect_hover; }
QPushButton#symbolBtn { background-color: $surface; color: $text; min-width: 30px; max-width: 44px; padding: 3px 4px; font-size: 16px; }
QPushButton#symbolBtn:hover { background-color: $accent; }
QPushButton#symbolBtn:disabled { color: $text_disabled; background-color: $surface_muted; }
QToolButton#symbolMore { background-color: $surface; color: $text; padding: 4px 8px; border-radius: 4px; }
QToolButton#symbolMore::menu-indicator { image: none; }
QCheckBox#mathToggle::indicator { width: 14px; height: 14px; border: 2px solid $text_muted; border-radius: 4px; background: $bg; }
QCheckBox#mathToggle::indicator:checked { background: $accent_checked; border-color: $accent_checked; }
QTreeView#deckTree::indicator { width: 14px; height: 14px; border: 2px solid $text_muted; border-radius: 4px; background: $bg; }
QTreeView#deckTree::indicator:checked { background: $accent_checked; border-color: $accent_checked; }
QTreeView#deckTree::indicator:indeterminate { background: $secondary_hover; border-color: $accent_checked; }
QTreeView#deckTree::indicator:disabled { border-color: $text_disabled; }
QTreeView#deckTree::indicator:checked:disabled { background: $text_disabled; }

/* Learn screen: light "paper" page */
QScrollArea#lessonScroll { background-color: $paper; border: none; }
#lessonPage { background-color: $paper; }
#lessonPage QWidget { background-color: transparent; }
#lessonPage QLabel, #lessonPage QRadioButton, #lessonPage QPushButton { font-size: ${lesson_px}px; }
#lessonPage QLabel, #lessonPage QRadioButton { color: $paper_text; background-color: transparent; }
#lessonPage QLabel#lessonTitle { font-size: 24px; font-weight: bold; }
#lessonPage QLabel#graphLinks { font-size: 18px; }
#lessonPage QLabel#topicName, #lessonPage QLabel#summaryTitle { font-size: 18px; font-weight: bold; }
#lessonPage QRadioButton::indicator { width: 16px; height: 16px; border-radius: 9px; border: 2px solid $card_ink; background: $card; }
#lessonPage QRadioButton::indicator:checked { background: $accent; border: 2px solid $card_ink; }
#lessonPage QRadioButton::indicator:disabled { border-color: $paper_rule; }
#lessonPage QRadioButton::indicator:checked:disabled { background: $paper_rule; }
#lessonPage QWidget#choiceRow[selected="true"] { background-color: $paper_choice; border-radius: 6px; }
#lessonPage QWidget#choiceRow[answer="true"] { background-color: $right_bg; border: 1px solid $right_border; border-radius: 6px; }
#lessonPage QLabel#lessonHeading { font-size: 20px; font-weight: bold; padding-bottom: 4px; border-bottom: 2px solid $paper_rule; }
#lessonPage QFrame#lessonCard { background-color: $paper_box; border: 1px solid $paper_rule; border-radius: 8px; }
#lessonPage QFrame#lessonSummary { background-color: $paper_box; border: 1px solid $paper_rule; border-radius: 8px; }
#lessonPage QPushButton { background-color: $accent; color: white; }
#lessonPage QPushButton:disabled { background-color: $paper_rule; color: white; }
#lessonPage QFrame#feedback[state="right"] { background: $right_bg; border: 1px solid $right_border; border-radius: 6px; }
#lessonPage QFrame#feedback[state="wrong"] { background: $wrong_bg; border: 1px solid $wrong_border; border-radius: 6px; }
#lessonPage QFrame#feedback[state="reveal"] { background: $reveal_bg; border: 1px solid $reveal_border; border-radius: 6px; }

/* Quiz screen (app/screens/quiz.py): same paper page as Learn */
#lessonPage QCheckBox { color: $paper_text; font-size: ${lesson_px}px; spacing: 10px; }
#lessonPage QCheckBox:disabled { color: $paper_rule; }
#lessonPage QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid $card_ink; border-radius: 4px; background: $card; }
#lessonPage QCheckBox::indicator:checked { background: $accent; }
#lessonPage QCheckBox::indicator:disabled { border-color: $paper_rule; }
#lessonPage QLabel#quizNote { color: $card_ink; font-size: 17px; }
#lessonPage QPushButton#lengthBtn { background-color: $card; color: $card_ink; border: 1px solid $paper_rule; }
#lessonPage QPushButton#lengthBtn:checked { background-color: $accent; color: white; border: 1px solid $accent; }
#lessonPage QPushButton#quizPrimary { padding: 10px 24px; font-weight: bold; }
#lessonPage QPushButton#quizPrimary:disabled { background-color: $paper_rule; }
#lessonPage QPushButton#quizSecondary { background-color: $secondary; color: white; padding: 10px 20px; }
#lessonPage QPushButton#quizSecondary:hover { background-color: $secondary_hover; }
#lessonPage QPushButton#quizSecondary:disabled { background-color: $paper_rule; }
#lessonPage QPushButton#quizLink { background: transparent; color: $paper_link; padding: 2px 0; text-decoration: underline; font-size: 18px; }
#lessonPage QProgressBar#unitBar { background: $card; border: 1px solid $paper_rule; border-radius: 6px; }
#lessonPage QProgressBar#unitBar::chunk { background: $correct; border-radius: 5px; }

QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: $accent; }
""")

STYLESHEET = _QSS.substitute(PALETTE, base_px=BASE_FONT_PX, lesson_px=LESSON_FONT_PX)
