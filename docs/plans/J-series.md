# Plan J: Sequences & Series unit (large, content; one lesson per step, you review each in the app before the next)

Part of the NEXT_STEPS plan (order: J Series, K Series graphs, L App tour).
A new calc2 unit with 11 lessons, its own cards and flashcard deck, and a few new lesson figure kinds.
The lesson format matches Plan D (`trig-sub.json`):
- an intro `text`
- `heading` parts
- `topic` blocks for new cards
- 8–14 `example`s with solutions
- 12–16 `question`s with `feedback`
- a closing `summary`

1. **Outline** (`app/lessons/outline.json`): a new top-level group after Integrals, before Trig:
   ```
   {"title": "Sequences & Series", "level": "calc2", "unit": "Series", "children": [
     {"title": "Sequences", "lesson": "sequences"},
     {"title": "Series Basics", "lesson": "series-basics"},
     {"title": "Convergence Tests", "unit": "Convergence Tests", "children": [
       integral-test, comparison-tests, alternating-series,
       ratio-root-tests, absolute-conditional, which-test]},
     {"title": "Power & Taylor Series", "children": [
       power-series, taylor-series, using-taylor]}]}
   ```
   - Power & Taylor inherits the "Series" quiz unit. `ContentStore`'s outline walk already takes a top-level `unit`, so `app/content.py` needs no change.
   - Add all 11 ids to `PENDING_LESSONS` in `tests/test_links.py` when the outline lands; remove each one as it's written.
2. **Flashcard deck:** cards use `"category": "series"`. Add `("Series", "series")` to `DECKS` in `app/screens/flashcards.py` and `("series", "Series")` to `CATEGORIES` in `app/widgets/deck_picker.py` (before My cards). Check that `card_unit()` falls back to "Series" for a card with no lesson.
3. **New figure kinds** in `app/widgets/figures.py` (bump `FIGURE_VERSION`; the validator and prerender pick them up):
   - `sequence`: dots aₙ against n, with an optional dashed line at the limit.
   - `partial-sums`: bars for the terms aₙ and a line for Sₙ.
   - `taylor`: f with its degree-n Taylor polynomial around a center a.
   - Reuse the `area` / `riemann` drawing for the integral test where it fits.
   - The Taylor coefficients live in a no-Qt `app/widgets/series_math.py`, which Plan K's graphs reuse. Tests in `tests/test_series_math.py`.
4. **Lessons**, one per step. New cards go in `app/content/series/` (`sequences_series.json`, `tests.json`, `power_taylor.json`) with `latex`, `name_latex`, `related`, `"level": "calc2"` and 3 `distractors` on every quiz card. Only truly generic rules go in `NO_DISTRACTORS`.
   1. **sequences:** notation, limits of sequences, monotone and bounded, common limits (rⁿ, n^(1/n), (1+1/n)ⁿ).
   2. **series-basics:** partial sums, geometric series (sum a/(1−r)), telescoping series, the nth-term (divergence) test.
   3. **integral-test:** the integral test and p-series.
   4. **comparison-tests:** direct and limit comparison.
   5. **alternating-series:** the alternating series test and its error bound.
   6. **ratio-root-tests:** the ratio and root tests.
   7. **absolute-conditional:** absolute vs conditional convergence.
   8. **which-test:** a strategy lesson: "which test should I use?" plus mixed practice.
   9. **power-series:** radius and interval of convergence (checking the endpoints), differentiating and integrating term by term.
   10. **taylor-series:** building them from derivatives; the standard ones (eˣ, sin x, cos x, 1/(1−x), ln(1+x), arctan x).
   11. **using-taylor:** substitution and multiplication, the Lagrange error bound, approximating values and limits.
5. **Wording:** the Home intro becomes "Study derivatives, integrals, trig and series."; the Flashcards and Graphs descriptions in `SECTIONS` (`app/screens/home.py`) mention series.

After each lesson:
- Run the validator. Check every formula against mathtext (`\sum_{n=0}^{\infty}`, `\frac{x^n}{n!}`, `\lim_{n \to \infty}`).
- Prerender.
- Take offscreen screenshots at the top, middle and recap.
- Remove it from `PENDING_LESSONS` in `tests/test_links.py`.
- Wait for your review.

Inline `graph` links to the series graphs are added in Plan K, once each graph exists.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review.
- `.\build.ps1` still builds. `CalcLearningApp.spec` bundles the whole `app/content` folder, so `app/content/series/` is picked up; check it.
- `NEXT_STEPS.md` and CLAUDE.md (figure kinds, Series deck) are updated, and you commit and merge each plan when you're happy with it.
