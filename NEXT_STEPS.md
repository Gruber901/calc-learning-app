# Next Steps

Personal dev to-do and idea list. Not part of the app. Add ideas at the top of a section;
move finished items to "Done" instead of deleting them.

Detailed plans for the open items are in `docs/plans/`, built in this order:
D lessons, E graphs (B search and C difficulty + quiz are done).

## Ideas / Backlog
- [ ] Flashcards: add a "Custom" deck button next to Derivatives / Integrals / Trig / All. It opens a picker (checkbox list of every card, grouped by category, with select all/none per group) so the user chooses exactly which cards are included. Save the selection (QSettings) so the Custom deck keeps it between launches.
- [ ] Lessons: add a small link to related graphs (e.g. "See it: Area Plot" in FTC) that opens that graph. Graphs already point to lessons via `lesson_id` in `app/graph_registry.py`, so the reverse links can come from there.
- [ ] New graphs: f vs f′ vs F (fills the `f-fprime-F` placeholder), arc length, surface area (`docs/plans/E-graphs.md`). A separate "surface of revolution" graph was dropped: it overlaps Surface area and Volume.
- [ ] Write the remaining lessons, one at a time with review in between (`docs/plans/D-lessons.md`): trig-foundations (rewrite), trig-unit-circle, trig-identities, approximation, improper-integrals, then a new Applications unit (volumes, arc length, surface area). Give the Applications group `"level": "calc2"` in `outline.json`.

## Bugs / Polish
- [ ] Quiz: write `distractors` for the integral (`rules.json`) and trig-identity cards too. Their wrong choices are borrowed from other cards, which have a different left side (e.g. "Integral of cos x" next to ∫ tan x dx), so the answer is easy to spot.

## Done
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
