# Plan I: Your own flashcards

## Context
The Custom deck (Plan F) lets you pick from the built-in cards only. You want to add cards of your own, for anything the app doesn't cover, by filling in a front/back template. Decisions: optional math (LaTeX with preview), your cards play in **Custom and All**, and they can be **added, edited and deleted**.

A card already has this shape (`app/widgets/flip_card.py` `set_card(front, formula, explanation, latex, name_latex)`): the front shows a name, and the back shows a big answer (text or math) with a smaller note under it. Your cards use the same fields, so FlipCard needs no changes.

## Step 0
Commit Plan F (still uncommitted) as its own commit before starting.

## 1. Storage: `app/user_cards.py` (new, no Qt)
- File `app_data_dir()/user_cards.json` (`app/paths.py`), a list of cards. `cards_path()` can be swapped out in tests, like `quiz.history_path`.
- Card dict: `{"id": "user-<8 hex>", "name", "formula", "latex" (only if math), "explanation", "category": "mine", "user": true}`.
- `load()`: returns `[]` if the file is missing. If the file is broken, log it, return `[]`, and don't overwrite it until the next save. `add(front, answer, is_math, note)` returns the new card; `update(card_id, ...)` and `delete(card_id)` change it. Writes are atomic (tmp file + replace), as in `quiz.save_quiz`.
- Move the validator's `_bad_tex` to `app/widgets/math_cache.py` as `bad_tex(tex)` (no Qt; it already uses matplotlib). `tools/validate_content.py` and the editor both import it.

## 2. Template dialog: `app/widgets/card_editor.py` (new)
A `QDialog` styled like `level_dialog.py`, laid out as a template:
- **Front** (one line, required). Placeholder: "e.g. Derivative of sinh x".
- **Back: answer** (one line, required), with a **"This is math (LaTeX)"** checkbox. When it's checked, a live preview is drawn with `math_label.tex_to_pixmap`. If the math can't be drawn, a red line shows `bad_tex`'s message.
- **Back: note** (optional, multi-line). Placeholder: "When to use it, a hint, an example…".
- A small `FlipCard` preview with a "Flip" button, so you see the real card.
- Save stays disabled while Front or the answer is empty, or the math doesn't parse. Opens empty for a new card, or filled in for Edit.
- Has a `__main__` block.

## 3. Picker: `app/widgets/deck_picker.py`
- Adds a last top-level group, **"My cards"** (category `"mine"`), holding your cards. They're never dimmed for level.
- Adds a row of buttons under the tree: **+ New card**, **Edit**, **Delete**. Edit and Delete are enabled only when one of your cards is selected. Delete asks first with a `QMessageBox` that names the card.
- Card changes save to `user_cards.json` right away, even if you later press Cancel in the picker. The deck selection still saves only on OK. A new card arrives already checked. The tree is rebuilt with your current check states kept.
- `load_selection()` counts your card ids as valid, so they aren't dropped as unknown.
- The editor dialog runs through a method that tests can replace, like `FlashcardsScreen._exec_dialog`.

## 4. Flashcards: `app/screens/flashcards.py`
- `_all_topics` = the built-in cards + `user_cards.load()`, reloaded after the picker closes.
- Your cards always count as in-level, so the filter lets them through at every level. They play in **All** and in **Custom** (if checked), not in Derivatives, Integrals or Trig.
- **Info** is disabled on your cards, since they have no lesson.

Not affected: Quiz, Search and Learn read `store()` only, so your cards stay out of them.

## 5. Tests and docs
- `tests/conftest.py`: points `user_cards.cards_path` at the temp folder and empties it before each test.
- New `tests/test_user_cards.py`:
  - storage: round trip, add/update/delete, a broken file reads as `[]`, unique ids
  - editor: Save disabled for empty fields and bad math, enabled for good math
  - picker: New, Edit and Delete with patched dialogs; a new card is checked; your ids survive `load_selection`
  - flashcards: a card of yours plays in All and Custom at Calc 1, not in Derivatives, and Info is disabled on it
- `CLAUDE.md` (the user cards module and file, `bad_tex`) and `NEXT_STEPS.md` (Done entry). This file is saved as `docs/plans/I-user-cards.md`.

## Verification
- `python -m pytest` and `python -m tools.validate_content` pass.
- `python -m app.widgets.card_editor` runs on its own.
- Offscreen screenshots of the editor (text and math) and of the picker with "My cards".
- In the app: Flashcards → Custom → Edit… → + New card. Make one text card and one math card, play them in Custom and All, then edit one, delete one, and restart to confirm they persist.
