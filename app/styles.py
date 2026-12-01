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
    # dark app chrome: neutral greys (no blue tint), hairline borders, one accent
    "bg": "#1c1c1c",              # screen background
    "surface": "#2b2b2b",         # cards and default (secondary) buttons
    "surface_muted": "#252525",
    "border": "#383838",          # 1px hairline around cards, buttons, inputs
    "border_hover": "#4a4a4a",
    "nav_bg": "#202020",
    "nav_hover": "#333333",
    "text": "#f3f3f3",
    "text_muted": "#a3a3a3",
    "text_nav": "#c8c8c8",
    "text_disabled": "#6a6a6a",
    "out_of_level": "#8a8a8a",    # Learn sidebar units outside the user's level
    "accent": "#6aabff",          # the one accent: primary action, current tab, focus
    "accent_hover": "#85bbff",
    "accent_pressed": "#4c9aff",
    "on_accent": "#0b1220",       # text on an accent fill
    "accent_checked": "#6aabff",  # checkbox / indicator fill
    "accent_checked_border": "#6aabff",
    "focus": "#6aabff",           # card hover outline
    "disabled_bg": "#262626",
    "disabled_text": "#6a6a6a",
    "splitter_line": "#3a3a3a",
    "splitter_grip": "#8a8a8a",
    # flashcard grading: tinted at rest, solid on hover
    "incorrect": "#e5484d", "incorrect_hover": "#ec5d61", "incorrect_tint": "rgba(229, 72, 77, 0.16)",
    "almost": "#f5a524", "almost_hover": "#f7b443", "almost_tint": "rgba(245, 165, 36, 0.16)",
    "correct": "#30a46c", "correct_hover": "#3cb97c", "correct_tint": "rgba(48, 164, 108, 0.16)",
    "secondary": "#2b2b2b", "secondary_hover": "#333333",
    "grade_disabled_bg": "#262626", "grade_disabled_text": "#6a6a6a",
    # light "paper" surfaces: lesson page, flashcards, formula cards
    "paper": "#fafaf7",
    "paper_box": "#ffffff",
    "paper_rule": "#e2dfd6",
    "paper_muted": "#8c8a82",     # disabled text on paper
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

/* Buttons. Default = neutral "secondary"; the accent fill is kept for the one
   main action per screen (objectName primaryBtn / continueBtn / quizPrimary). */
QPushButton {
    background-color: $surface;
    color: $text;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 7px 14px;
}
QPushButton:hover { background-color: $nav_hover; border-color: $border_hover; }
QPushButton:pressed { background-color: $surface_muted; }
QPushButton:disabled { background-color: transparent; color: $text_disabled; border-color: $border; }
/* Checkable buttons act as a segmented control: the chosen one gets an accent outline */
QPushButton:checked { background-color: $surface; color: $accent; border: 2px solid $accent; padding: 6px 13px; }

QPushButton#primaryBtn, QPushButton#continueBtn {
    background-color: $accent; color: $on_accent; border: 1px solid $accent; font-weight: 600;
}
QPushButton#primaryBtn:hover, QPushButton#continueBtn:hover { background-color: $accent_hover; border-color: $accent_hover; }
QPushButton#primaryBtn:pressed, QPushButton#continueBtn:pressed { background-color: $accent_pressed; border-color: $accent_pressed; }
QPushButton#primaryBtn:disabled { background-color: transparent; color: $text_disabled; border-color: $border; }

/* Flashcard grading: tinted at rest, solid on hover */
QPushButton#incorrectBtn { background-color: $incorrect_tint; color: $incorrect_hover; border: 1px solid $incorrect; border-radius: 8px; }
QPushButton#incorrectBtn:hover { background-color: $incorrect; color: white; }
QPushButton#almostBtn { background-color: $almost_tint; color: $almost_hover; border: 1px solid $almost; border-radius: 8px; }
QPushButton#almostBtn:hover { background-color: $almost; color: $on_accent; }
QPushButton#correctBtn { background-color: $correct_tint; color: $correct_hover; border: 1px solid $correct; border-radius: 8px; }
QPushButton#correctBtn:hover { background-color: $correct; color: white; }
QPushButton#navBtn { border-radius: 8px; }
QPushButton#incorrectBtn:disabled, QPushButton#almostBtn:disabled,
QPushButton#correctBtn:disabled, QPushButton#navBtn:disabled {
    background-color: transparent; color: $grade_disabled_text; border-color: $border;
}

/* Inputs */
QComboBox, QLineEdit {
    background-color: $surface; color: $text;
    border: 1px solid $border; border-radius: 6px; padding: 5px 8px;
}
QComboBox:hover, QLineEdit:hover { border-color: $border_hover; }
QComboBox:focus, QLineEdit:focus { border-color: $accent; }
QComboBox QAbstractItemView {
    background-color: $surface; border: 1px solid $border;
    selection-background-color: $nav_hover; selection-color: $text;
}
QSlider::groove:horizontal { height: 4px; background: $border; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: 2px; }
QSlider::handle:horizontal {
    background: $text; border: 3px solid $accent;
    width: 12px; height: 12px; margin: -7px 0; border-radius: 9px;
}

/* Top nav: flat tabs, the current screen gets an accent underline */
#navBar { background-color: $nav_bg; border-bottom: 1px solid $border; }
QLabel#navBrand { font-weight: 600; color: $text; padding: 0 12px 12px 0; }
QPushButton#navTab {
    background-color: transparent; color: $text_nav;
    border: none; border-bottom: 2px solid transparent; border-radius: 0;
    padding: 8px 4px 10px 4px;
}
QPushButton#navTab:hover { background-color: transparent; color: $text; }
QPushButton#navTab:checked { color: $text; font-weight: 600; border-bottom: 3px solid $accent; padding-bottom: 9px; }
QPushButton#navLink {
    background-color: transparent; color: $text_muted; border: none; padding: 8px 4px 10px 4px;
}
QPushButton#navLink:hover { background-color: transparent; color: $text; }

/* Global search box in the nav bar (its popup is styled in app/widgets/search_bar.py) */
QLineEdit#searchBox {
    background-color: $surface; color: $text;
    border: 1px solid $border; border-radius: 6px;
    padding: 5px 8px; font-size: 16px;
}
QLineEdit#searchBox:focus { border-color: $focus; }

/* Home screen */
QLabel#HomeTitle { font-size: 36px; font-weight: bold; }
QLabel#HomeIntro { color: $text_muted; }
QPushButton#continueBtn { padding: 12px 22px; font-weight: bold; }
#HomeCard { background: $surface; border: 1px solid $border; border-radius: 12px; }
#HomeCard:hover { border-color: $focus; }
QLabel#HomeCardTitle { font-size: 26px; font-weight: bold; }
QLabel#HomeCardText { color: $text_muted; }
QLabel#levelLabel { color: $text_muted; }
QPushButton#levelBtn { color: $text_nav; padding: 6px 18px; }
QPushButton#levelBtn:hover { color: $text; }
QPushButton#levelBtn:checked { color: $accent; border: 2px solid $accent; padding: 5px 17px; }
QPushButton#levelChoice { text-align: left; padding: 12px 18px; background-color: $surface; }
QPushButton#levelChoice:hover { background-color: $nav_hover; border-color: $accent; }
QPushButton#tourBtn { color: $text_nav; padding: 6px 18px; }
QPushButton#tourBtn:hover { color: $text; }

/* App tour (app/widgets/tour.py) */
#tourBubble { background: $surface; border: 1px solid $accent; border-radius: 12px; }
QLabel#tourTitle { font-size: 20px; font-weight: bold; color: $text; }
QLabel#tourText { color: $text; }
QLabel#tourCount { color: $text_muted; font-size: 15px; }
QPushButton#tourSkip { background: transparent; color: $text_muted; border: none; padding: 6px 10px; }
QPushButton#tourSkip:hover { color: white; background: $nav_hover; }
#weakCard { background: $surface; border: 1px solid $border; border-radius: 12px; }
QLabel#weakTitle { font-size: 20px; font-weight: bold; }

/* Small grey hint lines (keyboard shortcuts etc.) */
QLabel#hint { color: $text_muted; font-size: 15px; }

/* Learn sidebar: lessons that aren't written yet */
QTreeView::item:disabled { color: $text_disabled; }

#GraphCard { background: $surface; border: 1px solid $border; border-radius: 10px; }
#GraphCard:hover { border-color: $focus; }
#GraphCard[soon="true"] { background: $surface_muted; color: $text_disabled; }
#GraphCard[soon="true"]:hover { border-color: $border; }
#GraphTitle { font-size: 20px; font-weight: bold; margin-left: 12px; }
QLabel#dialogHeading { font-size: 20px; font-weight: bold; }
QLabel#mathError { color: $incorrect_hover; }
QPushButton#symbolBtn { background-color: $surface; color: $text; min-width: 30px; max-width: 44px; padding: 3px 4px; font-size: 16px; }
QPushButton#symbolBtn:hover { background-color: $nav_hover; border-color: $accent; }
QPushButton#symbolBtn:disabled { color: $text_disabled; background-color: $surface_muted; }
QToolButton#symbolMore { background-color: $surface; color: $text; border: 1px solid $border; padding: 4px 8px; border-radius: 4px; }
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
#lessonPage QRadioButton::indicator:checked { background: $figure_ray; border: 2px solid $card_ink; }
#lessonPage QRadioButton::indicator:disabled { border-color: $paper_rule; }
#lessonPage QRadioButton::indicator:checked:disabled { background: $paper_rule; }
#lessonPage QWidget#choiceRow[selected="true"] { background-color: $paper_choice; border-radius: 6px; }
#lessonPage QWidget#choiceRow[answer="true"] { background-color: $right_bg; border: 1px solid $right_border; border-radius: 6px; }
#lessonPage QLabel#lessonHeading { font-size: 20px; font-weight: bold; padding-bottom: 4px; border-bottom: 2px solid $paper_rule; }
#lessonPage QFrame#lessonCard { background-color: $paper_box; border: 1px solid $paper_rule; border-radius: 8px; }
#lessonPage QFrame#lessonSummary { background-color: $paper_box; border: 1px solid $paper_rule; border-radius: 8px; }
#lessonPage QPushButton { background-color: $card; color: $card_ink; border: 1px solid $paper_rule; }
#lessonPage QPushButton:hover { background-color: $paper; border-color: $paper_muted; }
#lessonPage QPushButton:disabled { background-color: transparent; color: $paper_muted; border-color: $paper_rule; }
#lessonPage QPushButton#primaryBtn, #lessonPage QPushButton#quizPrimary {
    background-color: $accent; color: $on_accent; border: 1px solid $accent; font-weight: 600;
}
#lessonPage QPushButton#primaryBtn:hover, #lessonPage QPushButton#quizPrimary:hover { background-color: $accent_hover; border-color: $accent_hover; }
#lessonPage QPushButton#primaryBtn:pressed, #lessonPage QPushButton#quizPrimary:pressed { background-color: $accent_pressed; }
#lessonPage QPushButton#primaryBtn:disabled, #lessonPage QPushButton#quizPrimary:disabled {
    background-color: transparent; color: $paper_muted; border-color: $paper_rule;
}
#lessonPage QFrame#feedback[state="right"] { background: $right_bg; border: 1px solid $right_border; border-radius: 6px; }
#lessonPage QFrame#feedback[state="wrong"] { background: $wrong_bg; border: 1px solid $wrong_border; border-radius: 6px; }
#lessonPage QFrame#feedback[state="reveal"] { background: $reveal_bg; border: 1px solid $reveal_border; border-radius: 6px; }

/* Quiz screen (app/screens/quiz.py): same paper page as Learn */
#lessonPage QCheckBox { color: $paper_text; font-size: ${lesson_px}px; spacing: 10px; }
#lessonPage QCheckBox:disabled { color: $paper_rule; }
#lessonPage QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid $card_ink; border-radius: 4px; background: $card; }
#lessonPage QCheckBox::indicator:checked { background: $figure_ray; }
#lessonPage QCheckBox::indicator:disabled { border-color: $paper_rule; }
#lessonPage QLabel#quizNote { color: $card_ink; font-size: 17px; }
#lessonPage QPushButton#lengthBtn { background-color: $card; color: $card_ink; border: 1px solid $paper_rule; }
#lessonPage QPushButton#lengthBtn:checked { background-color: $card; color: $paper_link; border: 3px solid $accent; padding: 5px 12px; }
#lessonPage QPushButton#quizPrimary { padding: 10px 24px; font-weight: bold; }
#lessonPage QPushButton#quizSecondary { padding: 10px 20px; }
#lessonPage QPushButton#quizLink { background: transparent; border: none; color: $paper_link; padding: 2px 0; text-decoration: underline; font-size: 18px; }
#lessonPage QPushButton#reportLink { background: transparent; border: none; color: $paper_muted; padding: 0; font-size: 15px; }
#lessonPage QPushButton#reportLink:hover { color: $paper_link; text-decoration: underline; }
/* Quiz results: every question, right answers in green, wrong picks in red */
#lessonPage QFrame#reviewCard { background-color: $paper_box; border: 1px solid $paper_rule; border-left: 4px solid $paper_rule; border-radius: 8px; }
#lessonPage QFrame#reviewCard[result="right"] { border-left-color: $correct; }
#lessonPage QFrame#reviewCard[result="wrong"] { border-left-color: $incorrect; }
#lessonPage QWidget#reviewChoice[state="right"] { background-color: $right_bg; border: 1px solid $right_border; border-radius: 6px; }
#lessonPage QWidget#reviewChoice[state="wrong"] { background-color: $wrong_bg; border: 1px solid $wrong_border; border-radius: 6px; }
#lessonPage QLabel#choiceTag { font-size: 16px; color: $card_ink; }
#lessonPage QLabel#verdict { font-size: 16px; font-weight: 600; padding: 2px 10px; border-radius: 10px; }
#lessonPage QLabel#verdict[result="right"] { color: #1d6b45; background-color: $right_bg; }
#lessonPage QLabel#verdict[result="wrong"] { color: #a32d2d; background-color: $wrong_bg; }
#lessonPage QFrame#reportBox { background-color: $paper_box; border: 1px solid $paper_rule; border-radius: 8px; }
#lessonPage QPlainTextEdit { background-color: $card; color: $card_ink; border: 1px solid $paper_rule; border-radius: 6px; padding: 4px; font-size: 17px; }
#lessonPage QPlainTextEdit:focus { border-color: $accent; }
#lessonPage QPushButton#reportSend, #lessonPage QPushButton#reportCancel { font-size: 16px; padding: 5px 14px; }
#lessonPage QProgressBar#unitBar { background: $card; border: 1px solid $paper_rule; border-radius: 6px; }
#lessonPage QProgressBar#unitBar::chunk { background: $correct; border-radius: 5px; }

QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: $accent; }
""")

STYLESHEET = _QSS.substitute(PALETTE, base_px=BASE_FONT_PX, lesson_px=LESSON_FONT_PX)
