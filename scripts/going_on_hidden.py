"""
HIDDEN. Whoever develops `lab go` does not read this file until the registered run is done.

The truths of that run, for `scripts/going_on.py --worlds THIS_FILE`. `make(rng)` draws one truth
and returns log y as a function of x, for any real x from 8 to 512.

The terms are those of scripts/missing_law.py, and hold exactly for every truth: log y at x = 8 is
uniform from log 10 to log 100, and the change from x = 8 to x = 32 has a size drawn log-uniformly
from 0.15 to 1.45. What else a shape needs is drawn too, and the last constant is solved for so
that the change comes out as drawn. A size that a shape cannot take is drawn again; the three
truths where that happens say so (exponential_area, logarithmic, b2).

    power exponential exponential_area linear logarithmic     on the question's own list of laws
    b1 b2 b3                      exactly a curve that stands in for an unlisted law (SAME names it)
    c1 c2 c3 c4 c5 c6 c7 c8       on no list. c1 c3 c4 c7 are smooth; c2 c5 c6 c8 are not, or have
                                  something local in them

Three truths always fall from x = 8 to x = 32 (b2 c1 c4), eight do so one time in three (power,
exponential, exponential_area, logarithmic, b3, c2, c3, c6) and five always rise: about a third of
all questions fall. The ranges were chosen from what such experiments give, before anything was
fitted to these truths, and were not changed after.
"""

from __future__ import annotations

import math

LOG4 = math.log(4)  # from x = 8 to x = 32, on a log scale
THIRD = 1 / 3


def _between(rng, low: float, high: float) -> float:
    """A number drawn log-uniformly from `low` to `high`."""
    return math.exp(rng.uniform(math.log(low), math.log(high)))


def _terms(rng, falls: float = 0.0, most_up: float = 9.0, most_down: float = 9.0):
    """(log y at x = 8, the change in log y from x = 8 to x = 32). `falls` is the chance that the
    change is a fall. A size of `most_up` or more, or `most_down` for a fall, is drawn again."""
    level = rng.uniform(math.log(10), math.log(100))
    down = rng.random() < falls
    size = _between(rng, 0.15, 1.45)
    while size >= (most_down if down else most_up):
        size = _between(rng, 0.15, 1.45)
    return level, -size if down else size


# ---- on the question's own list ----------------------------------------------------------------


# y = a x**b. Scaling laws: metabolic rate against body mass, drag against speed, the strength of
# a field against distance.
def power(rng):
    level, h = _terms(rng, falls=THIRD)
    return lambda x: level + h * math.log(x / 8) / LOG4


# y = a exp(b x). Change at a constant rate: cells in fresh medium, radioactive decay, light
# through an absorber.
def exponential(rng):
    level, h = _terms(rng, falls=THIRD)
    return lambda x: level + h * (x - 8) / 24


# y = a exp(b x**2). Falling: the intensity of scattered X-rays against angle, a Gaussian beam
# against distance from its axis. Rising: the time an L by L system takes to run through its
# states. log y has changed by 273 times the size at x = 512, so sizes of 1.08 and more (13% of
# them) are drawn again to keep |log y| below 300.
def exponential_area(rng):
    level, h = _terms(rng, falls=THIRD, most_up=1.08, most_down=1.08)
    return lambda x: level + h * (x * x - 64) / 960


# y = a x + b. Extension against load, a detector's signal against concentration, each with a zero
# that is a little off. It always rises: a straight line that falls by 14% or more between 8 and 32
# has passed zero by x = 181.
def linear(rng):
    level, h = _terms(rng)
    return lambda x: level + math.log1p(math.expm1(h) * (x - 8) / 24)


# y = a log(x) + b. Wind speed against height, an electrode's potential against concentration;
# falling, the magnetisation of a superconductor against time (flux creep). A fall of log 1.5 =
# 0.405 or more would take y to zero by x = 512, so those sizes are drawn again.
def logarithmic(rng):
    level, h = _terms(rng, falls=THIRD, most_down=0.405)
    return lambda x: level + math.log1p(math.expm1(h) * math.log(x / 8) / LOG4)


# ---- exactly one of the curves that stand in for an unlisted law -------------------------------


# s_curve, y = 1 / (a + b exp(-k x)): logistic growth. A culture's density against time, or the
# spread of a new thing through a population. The ceiling is 1.5 to 20 times what is reached at
# x = 32, so the bend may come early or late in the range. Kepler's `logistic` is the same curve
# with the same three constants, written another way.
def b1(rng):
    level, h = _terms(rng)
    ceiling = math.exp(h) * _between(rng, 1.5, 20)  # in units of y at x = 8
    rate = math.log((ceiling - 1) / (ceiling * math.exp(-h) - 1)) / 24
    return lambda x: level - math.log((1 + (ceiling - 1) * math.exp(-rate * (x - 8))) / ceiling)


# line_in_inverse, y = a / x + b: a fixed cost shared out. Time per item against the number of
# items handled at once, or a measured value that nears its limit as one over the system's size.
# It always falls. The cost that is not shared, b, has to be above zero, which leaves out sizes of
# log 4 = 1.386 and more (2% of them): those are drawn again.
def b2(rng):
    level, h = _terms(rng, falls=1, most_down=LOG4)
    return lambda x: level + math.log1p(math.expm1(h) * (1 / 8 - 1 / x) / (1 / 8 - 1 / 32))


# power_times_exp, y = a x**b exp(c x): a power law with a cut-off. X-ray counts against photon
# energy, how often clusters or avalanches of a given size occur; with b above zero, tracer in
# the blood against time. The cut-off lies between 50 and 400.
def b3(rng):
    level, h = _terms(rng, falls=THIRD)
    cutoff = _between(rng, 50, 400)
    slope = (h + 24 / cutoff) / LOG4
    return lambda x: level + slope * math.log(x / 8) - (x - 8) / cutoff


# ---- on no list --------------------------------------------------------------------------------


# Two decays at once, y = A exp(-x / fast) + B exp(-x / slow). A drug in the blood against time (it
# spreads into the tissues, then is cleared), or the light of two kinds of excited molecule: the
# usual finding whenever one exponential will not do. The two time constants are 2 to 6 times
# shorter, and 2 to 6 times longer, than the one the fall from 8 to 32 would give alone. Smooth.
def c1(rng):
    level, h = _terms(rng, falls=1)
    alone = 24 / -h
    fast, slow = alone / _between(rng, 2, 6), alone * _between(rng, 2, 6)
    lasts = math.exp(-24 / slow)
    share = (lasts - math.exp(h)) / (lasts - math.exp(-24 / fast))  # of y at 8, what goes fast

    def log_y(x):
        quick, steady = math.exp(-(x - 8) / fast), math.exp(-(x - 8) / slow)
        return level + math.log(share * quick + (1 - share) * steady)

    return log_y


# A spectral line on a sloping background: a power law times 1 + s / (1 + ((x - centre) / w)**2).
# Counts against photon energy, or transmission against frequency. Half are peaks, 0.4 to 3 times
# as high as the background; half are dips, 30% to 80% deep. The line sits anywhere from 16 to 200
# and its half-width is 6% to 20% of that, which is broad for a line and common for a resonance in
# a mechanical or an electrical system. Local.
def c2(rng):
    level, h = _terms(rng, falls=THIRD)
    centre = _between(rng, 16, 200)
    width = centre * rng.uniform(0.06, 0.20)
    height = _between(rng, 0.4, 3) if rng.random() < 0.5 else -rng.uniform(0.3, 0.8)

    def line(x):
        return math.log1p(height / (1 + ((x - centre) / width) ** 2))

    slope = (h - line(32) + line(8)) / LOG4
    return lambda x: level + slope * math.log(x / 8) + line(x) - line(8)


# The modified Arrhenius law, y = a x**b exp(-g / x). The form in which rate coefficients are
# listed for the chemistry of cold gas between the stars, against temperature from about 10 K
# upwards. The barrier g is 4 to 20 K, and b is what the change from 8 to 32 then asks for (from
# -2.4 to 0.8). Smooth: with b below zero, as is common, it climbs steeply, turns, and declines
# slowly.
def c3(rng):
    level, h = _terms(rng, falls=THIRD)
    barrier = rng.uniform(4, 20)
    slope = (h - barrier * (1 / 8 - 1 / 32)) / LOG4
    return lambda x: level + slope * math.log(x / 8) + barrier * (1 / 8 - 1 / x)


# Friction against sliding speed, the Stribeck curve: y = c (1 + d x + s exp(-x / v)). The surfaces
# grip at low speed, a film of oil parts them, and then the drag of the film grows with speed.
# Every bearing shows it. The grip fades over a speed v of 6 to 30, and drag is 0.3 to 3 times the
# plain friction by x = 256. Smooth, with its lowest point inside the range.
def c4(rng):
    level, h = _terms(rng, falls=1)
    fade = _between(rng, 6, min(30, 18 / -h))  # a grip that fades slower could not fall by h
    drag = _between(rng, 0.3, 3) / 256
    left = math.exp(h)
    grip = (1 + 32 * drag - left * (1 + 8 * drag)) / (
        left * math.exp(-8 / fade) - math.exp(-32 / fade)
    )

    def friction(x):
        return 1 + drag * x + grip * math.exp(-x / fade)

    return lambda x: level + math.log(friction(x) / friction(8))


# The time a program takes per step against the width of its arrays: a power law, and 16% to 100%
# more whenever the width is not a multiple of 8. Processors and graphics cards work in blocks of
# 8, and what is left over takes a slower path. The change depends on what x is divisible by, not
# only on its size. Not smooth anywhere: neighbouring settings differ.
def c5(rng):
    level, h = _terms(rng)
    slower = _between(rng, 0.15, 0.70)
    return lambda x: level + h * math.log(x / 8) / LOG4 + (slower if x % 8 else 0.0)


# A jump in a smooth trend: a power law, times a constant factor from some x on. The resistivity of
# a metal against temperature as it melts, or run time against the size of the data once they no
# longer fit in the cache. The jump is anywhere from x = 12 to 200, up or down, by 0.2 to 0.9 in
# log y (22% to 2.5 times). Where it falls between 8 and 32 the trend makes up the rest of the
# change. Local.
def c6(rng):
    level, h = _terms(rng, falls=THIRD)
    where = _between(rng, 12, 200)
    jump = _between(rng, 0.2, 0.9) * (1 if rng.random() < 0.5 else -1)
    slope = (h - (jump if where < 32 else 0.0)) / LOG4
    return lambda x: level + slope * math.log(x / 8) + (jump if x > where else 0.0)


# The dose-response curve of a bioassay, y = blank + signal / (1 + (half / x)**n): level at low
# dose, level again at high dose, an S on a log scale of dose. The curve most often fitted in
# biology; the standards of an immunoassay are commonly doubling dilutions over about 8 to 500
# pg/ml. Half the signal is reached at 25 to 150 and n is 1.5 to 3.5; both are drawn again where
# the blank would be under 1% of the signal, which no assay is. Smooth.
def c7(rng):
    level, h = _terms(rng)
    while True:
        half, n = _between(rng, 25, 150), rng.uniform(1.5, 3.5)
        at_8, at_32 = (1 / (1 + (half / x) ** n) for x in (8, 32))
        signal = math.expm1(h) / (at_32 - at_8)  # in units of y at x = 8, and so is the blank
        blank = 1 - signal * at_8
        if blank > 0.01 * signal:
            break
    return lambda x: level + math.log(blank + signal / (1 + (half / x) ** n))


# A heating curve: temperature against heat supplied. It rises in a straight line, stands still
# while the sample melts, and rises again in a line of another slope. Every thermal analysis shows
# one. Melting begins at 14 to 100 and ends at 1.5 to 3.5 times that; the slope of the liquid is
# 0.5 to 1.5 times that of the solid. Local: two kinks with a plateau between them.
def c8(rng):
    level, h = _terms(rng)
    begins = _between(rng, 14, 100)
    ends, liquid = begins * rng.uniform(1.5, 3.5), rng.uniform(0.5, 1.5)

    def warmed(x):
        return min(x, begins) - 8 + liquid * max(x - ends, 0.0)

    rate = math.expm1(h) / warmed(32)
    return lambda x: level + math.log1p(rate * warmed(x))


TRUTHS = {
    make.__name__: make
    for make in (
        power, exponential, exponential_area, linear, logarithmic,
        b1, b2, b3,
        c1, c2, c3, c4, c5, c6, c7, c8,
    )
}  # fmt: skip

SAME = {
    "b1": ["s_curve", "logistic"],
    "b2": ["line_in_inverse"],
    "b3": ["power_times_exp"],
}
