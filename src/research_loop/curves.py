"""Simple curves that stand in for a law nobody listed.

A question names the laws it asks about, and the true one may not be among them. `lab go`
therefore keeps this wider list in play beside the question's own laws, for three uses: a law is
named only when no curve as simple as it does nearly as well; what is said of y over the range
holds whichever of them is right; and new runs are spent where they still differ.

**No constant but the level.** `constant`: y does not depend on x.

**Two constants.** y, or log y, is a straight line in a power of x. The powers are Tukey's ladder,
-1, -1/2, 0 (log x), 1/2, 1, 3/2, 2, 3. Five of the sixteen are laws Kepler already has: the
logarithm and the straight line (y against log x and x), the power law, the exponential and the
exponential in x^2 (log y against log x, x and x^2). The other eleven are here. All sixteen are in
play whether the question lists them or not.

**Three constants, and one of four.** One more bend: a power law times an exponential, a power law
whose exponent drifts, log y straight in any power of x (two curves: powers above 0 and powers below
it), a level approached as x/(x + k), as rates and doses do, an S-curve, and a power law that
changes exponent. Kepler's `shifted_power` and `relaxation` join them.

They are Kepler laws like any other (fitted, ranked and tested the same way), written so that a
straight-line fit to the data gives starting constants close to the answer. They are descriptions:
nothing here says why y should follow one. Nor are they every shape there is. A ripple, a jump or
a second hump is on no list, and the check across the range (`research_loop.go`) is what shows it.

Their names are taken: a question may not give one of them to a law of its own (`TAKEN`).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from kepler import LAWS, Law

from research_loop.own_laws import LIBRARY

LADDER = {  # name: (the power, how it is written)
    "inverse": (-1.0, "1/x"),
    "inverse_root": (-0.5, "1/sqrt(x)"),
    "root": (0.5, "sqrt(x)"),
    "three_halves": (1.5, "x**1.5"),
    "square": (2.0, "x**2"),
    "cube": (3.0, "x**3"),
}
POWERS = (0.1, 0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3, 4)
LEAST = 0.02  # the powers of `exp_power_up` and `exp_power_down` stay this far from 0 (see below)
WITHOUT_ZERO = ("inverse", "inverse_root", "root", "three_halves")  # powers that need x > 0
FROM_KEPLER = (
    "constant", "logarithmic", "linear", "power", "exponential", "exponential_area",
    "shifted_power", "relaxation",
)  # fmt: skip
WORDS = {  # what a law or a curve is, for a reader
    "constant": "y does not depend on x",
    "logarithmic": "a straight line in log x",
    "linear": "a straight line in x",
    "power": "a power of x",
    "exponential": "an exponential in x",
    "exponential_area": "an exponential in x squared",
    "shifted_power": "a power of x added to a level",
    "relaxation": "a level approached exponentially",
    "line_in_inverse": "a straight line in 1/x",
    "line_in_inverse_root": "a straight line in 1 over the root of x",
    "line_in_root": "a straight line in the root of x",
    "line_in_three_halves": "a straight line in x to the 3/2",
    "line_in_square": "a straight line in x squared",
    "line_in_cube": "a straight line in x cubed",
    "exp_inverse": "log y a straight line in 1/x",
    "exp_inverse_root": "log y a straight line in 1 over the root of x",
    "exp_root": "log y a straight line in the root of x",
    "exp_three_halves": "log y a straight line in x to the 3/2",
    "exp_cube": "log y a straight line in x cubed",
    "power_times_exp": "a power of x times an exponential",
    "drifting_power": "a power of x whose exponent drifts with x",
    "exp_power_up": "log y a straight line in some power of x above 0",
    "exp_power_down": "log y a straight line in some power of x below 0",
    "saturating": "a level approached as x/(x + k)",
    "s_curve": "an S-shaped curve that levels off",
    "broken_power": "a power of x that changes exponent",
}
JOINED = "joined_settings"  # no curve: straight lines between settings (`research_loop.joined`)
TAKEN = frozenset({*WORDS, JOINED}) - frozenset(FROM_KEPLER)  # names no question's own law may have
_MADE: dict[str, Law] = {}  # the curves as they were last made known to Kepler


def _start(value: float, scale: float = 1.0) -> float:
    """A starting constant: finite and not 0 (a fit cannot move a constant that starts at 0)."""
    value = float(value)
    return value if math.isfinite(value) and value != 0 else 1e-3 * (abs(scale) or 1.0)


def _exp(value: float) -> float:
    return _start(math.exp(min(max(float(value), -690.0), 690.0)))


def _logs(y) -> np.ndarray:
    return np.log(np.maximum(np.asarray(y, dtype=float), 1e-300))


def _size(u: np.ndarray) -> float:
    """What a constant beside u is measured against: 1 over the largest u."""
    return 1.0 / (float(np.max(np.abs(u))) or 1.0)


def _line(u: np.ndarray, v: np.ndarray) -> tuple[float, float, float]:
    """(slope, level, sum of squares left over) of the straight line through v against u."""
    u, v = np.asarray(u, dtype=float), np.asarray(v, dtype=float)
    about = u - u.mean()
    spread = float(np.sum(about**2))
    slope = float(np.sum(about * v)) / spread if spread > 0 else 0.0
    level = float(v.mean() - slope * u.mean())
    return slope, level, float(np.sum((level + slope * u - v) ** 2))


def _plane(columns: Sequence[np.ndarray], v: np.ndarray) -> np.ndarray:
    """The level and slopes of the least squares, each column brought to one size: beside a column
    of ones, x in a small unit is so large, or in a large one so small, that one would be lost."""
    rows = np.column_stack([np.ones(len(v)), *columns])
    size = np.max(np.abs(rows), axis=0)
    size = np.where(size > 0, size, 1.0)
    return np.linalg.lstsq(rows / size, v, rcond=None)[0] / size


def _on_y(power: float) -> Callable:
    def guess(x, y):
        u, size = np.asarray(x, dtype=float) ** power, float(np.mean(np.abs(y)))
        slope, level, _ = _line(u, y)
        return [_start(slope, size * _size(u)), _start(level, size)]

    return guess


def _on_log(power: float) -> Callable:
    def guess(x, y):
        u = np.asarray(x, dtype=float) ** power
        slope, level, _ = _line(u, _logs(y))
        return [_exp(level), _start(slope, _size(u))]

    return guess


def _power_and_exponential(x, y):
    x = np.asarray(x, dtype=float)
    middle = math.exp(float(np.mean(np.log(x))))
    level, b, c = _plane([np.log(x / middle), x], _logs(y))
    return [_exp(level - b * math.log(middle)), _start(b), _start(c, _size(x))]


def _drifting(middle: float) -> Callable:
    def guess(x, y):
        u = np.log(np.asarray(x, dtype=float) / middle)
        level, b, c = _plane([u, u * u], _logs(y))
        return [_exp(level), _start(b), _start(c)]

    return guess


def _any_power(middle: float, sign: int) -> Callable:
    def guess(x, y):
        ratio, v = np.asarray(x, dtype=float) / middle, _logs(y)
        tried = [(*_line((ratio ** (sign * p) - 1) / (sign * p), v), p) for p in POWERS]
        slope, level, _, p = min(tried, key=lambda t: t[2])
        return [_exp(level), _start(slope), math.sqrt(p - LEAST)]

    return guess


def _saturating(x, y):
    """y is a straight line in x/(x + k): a scan over k."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    far = float(np.max(np.abs(x))) or 1.0
    tried = [(*_line(x / (x + k), y), float(k)) for k in np.geomspace(far / 1000, 10 * far, 32)]
    slope, level, _, k = min(tried, key=lambda t: t[2])
    size = float(np.mean(np.abs(y)))
    return [_start(level, size), _start(slope, size), math.sqrt(k)]


def _s_curve(x, y):
    """1/y is a straight line in exp(-k x): a scan over k."""
    x, v = np.asarray(x, dtype=float), 1.0 / np.maximum(np.asarray(y, dtype=float), 1e-300)
    sizes = np.abs(x[x != 0])
    far, near = (float(np.max(sizes)), float(np.min(sizes))) if len(sizes) else (1.0, 1.0)
    best = None
    for k in np.geomspace(0.2 / far, max(5.0 / near, 1.0 / far), 24):
        slope, level, _ = _line(np.exp(-k * x), v)
        off = float(np.sum(((level + slope * np.exp(-k * x)) / v - 1) ** 2))
        if level > 0 and slope > 0 and (best is None or off < best[0]):
            best = (off, level, slope, float(k))
    if best is not None:
        return [_start(best[1]), _start(best[2]), best[3]]
    slope, level, _ = _line(x, _logs(y))
    return [1e-3 * float(np.min(v)), _exp(-level), _start(abs(slope), _size(x))]


def _broken(x, y):
    """Two straight lines in log y against log x that meet at one of the settings."""
    u, v = np.log(np.asarray(x, dtype=float)), _logs(y)
    best = None
    for at in u[1:-1]:
        above = np.maximum(u - at, 0.0)
        level, b, c = _plane([u, above], v)
        off = float(np.sum((level + b * u + c * above - v) ** 2))
        if best is None or off < best[0]:
            best = (off, level, b, float(at), c)
    if best is None:
        slope, level, _ = _line(u, v)
        return [_exp(level), _start(slope), _exp(float(u.mean())), 1e-3]
    return [_exp(best[1]), _start(best[2]), math.exp(best[3]), _start(best[4])]


def stand_ins(low: float, high: float, space: str) -> tuple[str, ...]:
    """The names of the curves for settings from `low` to `high`, made known to Kepler. In linear
    space (values that are not all above zero) the curves for log y are left out, and so are those
    that need every x above zero where one is not."""
    positive = low > 0
    middle = float(f"{math.sqrt(low * high):.3g}") if positive else 1.0
    made: dict[str, Law] = {}

    def add(name: str, formula: str, constants: tuple[str, ...], guess: Callable, above: bool):
        if positive or not above:
            made[name] = Law(name, formula, constants, WORDS[name], guess, positive_x=above)

    for name, (power, text) in LADDER.items():
        above = name in WITHOUT_ZERO
        add(f"line_in_{name}", f"a*{text} + b", ("a", "b"), _on_y(power), above)
        if space == "log" and name != "square":  # that one is Kepler's exponential_area
            add(f"exp_{name}", f"a*exp(b*{text})", ("a", "b"), _on_log(power), above)
    if low >= 0:
        add("saturating", "c + a*x/(x + k**2)", ("c", "a", "k"), _saturating, False)
    if space == "log":
        three = ("a", "b", "c")
        add("power_times_exp", "a*x**b*exp(c*x)", three, _power_and_exponential, True)
        ratio, power = f"(x/{middle:g})", f"({LEAST:g} + k**2)"
        drifts = f"a*{ratio}**(b + c*log({ratio}))"  # (its a is y in the middle of the range)
        add("drifting_power", drifts, three, _drifting(middle), True)
        # log y straight in x**p for any p above 0, and for any below it: written so that p = 0,
        # the power law, is the limit both come near and neither reaches. There b/p would be
        # infinite, and a fit to an exact power law would run into it.
        up, down = f"({ratio}**{power} - 1)/{power}", f"(1 - {ratio}**(-{power}))/{power}"
        add("exp_power_up", f"a*exp(b*{up})", ("a", "b", "k"), _any_power(middle, 1), True)
        add("exp_power_down", f"a*exp(b*{down})", ("a", "b", "k"), _any_power(middle, -1), True)
        add("s_curve", "1/(a + b*exp(-k*x))", ("a", "b", "k"), _s_curve, False)
        four = ("a", "b", "x0", "c")
        add("broken_power", "a*x**b*(1 + (x/x0)**6)**(c/6)", four, _broken, True)
    for name, law in made.items():
        if name in LIBRARY or (name in LAWS and LAWS[name] is not _MADE.get(name)):
            raise ValueError(f"a law called {name!r} is there already: y = {LAWS[name].formula}")
        LAWS[name] = _MADE[name] = law
    return (*(n for n in FROM_KEPLER if positive or not LAWS[n].positive_x), *made)


def in_words(name: str) -> str:
    """What a law is, in words: a stand-in's, or the description a law of the question's own has."""
    return WORDS.get(name) or (LAWS[name].description if name in LAWS else "")
