# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview
"Calc Learning App": a PySide6 (Qt) desktop app for studying calculus (including sequences and series) and trig. Its screens are Home, Learn, Flashcards, Quiz and Graphs.

## Commands
Run every command from the project root, because modules import as `app.…`.

- Run one widget or screen on its own (some files have a `__main__` block): `python -m app.widgets.unit_circle`, `python -m app.widgets.area_plot`, `python -m app.widgets.flip_card`, `python -m app.widgets.deck_picker`, `python -m app.widgets.card_editor`, `python -m app.screens.flashcards`
- Check all content (topic/lesson ids, question answers, mathtext that won't parse): `python -m tools.validate_content`
- Build the Windows app and installer: `.\build.ps1` (validate, test, prerender math into `build\math_cache`, PyInstaller via `CalcLearningApp.spec`, zip, then Inno Setup via `installer.iss` if `iscc` is installed). Output goes to `dist\`. `.\build.ps1 -Release` also creates GitHub release `v<version>` through `gh`, with the version-less copies `CalcLearningApp-Setup.exe` and `CalcLearningApp-win64.zip` that the website links to.
- Refresh the website screenshots: `python -m tools.screenshots` writes `site/screenshots/*.png`, with settings and user data isolated as in `tests/conftest.py`, including `MainWindow`'s own QSettings. `site/` is the GitHub Pages download page, deployed by `.github/workflows/pages.yml`.

The content JSON is hand-edited and is the source of truth. There's no linter. The app logs to `%LOCALAPPDATA%\CalcLearningApp\app.log`.

## Architecture

**Shell:** `app/styles.py` holds `PALETTE` (every UI color) and the font sizes; the QSS is built from them, and self-painted widgets import `PALETTE` too. Version, author and links live in `app/__init__.py`.

**Content is data and loads through `app/content.py`:** `store()` returns one shared `ContentStore` that reads every file once. A broken JSON file is skipped and listed in `store().errors`, which `main.py` shows in a warning dialog. `lesson_exists()` is True only for outline lessons with a readable file; unwritten ones are greyed out in the sidebar and hidden as Graphs "Learn more" targets.
- **Topics** (`app/content/**/*.json`) are flat rule cards used by both Flashcards and Learn. A card's `category` (`derivatives`, `integrals`, `trig`, `series`) picks its Flashcards deck; a new category needs an entry in `DECKS` (`screens/flashcards.py`) and `CATEGORIES` (`widgets/deck_picker.py`).
- **Lessons** (`app/lessons/<lesson_id>.json`) are `{"blocks": [...]}`. `LearnScreen._render_lesson` turns each block type into a widget, so a new block type has to be handled there.
- **Outline** (`app/lessons/outline.json`) is the Learn sidebar tree. A leaf can point to a lesson file that doesn't exist yet; `load_lesson` then shows "Lesson coming soon."
- **Levels:** every card and outline leaf needs `"level": "calc1"|"calc2"` (the validator checks). In the outline a group's `level` and `unit` apply to everything under it, nearest wins; a lesson's quiz unit is its top-level group unless a group sets `"unit"` (Integration Techniques → "Techniques"). `ContentStore` resolves these into `lesson_level`, `lesson_unit` and `card_unit()`.

**Difficulty level:** `app/level.py` holds the user's setting (`calc1`/`calc2`/`both`, QSettings `user/level`, "both" until chosen) with `current()`, `set()`, `includes(level)` and `notifier().changed`, which Learn's sidebar, Flashcards, Quiz setup and Home listen to. The Qt-free rule is `content.level_includes`. The first-run prompt (`widgets/level_dialog.py`) is opened only by `main.py` via `MainWindow.ask_level_if_unset()`, so tests and offscreen runs never block. `tests/conftest.py` points the level, the Custom deck, quiz history and the user's own cards at temp files for every test.

**Custom flashcard deck:** `app/widgets/deck_picker.py` holds the picker dialog (category → unit → card checkboxes; out-of-level cards are dimmed and locked but stay saved) and `load_selection()`/`save_selection()` for QSettings `flashcards/custom` (`None` = never saved, so the first Custom click opens the picker). The Flashcards screen plays saved ids ∩ cards in the current level; an empty Custom deck shows a message instead of being disabled.

**Your own flashcards:** `app/user_cards.py` (no Qt) keeps cards the user writes in `app_data_dir()/user_cards.json` (`load`/`add`/`update`/`delete`; ids `user-…`, category `mine`, `"user": true`). They're written in the template dialog `widgets/card_editor.py` (front, answer with optional LaTeX, note, live `FlipCard` preview), opened from the picker's "My cards" group. They play in All and Custom at every level, have no Info lesson, and stay out of Quiz, Search and Learn. The editor's symbol bar (`widgets/symbol_bar.py`, symbols in `app/math_symbols.py`, no Qt) inserts at the cursor of the last field used: the math command into the answer (ticking "math"), the character itself into Front and note; `front_latex` turns those characters back into commands, since ±, ° and ² draw wrong inside `\mathrm`. `math_cache.bad_tex` is the shared "can mathtext draw this?" check (the validator uses it too).

**Quiz:** `app/quiz.py` (no Qt) builds `Question`s from lesson `question` blocks (id `lesson_id#n`) and from cards with `latex` ("Which is the …?"; wrong choices from the card's `distractors`, then other cards in the same unit and level), samples them in `build_quiz` (half lessons, half cards; weak topics double weight), grades, and keeps history in `app_data_dir()/quiz_history.json` (last 200). `weak_topics()` is per topic (per unit for lesson questions) over 30 days with at least 3 attempts. `app/screens/quiz.py` is the setup → questions → results UI.

**Math rendering:** strings in lesson JSON mark inline math with `$...$`, rendered by matplotlib mathtext, which is not full LaTeX. Only use commands mathtext supports. `MathLabel` renders a topic's `latex` and falls back to `formula`; a list-valued `latex` is drawn as stacked lines.

**Lesson figures:** an `example` or `question` can carry a `"figure"` field, and a `{"type": "figure", "figure": ...}` block stands alone. A figure is a spec of kind `right-triangle`, `unit-circle`, `trig-graph`, `riemann`, `area`, `revolution`, `arc`, `sequence`, `partial-sums` or `taylor` (formats in `app/widgets/figures.py`, no Qt; graph kinds pick `f` from its `RIEMANN_FUNCTIONS`, `sequence`/`partial-sums` pick `a` from `SEQUENCES`/`SERIES`, and `taylor` picks `f` from `series_math.FUNCTIONS`), or a list of them side by side. `app/widgets/series_math.py` (numpy, no Qt) has exact Taylor coefficients about any center and the radius of convergence for eˣ, sin, cos, 1/(1−x), ln(1+x) and arctan; the series graphs reuse it. It is drawn by matplotlib into the math image cache (bump `FIGURE_VERSION` when the drawing changes), prerendered, checked by the validator, and shown in the Quiz for lesson questions too. Labels that cross a line get a halo in the background color: cards by default, the page color for standalone `figure` blocks.

**Packaged app:** `app/paths.py` has `resource_root()` (project folder, or `sys._MEIPASS` in the built exe) for shipped files and `app_data_dir()` for per-user files. Never build file paths from `__file__`. In the built app the background prerender is skipped: lesson math ships prerendered in `math_cache/` inside the bundle, and `math_cache.ensure_png` checks there (`BUNDLED_DIR`) before rendering.

**Math image cache:** `app/widgets/math_cache.py` (no Qt) renders lesson math to PNGs in `%LOCALAPPDATA%\CalcLearningApp\math_cache`. The key includes the DPI, stroke, matplotlib version and a `RENDER_VERSION`, so bump `RENDER_VERSION` if the drawing code changes; the folder is safe to delete. On launch `main.py` starts `python -m app.prerender` in the background to fill it; uncached snippets render on the spot as a fallback.

**Search:** `app/search.py` (no Qt code) builds one index from `store()` and `GRAPHS`: written lessons, lesson `heading` blocks (target `(lesson_id, heading index)`), topics and gallery graphs. `search(query)` ranks title prefix > start of a word > title substring > subtitle, ignoring case and accents. `app/widgets/search_bar.py` is the nav-bar box (Ctrl+K) and `MainWindow.open_hit` routes a result; section results use `LearnScreen.show_lesson(lesson_id, heading=i)`. The index is cached per run.

**Graphs:** `app/graph_registry.py` holds `GRAPHS` (`GraphEntry(id, title, hint, factory, lesson_id, level)`), which the Graphs gallery is built from. To add a graph, write a widget in `app/widgets/` (usually a matplotlib canvas inside a QWidget) and register it there. An entry with no `factory` is hidden from the gallery. Solids of revolution share their 3D axes, rotation, zoom and view buttons through `app/widgets/revolution3d.py`; `arc_length.integrate` is the numpy-only quadrature (no scipy). `lesson_id` must match a `lesson` value in `outline.json`. Lessons link back automatically: a "See it:" row under the title lists every graph whose `lesson_id` is that lesson, and a `{"type": "graph", "id": ...}` block puts one link inline. Both emit `LearnScreen.graph_requested`; a graph opened that way goes Back to the lesson (`GraphsScreen.return_to_lesson`). Thumbnails are a hand-made PNG override if one exists, else the widget's `.canvas` grabbed off-screen; they're cached in `%LOCALAPPDATA%\CalcLearningApp\thumbnails`, keyed by the widget's source file, so editing a graph refreshes its thumbnail.

## Dev notes
`NEXT_STEPS.md` is the user's personal dev to-do/idea list (not part of the app), including open TODOs. Read it when asked about next steps or when resuming work. The implementation plans in `docs/plans/` A–J are done; keep them as a record. K (series graphs) and L (app tour) are next.

`tests/test_links.py` keeps `ALLOWED_ORPHAN_SOURCES` and `PENDING_LESSONS` for content that isn't written yet; it fails as a reminder once a pending lesson exists, so remove the entry then.
