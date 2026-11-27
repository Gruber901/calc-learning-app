# Plan E: New graphs (medium)

Part of the NEXT_STEPS plan (order: A Learn polish, B Search, C Difficulty + Quiz, D Lessons, E Graphs).
Each graph is a widget in `app/widgets/` following the `area_plot.py` / `volume_revolution.py` pattern: a matplotlib canvas exposed as `.canvas` for thumbnails, controls below, and a `FormulaView` for the math. Each is registered in `app/graph_registry.py` with a `level` and a `lesson_id`.

1. **f vs f′ vs F** (`f_fprime_F.py`, calc1, lesson `ftc`):
   - Pick a function from `app/widgets/functions.py` (which already has f, F and the derivatives).
   - Three stacked plots share an x-axis, with a draggable x-marker. They show the slope of F matching the height of f, and the slope of f matching the height of f′.
   - This replaces the placeholder entry `f-fprime-F`.
2. **Arc length** (`arc_length.py`, calc2, lesson `arc-length`):
   - Pick a curve and an interval; a slider sets n segments.
   - Shows the polyline length vs. the exact arc length (computed with numpy; no scipy needed).
   - `FormulaView` shows L = ∫√(1+f′(x)²) dx with the values plugged in.
3. **Surface area** (`surface_area.py`, calc2, lesson `surface-area`):
   - Reuses the 3D setup from `volume_revolution.py`: turntable rotation, slice slider, clamp tilt.
   - Shows the surface plus one highlighted frustum band, and S = 2π∫f(x)√(1+f′(x)²) dx.
   - Factor the shared 3D axis setup into a helper in `app/widgets/revolution3d.py`, used by both graphs.
4. **Tests:** pure-math checks for the arc length of y = x on [0, 1] (√2), the polyline converging as n grows, and the surface area of a cone.



## Verification (every plan)
- `python -m pytest` and `python -m tools.validate_content` pass.
- The offscreen run script (the same pattern used in earlier phases) drives the new UI and saves screenshots for review.
- `.\build.ps1` still builds after Plans C and E, because new modules and data must be bundled. Check that `CalcLearningApp.spec` picks up new `app/content` files automatically (it bundles the whole folder).
- `NEXT_STEPS.md` is updated, and you commit and merge each plan when you're happy with it.