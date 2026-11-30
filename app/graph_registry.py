from dataclasses import dataclass
from typing import Callable, Optional

from PySide6.QtWidgets import QWidget

from app.widgets.derivative_definition import DerivativeDefinitionWidget
from app.widgets.unit_circle import UnitCircleWidget
from app.widgets.arc_length import ArcLength
from app.widgets.area_plot import AreaPlot
from app.widgets.f_fprime_F import FFPrimeF
from app.widgets.integral_approx import IntegralApproxPlot
from app.widgets.surface_area import SurfaceArea
from app.widgets.volume_revolution import VolumeRevolution
from app.widgets.partial_sums import PartialSums
from app.widgets.integral_test import IntegralTest
from app.widgets.taylor_builder import TaylorBuilder



@dataclass
class GraphEntry:
    id: str
    title: str
    hint: str = ""
    factory: Optional[Callable[[], QWidget]] = None
    lesson_id: Optional[str] = None     # a "lesson" value from outline.json
    level: str = "calc1"                # "calc1" or "calc2"; search labels out-of-level graphs

GRAPHS = [
    GraphEntry(
        id="derivative-definition",
        title="Definition of the Derivative",
        hint="Drag the right slider toward the left one and watch the secant become the tangent.",
        factory=DerivativeDefinitionWidget,
        lesson_id="basic-derivatives",
    ),
    GraphEntry(
        id="unit-circle",
        title="Unit Circle",
        hint="Drag the point or use the slider. Press Play to watch the wave trace out.",
        factory=UnitCircleWidget,
        lesson_id="trig-unit-circle",
    ),
    GraphEntry(
        id="area-plot",
        title="Area Plot",
        hint="The shaded area under the curve is the value of the integral.",
        factory=AreaPlot,
        lesson_id="ftc",
    ),
    GraphEntry(
        id="f-fprime-F",
        title="f(x) vs f′(x) vs F(x)",
        hint="Drag the marker. The slope of each curve is the height of the one below it.",
        factory=FFPrimeF,
        lesson_id="ftc",
    ),
    GraphEntry(
        id="volume-revolution",
        title="Volume of Revolution",
        hint="Pick a region to see the solid it sweeps out when rotated.",
        factory=VolumeRevolution,
        lesson_id="volumes",
        level="calc2",
    ),
    GraphEntry(
        id="integral-approx",
        title="Approximating Integrals",
        hint="Pick a method, then raise n. Watch the error bound shrink and the approximation close in on the exact value.",
        factory=IntegralApproxPlot,
        lesson_id="approximation",
        level="calc2",
    ),
    GraphEntry(
        id="arc-length",
        title="Arc Length",
        hint="Raise n and watch the chords' total length close in on the exact arc length.",
        factory=ArcLength,
        lesson_id="arc-length",
        level="calc2",
    ),
    GraphEntry(
        id="surface-area",
        title="Surface Area",
        hint="Each band turns into a frustum. Add more bands and their total closes in on the surface area.",
        factory=SurfaceArea,
        lesson_id="surface-area",
        level="calc2",
    ),
    GraphEntry(
        id="sequence-plot",
        title="Sequence Limits",
        hint="Shrink the band around the limit and watch N, the last term outside it, move right.",
        factory=None,          # hidden: the ε-band version (SequencePlot) wasn't helpful; to be redesigned
        lesson_id="sequences",
        level="calc2",
    ),
    GraphEntry(
        id="partial-sums",
        title="Partial Sums",
        hint="Pick a series and add terms one at a time. Does the running total level off or keep climbing?",
        factory=PartialSums,
        lesson_id="series-basics",
        level="calc2",
    ),
    GraphEntry(
        id="integral-test",
        title="Integral Test",
        hint="Rectangles for the terms over and under the curve trap the sum between two integrals.",
        factory=IntegralTest,
        lesson_id="integral-test",
        level="calc2",
    ),
    GraphEntry(
        id="taylor-builder",
        title="Taylor Polynomials",
        hint="Raise the degree and drag the center. The green band is where the polynomial matches the function.",
        factory=TaylorBuilder,
        lesson_id="taylor-series",
        level="calc2",
    ),
    GraphEntry(
        id="radius-convergence",
        title="Radius of Convergence",
        hint="Slide x in and out of the interval and watch the partial sums settle, blow up, or creep along at an endpoint.",
        factory=None,          # hidden after review: not useful (RadiusConvergence in radius_convergence.py)
        lesson_id="power-series",
        level="calc2",
    ),
]
