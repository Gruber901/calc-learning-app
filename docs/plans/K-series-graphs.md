# Plan K: Series graphs (medium; one graph per step, you review each in the app before the next)

**Done.** Kept: Partial Sums, Integral Test, Taylor Polynomials. Hidden after review: Sequence Limits, Radius of Convergence. Skipped: Taylor error bound. Also: graph side panels scroll (`layout.scrolling_panel`), and gallery cards fit their thumbnail instead of cropping, with hand-made thumbnails in `assets/thumbnails/`.

Part of the NEXT_STEPS plan (order: J Series, K Series graphs, L App tour). Needs Plan J's lessons.
Each graph is a widget in `app/widgets/` following the `area_plot.py` / `arc_length.py` pattern: a matplotlib canvas exposed as `.canvas` for thumbnails, controls below, a `FormulaView` for the math, and a `__main__` block. Each is registered in `app/graph_registry.py` with `level="calc2"` and a `lesson_id`. numpy only, no scipy. The Taylor math comes from `app/widgets/series_math.py` (Plan J).

After each graph exists, add an inline `{"type": "graph", "id": ...}` block to its lesson where the lesson talks about it; the "See it:" row appears automatically.

1. **Sequence plot** (`sequence_plot.py`, id `sequence-plot`, lesson `sequences`): dots aₙ against n, a dashed horizontal line at the limit, and an ε-band slider that marks the N after which every term stays inside the band. **Built, then hidden after review** (not helpful enough): the registry entry has `factory=None` and the lesson has no inline link. Ideas for a redesign: a cobweb diagram for recursive sequences, or a growth race (ln n, nᵖ, bⁿ, n!).
2. **Partial sums** (`partial_sums.py`, id `partial-sums`, lesson `series-basics`): bars for the terms aₙ and a line for Sₙ. Pick geometric (r slider), harmonic, p-series or alternating, and watch Sₙ level off or keep climbing.
3. **Integral test** (`integral_test.py`, id `integral-test`, lesson `integral-test`): rectangles for aₙ drawn over the curve f(x), so the sum is visibly trapped between two integrals.
4. **Taylor polynomial builder** (`taylor_builder.py`, id `taylor-builder`, lesson `taylor-series`): f(x) plus its degree-n Taylor polynomial around a draggable center a. An n slider (0–15) and a choice of eˣ, sin, cos, ln(1+x), 1/(1−x) and arctan. Shade where the error is under a tolerance.
5. **Radius of convergence** (`radius_convergence.py`, id `radius-convergence`, lesson `power-series`): the partial sums of the power series for 1/(1−x) or ln(1+x), matching the function inside (−R, R) and blowing up outside it, with the interval marked on the x-axis. **Built, then hidden after review** (not useful): `factory=None` in the registry and no inline link. The Taylor builder already shows a ± R.
6. **Taylor error bound** (`taylor_error.py`, id `taylor-error`, lesson `using-taylor`): the actual error |f − Pₙ| against the Lagrange bound as n grows, on a log scale. **Skipped** after two similar graphs were hidden; the Using Taylor Series lesson covers the bound with worked examples.
7. **Tests** (`tests/test_series_math.py`, `tests/test_series_graphs.py`): Taylor coefficients of the standard functions, partial sums of a geometric series converge to a/(1−r), the Lagrange bound is never below the actual error, the ε-band N is correct for 1/n.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review; check each thumbnail in the Graphs gallery.
- `.\build.ps1` still builds with the new widget modules.
- `NEXT_STEPS.md` is updated, and you commit and merge each plan when you're happy with it.
