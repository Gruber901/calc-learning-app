# Plan D: Lessons (large, content; one lesson per step, you review each in the app before the next)

Part of the NEXT_STEPS plan (order: A Learn polish, B Search, C Difficulty + Quiz, D Lessons, E Graphs).
The format matches `trig-sub.json`:
- an intro `text`
- `heading` parts
- `topic` blocks for new cards
- 8–14 `example`s with solutions
- 12–16 `question`s with `feedback`
- a closing `summary`

Every lesson gets a `level` in the outline. Every new card goes in the matching content file with `latex`, `name_latex`, `related` and a `level`.

1. **trig-foundations** (rewrite, calc1): angles, degrees vs radians, arc length s = rθ, the six trig ratios on right triangles, special triangles. Cards come from `unit1_foundations.json`.
2. **trig-unit-circle** (calc1): coordinates (cos θ, sin θ), reference angles, signs by quadrant (ASTC), exact values, periodicity, the graphs of sin/cos. Cards from `unit2_unit_circle.json`; links the Unit Circle graph.
3. **trig-identities** (calc1): reciprocal and quotient identities, Pythagorean, even/odd, sum/difference, double-angle, power-reducing (sets up trig integrals). Cards from `unit3_identities.json`.
4. **approximation** (calc2): left, right and midpoint Riemann sums, trapezoid, Simpson's rule, error bounds, choosing n. New cards in `techniques.json`; links the Approximating Integrals graph.
5. **improper-integrals** (calc2): infinite limits, infinite discontinuities, convergence and divergence, p-integrals, the comparison test. New cards in `techniques.json`.
6. **New "Applications" unit** (calc2) under Integrals in `outline.json`:
   - **volumes:** disk and washer, links the Volume graph
   - **arc-length:** the formula, setting it up, the integrals that stay hard
   - **surface-area:** rotating about the x-axis
   - New cards go in a new `app/content/integrals/applications.json`.

After each lesson:
- Run the validator.
- Prerender.
- Take offscreen screenshots at the top, middle and recap.
- Remove it from `PENDING_LESSONS` in `tests/test_links.py`.
- Wait for your review.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review.
- `.\build.ps1` still builds after Plans C and E, because new modules and data must be bundled. Check that `CalcLearningApp.spec` picks up new `app/content` files automatically (it bundles the whole folder).
- `NEXT_STEPS.md` is updated, and you commit and merge each plan when you're happy with it.