# Plan H: Integral distractors (small)

Part of the second NEXT_STEPS round (order: H Integral distractors, G Lesson → graph links, F Custom deck).
Card quiz questions on the basic integral rules borrow wrong choices from other cards, which have a different left side (e.g. "∫ cos x dx = sin x + C" offered for ∫ tan x dx), so the answer is easy to spot. Give the specific rules hand-written `distractors`, like the derivative, technique and trig-identity cards.

1. **Cards** (`app/content/integrals/rules.json`), 3 distractors each:
   `int-reciprocal`, `int-exp`, `int-sin`, `int-cos`, `int-tan`, `int-cot`, `int-sec`, `int-csc`, `int-sec2`, `int-csc2`, `int-sec-tan`, `int-csc-cot`.
   - Skip the 4 generic rules (`int-constant-multiple`, `int-sum-difference`, `int-du`, `int-power`); they keep borrowed choices.
2. **Style:** every distractor keeps the card's left side exactly (same spacing as its `latex`, e.g. `\int \ \tan x\,dx = ...`). Mix common mistakes with one right side from a sibling rule:
   - mistakes: sign flip, wrong function (cos ↔ sin, sec ↔ csc), differentiating instead of integrating, dropping the absolute value or the ln.
   - siblings: ∫tan ↔ ∫cot, ∫sec ↔ ∫csc, ∫sec² ↔ ∫csc², ∫sec tan ↔ ∫csc cot, ∫sin ↔ ∫cos.
   - Only commands mathtext supports (the validator parses each one).
3. **Enforcement** (`tools/validate_content.py`, next to the existing distractor checks): every card with `latex` whose source is not in `content.NON_CARD_SOURCES` has at least 3 `distractors`, unless its id is in a `NO_DISTRACTORS` set holding the 4 generic ids. The existing checks already catch parse errors, duplicates and a distractor equal to the answer.

## Verification
- `python -m tools.validate_content` and `python -m pytest` pass.
- In the app, run a Quiz on the Integrals unit and read a few card questions: all four choices share the left side.
- `NEXT_STEPS.md` is updated, and you commit when you're happy with it.
