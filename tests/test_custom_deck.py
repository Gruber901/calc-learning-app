"""Custom flashcard deck: saving, the picker, and the Flashcards screen's Custom button."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app import level
from app.content import NON_CARD_SOURCES, store
from app.widgets import deck_picker
from app.widgets.deck_picker import DeckPicker


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _cards():
    return [t for t in store().topics if t.get("source") not in NON_CARD_SOURCES]


def _one(lvl):
    return next(t for t in _cards() if t.get("level", "calc1") == lvl)


def test_nothing_saved_reads_none():
    assert deck_picker.load_selection() is None


def test_save_load_round_trip_drops_unknown_ids():
    a, b = _one("calc1")["id"], _one("calc2")["id"]
    deck_picker.save_selection({a, b, "no-such-card"})
    assert deck_picker.load_selection() == {a, b}
    deck_picker.save_selection({a})                    # a 1-item list survives QSettings
    assert deck_picker.load_selection() == {a}
    deck_picker.save_selection(set())                  # saved but empty is not "never saved"
    assert deck_picker.load_selection() == set()


def test_picker_ok_disabled_at_zero_and_all_none(qapp):
    dlg = DeckPicker(_cards(), selected=set())
    assert not dlg.ok_btn.isEnabled()
    dlg.all_btn.click()
    assert dlg.ok_btn.isEnabled() and dlg.selected() == {t["id"] for t in _cards()}
    dlg.none_btn.click()
    assert not dlg.ok_btn.isEnabled() and dlg.selected() == set()


def test_picker_group_checks_its_cards(qapp):
    dlg = DeckPicker(_cards(), selected=set())
    group = dlg.tree.topLevelItem(0)                   # Derivatives
    group.setCheckState(0, Qt.Checked)
    derivs = {t["id"] for t in _cards() if t["category"] == "derivatives"}
    assert dlg.selected() == derivs
    group.child(0).setCheckState(0, Qt.Unchecked)      # one card off: the category goes partial
    assert group.checkState(0) == Qt.PartiallyChecked

    integrals = dlg.tree.topLevelItem(1)
    units = {integrals.child(i).text(0): integrals.child(i) for i in range(integrals.childCount())}
    techniques = units["Techniques"]                   # a unit row nested in its category
    techniques.setCheckState(0, Qt.Checked)
    assert integrals.checkState(0) == Qt.PartiallyChecked
    techniques.child(0).setCheckState(0, Qt.Unchecked)
    assert techniques.checkState(0) == Qt.PartiallyChecked


def test_out_of_level_cards_are_locked_but_kept(qapp):
    level.set("calc1")
    c2 = _one("calc2")["id"]
    dlg = DeckPicker(_cards(), selected={c2})
    assert not dlg.ok_btn.isEnabled()                  # nothing playable checked
    dlg.none_btn.click()
    assert c2 in dlg.selected()                        # None leaves locked cards alone
    leaf = next(l for l in dlg._leaves if l.data(0, deck_picker.ID_ROLE) == c2)
    assert not leaf.flags() & Qt.ItemIsEnabled and "(Calc 2)" in leaf.text(0)


# --- Flashcards screen ---
@pytest.fixture
def cards_screen(qapp):
    from app.screens.flashcards import FlashcardsScreen
    screen = FlashcardsScreen()
    screen.dialogs = []
    yield screen
    screen.deleteLater()


def _answer_picker(screen, ids):
    """Make the next picker 'click' OK with `ids` checked, or Cancel if ids is None."""
    def fake_exec(dlg):
        screen.dialogs.append(dlg)
        if ids is None:
            return False
        dlg.none_btn.click()
        for leaf in dlg._leaves:
            if leaf.data(0, deck_picker.ID_ROLE) in ids:
                leaf.setCheckState(0, Qt.Checked)
        return True
    screen._exec_dialog = fake_exec


def test_first_custom_click_cancel_returns_to_previous_deck(cards_screen):
    _answer_picker(cards_screen, None)
    cards_screen.deck_buttons["custom"].click()
    assert len(cards_screen.dialogs) == 1
    assert cards_screen.deck_buttons[None].isChecked() and cards_screen._category is None
    assert not cards_screen.edit_btn.isVisibleTo(cards_screen)
    assert deck_picker.load_selection() is None


def test_custom_deck_plays_saved_cards_and_edit_reopens(cards_screen):
    picked = {t["id"] for t in _cards()[:3]}
    _answer_picker(cards_screen, picked)
    cards_screen.deck_buttons["custom"].click()
    assert {t["id"] for t in cards_screen._topics} == picked
    assert cards_screen.edit_btn.isVisibleTo(cards_screen)
    assert deck_picker.load_selection() == picked

    cards_screen.deck_buttons[None].click()
    cards_screen.deck_buttons["custom"].click()        # saved now: no picker
    assert len(cards_screen.dialogs) == 1

    one = {_cards()[0]["id"]}
    _answer_picker(cards_screen, one)
    cards_screen.edit_btn.click()
    assert {t["id"] for t in cards_screen._topics} == one


def test_custom_deck_empty_at_level_shows_message(cards_screen):
    c2 = _one("calc2")["id"]
    deck_picker.save_selection({c2})
    cards_screen.deck_buttons["custom"].click()
    assert [t["id"] for t in cards_screen._topics] == [c2]
    level.set("calc1")                                 # out of level now, still saved
    assert cards_screen._category == "custom" and cards_screen.deck_buttons["custom"].isEnabled()
    assert cards_screen._topics == []
    assert not cards_screen.correct_btn.isEnabled() and not cards_screen.info_btn.isEnabled()
    assert deck_picker.load_selection() == {c2}
    level.set("calc2")
    assert [t["id"] for t in cards_screen._topics] == [c2]
