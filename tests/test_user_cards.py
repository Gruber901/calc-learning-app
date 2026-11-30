"""Your own flashcards: storage, the template editor, the picker's My cards group, and play."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app import level, user_cards
from app.content import NON_CARD_SOURCES, store
from app.widgets import deck_picker
from app.widgets.card_editor import CardEditor
from app.widgets.deck_picker import DeckPicker


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _builtin():
    return [t for t in store().topics if t.get("source") not in NON_CARD_SOURCES]


# --- storage ---
def test_no_file_means_no_cards():
    assert user_cards.load() == []


def test_add_update_delete_round_trip():
    a = user_cards.add(" Derivative of sinh x ", r"\cosh x", True, "hyperbolic")
    b = user_cards.add("Capital of France", "Paris", False)
    assert a["id"] != b["id"] and a["id"].startswith("user-")
    assert a["name"] == "Derivative of sinh x" and a["latex"] == r"\cosh x"
    assert "latex" not in b and user_cards.is_user_card(b)
    assert [c["id"] for c in user_cards.load()] == [a["id"], b["id"]]

    user_cards.update(a["id"], "Derivative of cosh x", "sinh x", False, "")
    changed = user_cards.load()[0]
    assert changed["name"] == "Derivative of cosh x" and "latex" not in changed

    user_cards.delete(b["id"])
    assert [c["id"] for c in user_cards.load()] == [a["id"]]
    with pytest.raises(KeyError):
        user_cards.update("user-nope", "x", "y", False)


def test_broken_file_reads_as_empty():
    user_cards.cards_path().write_text("{not json", encoding="utf-8")
    assert user_cards.load() == []


# --- template editor ---
def test_editor_save_needs_front_answer_and_good_math(qapp):
    dlg = CardEditor()
    assert not dlg.save_btn.isEnabled()
    dlg.front.setText("Derivative of sinh x")
    assert not dlg.save_btn.isEnabled()                # no answer yet
    dlg.answer.setText(r"\cosh x")
    assert dlg.save_btn.isEnabled()                    # plain text is fine as typed
    dlg.is_math.setChecked(True)
    assert dlg.save_btn.isEnabled() and dlg.math_error.isHidden()
    dlg.answer.setText(r"\frac{1}{")
    assert not dlg.save_btn.isEnabled() and not dlg.math_error.isHidden()
    dlg.answer.setText(r"\frac{1}{x}")
    assert dlg.save_btn.isEnabled()
    assert dlg.values() == ("Derivative of sinh x", r"\frac{1}{x}", True, "")


def test_front_uses_the_math_font_like_built_in_cards():
    assert user_cards.front_latex("Capital of France") == r"\mathrm{Capital\ of\ France}"
    assert user_cards.front_latex("50% off {set} a_b #1 & co") in ("", r"\mathrm{50\%\ off\ \{set\}\ a\_b\ \#1\ \&\ co}")
    assert user_cards.front_latex("") == ""
    card = user_cards.add("Capital of France", "Paris", False)
    assert card["name_latex"] == r"\mathrm{Capital\ of\ France}"


def test_old_cards_without_name_latex_get_one_on_load():
    import json
    user_cards.cards_path().write_text(json.dumps([{"id": "user-1", "name": "Old card",
                                                     "formula": "x", "user": True}]))
    assert user_cards.load()[0]["name_latex"] == r"\mathrm{Old\ card}"


def test_editor_flips_preview_to_the_side_being_filled_in(qapp):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QFocusEvent
    dlg = CardEditor()
    focus = lambda w: QApplication.sendEvent(w, QFocusEvent(QEvent.FocusIn))
    assert not dlg.preview.showing_back()
    focus(dlg.answer)
    assert dlg.preview.showing_back()
    focus(dlg.note)
    assert dlg.preview.showing_back()                  # already on the back: stays
    focus(dlg.front)
    assert not dlg.preview.showing_back()


def _symbol(text):
    from app.math_symbols import ALL
    return next(s for s in ALL if s.text == text)


def _focus(widget):
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QFocusEvent
    QApplication.sendEvent(widget, QFocusEvent(QEvent.FocusIn))


def test_every_symbol_draws_as_math():
    from app.math_symbols import ALL, UNICODE_TEX, tex_insert
    from app.widgets.math_cache import bad_tex
    for s in ALL:                                       # blanks filled in, as a user would
        tex = tex_insert(s).replace("{}", "{x}").replace("[]", "[n]").replace("to }", "to a}")
        assert bad_tex("y " + tex.replace("(  ", "( x ") + " z") is None, s.text
    for ch in UNICODE_TEX:
        assert user_cards.front_latex(f"a {ch} b"), ch


def test_front_draws_symbols_with_their_commands():
    assert user_cards.front_latex("Area: πr²") == r"\mathrm{Area:\ }\pi \mathrm{r}^{2}"


def test_symbol_goes_into_the_answer_at_the_cursor_as_math(qapp):
    dlg = CardEditor()
    dlg.answer.setText("A = r^2")
    dlg.answer.setCursorPosition(4)                     # A = |r^2
    _focus(dlg.answer)
    dlg.symbols.chosen.emit(_symbol("π"))
    assert dlg.answer.text() == r"A = \pi r^2" and dlg.is_math.isChecked()

    dlg.answer.clear()
    dlg.symbols.chosen.emit(_symbol("a⁄b"))
    assert dlg.answer.text() == r"\frac{}{}" and dlg.answer.cursorPosition() == len(r"\frac{")


def test_symbol_goes_into_front_and_note_as_a_character(qapp):
    dlg = CardEditor()
    dlg.front.setText("Area of a circle")
    _focus(dlg.front)
    dlg.symbols.chosen.emit(_symbol("π"))
    assert dlg.front.text() == "Area of a circleπ" and not dlg.is_math.isChecked()
    assert not dlg.symbols._template_buttons[0].isEnabled()   # no fractions on the front
    _focus(dlg.note)
    dlg.symbols.chosen.emit(_symbol("≤"))
    assert dlg.note.toPlainText() == "≤"
    _focus(dlg.answer)
    assert dlg.symbols._template_buttons[0].isEnabled()


def test_more_menu_holds_every_symbol(qapp):
    from PySide6.QtWidgets import QPushButton
    from app.math_symbols import ALL
    dlg = CardEditor()
    in_menu = {b.text() for b in dlg.symbols.menu.findChildren(QPushButton)}
    assert in_menu == {s.text for s in ALL}


def test_math_help_shows_only_while_ticked(qapp):
    dlg = CardEditor()
    assert dlg.math_help.isHidden()
    dlg.is_math.setChecked(True)
    assert not dlg.math_help.isHidden()


def test_editor_opens_filled_for_edit(qapp):
    card = user_cards.add("Front", r"x^2", True, "a note")
    dlg = CardEditor(card)
    assert dlg.values() == ("Front", "x^2", True, "a note")


# --- picker: My cards ---
def _fake_editor(values):
    def fake_exec(dlg):
        if values is None:
            return False
        front, answer, is_math, note = values
        dlg.front.setText(front)
        dlg.answer.setText(answer)
        dlg.is_math.setChecked(is_math)
        dlg.note.setPlainText(note)
        return True
    return fake_exec


def _my_cards_group(dlg):
    return dlg.tree.topLevelItem(dlg.tree.topLevelItemCount() - 1)


def test_picker_new_edit_delete(qapp):
    dlg = DeckPicker(_builtin(), selected=set())
    group = _my_cards_group(dlg)
    assert group.text(0) == "My cards" and group.child(0).text(0).startswith("No cards")
    assert not dlg.edit_card_btn.isEnabled() and not dlg.delete_btn.isEnabled()

    dlg._exec_dialog = _fake_editor(("Capital of France", "Paris", False, ""))
    dlg.new_btn.click()
    [card] = user_cards.load()
    assert dlg.selected() == {card["id"]}              # new cards start checked
    assert dlg.ok_btn.isEnabled()
    assert dlg.edit_card_btn.isEnabled()               # the new card is the current item

    dlg._exec_dialog = _fake_editor(("Capital of Italy", "Rome", False, ""))
    dlg.edit_card_btn.click()
    assert user_cards.load()[0]["name"] == "Capital of Italy"
    assert _my_cards_group(dlg).child(0).text(0) == "Capital of Italy"
    assert dlg.selected() == {card["id"]}              # still checked after editing

    dlg._confirm_delete = lambda c: False              # "No" keeps it
    dlg.delete_btn.click()
    assert len(user_cards.load()) == 1
    dlg._confirm_delete = lambda c: True
    dlg.delete_btn.click()
    assert user_cards.load() == [] and dlg.selected() == set()


def test_user_cards_stay_playable_at_any_level_and_survive_load_selection(qapp):
    level.set("calc1")
    card = user_cards.add("Mine", "answer", False)
    dlg = DeckPicker(_builtin(), selected={card["id"]})
    leaf = next(l for l in dlg._leaves if l.data(0, deck_picker.ID_ROLE) == card["id"])
    assert leaf.flags() & Qt.ItemIsEnabled
    deck_picker.save_selection({card["id"]})
    assert deck_picker.load_selection() == {card["id"]}


# --- Flashcards screen ---
@pytest.fixture
def cards_screen(qapp):
    from app.screens.flashcards import FlashcardsScreen
    screen = FlashcardsScreen()
    yield screen
    screen.deleteLater()


def test_user_cards_play_in_all_and_custom_not_categories(qapp):
    from app.screens.flashcards import FlashcardsScreen
    level.set("calc1")
    card = user_cards.add("Mine", "answer", False)
    deck_picker.save_selection({card["id"]})
    screen = FlashcardsScreen()
    ids = lambda: {t["id"] for t in screen._topics}
    assert card["id"] in ids()                         # All (the starting deck)
    screen.deck_buttons["derivatives"].click()
    assert card["id"] not in ids()
    screen.deck_buttons["custom"].click()
    assert ids() == {card["id"]}
    assert not screen.info_btn.isEnabled()             # no lesson to open
    screen.deleteLater()


def test_cards_made_in_a_cancelled_picker_still_reach_all(cards_screen):
    def fake_exec(picker):
        picker._exec_dialog = _fake_editor(("Mine", "answer", False, ""))
        picker.new_btn.click()
        return False                                   # then Cancel the picker
    cards_screen._exec_dialog = fake_exec
    cards_screen.deck_buttons["custom"].click()
    assert cards_screen._category is None              # back on All...
    [card] = user_cards.load()
    assert card["id"] in {t["id"] for t in cards_screen._topics}   # ...with the new card in it
