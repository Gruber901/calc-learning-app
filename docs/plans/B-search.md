# Plan B: Global search (medium)

Part of the NEXT_STEPS plan (order: A Learn polish, B Search, C Difficulty + Quiz, D Lessons, E Graphs).
Decisions: one search box in the nav bar on every screen (Ctrl+K focuses it). It finds lessons, lesson sections, topics and graphs, shown as **one ranked list** with a small kind label on each row. It **replaces** the Learn sidebar's own search box.

1. **Index** (new `app/search.py`, no Qt):
   - Build entries from `store()` and `GRAPHS`, each a `SearchHit(kind, title, subtitle, target)`:
     - lessons: outline titles, written lessons only
     - sections: `heading` blocks, target `(lesson_id, heading index)`
     - topics: name, plain-text formula and id; target topic id
     - graphs: title and hint
   - `search(query, limit=12)` scores matches: exact or prefix of the title > start of a word > substring of the title > substring of the subtitle. Ties break by kind order (lesson, section, topic, graph), then alphabetically.
   - Matching ignores case and accents, and every query word must match.
2. **UI** (new `app/widgets/search_bar.py`):
   - A `QLineEdit` in the nav bar, placed before About / Feedback.
   - Results appear in a frameless popup (`Qt.Popup`) holding a `QListWidget`. Rows show the title, a grey subtitle and a right-aligned kind label.
   - Keys: ↑/↓ move, Enter opens, Esc closes. Typing updates the list with a 100 ms debounce.
   - Signal: `hit_chosen(SearchHit)`.
3. **Navigation** (`app/main_window.py`, new `open_hit`):
   - lesson → `open_learn_lesson`
   - topic → `open_learn`
   - graph → `show_screen("graphs")` + `GraphsScreen.open_graph`
   - section → a new `LearnScreen.show_lesson(lesson_id, heading=i)`. `_render_lesson` must also record heading widgets as anchors (today only topic blocks are anchors) and scroll to them.
4. **Remove the sidebar search:**
   - Drop `search_box`, `_search_text` and the query filtering in `app/widgets/lesson_sidebar.py`.
   - `_rebuild` keeps only the tree.
5. **Tests** (`tests/test_search.py`):
   - "chain" ranks the Chain Rule topic first.
   - "trig sub" finds the lesson.
   - A heading word finds its section.
   - An unwritten lesson is not returned.
   - Case and accents are ignored.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review.
- `.\build.ps1` still builds after Plans C and E, because new modules and data must be bundled. Check that `CalcLearningApp.spec` picks up new `app/content` files automatically (it bundles the whole folder).
- `NEXT_STEPS.md` is updated, and you commit and merge each plan when you're happy with it.