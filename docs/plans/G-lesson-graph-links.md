# Plan G: Lesson → graph links (small/medium)

Part of the second NEXT_STEPS round (order: H Integral distractors, G Lesson → graph links, F Custom deck).
Graphs already point to lessons through `lesson_id` in `app/graph_registry.py` ("Learn more"). Add the reverse: lessons link to their graphs, both automatically under the title and, optionally, inline where a graph fits.

1. **Auto row under the title** (`LearnScreen._render_lesson`, `app/screens/learn.py`):
   - Right after `_new_page`, add one small line: "See it: Area Plot · f(x) vs f′(x) vs F(x)", built from `GRAPHS` entries whose `lesson_id` is this lesson and that have a `factory`.
   - Not filtered by level (a graph's level matches its lesson's). No row when there are none.
   - A label with `<a href="<graph id>">` links and a new object name (e.g. `graphLinks`), styled in `app/styles.py` from `PALETTE`.
2. **Inline block** `{"type": "graph", "id": "<graph id>"}`:
   - Rendered in `_render_lesson` as the same one-line link style: "▶ See it: <title>".
   - The auto row still lists every graph even when one is also placed inline.
   - `tools/validate_content.py` checks the id is in `GRAPHS` with a factory. Check that `app/search.py` and `app/prerender.py` skip the new block type cleanly.
   - Place 1–2 inline blocks where they fit (e.g. in FTC by the area discussion) and review them in the app.
3. **Routing:**
   - `LearnScreen.graph_requested = Signal(str)` (a graph id), emitted by both kinds of link.
   - `MainWindow.open_graph_from_lesson(graph_id)`: `show_screen("graphs")`, then `graphs.open_graph(graph_id, return_to_lesson=True)`.
4. **Back returns to the lesson** (`app/screens/graphs.py`):
   - `GraphsScreen.open_graph` takes a `return_to_lesson` flag and stores it on the screen.
   - When it is set, the detail's Back button and Esc (`_on_escape`) clear the detail (so the graph stops running) and emit a new `lesson_back_requested` instead of showing the gallery.
   - `MainWindow` handles that with `show_screen("learn")` only. The lesson isn't redrawn, so its scroll position is kept.
   - The flag clears when the gallery is shown or a graph is opened from the gallery or search.
5. **Tests:** `tests/test_links.py` checks every inline `graph` block id exists; a small offscreen test checks a lesson with a registered graph (e.g. `ftc`) renders the link row and one without a graph doesn't.

## Verification
- `python -m pytest` and `python -m tools.validate_content` pass.
- In the app: open FTC, click each link, and Back lands on FTC at the same scroll spot. A graph opened from the gallery still goes Back to the gallery.
- CLAUDE.md mentions the `graph` block type; `NEXT_STEPS.md` is updated, and you commit when you're happy with it.
