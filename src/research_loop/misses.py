"""When no law fits: how the best of them misses, and what that suggests asking next.

`how_they_miss` names a pattern, and says no more than the runs show:

    classes       the misses go with what is left when x, counted in the steps that it can be set
                  in, is divided by a small whole number (odd and even, for 2); and they do so along
                  a row of settings one after another, where there is one
    one setting   a law fits everything else
    some settings a law fits everything but a few, which miss the same way and have no remainder
                  in common
    end           a law fits up to some setting (or from one), and y leaves it beyond
    two parts     one law fits up to some setting, and another from the next on
    smooth        settings next to each other miss the same way: a bend that no curve here has
    fast          they do not, but right beside the setting that misses most y misses the same way:
                  y changes with x faster than settings this far apart can show
    step          right beside it y misses the same way on one side, and not on the other
    jumpy         right beside it y is back where it was: it jumps within a step of x, or
                  something besides the size of x matters
    unclear       neighbours do not miss together, and nobody looked right beside one

`follow_ups` turns an answer into questions that the loop can ask by itself: for an outcome that
repeats exactly, and that no law gives exactly, which setting tells about which other (`lab
relate`); each class on its own; the part of the range where a law fits, or each of two parts; for
an exact outcome again, y at every setting there is, when that can be paid for; and after a warm-up,
the same question on runs made from then on.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
from kepler import predict_covariance, rank
from kepler.fitting import _on_link
from scipy import stats

from research_loop.menu import MOST, number
from research_loop.picture import Picture
from research_loop.question import Question, QuestionError, on_grid

STANDS_OUT = 2.5  # standard errors from the best law at which a miss is told
FITS = 0.05  # a law fits "everything else" when its lack of fit there is no worse than this
ALIKE = 0.25  # neighbours miss together when this share of the misses' squares says so
SHUFFLES = 4000
OF_A_KIND = 0.8  # of a class's settings have to miss alike for the class to be what matters
MOST_CLASSES = 12  # x modulo m is looked at for m up to this
A_CLASS = 30  # runs that must be left for each class, for each to be asked on its own
IN_A_ROW = 12  # settings one right after another that tell classes from a bend; 4 to each class
BACK = 3.0  # standard errors between a miss and those right beside it for y to be back there


def _screen(picture: Picture, sets: Sequence[Sequence[float]]) -> list[list[tuple[float, str]]]:
    """For each set of settings: how well each law would fit the others, best first, as (the
    chance of misses as bad, law). Worked out from the fits to everything: for a law linear in its
    constants, leaving settings out takes u' (1 - H)^-1 u off its sum of squares, with u their
    misses and H their block of the hat matrix. A guide to what is worth fitting again."""
    n = len(picture.rows)
    s = picture.scatter
    dof = 1.0 if s is None else max(float(np.sum(s.nu)), 1.0)
    root = np.ones(n) if s is None else 1 / np.sqrt(s.per)
    out: list[list[tuple[float, str]]] = [[] for _ in sets]
    for e in picture.eligible:
        k = e.n_constants
        _, centre, span = _on_link(e.fit, [np.array(picture.xs, dtype=float)])
        if not (np.all(np.isfinite(centre)) and np.all(np.isfinite(span))):
            continue
        span = span * root[:, None]
        size = np.max(np.abs(span), axis=0)
        span = span / np.where(size > 0, size, 1.0)
        hat = span @ np.linalg.pinv(span)
        u = (picture.seen - centre) * root
        for i, left_out in enumerate(sets):
            at = [j for j, x in enumerate(picture.xs) if x in left_out]
            df = n - len(at) - k
            if df < 1:
                continue
            block = np.eye(len(at)) - hat[np.ix_(at, at)]
            rest = float(u @ u - u[at] @ np.linalg.pinv(block) @ u[at])
            if s is None:
                out[i].append((-math.log(max(rest, 1e-300) / df), e.name))
            else:
                out[i].append((float(stats.f.sf(max(rest, 0.0) / df, df, dof)), e.name))
    return [sorted(found, reverse=True) for found in out]


def without(picture: Picture, sets: Sequence[Sequence[float]]) -> list[tuple | None]:
    """For each set of settings: (a law, how well it fits everything else, its fit), when one
    does; None when none does or too little is left."""
    told = _screen(picture, sets)
    return [_without(picture, some, one) for some, one in zip(sets, told, strict=True)]


def _without(
    picture: Picture, left_out: Sequence[float], told: list[tuple[float, str]]
) -> tuple | None:  # fmt: skip
    """`without` for one set of settings, by what `_screen` told of it."""
    keep = np.array([x not in left_out for x in picture.xs])
    names = _promising(picture, told)
    if np.sum(keep) < 6 or not names:
        return None
    ranked = rank(picture.fitted(names, keep)).entries
    fitting = [(e, p) for e in ranked if e.eligible
               and (p := _fits(picture, e.fit, keep)) is not None]  # fmt: skip
    if not fitting:
        return None
    best, p = min(fitting, key=lambda f: (f[0].n_constants, f[0].bic))  # the simplest that does
    return best.name, p, best.fit


def _promising(picture: Picture, told: list[tuple[float, str]]) -> list[str]:
    """The laws worth fitting again: for each number of constants, the two that should do best."""
    many = {e.name: e.n_constants for e in picture.eligible}
    out: dict[int, list[str]] = {}
    for p, name in told:
        if picture.scatter is None or p > FITS / 10:
            out.setdefault(many[name], []).append(name)
    return [name for names in out.values() for name in names[:2]]


def _fits(picture: Picture, fit, keep: np.ndarray) -> float | None:
    """How well a law fits some of the settings, when it does: the chance of misses as bad, or for
    an exact outcome one less its largest miss."""
    if picture.scatter is None:
        if not picture.exact:
            return None
        xs = [x for x, k in zip(picture.xs, keep, strict=True) if k]
        told = np.asarray(predict_covariance(fit, xs)[0], dtype=float)
        seen = picture.seen[keep]
        size = 1.0 if picture.space == "log" else np.maximum(np.abs(seen), 0.1 * picture.largest)
        worst = float(np.max(np.abs((told - seen) / size)))
        return 1.0 - worst if worst <= picture.tolerance else None
    asked = picture.scatter.only(keep).asks(fit)
    return asked[0] if asked and asked[0] >= FITS else None


def odd_one(
    picture: Picture, looked: Sequence[float] = ()
) -> tuple[float, str, float, float] | None:  # fmt: skip
    """(the one setting without which a law fits everything else; that law; how far y lies from it
    there, as a share of it; how much of that the settings on either side miss by as well, 0 when
    they do not, 1 when by as much). Each setting but the first and the last is left out in turn,
    since the odd one can pull a fit to itself and make the others miss. One that was measured
    again before (`looked`) comes first; then the one without which the best fit is best."""
    inner = picture.xs[1:-1]
    found = [
        (x not in looked, -told[1], x, told[0], told[2])
        for x, told in zip(inner, without(picture, [[x] for x in inner]), strict=True) if told
    ]  # fmt: skip
    if not found:
        return None
    _, _, x, law, fit = min(found, key=lambda f: f[:4])
    misses, i = picture._share(-picture._off(fit)), picture.xs.index(x)
    off = float(misses[i])
    return x, law, off, float(misses[i - 1] + misses[i + 1]) / 2 / off if off else 0.0


def one_end(picture: Picture) -> tuple[list[float], str] | None:
    """(the settings at one end without which a law fits the rest, that law): at most a quarter of
    them, and as few as will do, where each setting left out counts as much as a constant more."""
    xs = picture.xs
    many = range(1, max(1, len(xs) // 4) + 1)
    sets = [end for k in many for end in (xs[-k:], xs[:k])]
    found = [
        (len(end) + told[2].n_constants, -told[1], end, told[0])
        for end, told in zip(sets, without(picture, sets), strict=True) if told
    ]  # fmt: skip
    return min(found)[2:] if found else None


def _counted(picture: Picture, misses: Sequence[tuple[float, float]]) -> list[tuple[int, float]]:
    """The misses with each setting counted in steps; none where they do not come in steps."""
    told = [(picture.menu.number(x), z) for x, z in misses]
    return [] if any(n is None for n, _ in told) else told


def classes(misses: Sequence[tuple[int, float]]) -> tuple[int, float] | None:
    """(m, p) when the misses at settings counted in whole steps n go with n modulo m, for m from 2
    to `MOST_CLASSES` (7 for days of the week, 12 for months or hours): how much of their spread
    lies between the classes, against the same misses dealt out to the settings at random, with the
    level shared out over the m tried. Each of two classes at least has to have three settings.
    The smallest m that shows it is the one told: what 2 explains, 4 and 6 explain as well."""
    if len(misses) < 8:
        return None
    n = np.array([v for v, _ in misses], dtype=int)
    z = np.array([v for _, v in misses])
    most = 2 * float(np.median(np.abs(z)))  # so that one far setting does not drown the others
    z = np.clip(z, -most, most) if most > 0 else z
    z = z - np.mean(z)
    dealt = np.random.default_rng([len(z), 7]).permuted(np.tile(z, (SHUFFLES, 1)), axis=1)
    for m in range(2, MOST_CLASSES + 1):
        members = [i for r in range(m) if len(i := np.flatnonzero(n % m == r))]
        if sum(len(i) >= 3 for i in members) < 2:
            continue
        between = sum(float(np.sum(z[i])) ** 2 / len(i) for i in members)
        by_luck = sum(np.sum(dealt[:, i], axis=1) ** 2 / len(i) for i in members)
        p = (1 + int(np.sum(by_luck >= between * (1 - 1e-12)))) / (SHUFFLES + 1)
        p = min(1.0, (MOST_CLASSES - 1) * p)
        if p < 0.01:
            return m, p
    return None


def _worst_class(misses: Sequence[tuple[int, float]], m: int) -> tuple[int, bool]:
    """(the remainder whose settings miss most, whether nearly all of them miss alike). Costs that
    jump at 8, 16, 32 and 64 go with x modulo 8 until somebody looks at 24 and 40."""
    of: dict[int, list[float]] = {}
    for n, z in misses:
        of.setdefault(n % m, []).append(z)
    many = {r: zs for r, zs in of.items() if len(zs) >= 2} or of
    worst = max(many, key=lambda r: abs(float(np.mean(many[r]))))
    middle = float(np.median(many[worst]))
    alike = np.mean([z / middle >= 1 / 3 for z in many[worst]]) if middle else 0.0
    return worst, bool(alike >= OF_A_KIND)


def two_parts(picture: Picture) -> tuple[int, str, str] | None:
    """(how many settings the lower part has, the law that fits it, the one that fits the rest),
    with six settings or more on either side. Of several places where it could be cut, the one
    that takes the fewest constants, and then the one where both fit best."""
    xs, found = picture.xs, []
    cuts = range(6, len(xs) - 5)
    told = _screen(picture, [end for k in cuts for end in (xs[k:], xs[:k])])
    for k, one, other in zip(cuts, told[::2], told[1::2], strict=True):
        if not _promising(picture, other):  # (no need to fit the one part when the other has none)
            continue
        low = _without(picture, xs[k:], one)
        high = low and _without(picture, xs[:k], other)
        if high:
            many = low[2].n_constants + high[2].n_constants
            found.append((many, -min(low[1], high[1]), k, low[0], high[0]))
    return min(found)[2:] if found else None


def _each_follows(picture: Picture, m: int) -> bool:
    """Whether each class of settings, their steps counted modulo m, with six or more in it,
    follows a law of its own."""
    others = [[x for x in picture.xs if picture.menu.number(x) % m != r] for r in range(m)]
    return all(told is not None for told in without(picture, others))


def _a_few(picture: Picture, misses: Sequence[tuple[float, float]]) -> tuple | None:
    """(some settings that all miss the same way, a law that fits everything else, how far y lies
    from it there): from two of them to a third of all. The settings that miss the best law pull it
    to themselves and make others seem to miss, so they are looked for again beside the law that
    fits without them."""
    least = 1.0 if picture.exact else STANDS_OUT
    size = picture._errors(picture.eligible[0].fit) if not picture.exact else None
    for sign in (1, -1):
        some = [x for x, z in misses if sign * z >= least]
        for _ in range(4):
            if not 2 <= len(some) <= len(misses) / 3:
                break
            (told,) = without(picture, [some])
            if not told:
                break
            off = -picture._off(told[2])
            share = picture._share(off)
            far = np.abs(share) > picture.tolerance if picture.exact else off * sign / size >= least
            again = [x for x, f in zip(picture.xs, far, strict=True) if f and x in some]
            if again == some:
                there = [float(v) for x, v in zip(picture.xs, share, strict=True) if x in some]
                return (some, told[0], there) if all(sign * v > 0 for v in there) else None
            some = again
    return None


def _odd_and_even(picture: Picture) -> tuple[int, float] | None:
    """The same for odd against even alone, with each miss weighted by how well it was measured:
    an effect that fades as x grows shows here sooner than among ranks. The misses of the odd
    settings have to differ from those of the even ones by more than the runs' scatter allows, and
    by more than the same misses dealt out to the settings at random mostly do."""
    fit = picture.eligible[0].fit
    told = picture.scatter.asks(fit) if picture.scatter else []
    if len(told) < 3 or told[2] > 0.002:
        return None
    off, weight = picture._off(fit), 1 / picture.scatter.per
    odd = picture.scatter.odd() == 1
    dealt = np.random.default_rng([len(odd), 13]).permuted(np.tile(odd, (SHUFFLES, 1)), axis=1)

    def apart(kinds: np.ndarray) -> np.ndarray:
        one, two = kinds @ weight, ~kinds @ weight
        return np.abs(kinds @ (weight * off) / one - ~kinds @ (weight * off) / two)

    # (many a deal of few settings is the split that was seen, or its like)
    p = (1 + int(np.sum(apart(dealt) >= apart(odd[None, :])[0] * (1 - 1e-9)))) / (SHUFFLES + 1)
    return (2, p) if p < 0.02 else None


def _in_a_row(picture: Picture, m: int) -> float | None:
    """How often chance would have the misses go with n modulo m as much as they do where settings
    were measured one right after another. There the class changes from each to the next while x is
    all but the same; across the range, misses that bend slowly may go with odd and even by which
    settings of either kind happened to be measured. In every such row a parabola is taken out of
    the misses, and what is left is dealt out to its settings at random. None without a row that is
    long enough."""
    counted = [picture.menu.number(x) for x in picture.xs]
    if any(n is None for n in counted):
        return None
    n, off = np.array(counted, dtype=int), picture._off(picture.eligible[0].fit)
    weight = 1 / picture.scatter.per if picture.scatter else np.ones(len(n))
    rows = np.split(np.arange(len(n)), np.flatnonzero(np.diff(n) != 1) + 1)
    rows = [row for row in rows if len(row) >= max(IN_A_ROW, 4 * m)]
    if not rows:
        return None
    seen, by_luck, rng = 0.0, np.zeros(SHUFFLES), np.random.default_rng([len(n), m, 17])
    for row in rows:
        kind, w, root = n[row] % m, weight[row], np.sqrt(weight[row])
        bend = np.vander(np.linspace(-1, 1, len(row)), 3)
        course = np.linalg.lstsq(bend * root[:, None], off[row] * root, rcond=None)[0]
        left = w * (off[row] - bend @ course)
        dealt = rng.permuted(np.tile(kind, (SHUFFLES, 1)), axis=1)
        seen += float(_between(kind, left, w, m))
        by_luck = by_luck + _between(dealt, left, w, m)
    return (1 + int(np.sum(by_luck >= seen * (1 - 1e-9)))) / (SHUFFLES + 1)


def _between(kinds: np.ndarray, left: np.ndarray, weight: np.ndarray, m: int) -> np.ndarray:
    """How much of the squares of some misses lies between the classes (`kinds`, one row for each
    way to deal them). `left`: the misses, each by its weight."""
    return sum((of @ left) ** 2 / (of @ weight) for of in (kinds == r for r in range(m)))


def beside(
    picture: Picture, x: float, near: Sequence[float]
) -> tuple[str, list[float], list[float]] | None:  # fmt: skip
    """What y does at the settings right beside one that misses, x: ("fast" when they miss as it
    does, "jumpy" when they do not, "step" when one of them does and the other does not; those that
    do, by half as much or more; those that do not). The setting looked at is the one of all that
    seems to miss most, and chance has mostly a part in that, so to say that y is back takes `BACK`
    standard errors, with an error of every visit's own counted in as soon as one shows. None when
    the runs do not tell, when none of them was measured, or when x does not miss."""
    fit, scatter = picture.eligible[0].fit, picture.scatter and picture.scatter.looser()
    told = dict(zip(picture.xs, -picture._off(fit), strict=True))
    there = [v for v in near if v in told]
    if x not in told or not there or told[x] == 0:
        return None
    part = {v: float(told[v] / told[x]) for v in there}
    alike, others = [v for v in there if part[v] >= 0.5], [v for v in there if part[v] < 0.5]
    if others:
        error = np.sqrt(scatter.per) if scatter else picture._errors(fit)
        error = dict(zip(picture.xs, 0.0 * error if picture.exact else error, strict=True))
        both = np.hypot(error[x], np.linalg.norm([error[v] for v in others]) / len(others))
        if abs(told[x]) * (1 - np.mean([part[v] for v in others])) >= BACK * both:
            return "step" if alike else "jumpy", alike, others
    return ("fast", alike, others) if np.mean(list(part.values())) >= 0.5 else None


class Pattern:
    """How the best law or curve misses (module docstring), worked out as far as it is asked for:
    whether a law fits a part of the settings takes hundreds of fits to say. `near(x, off)`: the
    settings right beside x that were measured well enough to show a miss of `off`, a share of
    y."""

    def __init__(
        self, picture: Picture,
        near: Callable[[float, float], list[float]] = lambda x, off: [],
    ) -> None:  # fmt: skip
        self.picture, self.near = picture, near
        self.best = picture.eligible[0].name
        self.misses = picture.misses()
        z = np.array([v for _, v in self.misses])
        self.size = {x: m for x, m, _ in picture.direct(picture.eligible[0]) or []}
        least = 1.0 if picture.exact else STANDS_OUT
        out_far = sorted(self.misses, key=lambda t: -abs(t[1]))
        far = [x for x, v in out_far if abs(v) >= least]
        self.worst = sorted(far[:6])
        self.alike = (
            float(np.sum(z[1:] * z[:-1]) / np.sum(z**2)) if len(z) > 2 and np.any(z) else 0.0
        )
        self.at = max(far or picture.xs, key=lambda x: abs(self.size.get(x, 0.0)))
        self.nearest = f"{self.best} comes nearest"
        if self.size:
            most = _percent(self.size[self.at])
            self.nearest += f" and misses by up to {most} (at {self.at:.12g})"

    @property
    def largest(self) -> tuple[float, float | None]:
        """(the setting that misses most of those that stand out, by how much)"""
        return self.at, self.size.get(self.at)

    @cached_property
    def end(self) -> tuple[list[float], str] | None:
        return one_end(self.picture)

    @cached_property
    def classes(self) -> dict | None:
        """What is told when each class of settings needs a law of its own. A law for each class
        accounts for every setting, and one that ends somewhere does not."""
        picture, counted = self.picture, _counted(self.picture, self.misses)
        split = classes(counted)
        if split is not None and split[0] > 2 and not _worst_class(counted, split[0])[1]:
            split = None
        split = split or _odd_and_even(picture)
        row = _in_a_row(picture, split[0] if split is not None else 2)
        if split is not None and row is not None and row > 0.01:
            split = None  # neighbours of either class miss alike: it is the bend that y has
        elif split is None and row is not None and row < 0.002:
            split = 2, row  # across the range the bend hides it
        if split is None or not (
            split[1] < 0.001 or self.end is None or _each_follows(picture, split[0])):  # fmt: skip
            return None
        m, p = split
        worst, by = _worst_class(counted, m)[0], m * picture.menu.one
        which = f"what is left when x is divided by {by:.12g}"
        if by == 2:
            which = "whether x is odd or even"
        return {"kind": "classes", "modulus": m, "p": p, "class": worst, "row": row, "note": (
            f"{self.nearest}, and its misses go with {which} (p = {p:.1g}): each of those classes "
            "of settings needs a law of its own"
        )}  # fmt: skip

    @cached_property
    def part(self) -> dict | None:
        """What is told when one law fits all but a few settings, or a part of the range."""
        picture, end = self.picture, self.end
        alone = odd_one(picture)
        if alone is not None and alone[3] < 1 / 3:
            x, law, off, _ = alone
            return {"kind": "one setting", "at": x, "law": law, "off": off, "note": (
                f"without the setting {x:.12g} {law} fits everything else, and there y lies "
                f"{_percent(off)} {'above' if off > 0 else 'below'} it: that setting is special, "
                "or something went wrong there"
            )}  # fmt: skip
        few = _a_few(picture, self.misses) if end is None else None
        if few is not None:
            some, law, far = few
            named = ", ".join(f"{x:.12g}" for x in some[:-1]) + f" and {some[-1]:.12g}"
            return {"kind": "some settings", "law": law, "left_out": some, "off": far, "note": (
                f"without the settings {named} {law} fits everything else, and there y lies "
                f"{_percent(min(map(abs, far)))} to {_percent(max(map(abs, far)))} "
                f"{'above' if far[0] > 0 else 'below'} it: what do these have in common?"
            )}  # fmt: skip
        if end is not None:
            left, law = end
            high = left[-1] == picture.xs[-1]
            kept = [x for x in picture.xs if x not in left]
            where = f"up to {kept[-1]:.12g}" if high else f"from {kept[0]:.12g}"
            return {"kind": "end", "law": law, "left_out": left, "kept": [kept[0], kept[-1]],
                    "note": f"{law} fits {where}, and y leaves it "
                            f"{'beyond' if high else 'below'}"}  # fmt: skip
        parts = two_parts(picture)
        if parts is None:
            return None
        k, law, other = parts
        xs = picture.xs
        return {
            "kind": "two parts", "law": law, "other_law": other, "kept": [xs[0], xs[k - 1]],
            "beyond": [xs[k], xs[-1]], "note": (
                f"{law} fits up to {xs[k - 1]:.12g}, and {other} from {xs[k]:.12g} on"
        )}  # fmt: skip

    @cached_property
    def otherwise(self) -> dict:
        """What is told when no law fits any part: whether settings next to each other miss alike,
        and those right beside the one that misses most."""
        if self.alike > ALIKE:
            return {"kind": "smooth", "note": (
                f"{self.nearest}, and settings next to each other miss the same way: y bends in a "
                "way that no curve here does"
            )}  # fmt: skip
        at = self.at
        close_by = self.near(at, self.size.get(at) or 0.0)
        kind, alike, others = beside(self.picture, at, close_by) or (None, [], [])
        named = lambda xs: " and ".join(f"{v:.12g}" for v in xs)  # noqa: E731
        if kind == "fast":
            return {"kind": kind, "near": [at, *close_by], "note": (
                f"{self.nearest}. Right beside {at:.12g} y misses in the same way, while settings "
                "further off do not: y changes with x faster than settings this far apart can show"
            )}  # fmt: skip
        if kind == "step":
            return {"kind": kind, "near": [at, *close_by], "note": (
                f"{self.nearest}. Right beside it y misses in the same way at {named(alike)}, and "
                f"does not at {named(others)}: y goes a long way in that one step of x"
            )}  # fmt: skip
        if kind == "jumpy":
            return {"kind": kind, "near": [at, *close_by], "note": (
                f"{self.nearest}, and right beside it (at {named(close_by)}) y is back: it jumps "
                "within a step of x there, or something besides how large x is makes a difference"
            )}  # fmt: skip
        return {"kind": "unclear", "note": (
            f"{self.nearest}, and settings next to each other do not miss together: either y "
            "changes with x faster than these settings can show, or something besides how large x "
            "is makes a difference"
        )}  # fmt: skip

    def is_(self, kind: str) -> bool:
        """Whether the pattern is "classes", or one of those told when no law fits any part, with
        no more fits than it takes to say so."""
        if kind == "classes" or self.classes is not None:
            return kind == "classes" and self.classes is not None
        return self.otherwise["kind"] == kind and self.part is None

    @cached_property
    def told(self) -> dict:
        """The pattern, and what to say of it."""
        return {
            "best": self.best, "points": [[x, v] for x, v in self.misses], "worst": self.worst,
            "neighbours": self.alike, "largest": list(self.largest),
            **(self.classes or self.part or self.otherwise),
        }  # fmt: skip


def how_they_miss(
    picture: Picture, near: Callable[[float, float], list[float]] = lambda x, off: []
) -> dict:
    """The pattern in which the best law or curve misses (`Pattern`), and what to say of it."""
    return Pattern(picture, near).told


def _percent(miss: float) -> str:
    return f"{abs(miss):.1%}" if abs(miss) < 0.095 else f"{abs(miss):.0%}"


# ---- the questions an answer raises --------------------------------------------------------------


@dataclass(frozen=True)
class FollowUp:
    """A question that an answer raises: `kind` is the command that asks it, "go" or "relate";
    `law` the one that seemed to fit, when the question is about that."""

    kind: str
    question: Question
    why: str
    law: str | None = None


def follow_ups(question: Question, body: dict, left: float) -> list[FollowUp]:
    """What to ask next when a question is not settled (`body`: its final verdict's), with `left`
    runs still to spend. What suggested a question was the runs already made, so it can only
    settle on runs still to come, which is how `go` settles anything. Where y is known with no law
    that fits (`research_loop.joined`), whether one fits a part of the range is still a question."""
    low, high = body.get("from"), body.get("to")
    settled = body["verdict"] not in ("none fits", "inconclusive") and not body.get("lines")
    if settled or low is None or question.kind == "table" or question.extra.get("every"):
        return []
    drift = body.get("drift") or {}
    if drift.get("matters"):
        if not drift["settles"] or question.kind == "manual" or question.extra.get("settled"):
            return []
        asked = replace(
            question, id=f"{question.id}.settled", extra={**question.extra, "settled": True},
            title=f"{question.heading()} (after the warm-up)",
        )  # fmt: skip
        return [FollowUp("go", asked, "the change over time looks like a warm-up: the same "
                                      "question, on runs made from now on")]  # fmt: skip
    misses = body.get("misses") or {"kind": None}
    left, kind, out = min(left, 1e6), misses["kind"], []  # 1e6: only minutes were set
    one = question.step
    in_steps = one is not None and number(low, one) is not None
    exact = bool(body.get("exact")) and in_steps
    if exact:  # which setting tells about which other comes first, since it takes few runs
        out.append(_ties(question, low, high, left))
    if kind == "classes" and in_steps and left >= A_CLASS * misses["modulus"]:
        m, first = misses["modulus"], number(low, one)
        for r in range(m):
            named = {0: "even", 1: "odd"}[r] if m == 2 else f"{r}-mod-{m}"
            which, by = f"those that leave {r * one:.12g} when divided by {m * one:.12g}", "steps"
            if one == 1:
                which, by = f"{named.replace('-', ' ')} settings", question.x
            out.append(_narrowed(
                question, named, (on_grid(low, (r - first) % m, one), high, m * one),
                which, f"the misses go with {by} modulo {m}",
            ))  # fmt: skip
    elif kind in ("end", "two parts") and question.range is not None:
        parts = [("part", misses["kept"], misses["law"])]
        if kind == "two parts":
            parts = [("low", *parts[0][1:]), ("high", misses["beyond"], misses["other_law"])]
        for name, (first, last), law in parts:
            out.append(_narrowed(
                question, name, (first, last, question.step or 0.0),
                f"{question.x} from {first:.12g} to {last:.12g}",
                f"{law} fits this part of the range", law,
            ))  # fmt: skip
    if exact:
        there, seen = round((high - low) / one) + 1, len(body.get("measured") or [])
        if there <= MOST and 0 < there - seen <= left:
            asked = replace(
                question, id=f"{question.id}.every", extra={**question.extra, "every": True},
                title=f"{question.heading()} (every setting)",
                range=(low, high, question.step or 0.0),
                confirm_at=(),
            )  # fmt: skip
            out.append(FollowUp("go", asked, (
                "it repeats exactly, and what is left pays for a run at every setting there is"
            )))  # fmt: skip
    return [f for f in out if f is not None]


def _ties(question: Question, low: float, high: float, left: float) -> FollowUp | None:
    """Which setting tells about which other: the first settings of the range, and on them what is
    tied to what at the ones that follow."""
    one = question.step
    first, last = number(low, one), round(high / one)
    many = int(min(46, left // 3, (last - first) // 2))
    if first < 1 or many < 12:
        return None
    more = int(min(82, left // 2, last - (first + many - 1)))
    if more < 8:
        return None
    fit = [on_grid(0.0, first + i, one) for i in range(many)]
    pool = [on_grid(0.0, first + many + i, one) for i in range(more)]
    asked = replace(
        question, id=f"{question.id}.relations", fit_at=tuple(fit), heldout_pool=tuple(pool),
        confirm_at=(), range=None, repeats=1, max_runs=float(left),
    )  # fmt: skip
    return FollowUp("relate", asked, "it repeats exactly, and no law here gives it exactly")


def _narrowed(
    question: Question, name: str, span: tuple, which: str, why: str, law: str | None = None
) -> FollowUp | None:  # fmt: skip
    """The question asked of the settings in `span` only (lowest, highest and a step, if any);
    None when they are too few to ask anything of. What was expected was expected of the whole."""
    spec = {k: v for k, v in question.to_dict().items()
            if k not in ("fit_at", "heldout_pool", "confirm_at", "expect")}  # fmt: skip
    title = f"{question.heading()} ({which})"
    try:
        asked = Question.from_dict(
            {**spec, "id": f"{question.id}.{name}", "title": title, "range": list(span)}
        )
    except QuestionError:
        return None
    settings = (asked.top() - asked.range[0]) / asked.step if asked.step else math.inf
    return FollowUp("go", asked, why, law) if settings >= 6 else None
