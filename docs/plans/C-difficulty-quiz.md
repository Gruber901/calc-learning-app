# Plan C: Difficulty level + Quiz (large)

Part of the NEXT_STEPS plan (order: A Learn polish, B Search, C Difficulty + Quiz, D Lessons, E Graphs).
Decisions:
- Levels are **Calc 1 / Calc 2 / Both**, chosen in a first-run prompt and by a toggle on Home, and remembered in QSettings.
- Out-of-level material is **collapsed and dimmed** in the Learn sidebar and **filtered** out of flashcard decks and the quiz. Search still finds it, labeled "Calc 2".
- Standard split:
  - Calc 1: trig, derivatives, basic integrals, FTC, trig integrals; the Area, Unit Circle and Derivative graphs.
  - Calc 2: by-parts, trig-sub, partial fractions, approximation, improper integrals, Applications; the Approximating Integrals, Volume, Arc length and Surface area graphs.

### C1. Tagging
- `outline.json`: add `"level": "calc1" | "calc2"` on group or leaf nodes. Leaves inherit from their parents (`ContentStore` resolves this into `store().lesson_level[lesson_id]`).
- Topic cards: add `"level"` to every card. Default it in `ContentStore` from the source file, so `techniques.json` = calc2 and everything else = calc1. Store it explicitly in the JSON so you can edit it.
- `GraphEntry` gets `level: str = "calc1"`.
- The validator requires a level on every outline leaf and card.

### C2. Level setting
- New `app/level.py` (QSettings key `user/level`; values `calc1`, `calc2`, `both`) with `current()`, `set()`, a `changed` signal on a small QObject, and `includes(level)`.
- First-run prompt: a modal with three large buttons, shown by `MainWindow` when the key is unset.
- The Home toggle is a three-button group under the title.
- Listeners:
  - The Learn sidebar re-sorts: in-level units first; out-of-level units collapsed and greyed with a "Calc 2" suffix but still clickable.
  - Flashcards rebuild their decks.
  - The Quiz setup refreshes its topics.
  - Home refreshes Continue and the weak-topics card.

### C3. Quiz questions (new `app/quiz.py`, no Qt)
`Question(id, unit, level, prompt, choices, answer, feedback, source, topic_ids, lesson_id)`.
- **From lessons:** every `question` block. The unit comes from the lesson's outline group (Derivatives, Integrals, Techniques, Trig). The id is `lesson_id#n`.
- **From cards:** for cards with `latex`, the prompt is "Which is the {name}?" (via `name_latex`) and the correct choice is its `latex`.
  - Wrong choices come first from the card's optional new `distractors` list, then from `latex` of other cards in the same unit and level, picked at random without duplicates.
  - Cards with list-valued latex use the first line.
- `build_quiz(units, length, level, weak_bias)` samples without repeats.
  - Half the questions come from lessons and half from cards when both are available.
  - When `weak_bias` is on, the weakest 30% of topics get double weight.
  - Choices are shuffled per question.
- **Distractors:** add hand-written `distractors` to the cards with common mistakes (e.g. d/dx tan x: `\sec x`, `\sec x\tan x`, `-\csc^2 x`). Start with the 23 derivative cards and the 9 technique cards. The rest use the automatic fallback.

### C4. Quiz UI (`app/screens/quiz.py`, un-hidden in `NAV`)
1. **Setup:** unit checkboxes (only in-level units are checked by default), length 5/10/20, a "Focus on weak topics" checkbox, and Start.
2. **Question view:**
   - Shows "3 / 10", the prompt as a `RichLabel` and the choices as `RichLabel` rows.
   - Back, Next, and Finish on the last question.
   - No right/wrong is shown until the end.
3. **Results:**
   - Score, then per-unit bars.
   - Then every missed question with your answer, the correct one, its feedback and a link to its lesson (`open_learn_lesson`).
   - Buttons: "Retake missed" and "New quiz".
- Reuse `RichLabel`, the choice-row styling (`choiceRow` QSS) and `app/styles.PALETTE`.

### C5. History and weak topics
- `app_data_dir()/quiz_history.json`: a list of `{date, level, units, results: [{question_id, topic_ids, unit, correct}]}`, capped at the last 200 quizzes.
- `weak_topics(n=3)`: the per-topic (or per-unit for lesson questions with no topic) accuracy over the last 30 days, needing at least 3 attempts, lowest first.
- Home card: "Review: Chain Rule, Trig Substitution" with a "Quiz these" button. It only appears once history exists.

### C6. Tests
- Card-question choices include the answer exactly once, and no two choices are the same.
- Level filtering.
- `weak_topics` math on fake history.
- The history file round-trips.
- An offscreen run: start a quiz, answer, finish, and check that the results list the misses.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review.
- `.\build.ps1` still builds after Plans C and E, because new modules and data must be bundled. Check that `CalcLearningApp.spec` picks up new `app/content` files automatically (it bundles the whole folder).
- `NEXT_STEPS.md` is updated, and you commit and merge each plan when you're happy with it.