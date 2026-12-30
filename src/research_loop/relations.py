"""Relations between settings: which measurement tells you about which other one.

A law says how y depends on x, and every setting then says something about every other. Some
outcomes follow no such law and are tied together all the same. The cycle that a machine on a
ring of N cells ends in can be 3 at N = 5, 31 at N = 11 and 4 at N = 12, and still be exactly
twice as long at 2N as at N. For such an outcome the question "which setting should I measure,
to know y at 176?" has a sharp answer (88, 44, 22 or 11) and a sharp list of settings that
cannot help (96, 128, 175). No law in a library finds that; this module does.

A relation here is, for one whole number k,

    s(y(kx)) = q s(y(x)) + c        s: the fit scale, log y or y

with one q > 0 and one c for every x. On the log scale q = 1 is the plain case, y(kx) = A y(x).
An outcome that repeats exactly is looked at on both scales, and the one on which more pairs are
tied exactly is kept: what is counted in steps is often tied by a sum, y(2x) = y(x) + 1.

What a relation is worth (`Classes`). If k holds for every x, a setting x tells you y at t
whenever t / x is a product of powers of the multipliers that hold, and by itself tells you
nothing about any other setting. The settings fall into classes. One measurement settles its
whole class; a target in a class nobody has measured needs one measurement in that class, and
no number of measurements elsewhere replaces it. (With the one multiplier 2 and exact values
this is the counting result of the golden-spectrum missing-law study of 2026-12-23: the classes
are the settings with the same odd part.) That follows from the relation. Whether the relation
holds is another matter, and only measurements can support it:

1. Measure `fit_at`. For every k up to `max_multiplier` with enough measured pairs (x, kx),
   find the map that the most pairs agree with. A pair agrees when the map takes one value to
   the other within `agree` (1%), or within what the runs' own scatter allows (2.6 standard
   errors), whichever is wider. A k is a candidate when at least half of its pairs agree.
   (`scan`, `candidates`)
2. Choose held-out settings kx whose x has been measured, for every candidate. (`plan`)
3. Write every candidate's predictions there to the ledger, then measure.
4. Judge. (`judge`) A relation is a claim about every x, so one clean miss sinks it, with one
   allowance. A relation may have exceptions, and then they come in whole classes, since a
   value that is out of line at x is out of line at every setting reached from x. So misses
   are allowed in the classes where the fit settings had already shown the relation to fail,
   and nowhere else (noisy readings may miss as often as noise makes them). And the agreements
   must be more than luck: the same predictions, dealt out to the settings at random, would
   hardly ever agree as often (a permutation test at the question's alpha, shared over the
   candidates). Where the readings are noisy and dealt-out predictions would agree with more
   than two settings in five, the readings are too coarse to tell a tie from a likeness, and
   nothing is claimed.

Why so strict: with few different values of y, a relation is easily mostly right. The repeating
block of 1/N in decimal is as long at 3N as at N for 9 N in 10, and longer whenever 9 divides
N. "3" is a good guess and not a relation, and a target that trusted it would be wrong without
warning. The multipliers that hold there are 2 and 5. Every relation reported comes with how
often it could still fail, given how many settings it was tested at.

`settle` turns the relations into advice for a target: settled already, and by what; or measure
this, the cheapest setting that would settle it; or nothing in the pool will; or do not trust
the relation here, because it fails in this target's class.

Limits. Whole-number multipliers only: shifts (x to x + d), and relations that need two
measurements at once, such as y(mn) from y(m) and y(n), are not looked for. A smooth law makes
every multiplier hold: ask for the law first (`lab ask`), and look for relations when none fits.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction

import numpy as np
from scipy import stats

from research_loop.experiment import Experimenter, Observation, Pending
from research_loop.ledger import Ledger
from research_loop.question import Question, tidy, xkey

MAX_MULTIPLIER = 12
AGREE = 0.01  # a prediction agrees when it is within this share of the measured value,
WIDTH = 2.576  # or within this many standard errors, whichever is wider
ROUNDING = 1e-12  # what is less than this share of the largest value is the arithmetic's
NOISE_MISS = 0.02  # how often noise alone may make a true relation miss (WIDTH alone: 0.01)
MIN_PAIRS = 4  # measured pairs a multiplier needs before it is scanned, or judged
TESTS = 16  # held-out settings per candidate
MAX_LUCK = 0.4  # above this share agreeing by luck, noisy readings are too coarse to judge by
SHUFFLES = 20_000
AWAITING = "awaiting"
HOLD, NONE, OPEN = "relations hold", "none holds", "inconclusive"


@dataclass(frozen=True)
class Reading:
    """A setting's value on the fit scale and its standard error (0 for an exact outcome)."""

    value: float
    se: float = 0.0


@dataclass(frozen=True)
class Relation:
    """s(y(multiplier * x)) = slope * s(y(x)) + shift, and how the measured pairs bear it out."""

    multiplier: int
    slope: float
    shift: float
    space: str
    pairs: int
    agreed: int
    exceptions: tuple[float, ...] = ()  # the larger setting of every measured pair it misses
    # the map's own uncertainty at z: sqrt(level_var + slope_var * (z - middle) ** 2)
    level_var: float = 0.0
    slope_var: float = 0.0
    middle: float = 0.0

    def __call__(self, z: Reading) -> Reading:
        """The fit-scale value at kx from the one at x, with its standard error."""
        own = self.level_var + self.slope_var * (z.value - self.middle) ** 2
        return Reading(self.slope * z.value + self.shift, math.sqrt(own + (self.slope * z.se) ** 2))

    @property
    def share(self) -> float:
        return self.agreed / self.pairs if self.pairs else 0.0

    def formula(self, x: str = "x") -> str:
        k = f"y({self.multiplier}{x})"
        if self.space != "log":
            front = "" if abs(self.slope - 1) < 1e-9 else f"{self.slope:.4g} "
            tail = f" {'-' if self.shift < 0 else '+'} {abs(self.shift):.4g}"
            return f"{k} = {front}y({x})" + ("" if self.shift == 0 else tail)
        factor = math.exp(self.shift)
        front = "" if abs(factor - 1) < 1e-9 else f"{factor:.4g} "
        power = "" if self.slope == 1.0 else f"^{self.slope:.4g}"
        return f"{k} = {front}y({x}){power}"

    def to_json(self) -> dict:
        return {**asdict(self), "exceptions": list(self.exceptions), "formula": self.formula()}

    @classmethod
    def from_json(cls, data: dict) -> Relation:
        kept = {k: data[k] for k in cls.__dataclass_fields__ if k in data}
        return cls(**{**kept, "exceptions": tuple(kept.get("exceptions", ()))})


# ---- what agrees with what ---------------------------------------------------------------------


def _reach(at, se, space: str, agree: float, size: float = 0.0):
    """How far a prediction may lie from a measured fit-scale value `at` and still agree with it,
    `se` being the standard error of their difference. `size`: the largest of the values that they
    are among, so that rounding does not tell a 0 from a 0."""
    share = math.log1p(agree) if space == "log" else agree * np.abs(at) + ROUNDING * size
    return np.maximum(share, WIDTH * np.asarray(se))


def agrees(
    predicted: Reading, measured: Reading, space: str, agree: float = AGREE, size: float = 0.0
) -> bool:  # fmt: skip
    if not (math.isfinite(predicted.value) and math.isfinite(measured.value)):
        return False
    size = max(size, abs(predicted.value), abs(measured.value))
    reach = _reach(measured.value, math.hypot(predicted.se, measured.se), space, agree, size)
    return bool(abs(predicted.value - measured.value) <= reach)


def beyond_noise(missed: Sequence[float], tested: int, noisy: bool) -> list[float]:
    """The misses, or none when noise alone would often make as many."""
    if noisy and len(missed) <= int(stats.binom.ppf(0.99, tested, NOISE_MISS)):
        return []
    return list(missed)


def readings(observations: Iterable[Observation], space: str) -> dict[float, Reading]:
    """Each complete setting's value on the fit scale, by its x. Its error comes from the runs'
    scatter about their own settings, pooled over the settings; from the error a single run
    reported; or is 0, for an outcome that has neither."""
    rows = [o for o in observations if o.complete and o.centre(space) is not None]
    within = [(o.log_within if space == "log" else o.within) or 0.0 for o in rows]
    spare = sum(o.n - 1 for o in rows)
    variance = sum(within) / spare if spare > 0 else 0.0
    out = {}
    for o in rows:
        se = math.sqrt(variance / o.n)
        if o.n == 1 and o.se is not None and o.se > 0:
            se = o.se / abs(o.y) if space == "log" else o.se
        out[o.x] = Reading(float(o.centre(space)), se)
    return out


# ---- 1. the scan ---------------------------------------------------------------------------------


def _at(values: dict[float, Reading], x: float) -> Reading | None:
    """The reading at a setting worked out from another: 3 times 0.7 is 2.1, but for the last digit
    of the arithmetic."""
    return values.get(x) or values.get(tidy(x))


def pairs_of(values: dict[float, Reading], k: int) -> list[tuple[float, Reading, Reading]]:
    """(x, reading at x, reading at kx) for every x measured together with kx."""
    return [(x, values[x], z) for x in sorted(values) if (z := _at(values, k * x)) is not None]


@dataclass(frozen=True)
class _Map:
    slope: float
    shift: float
    level_var: float = 0.0
    slope_var: float = 0.0
    middle: float = 0.0
    chi2: float = 0.0


class _Pairs:
    """The pairs of one multiplier as arrays, and the maps that can be put through them."""

    def __init__(self, k: int, pairs: Sequence, space: str, agree: float) -> None:
        self.k, self.space, self.agree = k, space, agree
        self.x = [p[0] for p in pairs]
        self.a, self.b = (np.array([p[i].value for p in pairs]) for i in (1, 2))
        self.va, self.vb = (np.array([p[i].se ** 2 for p in pairs]) for i in (1, 2))
        self.noisy = bool(np.all(self.va + self.vb > 0))
        self.size = float(np.max(np.abs([self.a, self.b]), initial=0.0))

    def agree_with(self, slope: float, shift: float) -> tuple[np.ndarray, float]:
        """Which pairs the map agrees with, and how closely all told (smaller is closer)."""
        se = np.sqrt(self.vb + slope**2 * self.va)
        reach = _reach(self.b, se, self.space, self.agree, self.size)
        with np.errstate(all="ignore"):  # (0 against 0 agrees)
            gap = np.nan_to_num(np.abs(slope * self.a + shift - self.b) / reach, nan=0.0)
        return gap <= 1.0, float(np.sum(np.minimum(gap, 1.0)))

    def _unlike(self, ok: np.ndarray) -> int:
        """How many different values of y(x) there are among some pairs, to nine figures of y."""
        nine = (lambda v: round(v, 9)) if self.space == "log" else (lambda v: float(f"{v:.9g}"))
        return len({nine(float(v)) for v in self.a[ok]})

    def _shift(self, shift: float) -> float:
        """A shift that is nothing but rounding is none."""
        return shift if self.space == "log" or abs(shift) > ROUNDING * self.size else 0.0

    def best(self, options: Iterable[tuple[float, float]], distinct: int = 1):
        """(pairs that agree, the map, which pairs) for the option that agrees with the most,
        taking in at least `distinct` different values of y(x)."""
        top = (0, -math.inf, None, None)
        for slope, shift in options:
            ok, gap = self.agree_with(slope, shift)
            if self._unlike(ok) >= distinct and (ok.sum(), -gap) > top[:2]:
                top = (int(ok.sum()), -gap, (slope, shift), ok)
        return top[0], top[2], top[3]

    def plain(self) -> list[tuple[float, float]]:
        """Slope 1 on the log scale, no shift on the linear one, through each pair in turn."""
        if self.space == "log":
            return [(1.0, float(v)) for v in self.b - self.a]
        both = zip(self.a, self.b, strict=True)
        return [(float(v / u), 0.0) for u, v in both if u and v / u > 0]

    def free(self) -> list[tuple[float, float]]:
        """The line through every two pairs with different y(x)."""
        out = []
        for i, j in itertools.combinations(range(len(self.a)), 2):
            if self.a[i] != self.a[j]:
                slope = float((self.b[j] - self.b[i]) / (self.a[j] - self.a[i]))
                if math.isfinite(slope) and slope > 0:
                    out.append((slope, self._shift(float(self.b[i] - slope * self.a[i]))))
        return out

    def settle(self, start: tuple[float, float], ok: np.ndarray, free: bool) -> _Map:
        """The map's constants from the pairs that agree with it, with their errors."""
        a, b, va, vb = (v[ok] for v in (self.a, self.b, self.va, self.vb))
        slope, shift = start
        if not self.noisy:
            if not free and self.space == "log":
                shift = float(np.median(b - a))
            return _Map(slope, shift)
        w = 1.0 / (vb + slope**2 * va)
        if free:  # errors in both readings: the line of least weighted squares, by iteration
            for _ in range(50):
                am, bm = np.average(a, weights=w), np.average(b, weights=w)
                pull = w * ((a - am) * vb + slope * (b - bm) * va)
                new = float(np.sum(w * pull * (b - bm)) / np.sum(w * pull * (a - am)))
                if not (math.isfinite(new) and new > 0):
                    break
                done, slope = abs(new - slope) < 1e-12 * slope, new
                w = 1.0 / (vb + slope**2 * va)
                if done:
                    break
        elif self.space != "log":
            slope = float(np.sum(w * a * b) / np.sum(w * a**2))
        middle = float(np.average(a, weights=w))
        if free:
            shift = float(np.average(b, weights=w)) - slope * middle
        elif self.space == "log":
            shift = float(np.average(b - a, weights=w))
        chi2 = float(np.sum(w * (slope * a + shift - b) ** 2))
        if not free and self.space != "log":  # a ratio: its error is all in the slope
            return _Map(slope, 0.0, 0.0, 1.0 / float(np.sum(w * a**2)), 0.0, chi2)
        # a slope near 1 passes for 1, so the error of a slope is kept even where none is fitted
        spread = max(float(np.sum(w * (a - middle) ** 2)), 1e-300)
        return _Map(slope, shift, 1.0 / float(np.sum(w)), 1.0 / spread, middle, chi2)


def fit_relation(
    k: int, pairs: Sequence[tuple[float, Reading, Reading]], space: str, agree: float = AGREE
) -> Relation | None:
    """The map from s(y(x)) to s(y(kx)) that the most pairs agree with, its constants then taken
    from those pairs. The plain map (slope 1 on the log scale, no shift on the linear one) is
    kept unless a free slope clearly does better: it agrees with at least two more pairs, or, for
    noisy pairs, lowers their chi-square by more than 6.6 (1% for one constant). A free slope
    must take in three different values of y(x), since two constants pass through any two."""
    if not pairs:
        return None
    data = _Pairs(k, pairs, space, agree)
    plain_hits, plain, plain_ok = data.best(data.plain())
    free_hits, free, free_ok = data.best(data.free(), distinct=3)
    if plain is None and free is None:
        return None
    use_free = plain is None or free_hits >= plain_hits + 2
    if not use_free and free is not None and data.noisy:
        gain = data.settle(plain, plain_ok, False).chi2 - data.settle(free, free_ok, True).chi2
        use_free = gain > 6.63
    m = data.settle(free, free_ok, True) if use_free else data.settle(plain, plain_ok, False)
    ok, _ = data.agree_with(m.slope, m.shift)
    missed = [k * x for x, good in zip(data.x, ok, strict=True) if not good]
    missed = beyond_noise(missed, len(pairs), data.noisy)
    return Relation(
        k, m.slope, m.shift, space, len(pairs), int(ok.sum()), tuple(missed),
        m.level_var, m.slope_var, m.middle,
    )  # fmt: skip


def scan(
    values: dict[float, Reading], space: str, *, max_multiplier: int = MAX_MULTIPLIER,
    min_pairs: int = MIN_PAIRS, agree: float = AGREE,
) -> list[Relation]:  # fmt: skip
    """Every multiplier with enough measured pairs, with its best map, the best first."""
    out = []
    for k in range(2, max_multiplier + 1):
        pairs = pairs_of(values, k)
        if len(pairs) >= min_pairs:
            found = fit_relation(k, pairs, space, agree)
            if found is not None:
                out.append(found)
    return sorted(out, key=lambda r: (-r.share, r.multiplier))


def scale_for(values: dict[float, float], **how) -> str:
    """For an outcome that repeats exactly: "linear" or "log", whichever scale ties more pairs of
    settings exactly (to one part in a million); "log" when they do as well, or when a value is
    not above zero there is no choice."""
    if min(values.values(), default=0.0) <= 0:
        return "linear"
    hits = {}
    for space in ("log", "linear"):
        told = {x: Reading(math.log(y) if space == "log" else y) for x, y in values.items()}
        hits[space] = sum(
            abs(_y(r(told[x]).value, space) - values[r.multiplier * x]) <= 1e-6 * abs(
                values[r.multiplier * x])
            for r in scan(told, space, **how) for x in told if r.multiplier * x in told
        )  # fmt: skip
    return "linear" if hits["linear"] > hits["log"] else "log"


def candidates(scanned: Sequence[Relation]) -> list[Relation]:
    """The multipliers worth testing: at least half of their measured pairs agree."""
    return [r for r in scanned if r.agreed * 2 >= r.pairs]


# ---- classes -------------------------------------------------------------------------------------


def _primes(n: int) -> list[int]:
    out, p = [], 2
    while p * p <= n:
        if n % p == 0:
            out.append(p)
            while n % p == 0:
                n //= p
        p += 1
    return [*out, n] if n > 1 else out


def _power(n: int, p: int) -> int:
    e = 0
    while n % p == 0:
        n, e = n // p, e + 1
    return e


def exponents(ks: Sequence[int], ratio: Fraction) -> tuple[int, ...] | None:
    """Whole numbers e with ratio = the product of k ** e, or None. Over the primes of the
    multipliers this is a set of linear equations; when several answers exist, one with small
    numbers is given."""
    if not ks:
        return () if ratio == 1 else None
    primes = sorted({p for k in ks for p in _primes(k)})
    wanted, rest = [], ratio
    for p in primes:
        e = _power(rest.numerator, p) - _power(rest.denominator, p)
        rest /= Fraction(p) ** e
        wanted.append(e)
    if rest != 1:
        return None
    rows = [[_power(k, p) for k in ks] for p in primes]
    near = np.linalg.lstsq(np.array(rows, float), np.array(wanted, float), rcond=None)[0]
    middle = [round(float(v)) for v in near]
    reach = 0 if len(ks) == 1 else 3
    for step in sorted(
        itertools.product(range(-reach, reach + 1), repeat=len(ks)), key=lambda s: sum(map(abs, s))
    ):
        e = [m + s for m, s in zip(middle, step, strict=True)]
        if all(
            sum(u * v for u, v in zip(row, e, strict=True)) == w
            for row, w in zip(rows, wanted, strict=True)
        ):
            return tuple(e)
    return None


def generators(holding: Sequence[Relation]) -> list[Relation]:
    """The multipliers that hold and are not products of others that hold."""
    out: list[Relation] = []
    for r in sorted(holding, key=lambda r: r.multiplier):
        if not out or exponents([g.multiplier for g in out], Fraction(r.multiplier)) is None:
            out.append(r)
    return out


@dataclass(frozen=True)
class Classes:
    """The classes of settings that the relations tie together (module docstring)."""

    relations: tuple[Relation, ...]  # the generators
    exceptions: tuple[float, ...] = ()  # settings where one of them was seen to fail

    def path(self, x: float, t: float) -> tuple[int, ...] | None:
        """How to get from x to t: t = x times the product of k ** e. None: not tied."""
        if not x or not t:
            return None
        return exponents(
            [r.multiplier for r in self.relations], Fraction(t / x).limit_denominator(10**9)
        )

    def tied(self, x: float, t: float) -> bool:
        return x == t or self.path(x, t) is not None

    def failed(self, t: float) -> list[float]:
        """The exceptions in t's class."""
        return [x for x in self.exceptions if self.tied(x, t)]

    def carry(self, x: float, z: Reading, t: float) -> Reading | None:
        """The fit-scale value at t from the one at x, along the relations. A map's constants are
        wrong by the same amount at every step it is used for, so its errors add up over the
        steps; the errors of the reading and of different maps are independent."""
        path = self.path(x, t) if x != t else ()
        if path is None:
            return None
        value, from_reading = z.value, 1.0
        errors: list[tuple[float, float]] = []  # (what a map's error does to the value, its var)
        for relation, e in zip(self.relations, path, strict=False):
            level = slope = 0.0
            for _ in range(abs(e)):
                q = relation.slope
                if e > 0:
                    level, slope = 1.0 + q * level, (value - relation.middle) + q * slope
                    value, gain = q * value + relation.shift, q
                else:
                    value, gain = (value - relation.shift) / q, 1.0 / q
                    level = (level - 1.0) * gain
                    slope = (slope - (value - relation.middle)) * gain
                from_reading *= gain
                errors = [(d * gain, var) for d, var in errors]
            errors += [(level, relation.level_var), (slope, relation.slope_var)]
        variance = (from_reading * z.se) ** 2 + sum(d * d * var for d, var in errors)
        return Reading(value, math.sqrt(variance))

    def count(self, targets: Iterable[float], measured: Iterable[float]) -> int:
        """How many further measurements the targets need at least, one for each class of theirs
        with nothing measured in it (exact values and relations that hold everywhere)."""
        have, unmeasured = list(measured), []
        for t in targets:
            if not any(self.tied(x, t) for x in (*have, *unmeasured)):
                unmeasured.append(t)
        return len(unmeasured)


def settle(
    classes: Classes, target: float, values: dict[float, Reading], pool: Sequence[float],
    cost: Callable[[float], float] = lambda x: x,
) -> dict:  # fmt: skip
    """What would settle y at `target`: a setting already measured; the cheapest setting of the
    pool in its class (by default the smallest) among those that would fix the target about as
    well as any, since with noise a far step costs accuracy; nothing in the pool; or no advice,
    where a relation was seen to fail in the target's class."""
    failed = classes.failed(target)
    if failed:
        return {"target": target, "status": "exception", "by": None, "failed_at": failed}
    have = {x: classes.carry(x, z, target) for x, z in values.items() if classes.tied(x, target)}
    if have:
        steps = lambda x: sum(map(abs, classes.path(x, target) or ()))  # noqa: E731
        near = min(have, key=lambda x: (have[x].se, steps(x), x))
        z = have[near]
        return {"target": target, "status": "settled", "by": near, "centre": z.value, "se": z.se}
    options = [x for x in pool if x not in values and x != target and classes.tied(x, target)]
    if options:
        # how well each would fix the target, if it read as the settings measured so far do
        read = list(values.values()) or [Reading(0.0)]
        typical = Reading(
            *(float(np.median([getattr(z, f) for z in read])) for f in ("value", "se"))
        )
        se = {x: classes.carry(x, typical, target).se for x in options}
        good = [x for x in options if se[x] <= 1.25 * min(se.values())]
        best = min(good, key=lambda x: (cost(x), x))
        return {"target": target, "status": "measure", "by": best, "options": sorted(options)}
    return {"target": target, "status": "out of reach", "by": None}


# ---- 2 to 4. the test ---------------------------------------------------------------------------


def plan(
    wanted: Sequence[Relation], values: dict[float, Reading], pool: Sequence[float],
    tests: int = TESTS, afford: Callable[[list[float]], bool] = lambda labels: True,
) -> list[float]:  # fmt: skip
    """The held-out settings: for every candidate k, up to `tests` settings kx of the pool whose x
    has been measured, outside the classes where it is known to fail. Settings with predicted
    values not yet among the chosen come first, since equal predictions cannot be told from
    luck, and then the smallest."""
    chosen: list[float] = []
    for r in wanted:
        k, own = r.multiplier, Classes((r,), r.exceptions)
        told = {
            x: _six(r(z).value, r.space)
            for x in sorted(pool)
            if x not in values and (z := _at(values, x / k)) is not None and not own.failed(x)
        }
        mine = [x for x in chosen if x in told]
        while len(mine) < tests:
            left = [x for x in told if x not in chosen and afford([*chosen, x])]
            if not left:
                break
            seen = [told[x] for x in mine]
            x = min(left, key=lambda x: (seen.count(told[x]), x))
            mine.append(x)
            chosen.append(x)
    return sorted(chosen)


def _six(value: float, space: str) -> float:
    """A fit-scale value to six figures of y."""
    return round(value, 6) if space == "log" else float(f"{value:.6g}")


def predictions(
    relation: Relation, values: dict[float, Reading], labels: Sequence[float]
) -> dict[float, Reading]:
    """The relation's fit-scale predictions at the held-out settings it can speak about."""
    k = relation.multiplier
    return {x: relation(z) for x in labels if (z := _at(values, x / k)) is not None}


def judge(
    relation: Relation, predicted: dict[float, Reading], measured: dict[float, Reading], *,
    alpha: float, agree: float = AGREE, seed: int = 0,
) -> dict:  # fmt: skip
    """How a candidate's recorded predictions did (module docstring, step 4).

    `tested` and `agreed` count the settings outside the classes where it was known to fail, and
    `missed` lists its misses there; `p` is how often its predictions, dealt out to the same
    settings at random, agree at least as often, and `luck` the share that then agree on
    average; `may_fail` is the largest rate of failing, over settings like these, that such a
    count leaves open (95%)."""
    own = Classes((relation,), relation.exceptions)
    xs = [x for x in sorted(predicted) if x in measured and not own.failed(x)]
    size = max((abs(measured[x].value) for x in xs), default=0.0)
    missed = [x for x in xs if not agrees(predicted[x], measured[x], relation.space, agree, size)]
    n, m = len(xs), len(missed)
    out = {
        "multiplier": relation.multiplier, "formula": relation.formula(), "tested": n,
        "agreed": n - m, "missed": missed, "p": None, "luck": None, "may_fail": None,
        "up_to": max(xs, default=None),
    }  # fmt: skip
    if n < MIN_PAIRS:
        return {**out, "status": "untested", "note": "too few held-out settings to say"}
    told, told_se = (np.array([getattr(predicted[x], f) for x in xs]) for f in ("value", "se"))
    seen, seen_se = (np.array([getattr(measured[x], f) for x in xs]) for f in ("value", "se"))
    rng = np.random.default_rng([seed, relation.multiplier, n])
    deal = rng.permuted(np.tile(np.arange(n), (SHUFFLES, 1)), axis=1)
    reach = _reach(seen, np.hypot(told_se[deal], seen_se), relation.space, agree, size)
    dealt = np.sum(np.abs(told[deal] - seen) <= reach, axis=1)
    out["p"] = (int(np.sum(dealt >= n - m)) + 1) / (SHUFFLES + 1)
    out["luck"] = float(np.mean(dealt)) / n
    out["may_fail"] = float(stats.beta.ppf(0.95, m + 1, n - m)) if m < n else 1.0
    noisy = bool(np.any(seen_se > 0))
    if beyond_noise(missed, n, noisy):
        if (n - m) >= 0.8 * n and out["p"] < alpha:
            note = (
                "mostly right, and wrong where nothing had said it would be: a guess, no relation"
            )
        else:
            note = "too few of its predictions agreed"
        return {**out, "status": "rejected", "note": note}
    if out["p"] >= alpha:
        note = "its predictions agreed, but so would the same values dealt out at random"
        if out["luck"] > 0.95:
            note += ": the settings all read alike, and a constant says as much"
        return {**out, "status": "undecided", "note": note}
    if noisy and out["luck"] > MAX_LUCK:
        note = (
            "its predictions agreed, but the readings are too coarse to judge by: dealt out at "
            f"random they would agree with {out['luck']:.0%} of the settings"
        )
        return {**out, "status": "undecided", "note": note}
    return {**out, "status": "holds", "note": ""}


# ---- the question -------------------------------------------------------------------------------


@dataclass
class RelationOutcome:
    question: Question
    question_hash: str
    verdict: str  # HOLD, NONE, OPEN or AWAITING
    relations: list[Relation]
    note: str
    runs: int
    targets: list[dict]
    verdict_hash: str | None


def ask_relations(
    question: Question,
    experimenter: Experimenter,
    ledger: Ledger,
    *,
    targets: Sequence[float] = (),
    check: bool = False,
    max_multiplier: int = MAX_MULTIPLIER,
    agree: float = AGREE,
    tests: int = TESTS,
    provenance: dict | None = None,
    records_file: str | None = None,
    log: Callable[[str], None] | None = None,
    resume: dict | None = None,
    follows: dict | None = None,
    known: dict[float, float] | None = None,
    expect: int | None = None,
) -> RelationOutcome:
    """The steps of the module docstring, each looked for in the ledger first, so that a question
    that stopped part-way is carried on. When a relation holds, every target gets its advice
    (`settle`); the settings advised are measured, the targets predicted from them, and, with
    `check`, the targets themselves measured last. Targets are never measured before that, even
    when they are in the pool.

    `known`: for an outcome that repeats exactly, the values at settings that an earlier question
    measured. They are read with those of `fit_at`, and no setting among them is measured again,
    held out or used as a target."""
    log = log or (lambda message: None)
    targets = [float(t) for t in targets]
    if resume is None:
        told = {"known": [[x, y] for x, y in sorted(known.items())]} if known else {}
        resume = ledger.append("question", {
            "id": question.id,
            "title": f"Which settings of {question.x} tell about which others, for {question.y}?",
            "spec": question.to_dict(),
            "relations": {
                "targets": targets, "check": check, "max_multiplier": max_multiplier,
                "agree": agree, "tests": tests, **told,
            },
            "provenance": provenance or {}, "records_file": records_file,
            "questions_asked_before": len(ledger.questions()),
            **({"follows": follows} if follows else {}),
        }, expect=expect)  # fmt: skip
    qh, records_file = resume["hash"], resume["body"].get("records_file")
    known = {float(x): float(y) for x, y in resume["body"]["relations"].get("known") or []}
    targets = [t for t in targets if t not in known]

    def mine(kind: str, **match) -> list[dict]:
        return [
            e for e in ledger.of(kind)
            if e["body"].get("question") == qh
            and all(e["body"].get(k) == v for k, v in match.items())
        ]  # fmt: skip

    def record(kind: str, body: dict) -> dict:
        return ledger.append(kind, {"question": qh, **body})

    def spent() -> int:
        return sum(e["body"].get("runs", 0) for e in mine("observations"))

    def measured(round_no: int, role: str, labels: list[float]) -> tuple[dict, dict, dict]:
        """The run and observations entries for these settings, made if they are not there, and
        the readings."""
        found = mine("run_started", round=round_no, role=role)
        run = found[0] if found else record("run_started", {
            "round": round_no, "role": role, "labels": labels, "records_file": records_file,
            "records_offset": experimenter.offset(),
        })  # fmt: skip
        seen = mine("observations", run=run["hash"])
        if not seen:
            got = experimenter.measure(run["body"]["labels"], run["body"]["records_offset"])
            seen = [record("observations", {
                "round": round_no, "role": role, "run": run["hash"],
                "rows": [o.to_json() for o in got.observations], "records": got.records,
                "runs": got.runs, "notes": got.notes,
                **({question.meter: math.fsum(s for many in got.seconds.values() for s in many)}
                   if got.seconds else {}),
            })]  # fmt: skip
        return run, seen[0], [Observation.from_json(r) for r in seen[0]["body"]["rows"]]

    def predict(round_no: int, told: dict[float, Reading], **body) -> None:
        record("prediction", {
            "round": round_no, "labels": list(told), "centre": [z.value for z in told.values()],
            "se": [z.se for z in told.values()], **body,
        })  # fmt: skip

    def outcome_of(entry: dict) -> RelationOutcome:
        body = entry["body"]
        return RelationOutcome(
            question, qh, body["verdict"], [Relation.from_json(r) for r in body["relations"]],
            body["note"], spent(), body["targets"], entry["hash"],
        )  # fmt: skip

    def finish(round_no: int, verdict: str, note: str, **body) -> RelationOutcome:
        entry = record("verdict", {
            "round": round_no, "verdict": verdict, "note": note, "law": None, "runs": spent(),
            "relations": [], "tests": [], "targets": [], "final": True, **body,
        })  # fmt: skip
        log(f"verdict: {verdict}")
        return outcome_of(entry)

    def awaiting(pending: Pending) -> RelationOutcome:
        return RelationOutcome(question, qh, AWAITING, [], pending.request, spent(), [], None)

    for entry in mine("verdict", final=True):
        return outcome_of(entry)
    first = [x for x in question.fit_at if float(x) not in known]
    if not mine("run_started", round=0) and question.cost(first) > question.max_runs:
        return finish(0, OPEN, "max_runs does not cover one measurement of fit_at")

    # 1. Measure and scan.
    log(f"measuring {len(first)} settings" + (f" beside {len(known)} known" if known else ""))
    fitted: list[str] = []
    fit_rows: list[Observation] = []
    if first:
        try:
            _, fit_entry, fit_rows = measured(0, "fit", first)
        except Pending as pending:
            return awaiting(pending)
        fitted = [fit_entry["hash"]]
    from research_loop.analysis import choose_space
    from research_loop.experiment import observe

    fit_rows = [*fit_rows, *(observe(x, [{"y": y}]) for x, y in known.items())]
    space = choose_space(question, fit_rows)
    exact = all((o.within or 0.0) == 0 and not o.se for o in fit_rows if o.complete)
    if exact and question.space == "auto":
        space = scale_for({o.x: o.y for o in fit_rows if o.complete},
                          max_multiplier=max_multiplier, agree=agree)  # fmt: skip
    values = readings(fit_rows, space)
    pool = [float(x) for x in question.heldout_pool if float(x) not in {*targets, *known}]

    # 2. Choose what to hold out.
    plans = mine("plan", round=1)
    if not plans:
        scanned = scan(values, space, max_multiplier=max_multiplier, agree=agree)
        wanted = candidates(scanned)
        labels = plan(wanted, values, pool, tests, afford=lambda chosen: (
            question.cost(chosen) <= question.max_runs - spent()))  # fmt: skip
        plans = [record("plan", {
            "round": 1, "space": space, "chosen": labels, "agree": agree,
            "scanned": [r.to_json() for r in scanned],
            "candidates": [r.multiplier for r in wanted],
        })]  # fmt: skip
    body = plans[0]["body"]
    scanned = [Relation.from_json(r) for r in body["scanned"]]
    wanted = [r for r in scanned if r.multiplier in body["candidates"]]
    labels = [float(x) for x in body["chosen"]]
    fits = {"fit_observations": fitted, "plan": plans[0]["hash"]}
    unreached = [{"target": t, "status": "out of reach", "by": None} for t in targets]
    if not wanted:
        tried = ", ".join(f"{r.multiplier}: {r.agreed} of {r.pairs}" for r in scanned)
        note = (
            "no multiplier ties even half of its measured pairs together"
            + (f" (pairs that agree, by multiplier: {tried})" if tried else "")
            + "; looked for "
            + ("y(kx) = a y(x)^b" if space == "log" else "y(kx) = a y(x) + b")
        )
        return finish(1, NONE, note, space=space, cites=fits, targets=unreached)
    if not labels:
        note = "no setting of the pool would test the candidates"
        return finish(1, OPEN, note, space=space, cites=fits, targets=unreached)

    # 3. Predict, then measure.
    if not mine("run_started", round=1, role="heldout"):
        written = {e["body"]["multiplier"] for e in mine("prediction", round=1)}
        for r in wanted:
            if r.multiplier not in written:
                predict(1, predictions(r, values, labels), plan=plans[0]["hash"], space=space,
                        law=r.formula(), multiplier=r.multiplier, relation=r.to_json())  # fmt: skip
    registered = mine("prediction", round=1)
    log(f"testing multipliers {[r.multiplier for r in wanted]} at {labels}")
    try:
        run, held_entry, held_rows = measured(1, "heldout", labels)
    except Pending as pending:
        return awaiting(pending)
    new = readings(held_rows, space)

    # 4. Judge.
    judged = [
        judge(Relation.from_json(e["body"]["relation"]), _recorded(e["body"]), new,
              alpha=question.alpha / len(registered), agree=agree)
        for e in registered
    ]  # fmt: skip
    good = {t["multiplier"] for t in judged if t["status"] == "holds"}
    base = generators([r for r in wanted if r.multiplier in good])
    values.update(new)
    cites = {
        **fits, "predictions": [e["hash"] for e in registered], "run_started": run["hash"],
        "heldout_observations": held_entry["hash"],
    }  # fmt: skip
    if not base:
        undecided = any(t["status"] in ("undecided", "untested") for t in judged)
        note = "; ".join(
            f"{t['formula']}: {t['agreed']} of {t['tested']} held-out predictions agreed "
            f"({t['note']})" for t in judged
        )  # fmt: skip
        return finish(1, OPEN if undecided else NONE, note, tests=judged, space=space,
                      cites=cites, targets=unreached)  # fmt: skip
    note = "; ".join(
        _told(r, next(t for t in judged if t["multiplier"] == r.multiplier)) for r in base
    )
    held = dict(relations=[r.to_json() for r in base], tests=judged, space=space)
    if not targets:
        return finish(1, HOLD, note, cites=cites, **held)
    if not mine("verdict", round=1):
        finish(1, HOLD, note, cites=cites, final=False, **held)

    # The targets: say what would settle each, measure that, and predict.
    classes = Classes(tuple(base), tuple(sorted({x for r in base for x in r.exceptions})))
    advice = [settle(classes, t, values, pool) for t in targets]
    to_measure = [a for a in advice if a["status"] == "measure"]
    if to_measure:
        plans = mine("plan", round=2) or [record("plan", {
            "round": 2, "space": space, "chosen": sorted({a["by"] for a in to_measure}),
            "advice": advice, "fewest": classes.count([a["target"] for a in to_measure], values),
        })]  # fmt: skip
        need = [float(x) for x in plans[0]["body"]["chosen"]]
        log(f"measuring {need} for the targets")
        try:
            _, _, advised = measured(2, "advised", need)
        except Pending as pending:
            return awaiting(pending)
        values.update(readings(advised, space))
    settled, told = [], {}
    for a in advice:
        done = a if a["status"] == "settled" else {}
        if a["status"] == "measure" and a["by"] in values:
            done = settle(classes, a["target"], {a["by"]: values[a["by"]]}, [])
        z = Reading(done["centre"], done["se"]) if done else None
        if z is not None:
            told[a["target"]] = z
        settled.append({**a, "centre": z and z.value, "se": z and z.se, **_on_y(z, space)})
    if not check or not told:
        note += "" if told else "; no target is within reach"
        return finish(2, HOLD, note, cites={"fit_observations": fits["fit_observations"]},
                      targets=settled, **held)  # fmt: skip
    if not mine("run_started", round=3, role="heldout"):
        predict(3, told, law=" and ".join(r.formula() for r in base), space=space)
    log(f"measuring the {len(told)} targets that were predicted")
    try:
        run, last, last_rows = measured(3, "heldout", list(told))
    except Pending as pending:
        return awaiting(pending)
    truth = readings(last_rows, space)
    for a in settled:
        if a["target"] in told and a["target"] in truth:
            z = truth[a["target"]]
            a["measured"] = _y(z.value, space)
            a["right"] = agrees(told[a["target"]], z, space, agree)
    seen = [a["right"] for a in settled if "right" in a]
    note += f"; {sum(seen)} of the {len(seen)} targets predicted and measured came out as predicted"
    return finish(3, HOLD, note, targets=settled, cites={
        "fit_observations": fits["fit_observations"], "run_started": run["hash"],
        "predictions": [e["hash"] for e in mine("prediction", round=3)],
        "heldout_observations": last["hash"],
    }, **held)  # fmt: skip


def _recorded(body: dict) -> dict[float, Reading]:
    """A prediction entry's predictions, by setting."""
    rows = zip(body["labels"], body["centre"], body["se"], strict=True)
    return {float(x): Reading(float(z), float(se)) for x, z, se in rows if z is not None}


def _y(z: float, space: str) -> float:
    return math.exp(z) if space == "log" else z


def _on_y(z: Reading | None, space: str) -> dict:
    """A prediction on y's own scale, with a 95% band when there is noise."""
    if z is None:
        return {"predicted": None}
    out = {"predicted": _y(z.value, space)}
    if z.se > 0:
        out |= {"low": _y(z.value - 1.96 * z.se, space), "high": _y(z.value + 1.96 * z.se, space)}
    return out


def _told(relation: Relation, test: dict) -> str:
    text = (
        f"{relation.formula()} held at {test['agreed']} of {test['tested']} settings held out"
        f"{f' (up to {test["up_to"]:.12g})' if test.get('up_to') else ''}, so it fails at no more "
        f"than {test['may_fail']:.0%} of settings like them (95%)"
    )
    if relation.exceptions:
        at = ", ".join(xkey(x).removesuffix(".0") for x in relation.exceptions)
        text += f"; it is known to fail in the classes of {at}"
    return text
