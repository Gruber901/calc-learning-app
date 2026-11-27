# Next Steps

Personal dev to-do and idea list. Not part of the app. Add ideas at the top of a section;
move finished items to "Done" instead of deleting them.

## Ideas / Backlog
- [ ] New graph/visual ideas: surface of revolution, arc length, surface area
- [ ] Graphs entry `f-fprime-F` still has no widget; the Quiz screen is a placeholder
- [ ] Global search bar available on most, if not all, screens. Results let the user choose where to go: a lesson, a graph, or something else (for example a flashcard topic)
- [ ] Skim the Regular, FTC and Trig Integrals lessons in the running app for layout and spacing
- [ ] Click through the Flashcards "info" button and the Graphs "learn" button to confirm they open the right lessons
- [ ] Write the remaining integral lessons, one at a time with review in between: approximation, improper-integrals (by-parts, trig-sub and partial-fractions are written; new cards go in `app/content/integrals/techniques.json`)
- [ ] Write the missing lesson files that graphs point to: trig-unit-circle, trig-identities
- [ ] Home screen: let the user choose a difficulty level (for example, Calc 1 vs Calc 2)

## Bugs / Polish
- [ ] Learn sidebar (lessons list): reduce the indent per level by a few pixels so more of each lesson title is visible
- [ ] Learn lesson padding: add more white space on the left and right edges of the lesson content
- [ ] Learn screen: spacing and formatting polish

## Done
- [x] Deleted `add_latex.py` (the JSON is the source of truth; old script is in git history)
- [x] Partial Fractions lesson (`partial-fractions`): distinct and repeated linear factors, long division first, definite integrals; 3 new cards in `techniques.json`
- [x] Trig Substitution lesson (`trig-sub`): trig powers, the three substitutions, completing the square, definite integrals; also teaches the inverse-trig forms (arcsin, arctan, arcsec), with 3 new cards in `techniques.json`
- [x] `MathLabel` draws list-valued `latex` as stacked lines in Learn (and `prerender` caches each line)
- [x] Regular Functions, FTC and Trig Integrals lessons
- [x] Fix "Constanst" typo in `int-constant-multiple`
- [x] Faster lesson loading: persistent math image cache + background prerender (first open went from ~2 s to under 0.1 s)
- [x] Added `name_latex` to all 21 flashcards that lacked it (every card now has one); `NAME_LATEX` in `add_latex.py` synced so a re-run keeps them
