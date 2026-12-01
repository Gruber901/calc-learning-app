# Plan L: App tour (medium)

Part of the NEXT_STEPS plan (order: J Series, K Series graphs, L App tour). Built last so the tour shows the finished app, Series included.
A "Take a tour" button on Home walks the user through the app with coach marks: the real screens, a dimmed overlay with a cut-out around the widget being explained, and a callout bubble.

1. **Overlay** (`app/widgets/tour.py`):
   - A child widget covering the whole `MainWindow` (nav bar and screens). It paints a dimmed background with a cut-out around the target widget's rect (mapped to overlay coordinates, kept in place on resize) and a callout bubble: title, text, "n / N", Back / Next / Skip. Next becomes Done on the last step.
   - It blocks all clicks; Esc is Skip. Colors from `PALETTE` in `app/styles.py`.
   - Steps are data: (screen key, a callable returning the target widget or None, title, text).
2. **Steps:**
   1. Welcome (Home, no target)
   2. The level toggle on Home (Calc 1 / Calc 2 / Both)
   3. The Continue button
   4. The Learn sidebar
   5. A lesson's "See it:" row: the Continue lesson if it has graphs, else `basic-derivatives`. The tour doesn't overwrite `learn/last_lesson`.
   6. The Flashcards deck buttons (including Series)
   7. Custom + Edit…: the bubble explains the picker and "My cards" / "+ New card". No dialog is opened, and the saved Custom deck is untouched.
      - Changed during review: the tour now goes inside. It opens the real picker (its card list, then the My cards buttons) and the new-card editor on top of it, with an example card typed in (fields and symbol bar, then the live preview). Both are opened without being modal, under their own shade, never accepted and closed afterwards, so the saved Custom deck and your own cards are still untouched. 15 steps in all.
   8. Quiz setup
   9. The Graphs gallery
   10. The search box (Ctrl+K)
   11. Done
   - Finishing or skipping goes back to Home.
3. **Triggers:**
   - A "Take a tour" button on Home (`app/screens/home.py`), any time, wired to `MainWindow.start_tour()`.
   - First run only: when `ask_level_if_unset()` actually shows the level dialog, ask "Take a quick tour?" (Yes / Not now) right after it. Only `main.py` reaches this, so tests and offscreen runs never block. Users who already picked a level get no offer.
4. **Tests** (`tests/test_tour.py`, offscreen): every step's target exists and is visible after its screen switch; Next, Back, Skip and Esc work; ending returns Home; the saved last lesson and Custom deck are unchanged; no offer when the level is already set.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the tour and saves a screenshot of every step for review.
- `.\build.ps1` still builds.
- `NEXT_STEPS.md` and CLAUDE.md (tour module) are updated, and you commit and merge the plan when you're happy with it.
