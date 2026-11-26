# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview
"Calc Learning App": a PySide6 (Qt) desktop app for studying calculus and trig. Its screens are Home, Learn, Flashcards and Graphs. Quiz (`app/screens/quiz.py`) is a placeholder and is left out of the nav bar until it's built.

## Commands
Run every command from the project root, because modules import as `app.…`.

- Install: `pip install -r requirements.txt` (PySide6, matplotlib, numpy)
- Run the app: `python main.py`
- Run one widget or screen on its own (some files have a `__main__` block): `python -m app.widgets.unit_circle`, `python -m app.widgets.area_plot`, `python -m app.widgets.flip_card`, `python -m app.screens.flashcards`
- Check all content (topic/lesson ids, question answers, mathtext that won't parse): `python -m tools.validate_content`
- Run the tests: `python -m pytest` (needs `pip install -r requirements-dev.txt`)

The content JSON is hand-edited and is the source of truth. There's no linter or build step yet. The app logs to `%LOCALAPPDATA%\CalcLearningApppp.log`.

## Architecture

**Shell:** `main.py` loads the fonts in `assets/fonts/` and an optional `assets/icon.ico`/`icon.png`, applies the global QSS from `app/styles.py`, and opens `MainWindow`. `app/styles.py` holds `PALETTE` (every UI color) and `BASE_FONT_PX`/`LESSON_FONT_PX`; the QSS is built from them, and self-painted widgets import `PALETTE` too. Version, author and links (`__version__`, `REPO_URL`, `FEEDBACK_PREFILL_URL`) live in `app/__init__.py`. The nav bar's About / Feedback button opens `app/widgets/about_dialog.py`; `app/feedback.py` posts the form to a Google Form (from its pre-filled link) with Qt networking, and keeps unsent feedback in `%LOCALAPPDATA%\CalcLearningApp\feedback_outbox.jsonl`, retried at startup. `MainWindow` remembers window geometry, the open screen and the last lesson in `QSettings`. `app/main_window.py` puts every screen in a `QStackedWidget` behind a top nav bar and connects the cross-screen signals:
- `FlashcardsScreen.info_requested(topic_id)` → `LearnScreen.show_topic`
- `GraphsScreen.learn_requested(lesson_id)` → `LearnScreen.show_lesson`

**Content is data and loads through `app/content.py`:** `store()` returns one shared `ContentStore` that reads every file once. A broken JSON file is skipped and listed in `store().errors`, which `main.py` shows in a warning dialog. `lesson_exists()` is True only for outline lessons with a readable file; unwritten ones are greyed out in the sidebar and hidden as Graphs "Learn more" targets.
- **Topics** (`app/content/**/*.json`): each is a flat rule card with `id`, `name`, `name_latex`, `category`, `formula` (plain text), `latex`, `explanation`, `video` and `related` (a list of topic ids). Flashcards and Learn both use topics. Topic id prefixes include `d-…` for derivatives and `int-…` for integrals.
- **Lessons** (`app/lessons/<lesson_id>.json`): `{"blocks": [...]}`, where each block's `type` is `text`, `heading` (`text`), `summary` (`title`, `ids`: a recap box of topic names and formulas), `topic` (refers to a topic `id`), `question` (`prompt`, `choices`, `answer` index, `feedback`) or `example`. `LearnScreen._render_lesson` turns each block type into a widget, so a new block type has to be handled there.
- **Outline** (`app/lessons/outline.json`): a nested `{title, children | lesson}` tree used for the Learn sidebar. A leaf can point to a lesson file that doesn't exist yet. `load_lesson` then shows "Lesson coming soon." `topic_to_lesson()` maps each topic to the first lesson that includes it.

**Math rendering:** strings in lesson JSON mark inline math with `$...$`. `RichLabel`/`rich_html` in `app/widgets/math_label.py` turn it into images using matplotlib mathtext, which is not full LaTeX. Only use commands mathtext supports. `MathLabel` renders a topic's `latex` and falls back to `formula`. `app/widgets/math_render.py` gives Flashcards and `FormulaView` QImages; it uses the same `math_cache` drawing with `stroke=0` (thinner look) and handles stacked lines when `latex` is a list.

**Math image cache:** lesson math is rendered by `app/widgets/math_cache.py` (no Qt) into PNGs kept in `%LOCALAPPDATA%\CalcLearningApp\math_cache`. The key includes the DPI, stroke, matplotlib version and a `RENDER_VERSION`, so bump `RENDER_VERSION` if the drawing code changes; the folder is safe to delete. On launch `main.py` starts `python -m app.prerender` in the background to fill the cache for every lesson (it can also be run by hand). If a snippet isn't cached yet, `RichLabel` renders it on the spot as a fallback. Example solutions are only built when "Show solution" is first clicked.

**Graphs:** `app/graph_registry.py` holds `GRAPHS`, a list of `GraphEntry(id, title, hint, factory, lesson_id)`. The Graphs screen builds its gallery from this list. Thumbnails are a hand-made PNG override if one exists, or else the widget rendered off-screen and grabbed from its `.canvas` if it has one. To add a graph, write a widget in `app/widgets/` (usually a matplotlib canvas inside a QWidget) and register it there. An entry with no `factory` is hidden from the gallery. `lesson_id` must match a `lesson` value in `outline.json`.

**Startup:** the Learn page is drawn on first view (`LearnScreen.showEvent`), and the Graphs gallery is built on first view. Graph thumbnails are cached in `%LOCALAPPDATA%\CalcLearningApp\thumbnails`, keyed by the widget's source file, so editing a graph refreshes its thumbnail.

## TODO
- Learn screen: spacing and further formatting polish.
- New graph/visual ideas: surface of revolution, arc length, surface area. New lesson topic: improper integrals.
- Graphs entry `f-fprime-F` still has no widget; the Quiz screen is a placeholder.
- `lesson_id`s `trig-unit-circle` and `approximation` in `graph_registry.py` have no lesson file yet.

## Dev notes
`NEXT_STEPS.md` is the user's personal dev to-do/idea list (not part of the app). Read it when asked about next steps or when resuming work.
