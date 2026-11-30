# Graphs gallery thumbnails

Hand-made thumbnails for the cards in the Graphs gallery. A file named `<graph id>.png`
here is used instead of the automatic one (the graph's plot grabbed off-screen).

- Show just the plot: no sliders, dropdowns or formula card.
- Any shape works; the card scales the whole image to fit without cropping. About 2:1
  (wide) fills the card best, e.g. 880 × 440.
- The build ships this folder (`CalcLearningApp.spec`), so a new file shows up in the
  next build. In a dev run it shows up the next time the app starts.

Graph ids (from `app/graph_registry.py`):

| File | Graph |
|---|---|
| `derivative-definition.png` | Definition of the Derivative |
| `unit-circle.png` | Unit Circle |
| `area-plot.png` | Area Plot |
| `f-fprime-F.png` | f(x) vs f′(x) vs F(x) |
| `volume-revolution.png` | Volume of Revolution |
| `integral-approx.png` | Approximating Integrals |
| `arc-length.png` | Arc Length |
| `surface-area.png` | Surface Area |
| `partial-sums.png` | Partial Sums |
| `integral-test.png` | Integral Test |
