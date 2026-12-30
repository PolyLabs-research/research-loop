"""What the runs made so far say, and which further runs would say more.

`Picture` is the analysis `lab go` makes after every round: each law on the question's list and
each stand-in curve (`research_loop.curves`) fitted to everything measured; which of them still
stand; how well y is known over the range whichever of those is right; and what keeps the leading
law from being named. `Picture.route` then plans the runs that would settle it.

**Standing.** A law stands when it fits everything measured, at 1%, and is within `decisive_bic`
points of the best that does. Whether it fits is asked in up to three ways, with the level shared
between them: all the misses together, against the runs' own scatter; the largest sum of misses
over one to five neighbouring settings, which sees a hump that the first spreads too thin to notice;
and, where the settings are whole numbers, whether the odd ones miss otherwise than the even ones,
the commonest way for a law of size alone to be wrong. How runs scatter, how laws are fitted with
that, and how these three are asked is in `research_loop.scatter`.

**Outcomes that repeat exactly** have no scatter to hide behind. When at least three settings were
measured twice or more and gave the same every time, a law is judged by the largest share of y by
which it misses a measured setting: it stands when that is inside the tolerance, and it is right
only when it is nothing (`right`). At a setting that was not measured such a law can miss by more:
`width` allows for half as much again.

**How well y is known.** Each standing law has a band that holds over the whole range at once with
95% confidence (Scheffe's: the reach is sqrt(k F) for k constants). The envelope of those bands is
what can be said of y without choosing a law, and `width` is the furthest that it goes from the
leading law's curve, which is the one given as y, as a share of it. That takes one of the laws to be
right. `direct` does not: it is how far y can be from the leading law at the settings that were
measured, by their own runs.

On the linear scale a share of y means nothing where y passes through zero. There it is a share of
a tenth of the largest y measured (`small` says where).

**A route.** Suppose the leading law is right, and make its own predictions the data. Adding n runs
at a setting x then moves every law's fit by a known amount, and raises law j's chi-square over the
leader's by

    (mu_lead(x) - mu_j(x))^2 / (s^2(x) / n + var_j(x)).

That is exact for laws that are linear in their constants and runs that scatter alike, and an
approximation otherwise. So a route can be planned a few runs at a time, each where it does most
for the goal, with no fitting: until every rival is out (`name`), or until the envelope is inside
the accuracy wanted (`know`). A rival is out when it has fallen behind by the margin and a little
more, or when it has more constants than the leader and can no longer differ from it in practice.
A route is an expectation: the leader may be wrong and the runs may fall badly, so the loop does
only part of one before it looks again.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cached_property
from itertools import pairwise

import numpy as np
from kepler import Fit, Ranking, predict_covariance, rank
from kepler.fitting import at_its_limit
from scipy import stats

from research_loop import own_laws
from research_loop.analysis import (
    FLOOR,
    RIGHT,
    Z95,
    fit_laws,
    runs_of,
    unsaid,
    usable,
    with_errors,
)
from research_loop.experiment import Observation
from research_loop.menu import Menu, anything_between
from research_loop.question import Question
from research_loop.scatter import (
    Drift,
    Scatter,
    Visits,
    drift,
    predicted,
    same_every_time,
    without_repeats,
)

LACK_OF_FIT = 0.01  # a law that fits everything measured worse than this does not stand
SIMPLER = 2.0  # a law with fewer constants leads one that is ahead by less than this (BIC)
SURE = 0.84  # a route aims this many standard deviations past the margin: 80% of the time
CHECK = 2.0  # a check measures a setting until its standard error is the accuracy over this
SCAN = 3.0  # laws further than this many margins behind the best are not looked at further
EXACT = 3  # settings whose runs agree exactly, before an outcome is taken to repeat
UNSEEN = 1.5  # times its largest miss: what an exact outcome's law may miss by where nobody looked
DRIFTS = 0.001  # how sure to be that what a setting gives goes with when it was measured
CLOSE_BY = 0.125  # of a check's step: what lies between nearer neighbours is left as it is
EXACTLY = 1e-4  # of y: known to less by its law, an exact outcome is known exactly
LOST = 1e6  # times as uncertain between two measured settings as at both: nothing is said there


@dataclass
class Route:
    goal: str  # "name" or "know"
    steps: list[tuple[float, int]]  # (setting, runs), in the order planned
    cost: float
    arrives: bool  # whether it reaches the goal within what it was allowed

    def first(self, share: float, least: float, cost) -> dict[float, int]:
        """The first part of the route, as runs at each setting."""
        out: dict[float, int] = {}
        done = 0.0
        for x, n in self.steps:
            out[x] = out.get(x, 0) + n
            done += n * cost(x)
            if done >= max(least, share * self.cost):
                break
        return out

    def whole(self) -> dict[float, int]:
        out: dict[float, int] = {}
        for x, n in self.steps:
            out[x] = out.get(x, 0) + n
        return dict(sorted(out.items()))


def merged(stretches: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """Stretches between two settings in order, those that overlap as one."""
    out: list[tuple[float, float]] = []
    for low, high in sorted(stretches):
        if out and low < out[-1][1]:
            out[-1] = (out[-1][0], max(high, out[-1][1]))
        else:
            out.append((low, high))
    return out


class Picture:
    """See the module docstring. `laws` are the names in play; `rows` one observation a setting.
    `visits`: each setting's runs, a list for every measurement that made some of them. `repeats`:
    the experiment is known to give the same every time."""

    def __init__(
        self, question: Question, laws: Sequence[str], rows: Sequence[Observation], space: str,
        menu: Menu, tolerance: float, visits: Visits | None = None, repeats: bool = False,
    ) -> None:  # fmt: skip
        self.question, self.space, self.menu, self.tolerance = question, space, menu, tolerance
        self.rows = usable(rows, space)
        self.xs = [o.x for o in self.rows]
        self.seen = np.array([o.centre(space) for o in self.rows], dtype=float)
        self.runs = runs_of(self.rows, space)
        self.counts = dict(zip(self.xs, (o.n for o in self.rows), strict=True))
        self.largest = 1.0 if space == "log" else float(np.max(np.abs(self.seen))) or 1.0
        self.scatter = Scatter.of(self.runs, question.scatter == "varying", visits, menu.one)
        # (the rows of a table may stand in any order)
        self.drift: Drift | None = None
        if self.scatter and visits and question.kind != "table":
            by_hand = question.kind == "manual"
            self.drift = drift(self.runs, self.scatter.variance, visits, in_order=not by_hand)
        repeated = [c for o, c in zip(self.rows, self.seen, strict=True) if o.n > 1]
        self.exact = self.scatter is None and (repeats or len(repeated) >= EXACT)
        gave = [math.exp(c) if space == "log" else c for c in repeated]
        self.repeats = self.exact and (repeats or same_every_time(gave))
        self.laws = tuple(dict.fromkeys(laws))
        self.ranking: Ranking = rank(self.fitted(self.laws))
        fitted = [e for e in self.ranking.entries
                  if (e.eligible and not self._lost(e.fit)) or self._there(e.fit)]  # fmt: skip
        self.bics = {e.name: self._bic(e) for e in fitted}
        self.eligible = sorted(fitted, key=lambda e: self.bics[e.name])
        self.p: dict[str, float | None] = {}  # how a law fits everything measured
        self.miss: dict[str, float] = {}  # for an exact outcome, its largest miss
        lowest = min(self.bics.values(), default=0.0)
        for e in self.eligible:
            if self.exact:
                self.miss[e.name] = float(np.max(np.abs(self._share(self._off(e.fit)))))
            elif self.bics[e.name] - lowest < SCAN * question.decisive_bic:
                self.p[e.name] = self._misfit(e.fit)
        self.standing = self._stands()
        if self.standing:
            self._measure_up()

    @property
    def visit(self) -> float:
        """The variance of the error that each visit to a setting has of its own; mostly 0."""
        return self.scatter.visit if self.scatter else 0.0

    @property
    def drifts(self) -> bool:
        """Whether what a setting gives goes with when it was measured, by enough to matter."""
        if self.drift is None or self.drift.p >= DRIFTS:
            return False
        size = abs(self.drift.size)
        if self.space != "log":
            size *= float(np.median(self.scale_at(self.xs)))
        return size > self.allowance(self.tolerance) / 2

    def fitted(self, laws: Sequence[str], keep: np.ndarray | None = None) -> list[Fit]:
        """Laws fitted to all the settings, or to some of them, with the scatter that all show."""
        own_laws.register(self.question.own_laws)  # (another question may begin elsewhere)
        if self.scatter is None:
            rows = self.rows if keep is None else [
                o for o, k in zip(self.rows, keep, strict=True) if k]  # fmt: skip
            return fit_laws(self.question, laws, rows, self.space)
        scatter = self.scatter if keep is None else self.scatter.only(keep)
        return [scatter.fit(law) for law in laws]

    # ---- which stand -----------------------------------------------------------------------------

    def _there(self, fit: Fit) -> bool:
        """Whether a fit that did not come to its end gives an exact outcome at every setting all
        the same. The tails of a steep step differ from their level in the last digits, and a fit
        can follow those for ever."""
        if not (self.exact and fit.success and np.all(np.isfinite(fit.covariance))):
            return False
        return float(np.max(np.abs(self._share(self._off(fit))))) <= RIGHT

    def _lost(self, fit: Fit) -> bool:
        """Whether a law that is not said to be at its limit tells nothing of y between two of the
        settings, whatever it tells at both. Kepler looks for that only where a law is worth its
        constants beside one value for all of them. In an outcome that is flat a step or a peak is
        not, and it can be hidden between any two: then its constants cannot be told."""
        if self.exact or at_its_limit(fit):
            return False
        at = [x for a, b in pairwise(self.xs) if anything_between(self.question, a, b)
              for x in (a, (a + b) / 2, b)]  # fmt: skip
        if not at:
            return False
        error = np.sqrt(np.maximum(np.diag(predicted(fit, at)[1]), 0.0)).reshape(-1, 3)
        return bool(np.any(error[:, 1] > LOST * np.maximum(error[:, 0], error[:, 2])))

    def _bic(self, entry) -> float:
        """Kepler's BIC. For an outcome that repeats exactly, laws that are right to within
        rounding are equally right, and only their constants count: left to the arithmetic, which
        of them is ahead would be an accident of the last digit."""
        if not self.exact:
            return float(entry.bic)
        n = len(self.rows)
        off = float(np.sqrt(np.mean(self._share(self._off(entry.fit)) ** 2)))
        # (two that are right are equally right: what is left is how y was rounded)
        return 2 * n * math.log(max(off, RIGHT)) + entry.n_constants * math.log(n)

    def _off(self, fit) -> np.ndarray:
        """How far a law lies above each measured setting, on the fit scale."""
        told, _ = predict_covariance(fit, self.xs)
        return np.asarray(told, dtype=float) - self.seen

    def _share(self, off: np.ndarray) -> np.ndarray:
        """Distances from the measured settings, on the fit scale, as shares of y."""
        if self.space == "log":
            return np.expm1(np.minimum(off, 700.0))
        return off / np.maximum(np.abs(self.seen), FLOOR * self.largest)

    def _misfit(self, fit) -> float | None:
        """How well a law fits everything measured: the chance of misses as bad as these, were it
        right (module docstring); None where nothing can be asked (no setting measured twice)."""
        asked = self.scatter.asks(fit) if self.scatter else without_repeats(fit, self.runs)
        return min(1.0, len(asked) * min(asked)) if asked else None

    def fits(self, name: str) -> bool:
        """Whether a law fits everything measured."""
        if self.exact:
            return self.miss.get(name, math.inf) <= self.tolerance
        p = self.p.get(name, 0.0)
        return p is None or p >= LACK_OF_FIT

    @cached_property
    def refused(self) -> list[str]:
        """The laws and curves that are not ranked, for their constants cannot be told, although
        they fit everything measured."""
        return [e.name for e in self.ranking.entries
                if e.name not in self.bics and e.fit.success and self._through(e.fit)]  # fmt: skip

    @cached_property
    def unjudged(self) -> list[str]:
        """Those of them that a reader has to hear of: all where nothing else stands, and those on
        the question's list where something does."""
        return [n for n in self.refused if not self.standing or n in self.question.laws]

    def comes_within(self, names: Sequence[str]) -> float | None:
        """How near laws that were not judged come to an outcome that repeats exactly and that they
        do not give; None where they fit it."""
        fits = [e.fit for e in self.ranking.entries if e.name in names]
        if not (self.exact and fits):
            return None
        most = max(float(np.max(np.abs(self._share(self._off(f))))) for f in fits)
        return most if most > RIGHT else None

    def _through(self, fit) -> bool:
        off = self._off(fit)
        if not np.all(np.isfinite(off)):
            return False
        if self.exact:
            return float(np.max(np.abs(self._share(off)))) <= self.tolerance
        p = self._misfit(fit)
        return p is not None and p >= LACK_OF_FIT

    def right(self, name: str) -> bool:
        """Whether an exact outcome is given exactly by this law, at every measured setting."""
        return self.exact and self.miss.get(name, math.inf) <= RIGHT

    def _stands(self) -> list:
        """The laws that stand, best first, each with its predictions over the menu. A stand-in
        whose fitted curve is that of a law on the question's list, with as many constants, is
        that law under another name, and is left out."""
        fine = [e for e in self.eligible if self.fits(e.name)]
        out, centre, cov = [], [], []
        listed = [e for e in fine if e.name in self.question.laws]
        for e in fine:
            if self.bics[e.name] - self.bics[fine[0].name] >= self.question.decisive_bic:
                break
            c, v = predicted(e.fit, self.menu.settings)
            if not (np.all(np.isfinite(c)) and np.all(np.isfinite(v))):
                continue
            if e not in listed and any(self._alike(c, o) for o in listed if _as_rich(e, o)):
                self.eligible.remove(e)
                continue
            out.append(e)
            centre.append(c)
            cov.append(v)
        self.centre, self.cov = np.array(centre), np.array(cov)
        return out

    def _alike(self, centre: np.ndarray, other) -> bool:
        told = np.asarray(predict_covariance(other.fit, list(self.menu.settings))[0], dtype=float)
        size = 1.0 if self.space == "log" else max(float(np.max(np.abs(centre))), 1e-300)
        return bool(np.all(np.abs(told - centre) <= 1e-6 * size))

    # ---- how they compare ------------------------------------------------------------------------

    def _measure_up(self) -> None:
        self.bic = np.array([self.bics[e.name] for e in self.standing])
        self.constants = np.array([e.n_constants for e in self.standing])
        # (a law at its limit had its pick of the settings to jump between, or to run away from: as
        # long as one stands that is not at its limit, the best of those is what others are
        # measured against, and it leads unless a simpler one is as good)
        best = 0
        if at_its_limit(self.standing[0].fit) and not self.exact:
            sound = (i for i, e in enumerate(self.standing) if not at_its_limit(e.fit))
            best = next(sound, 0)
        self.lead, close = best, self.bic - self.bic[best] < SIMPLER
        for i, e in enumerate(self.standing):
            if e.n_constants < self.constants[self.lead] and close[i]:
                self.lead = i
        dof = [max(e.fit.error_dof or 1.0, 1.0) for e in self.standing]
        self.reach = np.sqrt(self.constants * stats.f.isf(0.05, self.constants, dof))
        size = np.abs(self.centre[self.lead])
        floor = FLOOR * self.largest
        self.small = [] if self.space == "log" or not np.any(self.seen) else [
            x for x, s in zip(self.menu.settings, size, strict=True) if s < floor
        ]  # fmt: skip
        # what turns a distance on the fit scale into a share of y, at each setting of the menu
        self.scale = np.ones(len(size))
        if self.space != "log":
            self.scale = 1.0 / np.maximum(size, floor)
        self.variance = self._one_run()
        self.apart = self._differ(self.centre, self._sd(), self._at(self.counts))

    @property
    def leader(self):
        return self.standing[self.lead]

    @property
    def about_zero(self) -> bool:
        """Whether y is small beside how much the runs scatter, at more than half of the settings
        measured: then a share of it cannot be reached with any number of runs one would make."""
        if not self.standing or self.space == "log" or self.exact:
            return False
        lost = np.abs(self.seen) < 3 * self._errors(self.leader.fit)
        return bool(np.mean(lost) > 0.5)

    def names(self, which: np.ndarray | None = None) -> list[str]:
        keep = np.ones(len(self.standing), dtype=bool) if which is None else which
        return [e.name for e, k in zip(self.standing, keep, strict=True) if k]

    def _one_run(self) -> np.ndarray:
        """One run's variance at each setting of the menu. Where there are runs, as the scatter
        model has it; elsewhere from the power of the mean, within a factor of two of what the
        measured settings show, or on a line between those when no power describes them."""
        if self.scatter is None:
            return np.full(len(self.menu.settings), float(self.leader.fit.noise_variance or 0.0))
        s, centre = self.scatter, self.centre[self.lead]
        here = np.array([self.menu.at(x) for x in self.xs])
        if math.isinf(s.prior) and s.follows:
            z = centre if self.space == "log" else np.log(np.maximum(np.abs(centre), 1e-300))
            out = np.clip(s.function(z), 0.5 * np.min(s.variance), 2.0 * np.max(s.variance))
        else:
            floor = 1e-9 * float(np.max(s.variance))
            out = np.exp(np.interp(self.menu.where, here, np.log(np.maximum(s.variance, floor))))
        for x, v in zip(self.xs, s.variance, strict=True):
            if x in self.menu:
                out[self.menu.index(x)] = v
        return np.maximum(out, 1e-9 * float(np.max(out)))

    def _at(self, settings) -> np.ndarray:
        return np.array([x in settings for x in self.menu.settings])

    def _sd(self, cov: np.ndarray | None = None) -> np.ndarray:
        cov = self.cov if cov is None else cov
        return np.sqrt(np.maximum(np.diagonal(cov, axis1=1, axis2=2), 0.0))

    def _gap(self, centre: np.ndarray, sd: np.ndarray) -> np.ndarray:
        """How far each law can be from the leading one at each setting, for both laws' errors, on
        the scale of `allowance`."""
        gap = np.abs(centre - centre[self.lead]) + Z95 * np.hypot(sd, sd[self.lead])
        return gap * self.scale

    def _differ(self, centre: np.ndarray, sd: np.ndarray, at: np.ndarray) -> np.ndarray:
        """Which laws can differ from the leader by more than the question's `equivalence` at one
        of the settings `at`: the loop's rule for whether a richer law makes a practical
        difference (research_loop.analysis.equivalent)."""
        return np.max(self._gap(centre, sd)[:, at], axis=1) > self.allowance(
            self.question.equivalence
        )

    def blocking(self) -> np.ndarray:
        """The standing laws that keep the leader from being named: as simple as it, or richer and
        not practically the same."""
        out = (self.constants <= self.constants[self.lead]) | self.apart
        out[self.lead] = False
        return out

    def carried_by_one(self) -> float | None:
        """The setting without which another law, as simple, would be ahead; None when the lead
        does not hang on any one setting."""
        if self.exact:  # nothing here is a low draw
            return None
        leader = self.leader
        rivals = [
            e.name for e in self.eligible
            if e.name != leader.name and e.n_constants <= leader.n_constants
        ][:4]  # fmt: skip
        if not rivals or len(self.rows) - 1 < max(self.question.min_points, 3):
            return None
        for i, o in enumerate(self.rows):
            keep = np.arange(len(self.rows)) != i
            left = rank(self.fitted([leader.name, *rivals], keep)).entries
            first = min((e for e in left if e.eligible), key=lambda e: e.bic, default=None)
            if first is None or first.name != leader.name:
                return o.x
        return None

    # ---- how well y is known ---------------------------------------------------------------------

    def allowance(self, level: float) -> float:
        """A share of y as a distance on the fit scale, after `scale`."""
        return math.log1p(level) if self.space == "log" else level

    def share(self, half: float) -> float:
        """Such a distance as a share of y."""
        return math.expm1(min(half, 700.0)) if self.space == "log" else float(half)

    def envelope(self) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and the highest that any standing law's band allows at each setting."""
        far = self.reach[:, None] * self._sd()
        return np.min(self.centre - far, axis=0), np.max(self.centre + far, axis=0)

    def band(self, i: int) -> tuple[np.ndarray, np.ndarray]:
        far = self.reach[i] * self._sd()[i]
        return self.centre[i] - far, self.centre[i] + far

    def scale_at(self, xs: Sequence[float]) -> np.ndarray:
        """What turns a distance on the fit scale into a share of y at measured settings."""
        if self.space == "log":
            return np.ones(len(xs))
        seen = dict(zip(self.xs, self.seen, strict=True))
        return np.array([1 / max(abs(seen[x]), FLOOR * self.largest) for x in xs])

    def widths(self, low: np.ndarray, high: np.ndarray) -> np.ndarray:
        """How far a band goes from the leading law's curve at each setting of the menu, as a share
        of y."""
        far = np.maximum(high - self.centre[self.lead], self.centre[self.lead] - low) * self.scale
        return np.expm1(np.minimum(far, 700.0)) if self.space == "log" else far

    @property
    def width(self) -> float:
        """How well y is known over the range, as a share of it: the envelope where it is widest,
        and no better than `least`."""
        return max(float(np.max(self.widths(*self.envelope()))), self.least)

    def jumps(self, own: bool = False) -> list[tuple[float, float]]:
        """Between which measured settings the laws that stand (`own`: the leading one alone) leave
        open how y goes. They are at their limit there (kepler's `Fit.gaps`): whichever way y takes
        from the one to the other, they pass both. Only where that makes more of a difference than
        the tolerance: else y is known there all the same. But a law that gives an exact outcome
        exactly is said to do just that, and any difference is one."""
        left = self._left_open(own)
        wider = self._wider_between([(low, high) for low, high, _ in left], own)
        return merged([*self._hidden(own), *((low, high) for low, high, law in left
                       if (low, high) in wider or self._matters(low, high, law))])  # fmt: skip

    def _hidden(self, own: bool) -> list[tuple[float, float]]:
        """The settings close by one another (`go.near`: no closer look is taken there) between
        which y is known far less well than at either, and not to the tolerance (or, by the law of
        an exact outcome, not exactly). A law may be as steep as it is said to be, and the settings
        on either side of its step do not tell where that is."""
        most = CLOSE_BY * self.menu.step(1.5) * (1 + 1e-9)
        next_to = [(a, b) for a, b in pairwise(self.xs) if self.menu.at(b) - self.menu.at(a) <= most
                   and anything_between(self.question, a, b)]  # fmt: skip
        at = [x for a, b in next_to for x in (a, (a + b) / 2, b)]
        far = self._widths_at(at, own).reshape(-1, 3)
        least = EXACTLY if self.right(self.leader.name) else self.tolerance
        return [pair for pair, (low, half, high) in zip(next_to, far, strict=True)
                if half > max(least, 2 * low, 2 * high)]  # fmt: skip

    def _of(self, own: bool) -> Sequence[int]:
        """Which of the standing laws: the leading one, or all."""
        return [self.lead] if own else range(len(self.standing))

    def _left_open(self, own: bool) -> list[tuple[float, float, int]]:
        """(from, to, which of the standing laws) of each stretch that one leaves open."""
        return sorted((*gap, i) for i in self._of(own) for gap in self.standing[i].fit.gaps)

    def _matters(self, low: float, high: float, i: int) -> bool:
        """Whether what a law leaves open between two settings makes more of a difference than the
        tolerance; or any, for one that is right about an exact outcome."""
        law, want = self.standing[i], self.allowance(self.tolerance)
        return self.right(law.name) or self._open_by(law.fit, low, high) * self.reach[i] > want

    def _wider_between(self, stretches: list, own: bool) -> set[tuple[float, float]]:
        """Those of some stretches at both ends of which y is known to within the tolerance, and
        half-way between them not, by all of the laws together."""
        which = list(dict.fromkeys(stretches))
        at = [x for low, high in which for x in (low, (low + high) / 2, high)]
        known = self._widths_at(at, own).reshape(-1, 3) <= self.tolerance
        return {s for s, (low, half, high) in zip(which, known, strict=True)
                if low and high and not half}  # fmt: skip

    def _open_by(self, fit: Fit, low: float, high: float) -> float:
        """The error of a law half-way between two settings, as a share of y on the fit scale."""
        centre, cov = predicted(fit, [(low + high) / 2])
        size = 1.0 if self.space == "log" else max(abs(centre[0]), FLOOR * self.largest)
        return math.sqrt(max(cov[0, 0], 0.0)) / size

    def as_near(self) -> Fit | None:
        """The law that comes closest to every setting, for when none stands, with what those say of
        its constants if it need only come as near to them all as it is said to. The runs' own
        errors do not tell: where a law is off by more than those, it is the misses themselves that
        seem to settle its constants, and a jump looks like a slope that is known."""
        near = self.closest()
        if not near:
            return None
        error = self.allowance(max(b for _, _, b in near[1])) / Z95 * self._sizes()
        return with_errors(near[0].fit, self.xs, self.seen, error**2, self.space)

    def _sizes(self) -> np.ndarray:
        """What a share of y is one of at each measured setting, on the fit scale."""
        if self.space == "log":
            return np.ones(len(self.xs))
        return np.maximum(np.abs(self.seen), FLOOR * self.largest)

    def gaps_of_the_closest(self) -> list[tuple[float, float]]:
        """`jumps` of the law that comes closest, for when none stands: between which settings it
        goes another way with constants that keep it as near to them all (`as_near`)."""
        again = self.as_near()
        if again is None:
            return []
        fit, want = self.closest()[0].fit, self.allowance(self.tolerance)
        xs, size, k = np.array(self.xs, dtype=float), self._sizes(), fit.n_constants
        reach = math.sqrt(k * stats.f.isf(0.05, k, max(fit.error_dof or 1.0, 1.0)))
        out = []
        for low, high in {*fit.gaps, *again.gaps}:
            a, b = predict_covariance(fit, [low, high])[0]
            most = np.max(size[(xs == low) | (xs == high)])
            if max(abs(b - a) / most, self._open_by(again, low, high) * reach) > want:
                out.append((low, high))
        return merged(out)

    def known_to(self, own: bool = False, share: bool = True) -> float:
        """How well y is known where anything is said of it: `width`, but for the settings inside a
        jump, and with what is left open between two settings where that matters less than the
        tolerance (and where there is a setting in between). `own`: by the leading law alone, if
        it is right; not a `share` of y: as y is."""
        far = self.widths(*(self.band(self.lead) if own else self.envelope()))
        far, over = far if share else far / self.scale, self.jumps(own)
        said = [not unsaid(over, x) for x in self.menu.settings]
        left = dict.fromkeys((low, high) for low, high, _ in self._left_open(own))
        small = [(a + b) / 2 for a, b in left if anything_between(self.question, a, b)]
        there = self._widths_at([x for x in small if not unsaid(over, x)], own, share)
        return max(float(np.max(v, initial=0.0)) for v in (far[said], there, [self.least]))

    def _widths_at(self, xs: Sequence[float], own: bool, share: bool = True) -> np.ndarray:
        """`widths` at settings that need not be on the menu."""
        if not len(xs):
            return np.zeros(0)
        lead = np.asarray(predict_covariance(self.leader.fit, list(xs))[0], dtype=float)
        far = np.zeros(len(xs))
        for i in self._of(own):
            centre, cov = predicted(self.standing[i].fit, xs)
            band = self.reach[i] * np.sqrt(np.maximum(np.diag(cov), 0.0))
            far = np.maximum(far, np.abs(centre - lead) + band)
        if self.space == "log":
            return np.expm1(np.minimum(far, 700.0))
        return far / np.maximum(np.abs(lead), FLOOR * self.largest) if share else far

    def width_among(self, which: np.ndarray) -> float:
        """`width`, over some of the settings of the menu."""
        return max(float(np.max(self.widths(*self.envelope())[which], initial=0.0)), self.least)

    @property
    def least(self) -> float:
        """What no further runs can bring `width` below: for an exact outcome, half as much again
        as the leading law's largest miss."""
        return UNSEEN * self.miss[self.leader.name] if self.exact else 0.0

    def direct(self, entry=None) -> list[tuple[float, float, float]] | None:
        """(setting, a law's miss there as a share of y, how far y itself can be from the law
        there): by each setting's own runs, at every measured setting at once with 95% confidence,
        whether or not any law is right. For the leading law, or the one given; None when nothing
        was measured twice."""
        fit = (entry or self.leader).fit
        off = -self._off(fit)  # how far y lies above the law
        if self.exact:
            told = zip(self.xs, self._share(off), self._share(np.abs(off)), strict=True)
            return [(x, float(m), float(b)) for x, m, b in told]
        if self.scatter is None:
            return None
        far = self._reach_of_one() * self._errors(fit)
        most = self._share(np.abs(off) + far)
        return [(x, float(m), float(b))
                for x, m, b in zip(self.xs, self._share(off), most, strict=True)]  # fmt: skip

    def _reach_of_one(self) -> np.ndarray:
        """Standard errors from each setting's mean to where y can be, at every one at once."""
        s = self.scatter
        dof = np.full(len(self.rows), float(np.sum(s.nu))) if math.isinf(s.prior) else (
            s.prior + s.nu)  # fmt: skip
        return stats.t.isf(0.025 / len(self.rows), np.maximum(dof, 1.0))

    def _errors(self, fit=None) -> np.ndarray:
        """The standard error of each measured setting's mean. Without repeated runs, from the
        scatter of the settings about a law."""
        if self.scatter is not None:
            return np.sqrt(self.scatter.per)
        counts = np.array([o.n for o in self.rows], dtype=float)
        return np.sqrt(float((fit and fit.noise_variance) or 0.0) / counts)

    def misses(self, entry=None) -> list[tuple[float, float]]:
        """(setting, how far its mean lies above a law, in standard errors): of the best law, or
        the one given. For an exact outcome, in units of the misses' own size."""
        fit = (entry or self.eligible[0]).fit
        off = -self._off(fit)
        if self.exact:
            size = np.full(len(off), float(np.sqrt(np.mean(off**2))))
        else:
            size = self._errors(fit)
        with np.errstate(all="ignore"):
            z = np.where(size > 0, off / size, 0.0)
        return [(x, float(v)) for x, v in zip(self.xs, z, strict=True)]

    def true_misses(self, entry) -> np.ndarray:
        """How far a law may be taken to miss each measured setting, as a share of y: what is seen
        less what the scatter of the runs would show by itself."""
        off = self._off(entry.fit)
        se = np.zeros(len(off)) if self.exact else self._errors(entry.fit)
        return np.abs(self._share(np.sqrt(np.maximum(off**2 - se**2, 0.0))))

    def doubtful(self, level: float) -> list[tuple[float, float, float]]:
        """(setting, the chance that y lies further than `level` from the leading law there, by
        that setting's own runs and nothing else, how many standard errors its mean lies off); the
        likeliest first."""
        if self.scatter is None:
            return []
        fit = self.leader.fit
        scale = self.scale_at(self.xs)
        off, se = np.abs(self._off(fit)) * scale, self._errors(fit) * scale
        want = self.allowance(level)
        with np.errstate(all="ignore"):
            p = stats.norm.sf((want - off) / se) + stats.norm.sf((want + off) / se)
            z = off / se
        told = zip(self.xs, map(float, p), map(float, z), strict=True)
        return sorted(told, key=lambda t: -t[1])

    def closest(self):
        """The law that comes closest to every measured setting, whether or not it fits: (its
        entry, `direct` for it); None without repeated runs."""
        found = [
            (round(float(np.max(self.true_misses(e))), 3), e.n_constants, e.name, e)
            for e in self.eligible[:12]
        ]
        best = min(found, key=lambda f: f[:3], default=None)
        told = best and self.direct(best[3])
        return (best[3], told) if told else None

    # ---- what would say more ---------------------------------------------------------------------

    def one_run(self, x: float) -> float:
        """One run's variance at a setting as a share of y squared (on the log scale, of log y)."""
        if self.standing and x in self.menu:
            i = self.menu.index(x)
            return float(self.variance[i] * self.scale[i] ** 2)
        near = min(
            range(len(self.xs)), key=lambda i: abs(self.menu.at(self.xs[i]) - self.menu.at(x))
        )
        one = float(self.scatter.variance[near]) if self.scatter else 0.0
        return one if self.space == "log" else one * float(self.scale_at([self.xs[near]])[0]) ** 2

    def visits_needed(self, level: float) -> int:
        """How many times a setting has to be visited for its mean to be known as well as a check
        to `level` asks, when every visit has an error of its own."""
        if not self.visit:
            return 1
        typical = 1.0 if self.space == "log" else float(np.median(self.scale_at(self.xs)))
        want = (self.allowance(level) / CHECK) ** 2
        return max(1, math.ceil(2 * self.visit * typical**2 / want))

    def good_to(self, x: float, level: float) -> bool:
        """Whether the runs at a measured setting are enough for a check to `level`."""
        i = self.xs.index(x)
        se = float(self._errors(self.leader.fit if self.standing else None)[i])
        se *= float(self.scale_at([x])[0])
        return se <= 1.1 * self.allowance(level) / CHECK

    def needed(self, x: float, level: float) -> float:
        """Runs for the mean at a setting to have a standard error of `level` over `CHECK`."""
        return max(self.one_run(x) * (CHECK / self.allowance(level)) ** 2 - 1e-9, 1.0)

    def needed_close(self, entry, level: float) -> dict[float, float] | None:
        """Runs at each measured setting for its own mean to show that y is within `level` of a law
        there; None when the law misses by too much for that at any of them."""
        want = self.allowance(level)
        size = (
            1.0 if self.space == "log" else 1 / np.maximum(np.abs(self.seen), FLOOR * self.largest)
        )
        off, se = np.abs(self._off(entry.fit)) * size, self._errors(entry.fit) * size
        if np.any(off - 2 * se > 0.6 * want):  # it misses there, and not by the luck of a few runs
            return None
        room = want - np.minimum(np.sqrt(np.maximum(off**2 - se**2, 0.0)), 0.6 * want)
        far = self._reach_of_one()
        return {
            x: self.one_run(x) * (q / r) ** 2 for x, q, r in zip(self.xs, far, room, strict=True)
        }

    def route(
        self, goal: str, unit: int, most: float, allowed: np.ndarray, cost: np.ndarray,
        level: float | None = None, asked: np.ndarray | None = None,
    ) -> Route:  # fmt: skip
        """The route to a goal (module docstring) through the `allowed` settings, `unit` runs or
        more at a time, costing at most `most`; `cost` is what one run costs at each setting,
        `level` how well y is to be known, and `asked` at which settings, when it is not all of
        them. An outcome that repeats exactly is measured once at a setting, and not again."""
        asked = np.ones(len(allowed), dtype=bool) if asked is None else asked
        allowed, at = np.array(allowed), self._at(self.counts)
        lead, margin = self.lead, self.question.decisive_bic
        centre, cov, bic = self.centre.copy(), self.cov.copy(), self.bic.copy()
        truth = centre[lead].copy()
        richer = self.constants > self.constants[lead]
        block, want = self.blocking(), self.allowance(level or self.tolerance)
        z = 2 * SURE
        behind = np.maximum(margin - (bic - bic[lead]), 0.0)
        need = ((z + np.sqrt(z * z + 4 * behind)) / 2) ** 2
        grown = np.zeros(len(bic))
        steps: list[tuple[float, int]] = []
        used, taken = 0.0, 0
        while True:
            sd = self._sd(cov)
            if goal == "name":
                still = block & (grown < need) & (~richer | self._differ(centre, sd, at))
                there = not np.any(still)
            else:
                far = np.where(asked, self._far(centre, sd, bic - bic.min() < margin), 0.0)
                there = bool(np.max(far) <= 0.95 * want)
            if there or used >= most:
                return Route(goal, steps, used, there)
            # longer steps on a longer route
            n = 1 if self.exact else unit * max(1, taken // (6 * unit))
            total = np.maximum(sd**2 + self.variance / n + self.visit, 1e-300)
            gap = truth[None] - centre
            gain = gap**2 / total
            if goal == "name":
                part = np.minimum(gain / np.maximum(need - grown, 1e-12)[:, None], 1.0)
                nearer = self._nearer(centre, cov, sd, total, gap, at)
                part = np.where(richer[:, None], np.maximum(part, nearer), part)
                score = np.sum(part[still], axis=0)
            else:
                score = self._narrower(far, centre, cov, sd, bic, total, gap, gain, asked)
            score = np.where(allowed, score / cost, -np.inf)
            i = int(np.argmax(score))
            if not score[i] > 1e-9 / float(np.max(cost)):
                return Route(goal, steps, used, False)
            steps.append((self.menu.settings[i], n))
            allowed[i], at[i] = not self.exact, True
            used, taken = used + n * float(cost[i]), taken + n
            pull = cov[:, :, i] / total[:, i][:, None]
            centre = centre + pull * gap[:, i][:, None]
            cov = cov - pull[:, :, None] * cov[:, i, :][:, None, :]
            bic, grown = bic + gain[:, i], grown + gain[:, i]

    def _nearer(self, centre, cov, sd, total, gap, at) -> np.ndarray:
        """What the next runs at each setting do towards showing that a richer law cannot differ
        from the leader in practice: the share of the excess that they take away, where the two
        can differ most among the settings `at`."""
        bound = self.allowance(self.question.equivalence)
        apart = np.where(at[None, :], self._gap(centre, sd), -np.inf)
        out = np.zeros_like(centre)
        lead = self.lead
        for j in range(len(centre)):
            w = int(np.argmax(apart[j]))
            if j == lead or not apart[j, w] > bound:
                continue
            pull = cov[[j, lead], w, :] / total[[j, lead]]
            moved = centre[[j, lead], w][:, None] + pull * gap[[j, lead]]
            left = np.maximum(sd[[j, lead], w][:, None] ** 2 - pull**2 * total[[j, lead]], 0.0)
            new = np.abs(moved[0] - moved[1]) + Z95 * np.sqrt(left[0] + left[1])
            out[j] = (apart[j, w] - new * self.scale[w]) / (apart[j, w] - bound)
        return np.clip(out, 0.0, 1.0)

    def _far(self, centre: np.ndarray, sd: np.ndarray, stand: np.ndarray) -> np.ndarray:
        """How far the envelope goes from the leading law's curve at each setting, on the scale of
        `allowance`."""
        far = self.reach[:, None] * sd
        low = np.min((centre - far)[stand], axis=0)
        high = np.max((centre + far)[stand], axis=0)
        return np.maximum(high - centre[self.lead], centre[self.lead] - low) * self.scale

    def _narrower(self, now, centre, cov, sd, bic, total, gap, gain, asked) -> np.ndarray:
        """How much narrower the envelope gets with the next runs at each setting: the fall in the
        log of its width (`now`), taken over the range with most weight where it is widest."""
        pull = cov / total[:, None, :]  # law, setting looked at, setting measured
        after = centre[:, :, None] + pull * gap[:, None, :]
        left = np.sqrt(np.maximum(sd[:, :, None] ** 2 - pull**2 * total[:, None, :], 0.0))
        then = bic[:, None] + gain
        stand = (then - then.min(axis=0) < self.question.decisive_bic)[:, None, :]
        far = self.reach[:, None, None] * left
        low = np.min(np.where(stand, after - far, np.inf), axis=0)
        high = np.max(np.where(stand, after + far, -np.inf), axis=0)
        lead = after[self.lead]
        new = np.maximum(high - lead, lead - low) * self.scale[:, None] * asked[:, None]
        most = max(float(np.max(now)), 1e-300)
        old, new = np.mean((now / most) ** 6), np.mean((new / most) ** 6, axis=0)
        return (np.log(np.maximum(old, 1e-300)) - np.log(np.maximum(new, 1e-300))) / 6


def _as_rich(one, other) -> bool:
    return one.n_constants == other.n_constants and one.name != other.name
