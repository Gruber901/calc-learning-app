"""Math symbols the card editor can insert (no Qt).

Each `Symbol` has a readable `text` (what you see on its button, and what goes into plain
fields like the card's Front) and the mathtext `tex` that goes into a math answer.
Templates such as a fraction have no plain-text form (`text` is only a button label,
`template=True`), and `back` says how far to step the cursor back so it lands in the
first blank, e.g. \\frac{|}{}.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Symbol:
    text: str               # button label; inserted as-is into plain fields
    tex: str                # inserted into a math answer
    name: str               # tooltip
    template: bool = False  # math-only (fraction, power, …): no plain-text form
    back: int = 0           # cursor steps back after inserting `tex`


def _s(text, tex, name):
    return Symbol(text, tex, name)


def _t(label, tex, name, back):
    return Symbol(label, tex, name, template=True, back=back)


GROUPS = [
    ("Templates", [
        _t("x²", "^{}", "Power: x^{2}", 1),
        _t("xₙ", "_{}", "Subscript: x_{n}", 1),
        _t("a⁄b", r"\frac{}{}", "Fraction: \\frac{a}{b}", 3),
        _t("√x", r"\sqrt{}", "Square root: \\sqrt{x}", 1),
        _t("ⁿ√x", r"\sqrt[]{}", "nth root: \\sqrt[n]{x}", 3),
        _t("∫ₐᵇ", r"\int_{}^{}", "Definite integral: \\int_{a}^{b}", 4),
        _t("lim", r"\lim_{x \to }", "Limit: \\lim_{x \\to a}", 1),
        _t("( )", r"\left(  \right)", "Brackets that grow to fit", 8),
    ]),
    ("Greek", [
        _s("π", r"\pi", "pi"), _s("θ", r"\theta", "theta"), _s("α", r"\alpha", "alpha"),
        _s("β", r"\beta", "beta"), _s("γ", r"\gamma", "gamma"), _s("δ", r"\delta", "delta"),
        _s("Δ", r"\Delta", "Delta (change in)"), _s("ε", r"\varepsilon", "epsilon"),
        _s("λ", r"\lambda", "lambda"), _s("μ", r"\mu", "mu"), _s("σ", r"\sigma", "sigma"),
        _s("Σ", r"\Sigma", "Sigma"), _s("φ", r"\phi", "phi"), _s("ω", r"\omega", "omega"),
    ]),
    ("Operators", [
        _s("±", r"\pm", "plus or minus"), _s("×", r"\times", "times"), _s("÷", r"\div", "divided by"),
        _s("·", r"\cdot", "dot (times)"), _s("≤", r"\leq", "less than or equal"),
        _s("≥", r"\geq", "greater than or equal"), _s("≠", r"\neq", "not equal"),
        _s("≈", r"\approx", "approximately"), _s("→", r"\to", "approaches / goes to"),
        _s("⇒", r"\Rightarrow", "implies"), _s("°", r"^{\circ}", "degrees"),
    ]),
    ("Calculus", [
        _s("∞", r"\infty", "infinity"), _s("∫", r"\int", "integral"), _s("∑", r"\sum", "sum"),
        _s("∂", r"\partial", "partial derivative"), _s("′", "'", "prime: f′(x)"),
        Symbol("√", r"\sqrt{}", "square root", back=1), _s("ℝ", r"\mathbb{R}", "real numbers"),
        _s("∈", r"\in", "is in"),
    ]),
]
ALL = [s for _, group in GROUPS for s in group]
QUICK_TEXTS = ("x²", "a⁄b", "√x", "∫ₐᵇ", "π", "θ", "Δ", "∞", "±", "≤", "≥", "≠", "→")
QUICK = [next(s for s in ALL if s.text == t) for t in QUICK_TEXTS]   # always-visible row

# Plain characters → mathtext, for drawing a typed Front in the math font. Some glyphs
# (±, °, ²) draw wrong inside \mathrm{}, so every symbol goes through its command.
UNICODE_TEX = {s.text: s.tex for s in ALL if not s.template and s.text != "√"}   # √ draws fine as is
UNICODE_TEX.update({"²": "^{2}", "³": "^{3}"})


def tex_insert(symbol):
    """The text to put into a math answer: `tex`, plus a space after a command that ends
    in a letter, so typing on after \\pi gives "\\pi x", not "\\pix"."""
    tex = symbol.tex
    if tex.startswith("\\") and tex[-1].isalpha():
        tex += " "
    return tex
