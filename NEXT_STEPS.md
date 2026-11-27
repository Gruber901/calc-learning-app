# Next Steps

Personal dev to-do and idea list. Not part of the app. Add ideas at the top of a section;
move finished items to "Done" instead of deleting them.

Detailed plans for the open items are in `docs/plans/`, built in this order:
C difficulty + quiz, D lessons, E graphs (B search is done).

## Ideas / Backlog
- [ ] New graphs: f vs f′ vs F (fills the `f-fprime-F` placeholder), arc length, surface area (`docs/plans/E-graphs.md`). A separate "surface of revolution" graph was dropped: it overlaps Surface area and Volume.
- [ ] Quiz screen: mixed review quiz with weak-topic tracking (`docs/plans/C-difficulty-quiz.md`)
- [ ] Write the remaining lessons, one at a time with review in between (`docs/plans/D-lessons.md`): trig-foundations (rewrite), trig-unit-circle, trig-identities, approximation, improper-integrals, then a new Applications unit (volumes, arc length, surface area)
- [ ] Difficulty level: Calc 1 / Calc 2 / Both, first-run prompt plus a Home toggle; filters flashcards and quiz, dims out-of-level units in Learn (`docs/plans/C-difficulty-quiz.md`)

## Bugs / Polish

## Done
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
