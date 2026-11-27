# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview
"Calc Learning App": a PySide6 (Qt) desktop app for studying calculus and trig. Its screens are Home, Learn, Flashcards and Graphs. Quiz (`app/screens/quiz.py`) is a placeholder and is left out of the nav bar until it's built.

## Commands
Run every command from the project root, because modules import as `app.…`.

- Run one widget or screen on its own (some files have a `__main__` block): `python -m app.widgets.unit_circle`, `python -m app.widgets.area_plot`, `python -m app.widgets.flip_card`, `python -m app.screens.flashcards`
- Check all content (topic/lesson ids, question answers, mathtext that won't parse): `python -m tools.validate_content`
- Build the Windows app and installer: `.\build.ps1` (validate, test, prerender math into `build\math_cache`, PyInstaller via `CalcLearningApp.spec`, zip, then Inno Setup via `installer.iss` if `iscc` is installed). Output goes to `dist\`.

The content JSON is hand-edited and is the source of truth. There's no linter. The app logs to `%LOCALAPPDATA%\CalcLearningApp\app.log`.

## Architecture

**Shell:** `app/styles.py` holds `PALETTE` (every UI color) and the font sizes; the QSS is built from them, and self-painted widgets import `PALETTE` too. Version, author and links live in `app/__init__.py`.

**Content is data and loads through `app/content.py`:** `store()` returns one shared `ContentStore` that reads every file once. A broken JSON file is skipped and listed in `store().errors`, which `main.py` shows in a warning dialog. `lesson_exists()` is True only for outline lessons with a readable file; unwritten ones are greyed out in the sidebar and hidden as Graphs "Learn more" targets.
- **Topics** (`app/content/**/*.json`) are flat rule cards used by both Flashcards and Learn.
- **Lessons** (`app/lessons/<lesson_id>.json`) are `{"blocks": [...]}`. `LearnScreen._render_lesson` turns each block type into a widget, so a new block type has to be handled there.
- **Outline** (`app/lessons/outline.json`) is the Learn sidebar tree. A leaf can point to a lesson file that doesn't exist yet; `load_lesson` then shows "Lesson coming soon."

**Math rendering:** strings in lesson JSON mark inline math with `$...$`, rendered by matplotlib mathtext, which is not full LaTeX. Only use commands mathtext supports. `MathLabel` renders a topic's `latex` and falls back to `formula`; a list-valued `latex` is drawn as stacked lines.

**Packaged app:** `app/paths.py` has `resource_root()` (project folder, or `sys._MEIPASS` in the built exe) for shipped files and `app_data_dir()` for per-user files. Never build file paths from `__file__`. In the built app the background prerender is skipped: lesson math ships prerendered in `math_cache/` inside the bundle, and `math_cache.ensure_png` checks there (`BUNDLED_DIR`) before rendering.

**Math image cache:** `app/widgets/math_cache.py` (no Qt) renders lesson math to PNGs in `%LOCALAPPDATA%\CalcLearningApp\math_cache`. The key includes the DPI, stroke, matplotlib version and a `RENDER_VERSION`, so bump `RENDER_VERSION` if the drawing code changes; the folder is safe to delete. On launch `main.py` starts `python -m app.prerender` in the background to fill it; uncached snippets render on the spot as a fallback.

**Search:** `app/search.py` (no Qt code) builds one index from `store()` and `GRAPHS`: written lessons, lesson `heading` blocks (target `(lesson_id, heading index)`), topics and gallery graphs. `search(query)` ranks title prefix > start of a word > title substring > subtitle, ignoring case and accents. `app/widgets/search_bar.py` is the nav-bar box (Ctrl+K) and `MainWindow.open_hit` routes a result; section results use `LearnScreen.show_lesson(lesson_id, heading=i)`. The index is cached per run.

**Graphs:** `app/graph_registry.py` holds `GRAPHS` (`GraphEntry(id, title, hint, factory, lesson_id)`), which the Graphs gallery is built from. To add a graph, write a widget in `app/widgets/` (usually a matplotlib canvas inside a QWidget) and register it there. An entry with no `factory` is hidden from the gallery. `lesson_id` must match a `lesson` value in `outline.json`. Thumbnails are a hand-made PNG override if one exists, else the widget's `.canvas` grabbed off-screen; they're cached in `%LOCALAPPDATA%\CalcLearningApp\thumbnails`, keyed by the widget's source file, so editing a graph refreshes its thumbnail.

## Dev notes
`NEXT_STEPS.md` is the user's personal dev to-do/idea list (not part of the app), including open TODOs. Read it when asked about next steps or when resuming work. Detailed implementation plans for its open items are in `docs/plans/` (C difficulty + quiz, D lessons, E graphs; build in that order; B search is done).

`tests/test_links.py` keeps `ALLOWED_ORPHAN_SOURCES` and `PENDING_LESSONS` for content that isn't written yet; it fails as a reminder once a pending lesson exists, so remove the entry then.
