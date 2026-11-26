"""Adds a "latex" field (right after "formula") and an optional "name_latex" field (right after "name") to every card in content/**/*.json.

Run from the project root:  python add_latex.py
Safe to re-run: it overwrites any existing "latex" field. Back up content/ first.
A value is a string (one line) or a list of strings (stacked lines).
"""
import json
from pathlib import Path

LATEX = {
    # ---------------- derivatives ----------------
    "d-constant-multiple": r"\frac{d}{dx}\left[c\cdot f(x)\right] = c\cdot f'(x)",
    "d-sum-difference": r"\frac{d}{dx}\left[f(x) \pm g(x)\right] = f'(x) \pm g'(x)",
    "d-product": r"\frac{d}{dx}\left[f(x)\cdot g(x)\right] = f(x)\cdot g'(x) + g(x)\cdot f'(x)",
    "d-quotient": r"\frac{d}{dx}\left[\frac{f(x)}{g(x)}\right] = \frac{g(x)\cdot f'(x) - f(x)\cdot g'(x)}{g(x)^2}",
    "d-constant": r"\frac{d}{dx}\left[c\right] = 0",
    "d-power": r"\frac{d}{dx}\left[x^n\right] = n\,x^{n-1}",
    "d-identity": r"\frac{d}{dx}\left[x\right] = 1",
    "d-abs": r"\frac{d}{dx}\left[|x|\right] = \frac{x}{|x|},\quad x \neq 0",
    "d-ln": r"\frac{d}{dx}\left[\ln x\right] = \frac{1}{x}",
    "d-exp": r"\frac{d}{dx}\left[e^x\right] = e^x",
    "d-sin": r"\frac{d}{dx}\left[\sin x\right] = \cos x",
    "d-cos": r"\frac{d}{dx}\left[\cos x\right] = -\sin x",
    "d-tan": r"\frac{d}{dx}\left[\tan x\right] = \sec^2 x",
    "d-cot": r"\frac{d}{dx}\left[\cot x\right] = -\csc^2 x",
    "d-sec": r"\frac{d}{dx}\left[\sec x\right] = \sec x\,\tan x",
    "d-csc": r"\frac{d}{dx}\left[\csc x\right] = -\csc x\,\cot x",
    "d-arcsin": r"\frac{d}{dx}\left[\arcsin x\right] = \frac{1}{\sqrt{1 - x^2}}",
    "d-arccos": r"\frac{d}{dx}\left[\arccos x\right] = -\frac{1}{\sqrt{1 - x^2}}",
    "d-arctan": r"\frac{d}{dx}\left[\arctan x\right] = \frac{1}{1 + x^2}",
    "d-arccot": r"\frac{d}{dx}\left[\mathrm{arccot}\,x\right] = -\frac{1}{1 + x^2}",
    "d-arcsec": r"\frac{d}{dx}\left[\mathrm{arcsec}\,x\right] = \frac{1}{|x|\sqrt{x^2 - 1}}",
    "d-arccsc": r"\frac{d}{dx}\left[\mathrm{arccsc}\,x\right] = -\frac{1}{|x|\sqrt{x^2 - 1}}",
    "d-chain": r"\frac{d}{dx}\left[f(g(x))\right] = f'(g(x))\cdot g'(x)",

    # ---------------- integrals ----------------
    "int-constant-multiple": r"\int k\cdot f(x)\,dx = k\int f(x)\,dx",
    "int-sum-difference": r"\int \left[f(x) \pm g(x)\right]dx = \int f(x)\,dx \pm \int g(x)\,dx",
    "int-du": r"\int dx = x + C",
    "int-power": r"\int x^n\,dx = \frac{x^{n+1}}{n+1} + C,\quad n \neq -1",
    "int-reciprocal": r"\int \frac{dx}{x} = \ln|x| + C",
    "int-exp": r"\int e^x\,dx = e^x + C",
    "int-sin": r"\int \sin x\,dx = -\cos x + C",
    "int-cos": r"\int \cos x\,dx = \sin x + C",
    "int-tan": r"\int \tan x\,dx = -\ln|\cos x| + C",
    "int-cot": r"\int \cot x\,dx = \ln|\sin x| + C",
    "int-sec": r"\int \sec x\,dx = \ln|\sec x + \tan x| + C",
    "int-csc": r"\int \csc x\,dx = -\ln|\csc x + \cot x| + C",
    "int-sec2": r"\int \sec^2 x\,dx = \tan x + C",
    "int-csc2": r"\int \csc^2 x\,dx = -\cot x + C",
    "int-sec-tan": r"\int \sec x\,\tan x\,dx = \sec x + C",
    "int-csc-cot": r"\int \csc x\,\cot x\,dx = -\csc x + C",
    "int-arcsin": r"\int \frac{dx}{\sqrt{a^2 - x^2}} = \arcsin\left(\frac{x}{a}\right) + C",
    "int-arctan": r"\int \frac{dx}{a^2 + x^2} = \frac{1}{a}\arctan\left(\frac{x}{a}\right) + C",
    "int-arcsec": r"\int \frac{dx}{x\sqrt{x^2 - a^2}} = \frac{1}{a}\,\mathrm{arcsec}\left(\frac{|x|}{a}\right) + C",

    # ---------------- trig unit 1 ----------------
    "trig-right-triangle": [
        r"\sin\theta = \frac{\mathrm{opp}}{\mathrm{hyp}},\quad \cos\theta = \frac{\mathrm{adj}}{\mathrm{hyp}},\quad \tan\theta = \frac{\mathrm{opp}}{\mathrm{adj}}",
        r"\csc\theta = \frac{\mathrm{hyp}}{\mathrm{opp}},\quad \sec\theta = \frac{\mathrm{hyp}}{\mathrm{adj}},\quad \cot\theta = \frac{\mathrm{adj}}{\mathrm{opp}}",
    ],
    "trig-circular": [
        r"\sin\theta = \frac{y}{r},\quad \cos\theta = \frac{x}{r},\quad \tan\theta = \frac{y}{x}",
        r"\csc\theta = \frac{r}{y},\quad \sec\theta = \frac{r}{x},\quad \cot\theta = \frac{x}{y}",
        r"r = \sqrt{x^2 + y^2}",
    ],
    "trig-reciprocal": [
        r"\sin x = \frac{1}{\csc x},\quad \cos x = \frac{1}{\sec x},\quad \tan x = \frac{1}{\cot x}",
        r"\csc x = \frac{1}{\sin x},\quad \sec x = \frac{1}{\cos x},\quad \cot x = \frac{1}{\tan x}",
    ],
    "trig-quotient": r"\tan x = \frac{\sin x}{\cos x},\quad \cot x = \frac{\cos x}{\sin x}",
    "trig-pythagorean": [
        r"\sin^2 x + \cos^2 x = 1",
        r"1 + \tan^2 x = \sec^2 x",
        r"1 + \cot^2 x = \csc^2 x",
    ],
    "trig-cofunction": [
        r"\sin\left(\frac{\pi}{2} - x\right) = \cos x,\quad \cos\left(\frac{\pi}{2} - x\right) = \sin x",
        r"\tan\left(\frac{\pi}{2} - x\right) = \cot x,\quad \cot\left(\frac{\pi}{2} - x\right) = \tan x",
        r"\csc\left(\frac{\pi}{2} - x\right) = \sec x,\quad \sec\left(\frac{\pi}{2} - x\right) = \csc x",
    ],
    "trig-even-odd": [
        r"\sin(-x) = -\sin x,\quad \cos(-x) = \cos x",
        r"\tan(-x) = -\tan x,\quad \cot(-x) = -\cot x",
        r"\csc(-x) = -\csc x,\quad \sec(-x) = \sec x",
    ],

    # ---------------- trig unit 2 (unit-circle-reference-angle is a sentence: no latex) ----------------
    "unit-circle-overview": [
        r"(x,\ y) = (\cos\theta,\ \sin\theta)",
        r"x^2 + y^2 = 1",
    ],
    "unit-circle-30": r"(\cos,\ \sin) = \left(\frac{\sqrt{3}}{2},\ \frac{1}{2}\right),\quad \tan = \frac{\sqrt{3}}{3}",
    "unit-circle-45": r"(\cos,\ \sin) = \left(\frac{\sqrt{2}}{2},\ \frac{\sqrt{2}}{2}\right),\quad \tan = 1",
    "unit-circle-60": r"(\cos,\ \sin) = \left(\frac{1}{2},\ \frac{\sqrt{3}}{2}\right),\quad \tan = \sqrt{3}",
    "unit-circle-quadrantal": [
        r"0:\ (1,\ 0)\qquad \frac{\pi}{2}:\ (0,\ 1)",
        r"\pi:\ (-1,\ 0)\qquad \frac{3\pi}{2}:\ (0,\ -1)",
    ],
    "unit-circle-signs": [
        r"\mathrm{QI:\ all}\ +\qquad \mathrm{QII:}\ \sin +",
        r"\mathrm{QIII:}\ \tan +\qquad \mathrm{QIV:}\ \cos +",
    ],
    "unit-circle-radians": [
        r"\mathrm{radians} = \mathrm{degrees}\times\frac{\pi}{180}",
        r"\mathrm{degrees} = \mathrm{radians}\times\frac{180}{\pi}",
    ],

    # ---------------- trig unit 3 ----------------
    "trig-sum-diff-sin": r"\sin(u \pm v) = \sin u\cos v \pm \cos u\sin v",
    "trig-sum-diff-cos": r"\cos(u \pm v) = \cos u\cos v \mp \sin u\sin v",
    "trig-sum-diff-tan": r"\tan(u \pm v) = \frac{\tan u \pm \tan v}{1 \mp \tan u\tan v}",
    "trig-double-sin": r"\sin 2u = 2\sin u\cos u",
    "trig-double-cos": [
        r"\cos 2u = \cos^2 u - \sin^2 u",
        r"= 2\cos^2 u - 1 = 1 - 2\sin^2 u",
    ],
    "trig-double-tan": r"\tan 2u = \frac{2\tan u}{1 - \tan^2 u}",
    "trig-power-reducing": [
        r"\sin^2 u = \frac{1 - \cos 2u}{2}",
        r"\cos^2 u = \frac{1 + \cos 2u}{2}",
        r"\tan^2 u = \frac{1 - \cos 2u}{1 + \cos 2u}",
    ],
    "trig-sum-to-product": [
        r"\sin u + \sin v = 2\sin\left(\frac{u+v}{2}\right)\cos\left(\frac{u-v}{2}\right)",
        r"\sin u - \sin v = 2\cos\left(\frac{u+v}{2}\right)\sin\left(\frac{u-v}{2}\right)",
        r"\cos u + \cos v = 2\cos\left(\frac{u+v}{2}\right)\cos\left(\frac{u-v}{2}\right)",
        r"\cos u - \cos v = -2\sin\left(\frac{u+v}{2}\right)\sin\left(\frac{u-v}{2}\right)",
    ],
    "trig-product-to-sum": [
        r"\sin u\sin v = \frac{1}{2}\left[\cos(u-v) - \cos(u+v)\right]",
        r"\cos u\cos v = \frac{1}{2}\left[\cos(u-v) + \cos(u+v)\right]",
        r"\sin u\cos v = \frac{1}{2}\left[\sin(u+v) + \sin(u-v)\right]",
        r"\cos u\sin v = \frac{1}{2}\left[\sin(u+v) - \sin(u-v)\right]",
    ],
}


# Optional formatted card titles. Cards not listed keep their plain "name".
NAME_LATEX = {
    "d-identity": r"\mathrm{Derivative\ of}\ x",
    "d-abs": r"\mathrm{Derivative\ of}\ |x|",
    "d-ln": r"\mathrm{Derivative\ of}\ \ln x",
    "d-exp": r"\mathrm{Derivative\ of}\ e^x",
    "d-sin": r"\mathrm{Derivative\ of}\ \sin x",
    "d-cos": r"\mathrm{Derivative\ of}\ \cos x",
    "d-tan": r"\mathrm{Derivative\ of}\ \tan x",
    "d-cot": r"\mathrm{Derivative\ of}\ \cot x",
    "d-sec": r"\mathrm{Derivative\ of}\ \sec x",
    "d-csc": r"\mathrm{Derivative\ of}\ \csc x",
    "d-arcsin": r"\mathrm{Derivative\ of}\ \arcsin x",
    "d-arccos": r"\mathrm{Derivative\ of}\ \arccos x",
    "d-arctan": r"\mathrm{Derivative\ of}\ \arctan x",
    "d-arccot": r"\mathrm{Derivative\ of}\ \mathrm{arccot}\,x",
    "d-arcsec": r"\mathrm{Derivative\ of}\ \mathrm{arcsec}\,x",
    "d-arccsc": r"\mathrm{Derivative\ of}\ \mathrm{arccsc}\,x",
    "int-du": r"\mathrm{Integral\ of}\ dx",
    "int-reciprocal": r"\mathrm{Integral\ of}\ \frac{1}{x}",
    "int-exp": r"\mathrm{Integral\ of}\ e^x",
    "int-sin": r"\mathrm{Integral\ of}\ \sin x",
    "int-cos": r"\mathrm{Integral\ of}\ \cos x",
    "int-tan": r"\mathrm{Integral\ of}\ \tan x",
    "int-cot": r"\mathrm{Integral\ of}\ \cot x",
    "int-sec": r"\mathrm{Integral\ of}\ \sec x",
    "int-csc": r"\mathrm{Integral\ of}\ \csc x",
    "int-sec2": r"\mathrm{Integral\ of}\ \sec^2 x",
    "int-csc2": r"\mathrm{Integral\ of}\ \csc^2 x",
    "int-sec-tan": r"\mathrm{Integral\ of}\ \sec x\,\tan x",
    "int-csc-cot": r"\mathrm{Integral\ of}\ \csc x\,\cot x",
    "unit-circle-30": r"30^\circ\ \left(\frac{\pi}{6}\right)",
    "unit-circle-45": r"45^\circ\ \left(\frac{\pi}{4}\right)",
    "unit-circle-60": r"60^\circ\ \left(\frac{\pi}{3}\right)",
    "trig-sum-diff-sin": r"\mathrm{Sum/Difference:\ Sine}",
    "trig-sum-to-product": r"\mathrm{Sum\ to\ Product\ Formulas}",
    "trig-product-to-sum": r"\mathrm{Product\ to\ Sum\ Formulas}",
    "d-constant-multiple": r"\mathrm{Constant\ Multiple\ Rule}",
    "d-sum-difference": r"\mathrm{Sum\ and\ Difference\ Rule}",
    "d-product": r"\mathrm{Product\ Rule}\ \frac{d}{dx}\left[f(x)\cdot g(x)\right]",
    "d-quotient": r"\mathrm{Quotient\ Rule}",
    "d-constant": r"\mathrm{Constant\ Rule}",
    "d-power": r"\mathrm{Power\ Rule}",
    "d-chain": r"\mathrm{Chain\ Rule}",
    "int-arcsin": r"\mathrm{Arcsin\ Form}",
    "int-arctan": r"\mathrm{Arctan\ Form}",
    "int-arcsec": r"\mathrm{Arcsec\ Form}",
    "int-constant-multiple": r"\mathrm{Constant\ Multiple\ Rule}",
    "int-sum-difference": r"\mathrm{Sum\ and\ Difference\ Rule}",
    "int-power": r"\mathrm{Power\ Rule\ (Integration)}",
    "trig-right-triangle": r"\mathrm{Right\ Triangle\ Definitions}",
    "trig-circular": r"\mathrm{Circular\ Definitions}",
    "trig-reciprocal": r"\mathrm{Reciprocal\ Identities}",
    "trig-quotient": r"\mathrm{Tangent\ and\ Cotangent\ Identities}",
    "trig-pythagorean": r"\mathrm{Pythagorean\ Identities}",
    "trig-cofunction": r"\mathrm{Cofunction\ Identities}",
    "trig-even-odd": r"\mathrm{Even/Odd\ (Negative\ Angle)\ Identities}",
    "unit-circle-overview": r"\mathrm{The\ Unit\ Circle}",
    "unit-circle-quadrantal": r"\mathrm{Quadrantal\ Angles}",
    "unit-circle-signs": r"\mathrm{Signs\ by\ Quadrant\ (ASTC)}",
    "unit-circle-reference-angle": r"\mathrm{Reference\ Angles}",
    "unit-circle-radians": r"\mathrm{Degrees\ and\ Radians}",
    "trig-sum-diff-cos": r"\mathrm{Sum/Difference:\ Cosine}",
    "trig-sum-diff-tan": r"\mathrm{Sum/Difference:\ Tangent}",
    "trig-double-sin": r"\mathrm{Double\ Angle:\ Sine}",
    "trig-double-cos": r"\mathrm{Double\ Angle:\ Cosine}",
    "trig-double-tan": r"\mathrm{Double\ Angle:\ Tangent}",
    "trig-power-reducing": r"\mathrm{Power\ Reducing\ Formulas}",
}



def patch_file(path, seen, skipped):
    entries = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for e in entries:
        cid = e["id"]
        add_f = cid in LATEX and "formula" in e
        add_n = cid in NAME_LATEX and "name" in e
        if add_f or add_n:
            seen.add(cid)
            new = {}
            for k, v in e.items():
                if k in ("latex", "name_latex"):
                    continue                      # drop old values; re-added below
                new[k] = v
                if k == "name" and add_n:
                    new["name_latex"] = NAME_LATEX[cid]     # right after "name"
                if k == "formula" and add_f:
                    new["latex"] = LATEX[cid]               # right after "formula"
            e = new
        else:
            skipped.append(cid)
        out.append(e)
    # one card per line, like the originals
    text = "[\n  " + ",\n  ".join(json.dumps(e, ensure_ascii=False) for e in out) + "\n]\n"
    path.write_text(text, encoding="utf-8")


def main():
    seen, skipped = set(), []
    for path in sorted(Path(r"proj\free_coding_project\app\content").rglob("*.json")):
        patch_file(path, seen, skipped)
        print("patched", path)
    print(f"\n{len(seen)} cards got latex.")
    if skipped:
        print("No latex (plain formula is used):", ", ".join(skipped))
    unmatched = sorted((set(LATEX) | set(NAME_LATEX)) - seen)
    if unmatched:
        print("IDs in this script that matched no card:", ", ".join(unmatched))


if __name__ == "__main__":
    main()