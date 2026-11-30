# Next Steps

Personal dev to-do and idea list. Not part of the app. Add ideas at the top of a section;
move finished items to "Done" instead of deleting them.

Plans A–E in `docs/plans/` are all done (Learn polish, search, difficulty + quiz,
lessons, graphs). Plans F–I (custom deck, lesson → graph links, integral distractors,
your own flashcards) are done too.

## Ideas / Backlog
- [ ] **App tour:** a "Take a tour" button on the Home screen that walks a new user through the app step by step: Learn, Flashcards (including the Custom deck and your own cards), Quiz, Graphs, the search bar (Ctrl+K) and the Calc 1 / Calc 2 level setting.
- [ ] **Sequences & Series unit (calc2)**: a new top-level outline group with its own quiz unit, plus cards in a new `app/content/series/` file (with `distractors` on each quiz card) and lessons:
  - **Sequences:** notation, limits of sequences, monotone and bounded, and common limits (rⁿ, n^(1/n), (1+1/n)ⁿ).
  - **Series basics:** partial sums, geometric series (sum a/(1−r)), telescoping series, the nth-term (divergence) test.
  - **Convergence tests:**
    - integral test and p-series
    - direct and limit comparison
    - alternating series test (with its error bound)
    - ratio and root tests
    - absolute vs conditional convergence
    - a "which test should I use?" summary
  - **Power series:** radius and interval of convergence (checking the endpoints), and differentiating and integrating term by term.
  - **Taylor & Maclaurin series:** building them from derivatives, and the standard ones (eˣ, sin x, cos x, 1/(1−x), ln(1+x), arctan x).
  - **Using Taylor series:** substitution and multiplication, the Taylor remainder (Lagrange error bound), and approximating values and limits.
  - Check every formula against mathtext (`\sum_{n=0}^{\infty}`, `\frac{x^n}{n!}`, `\lim_{n \to \infty}`); the validator will flag anything it can't draw.
- [ ] **Series graphs** (each with `lesson_id` pointing at the matching lesson, so the "See it" links appear):
  - **Sequence plot:** dots aₙ against n, with a dashed horizontal line at the limit and an ε-band slider showing the N after which every term stays inside the band.
  - **Partial sums:** bars for the terms aₙ and a line for Sₙ. Pick geometric (try different r), harmonic, p-series or alternating, and watch Sₙ level off or keep climbing.
  - **Integral test:** rectangles for aₙ drawn over the curve f(x), so the sum is visibly trapped between two integrals.
  - **Taylor polynomial builder:** f(x) plus its degree-n Taylor polynomial around a draggable center a. An n slider (0–15) and a choice of eˣ, sin, cos, ln(1+x), 1/(1−x) and arctan. Shade where the error is under a tolerance.
  - **Radius of convergence:** the partial sums of a power series for 1/(1−x) or ln(1+x), shown matching the function inside (−R, R) and blowing up outside it, with the interval marked on the x-axis.
  - **Taylor error bound:** the actual error |f − Pₙ| against the Lagrange bound as n grows, on a log scale.

## Bugs / Polish
(none open)

## Done
- [x] Flashcards: a back with no note centers the answer on the whole card, and card text is about 15% bigger (sizes are `MATH_PT`, `FRONT_PT`, `ANSWER_PT`, `NOTE_PT` in `app/widgets/flip_card.py`).
- [x] The search box no longer takes keyboard focus at launch or keeps it, which blocked the Flashcards arrows, Space and Enter. It takes focus only on a click or Ctrl+K, and clicking a screen or switching screens takes it back. Tests in `tests/test_focus.py`.
- [x] Your own flashcards (`docs/plans/I-user-cards.md`): "+ New card" / Edit / Delete in the Custom deck picker's "My cards" group open a front/back template with optional LaTeX math, a symbol bar (π, Σ, ≤, fraction, power, … plus "More ▾") that inserts at the cursor, and a live card preview that flips to the side being edited. Fronts draw in the math font like the built-in cards. Saved in `%LOCALAPPDATA%\CalcLearningApp\user_cards.json`; they play in All and Custom at every level. Tests in `tests/test_user_cards.py`.
- [x] Custom flashcard deck (`docs/plans/F-custom-deck.md`): a "Custom" deck button plus "Edit…", opening a picker (`app/widgets/deck_picker.py`) with category → unit → card checkboxes and All/None. Out-of-level cards are dimmed and locked but kept. Saved in QSettings `flashcards/custom`; an empty deck at the current level shows a message. Tests in `tests/test_custom_deck.py`.
- [x] Lesson → graph links (`docs/plans/G-lesson-graph-links.md`): a "See it:" row under each lesson title for its graphs, plus an inline `graph` block (validator-checked). Inline links replace the "open the Graphs tab" sentences in basic-derivatives, ftc (Area Plot; f vs f′ vs F by FTC Part 1), approximation, trig-unit-circle and volumes. Back on a graph opened from a lesson returns to the lesson at the same scroll spot. Tests in `tests/test_links.py`.
- [x] Integral distractors (`docs/plans/H-integral-distractors.md`): 3 hand-written wrong answers on the 12 specific cards in `integrals/rules.json` (same left side; common mistakes plus a sibling rule). The validator now requires 3 on every quiz card except the 4 generic rules in `NO_DISTRACTORS`.
- [x] New graphs (`docs/plans/E-graphs.md`), each reviewed in the app before the next: f vs f′ vs F (calc1, FTC; three stacked plots with a draggable marker, tangents and height bars in matching colors), Arc Length (calc2; n chords vs the exact length), Surface Area (calc2; 2D profile + 3D surface with one highlighted frustum band). The shared 3D setup moved to `app/widgets/revolution3d.py` (Volume of Revolution uses it too). Math tests in `tests/test_arc_surface.py`. A separate "surface of revolution" graph was dropped: it overlaps Surface Area and Volume.
- [x] Remaining lessons (`docs/plans/D-lessons.md`), each reviewed in the app before the next: trig-foundations (rewrite), trig-unit-circle, trig-identities, approximation, improper-integrals, and a new Applications unit (calc2, its own quiz unit) with volumes, arc-length and surface-area. New cards: 2 in `unit1_foundations.json`, 1 in `unit2_unit_circle.json`, 8 in `techniques.json`, 7 in the new `applications.json`; distractors on the 9 trig-identity cards. The Volume of Revolution graph now links to the volumes lesson.
- [x] Lesson figures (`app/widgets/figures.py`): an example, question or `figure` block can show a labeled right triangle, unit circle, sin/cos graph, Riemann sum, area under a curve (to ∞, asymptotes, comparison curve), solid of revolution (disk, washer or surface band) or arc. Drawn by matplotlib into the math cache and prerendered; also shown in the Quiz.
- [x] Lesson questions no longer scroll the page when Submit locks them (focus used to jump to the next button).
- [x] Quiz screen (`docs/plans/C-difficulty-quiz.md`): setup (units, 5/10/20, focus on weak topics), one question at a time with Back/Next, results at the end with a bar per unit and every miss linked to its lesson; "Retake missed". Questions are lesson `question` blocks plus generated card questions with hand-written distractors on the 23 derivative and 9 technique cards. History in `%LOCALAPPDATA%\CalcLearningApp\quiz_history.json`; weak topics on a Home card with "Quiz these".
- [x] Difficulty level: Calc 1 / Calc 2 / Both, first-run prompt plus a Home toggle (`app/level.py`). Out-of-level units sort last in the Learn sidebar, dimmed and tagged "Calc 2"; flashcards and the quiz leave them out; search still finds them, labeled. Every card and outline leaf has a `level` (the validator checks).
- [x] Global search (`docs/plans/B-search.md`): a box in the nav bar on every screen (Ctrl+K) with one ranked list of lessons, sections, topics and graphs; a section result scrolls Learn to that heading. Replaced the Learn sidebar's search box.
- [x] Learn polish: 28px between blocks plus extra space above headings, lesson column capped at 820px and centered with side padding, examples and questions in light cards, headings aligned with the text, sidebar indent 20 → 14px. Skimmed Regular Functions, FTC and Trig Integrals at two window sizes.
- [x] Flashcards "Info" and Graphs "Learn more" links checked by `tests/test_links.py` (9 trig-identity cards wait for the trig-identities lesson)
- [x] Deleted `add_latex.py` (the JSON is the source of truth; old script is in git history)
- [x] Partial Fractions lesson (`partial-fractions`): distinct and repeated linear factors, long division first, definite integrals; 3 new cards in `techniques.json`
- [x] Trig Substitution lesson (`trig-sub`): trig powers, the three substitutions, completing the square, definite integrals; also teaches the inverse-trig forms (arcsin, arctan, arcsec), with 3 new cards in `techniques.json`
- [x] `MathLabel` draws list-valued `latex` as stacked lines in Learn (and `prerender` caches each line)
- [x] Regular Functions, FTC and Trig Integrals lessons
- [x] Fix "Constanst" typo in `int-constant-multiple`
- [x] Faster lesson loading: persistent math image cache + background prerender (first open went from ~2 s to under 0.1 s)
- [x] Added `name_latex` to all 21 flashcards that lacked it (every card now has one); `NAME_LATEX` in `add_latex.py` synced so a re-run keeps them
