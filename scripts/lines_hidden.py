"""SEALED: do not read before the study is over.

Twenty kinds of dependence that people meet when they measure something, and that no simple formula describes over the
whole range (three of them, the 'narrow' ones, may be a simple formula with one narrow thing in it).

`question(name, key)` gives one question of a kind. All that varies comes from numpy.random.default_rng([key, number of
the kind]).

SMOOTH
k01  dose          Growth of a plant (or a cell culture) against the dose of a poison: as without it at the smallest doses,
                   MORE growth at small doses (hormesis), then the usual fall to a small rest. x: dose; y: mass.
k03  time          Height of the tide at a harbour against the minutes of a day: two unequal highs and lows (moon, sun, the
                   daily parts and a little shallow-water part). Crosses zero (the mean level); absolute scatter.
k04  size          Time of one memory access against the size of the data (KiB): a staircase over the caches.
k06  speed         Friction coefficient of an oiled bearing against its speed (the Stribeck curve): nearly constant while the
                   surfaces touch, a deep fall as the oil film begins to carry, a lowest point, then a slow rise with the
                   drag of the oil.
k07  temperature   Stiffness (storage modulus) of a plastic against temperature in Celsius from 0: stiff as glass, a fall by
                   two powers of ten or so, a rubber plateau, and a last fall where it begins to flow.
k09  price         Takings against the price of a thing that two groups of buyers want (a cheap mass market and a small dear
                   one): two humps with a hollow between.
k10  temperature   Heat flux from a hot wall into water against how much hotter it is than boiling (the boiling curve):
                   convection, nucleate boiling, the crisis (a peak), the Leidenfrost minimum, film boiling and radiation.
k12  time          Demand for electricity over a day in steps of ten minutes: night, morning rise, a hollow at midday (solar
                   power on the roofs), evening peak, fall.
k13  height        Flow of a river against its water level: a power law in its bed, and from the banks upwards the flood plain
                   carries water too (a bend at the level of the banks; for some keys nearly a kink).
k14  frequency     The faintest tone that is heard, in decibels, against its frequency (units of 100 Hz), by somebody who has
                   worked in noise for years: falls to about zero at one kHz or so, a hill of lost hearing at three or four
                   kHz, better again at eight, a steep rise at the top (Terhardt's form and the loss). Comes near zero or
                   crosses it; absolute scatter.
k16  size          Error on new data against the size of a model: falls, rises to a peak where the model can just learn the
                   data by heart, and falls again (double descent).
k17  time          The faintest light that an eye sees against its time in the dark (units of 10 s): the cones settle, and at
                   a KINK the rods take over and go on for much longer.
k19  time          Creep: strain of a loaded hot metal against time (hours): fast at first, then steady, then faster and
                   faster towards the break.
k20  temperature   Heat conductivity of a metal against temperature (K): rises in proportion at the cold end, a peak at 10 to
                   30 K whose height goes by the purity, a fall, and nearly constant above 100 K or so.

JUMP
k02  flow          Friction factor of a pipe or duct against flow: laminar (56 to 96 over Re, by its cross-section), one jump
                   UP where the flow turns turbulent, then the slow fall of a more or less rough pipe.
k08  number        Price of one piece against the number ordered: the cost of setting up shared out, and two jumps DOWN at
                   the quantities from which a better price list holds.
k15  depth         Speed of sound (P waves) in a planet against depth from 0 to its centre (units of 10 km): rises through
                   the mantle, one jump DOWN at the core, rises again.

NARROW
k05  temperature   Heat capacity of a crystal against temperature (K): electrons and lattice (Debye), and one narrow hill
                   where its magnetic order is lost (steeper on the warm side).
k11  frequency     Sound insulation of a wall in decibels against frequency (units of 10 Hz): a straight line in the
                   logarithm of the frequency (mass law), and one narrow DIP at the coincidence frequency.
k18  depth         Chlorophyll in the sea against depth from 0 (units of 10 cm): a broad hump below the surface, a fall in the
                   dark, and one thin layer of plankton: a narrow hill.

`places`, for the jumps, is a point between two whole settings. For the narrow hills and dips it is where they reach 5% of
their full height or more; their width at half height is a factor of 1.1 to 1.4 in x.
"""

import math

import numpy as np

KINDS = (
    ("k01", "smooth"),
    ("k02", "jump"),
    ("k03", "smooth"),
    ("k04", "smooth"),
    ("k05", "narrow"),
    ("k06", "smooth"),
    ("k07", "smooth"),
    ("k08", "jump"),
    ("k09", "smooth"),
    ("k10", "smooth"),
    ("k11", "narrow"),
    ("k12", "smooth"),
    ("k13", "smooth"),
    ("k14", "smooth"),
    ("k15", "jump"),
    ("k16", "smooth"),
    ("k17", "smooth"),
    ("k18", "narrow"),
    ("k19", "smooth"),
    ("k20", "smooth"),
)

HALF = 2 * math.sqrt(2 * math.log(2))  # width at half height of a bell, in its standard deviations
FOOT = math.sqrt(2 * math.log(20))  # where a bell has fallen to 5% of its height, in its standard deviations
NODES, WEIGHTS = np.polynomial.legendre.leggauss(48)


def _draw(key, kind):
    """Three ways to draw the numbers of one question: even between a and b; even in the logarithm; a whole number."""
    r = np.random.default_rng([key, kind])

    def even(a, b):
        return float(r.uniform(a, b))

    def ratio(a, b):
        return math.exp(r.uniform(math.log(a), math.log(b)))

    def whole(a, b):
        return int(r.integers(a, b + 1))

    return even, ratio, whole


def _step(x, at, p):
    """From 0 to 1 about `at`: from 10% to 90% within a factor 81 ** (1 / p) of x."""
    return 1.0 / (1.0 + (at / x) ** p) if x > 0 else 0.0


def _ramp(x, at, w):
    """From 0 to 1 about `at`: from 10% to 90% within 4.4 w."""
    return 1.0 / (1.0 + math.exp(min(700.0, (at - x) / w)))


def _bell(z):
    return math.exp(-0.5 * z * z)


def _k01(key):
    even, ratio, whole = _draw(key, 1)
    low = whole(1, 3)
    high = int(low * even(250, 480))
    control = ratio(2, 200)
    fall = high * ratio(0.05, 0.17)
    steep = even(1.9, 3.5)
    boost = even(0.6, 1.2)
    start = fall * ratio(0.1, 0.22)
    quick = even(1.4, 2.5)
    rest = even(0.05, 0.18)

    def truth(x):
        return control * (rest + (1 - rest + boost * _step(x, start, quick)) / (1 + (x / fall) ** steep))

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.08, 0.2)}


def _k02(key):
    even, ratio, whole = _draw(key, 2)
    low = whole(5, 11)
    high = int(low * even(120, 420))
    per = ratio(90, 330) / low

    def turbulent(re, rough):
        return (-1.8 * math.log10((rough / 3.7) ** 1.11 + 6.9 / re)) ** -2

    while True:
        shape, rough, turn = even(56, 96), ratio(1e-4, 1.5e-2), even(1800, 2700)
        if 1.45 <= turbulent(turn, rough) * turn / shape <= 1.95:
            break
    at = math.floor(turn / per) + 0.5

    def truth(x):
        return shape / (per * x) if x < at else turbulent(per * x, rough)

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.14), "places": [(at, at)]}


def _k03(key):
    even, ratio, whole = _draw(key, 3)
    high = whole(1380, 1560)
    main = ratio(40, 400)
    turn = 2 * math.pi
    daily = even(0, 1)
    waves = (
        (main, 745.2, even(0, 1)),
        (main * even(0.12, 0.45), 720.0, even(0, 1)),
        (main * even(0.3, 0.6), 1436.1, daily),
        (main * even(0.05, 0.3), 1549.2, daily + even(-0.2, 0.2)),
        (main * even(0.02, 0.09), 372.6, even(0, 1)),
    )
    mean = main * even(-0.15, 0.15)

    def truth(x):
        return mean + sum(a * math.cos(turn * (x / period + phase)) for a, period, phase in waves)

    top = max(abs(truth(x)) for x in range(high + 1))
    return {"truth": truth, "low": 0, "high": high, "scatter": even(0.03, 0.12) * top, "added": True}


def _k04(key):
    even, ratio, whole = _draw(key, 4)
    low = whole(8, 10)
    high = int(low * even(300, 480))
    first = low * even(2.6, 5)
    third = high * even(0.3, 0.7)
    second = math.sqrt(first * third) * ratio(0.75, 1.35)
    t1 = even(0.9, 2.2)
    t2 = t1 * even(2.2, 4.0)
    t3 = t2 * even(2.0, 4.5)
    t4 = t3 * even(2.5, 5.0)
    p1, p2, p3 = even(3, 6.5), even(3, 6.5), even(3, 6.5)

    def truth(x):
        return t1 + (t2 - t1) * _step(x, first, p1) + (t3 - t2) * _step(x, second, p2) + (t4 - t3) * _step(x, third, p3)

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.16)}


def _debye(t):
    """Debye's heat capacity as a share of its value at high temperature; t: temperature over Debye temperature."""
    top = min(60.0, 1 / t)
    y = 0.5 * top * (NODES + 1)
    part = y**4 * np.exp(-y) / (-np.expm1(-y)) ** 2
    return 3 * t**3 * 0.5 * top * float(np.dot(WEIGHTS, part))


def _k05(key):
    even, ratio, whole = _draw(key, 5)
    low = whole(2, 5)
    high = whole(220, 380)
    theta = even(160, 460)
    full = 24.94 * even(1, 3)
    electrons = ratio(0.004, 0.06)
    at = ratio(12, 110)
    height = even(0.45, 1.0)
    width = math.log(even(1.13, 1.36)) / (HALF / 2)
    cold = width * even(0.55, 0.72)
    warm = width - cold

    def plain(x):
        return electrons * x + full * _debye(x / theta)

    add = height * plain(at)

    def truth(x):
        z = math.log(x / at)
        return plain(x) + add * _bell(z / (cold if z < 0 else warm))

    place = (at * math.exp(-FOOT * cold), at * math.exp(FOOT * warm))
    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.14), "places": [place]}


def _k06(key):
    even, ratio, whole = _draw(key, 6)
    low = whole(1, 4)
    high = int(low * even(260, 490))
    touch, sink = even(0.08, 0.17), even(0.0, 0.08)
    lift, p = low * ratio(7, 18), even(1.7, 2.8)
    drag, q = ratio(0.02, 0.07), even(0.5, 0.95)

    def truth(x):
        return touch * (x / low) ** -sink / (1 + (x / lift) ** p) + drag * (x / high) ** q

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.06, 0.2)}


def _k07(key):
    even, ratio, whole = _draw(key, 7)
    high = whole(140, 260)
    glass = math.log10(even(1400, 4000))
    slope = even(0.05, 0.3) / high
    at, w, drop = high * even(0.28, 0.58), high * even(0.032, 0.05), even(1.6, 2.6)
    late, w2, last = high * even(0.88, 1.0), high * even(0.045, 0.07), even(0.4, 1.1)

    def truth(x):
        return 10 ** (glass - slope * x - drop * _ramp(x, at, w) - last * _ramp(x, late, w2))

    return {"truth": truth, "low": 0, "high": high, "scatter": even(0.08, 0.22)}


def _k08(key):
    even, ratio, whole = _draw(key, 8)
    low = whole(2, 10)
    high = int(low * even(130, 420))
    piece = ratio(0.5, 60)
    setting = low * even(0.6, 3)
    one = math.floor(low * ratio(4, 12)) + 0.5
    two = math.floor(one * ratio(3.9, 7)) + 0.5
    cut1, cut2 = 1 - even(0.25, 0.42), 1 - even(0.22, 0.4)

    def truth(x):
        return piece * (1 + setting / x) * (cut1 if x > one else 1.0) * (cut2 if x > two else 1.0)

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.12), "places": [(one, one), (two, two)]}


def _k09(key):
    even, ratio, whole = _draw(key, 9)
    low = whole(2, 3)
    high = int(low * even(22, 34))
    dear = high * even(0.5, 0.68)
    cheap = dear / even(6.5, 8.5)
    k1, k2 = even(3.5, 4.8), even(3.8, 5.8)
    share = ratio(0.75, 1.6) * cheap / dear
    size = ratio(10, 3000)

    def truth(x):
        return size * x * (1 / (1 + (x / cheap) ** k1) + share / (1 + (x / dear) ** k2))

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.08, 0.2)}


def _k10(key):
    even, ratio, whole = _draw(key, 10)
    low = whole(2, 3)
    high = int(low * even(240, 440))
    crisis = even(16, 45)
    peak = ratio(300, 2500)
    n = even(2.6, 3.3)
    m = n + even(2.4, 3.4)
    calm = (1 / even(3, 6)) ** (n - 1.3)
    least = crisis * even(4, 6)
    film = peak * ratio(0.025, 0.09)
    glow = even(0.01, 0.06)

    def truth(x):
        z, s = x / crisis, x / least
        return 2 * peak * (z**n + calm * z**1.3) / (1 + z**m) + film * (s**0.85 + glow * s**2.5)

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.1, 0.25)}


def _k11(key):
    even, ratio, whole = _draw(key, 11)
    low = whole(8, 14)
    high = whole(380, 520)
    start = even(11, 22)
    slope = even(14, 21)
    at = ratio(4.5 * low, 0.6 * high)
    depth = even(0.28, 0.5)
    width = math.log(even(1.15, 1.38)) / HALF
    dip = depth * (start + slope * math.log10(at / low))

    def truth(x):
        return start + slope * math.log10(x / low) - dip * _bell(math.log(x / at) / width)

    place = (at * math.exp(-FOOT * width), at * math.exp(FOOT * width))
    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.1), "places": [place]}


def _k12(key):
    even, ratio, whole = _draw(key, 12)
    size = ratio(0.3, 60)
    night = even(0.5, 0.72)
    up, w1 = even(6, 7.8), even(0.7, 1.0)
    evening, late, s1 = even(0.15, 0.4), even(18, 20), even(1.5, 1.9)
    down, w2 = late + even(2.3, 3.3), even(0.85, 1.2)
    sun, noon, s2 = even(0.2, 0.48), even(12.4, 13.4), even(1.8, 2.4)

    def truth(x):
        t = x / 6
        day = _ramp(t, up, w1) - _ramp(t, down, w2) + 1 - _ramp(t, down - 24, w2)
        return size * (night + (1 - night) * day + evening * _bell((t - late) / s1) - sun * _bell((t - noon) / s2))

    return {"truth": truth, "low": 0, "high": 144, "scatter": even(0.05, 0.12)}


def _k13(key):
    even, ratio, whole = _draw(key, 13)
    low = whole(30, 60)
    high = int(low * even(9, 18))
    dry = low * even(0.3, 0.8)
    bed = even(1.4, 2.1)
    banks = high * even(0.3, 0.55)
    plain = even(2.2, 6)
    wide = even(1.0, 1.5)
    size = ratio(0.02, 8) / (low - dry) ** bed

    def truth(x):
        flow = (x - dry) ** bed
        if x > banks:
            flow += plain * (banks - dry) ** bed * ((x - banks) / banks) ** wide
        return size * flow

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.06, 0.2)}


def _k14(key):
    even, ratio, whole = _draw(key, 14)
    low = whole(1, 2)
    high = whole(150, 185)
    a, b = even(2.6, 6.5), even(0.6, 0.95)
    loss, at, w = even(26, 58), even(2.6, 3.7), even(0.35, 0.42)
    top, p = even(35, 80), even(2.9, 3.8)
    shift = even(-7, 1)

    def truth(x):
        f = x / 10
        return shift + a * f**-b + loss * _bell(math.log(f / at) / w) + top * (x / high) ** p

    most = max(abs(truth(x)) for x in range(low, high + 1))
    return {"truth": truth, "low": low, "high": high, "scatter": even(0.03, 0.1) * most, "added": True}


def _k15(key):
    even, ratio, whole = _draw(key, 15)
    high = whole(300, 690)
    core = math.floor(high * even(0.35, 0.62)) + 0.5
    top = even(5.5, 8.5)
    base = top * even(1.35, 1.8)
    bend = even(1.2, 2.6)
    cut = 1 - even(0.28, 0.46)
    centre = even(1.15, 1.5)

    def truth(x):
        if x < core:
            return top + (base - top) * (1 - (1 - x / core) ** bend)
        s = min(1.0, (x - core) / (high - core))
        return base * cut * (1 + (centre - 1) * (1 - (1 - s) ** 1.8))

    return {"truth": truth, "low": 0, "high": high, "scatter": even(0.05, 0.12), "places": [(core, core)]}


def _k16(key):
    even, ratio, whole = _draw(key, 16)
    low = whole(2, 4)
    high = int(low * even(260, 480))
    size = ratio(0.1, 30)
    p = even(0.6, 1.0)
    at = low * ratio(22, 60)
    hump, left, right = even(0.4, 1.1), even(0.5, 0.85), even(0.36, 0.6)
    rest, extra = even(0.05, 0.13), even(0.05, 0.2)

    def truth(x):
        z = math.log(x / at)
        return size * ((x / low) ** -p + hump * _bell(z / (left if z < 0 else right)) + rest + extra * (1 - _step(x, 1.5 * at, 2)))

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.06, 0.2)}


def _k17(key):
    even, ratio, whole = _draw(key, 17)
    low = whole(2, 4)
    high = whole(150, 240)
    size = ratio(0.5, 500)
    meet = even(28, 60)
    cones, tc = even(0.8, 1.3), meet * even(0.2, 0.36)
    rods = even(1.8, 2.6)
    tr = rods * meet * even(0.85, 1.4)

    def truth(x):
        one = cones * math.exp(-x / tc)
        other = -rods * (1 - math.exp((meet - x) / tr))
        return size * 10 ** min(one, other)

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.08, 0.22)}


def _k18(key):
    even, ratio, whole = _draw(key, 18)
    high = whole(350, 800)
    size = ratio(0.2, 6)
    broad, at, w = even(0.5, 1.6), high * even(0.22, 0.5), high * even(0.11, 0.17)
    dark, wd, rest = high * even(0.6, 0.85), high * even(0.05, 0.09), even(0.12, 0.3)
    share = even(0.15, 0.7)
    layer = high * share
    height = even(0.5, 1.0)
    most = 0.09 / share  # it is narrower than a tenth of the range as well
    most = min(1.36, ((most + math.sqrt(most**2 + 4)) / 2) ** 2)
    width = math.log(even(1.1, most)) / HALF

    def plain(x):
        return size * (rest + (1 + broad * _bell((x - at) / w)) * (1 - _ramp(x, dark, wd)))

    add = height * plain(layer)

    def truth(x):
        return plain(x) + (add * _bell(math.log(x / layer) / width) if x > 0 else 0.0)

    place = (layer * math.exp(-FOOT * width), layer * math.exp(FOOT * width))
    return {"truth": truth, "low": 0, "high": high, "scatter": even(0.06, 0.16), "places": [place]}


def _k19(key):
    even, ratio, whole = _draw(key, 19)
    low = whole(1, 4)
    high = int(low * even(240, 490))
    size = ratio(0.02, 3)
    start, steady = even(0.01, 0.07), even(0.05, 0.35)
    first, power = low * ratio(8, 22) / high, even(0.8, 1.1)
    last, rate = even(2.5, 9), even(3.6, 4.9)

    def truth(x):
        t = x / high
        return size * (start - math.expm1(-((t / first) ** power)) + steady * t + last * math.expm1(rate * t) / math.expm1(rate))

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.06, 0.2)}


def _k20(key):
    even, ratio, whole = _draw(key, 20)
    low = whole(2, 4)
    high = whole(260, 420)
    warm = ratio(40, 450)
    pure = ratio(35, 280)
    knee, n = even(45, 105), even(2.1, 3.0)

    def truth(x):
        z = (x / knee) ** n
        return warm / (300 / (pure * x) + z / (1 + z))

    return {"truth": truth, "low": low, "high": high, "scatter": even(0.05, 0.18)}


MAKE = {
    "k01": _k01,
    "k02": _k02,
    "k03": _k03,
    "k04": _k04,
    "k05": _k05,
    "k06": _k06,
    "k07": _k07,
    "k08": _k08,
    "k09": _k09,
    "k10": _k10,
    "k11": _k11,
    "k12": _k12,
    "k13": _k13,
    "k14": _k14,
    "k15": _k15,
    "k16": _k16,
    "k17": _k17,
    "k18": _k18,
    "k19": _k19,
    "k20": _k20,
}


def question(name, key):
    return MAKE[name](int(key))
