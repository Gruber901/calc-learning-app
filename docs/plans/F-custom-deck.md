# Plan F: Custom flashcard deck (medium)

Part of the second NEXT_STEPS round (order: H Integral distractors, G Lesson → graph links, F Custom deck).
Add a "Custom" deck next to Derivatives / Integrals / Trig / All. The user picks exactly which cards are in it, and the selection is saved between launches.

1. **Deck buttons** (`app/screens/flashcards.py`):
   - Add "Custom" to the deck row with a special key (e.g. `"custom"`), handled apart from the `category` filter.
   - A small "Edit…" button next to it, shown only while Custom is selected.
   - First click with nothing saved opens the picker; Cancel there goes back to the previous deck. Later clicks start the saved deck at once; Edit… reopens the picker, prefilled.
2. **Picker** (new modal `app/widgets/deck_picker.py`, a `QDialog` styled like `widgets/level_dialog.py`):
   - A `QTreeWidget` with tristate checkboxes: Category (Derivatives / Integrals / Trig) → unit (`store().card_unit(topic)`) → card (`name`). Checking a parent selects all/none in that group; "All" / "None" buttons at the top.
   - Cards outside the user's level (`level.includes`) are shown dimmed, tagged "Calc 1"/"Calc 2", and can't be toggled while out of level, but stay in the saved selection.
   - OK is disabled while 0 playable cards are checked.
   - Returns the selected id set. Has a `__main__` block like the other widgets.
3. **Saving:** QSettings key `flashcards/custom` holds the list of card ids. Ids of cards that no longer exist are dropped silently on load. Load/save live in a small helper (e.g. in the picker module); `tests/conftest.py` points it at a temp file, as it does for `user/level`.
4. **Playing:**
   - Custom deck = saved ids ∩ the flashcard topics ∩ cards in the user's level.
   - Unlike the other decks, Custom stays enabled when that is empty: the card reads "No cards in your Custom deck at this level. Press Edit… to choose some." and grading is disabled.
   - Re-applied on `level.notifier().changed`, like `_apply_category` today.
5. **Tests** (new `tests/test_custom_deck.py`, offscreen): save/load round-trip, unknown ids dropped, out-of-level ids skipped but kept, the empty-at-level message, and the picker's OK disabled at zero.

## Verification
- `python -m pytest` and `python -m tools.validate_content` pass.
- `python -m app.widgets.deck_picker` and `python -m app.screens.flashcards` run on their own.
- In the app: pick a few cards, restart, and Custom still has them. Switch level and check the dimming and the empty message.
- CLAUDE.md mentions the picker module and the QSettings key; `NEXT_STEPS.md` is updated, and you commit when you're happy with it.
