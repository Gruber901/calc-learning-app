"""The nav-bar search box must not keep keyboard focus, or it swallows the screens' keys
(Flashcards' arrows, Space and Enter)."""
import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


@pytest.fixture
def window():
    QApplication.instance() or QApplication([])
    from app.main_window import MainWindow
    w = MainWindow()
    w.show()
    w.activateWindow()
    QApplication.processEvents()
    yield w
    w.close()


def test_search_box_only_takes_focus_when_asked():
    from app.widgets.search_bar import SearchBar
    QApplication.instance() or QApplication([])
    assert SearchBar().focusPolicy() == Qt.ClickFocus   # no Tab focus: not given focus at startup


def test_search_box_does_not_start_with_focus(window):
    assert not window.search_bar.hasFocus()


def test_switching_screens_or_clicking_takes_focus_from_search(window):
    window.search_bar.focus_search()
    QApplication.processEvents()
    if not window.search_bar.hasFocus():
        pytest.skip("this platform gives no keyboard focus to test windows")
    window.show_screen("flashcards")
    assert not window.search_bar.hasFocus()

    window.search_bar.focus_search()
    QApplication.processEvents()
    QTest.mouseClick(window.screens["flashcards"].card, Qt.LeftButton, pos=QPoint(50, 50))
    QApplication.processEvents()
    assert not window.search_bar.hasFocus()
