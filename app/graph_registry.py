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

]
