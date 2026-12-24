"""What the runs made so far say, and which further runs would say more.

`Picture` is the analysis `lab go` makes after every round: each law on the question's list and
each stand-in curve (`research_loop.curves`) fitted to everything measured; which of them still
stand; how well y is known over the range whichever of those is right; and what keeps the leading
law from being named. `Picture.route` then plans the runs that would settle it, and so its price.

**Standing.** A law stands when it fits everything measured (Kepler's lack-of-fit test against the
runs' own scatter, at 1%) and is within `decisive_bic` points of the best that does. An outcome that
repeats exactly has no scatter to hide behind: a law then fits when it misses no measured setting by
more than the tolerance.

**How well y is known.** Each standing law has a band that holds over the whole range at once with
95% confidence (Scheffe's: the reach is sqrt(k F) for k constants). The envelope of those bands is
what can be said of y without choosing a law, and `width` is its half-width where it is widest, as
a share of y.

**A route.** Suppose the leading law is right, and make its own predictions the data. Adding n runs
at a setting x then moves every law's fit by a known amount, and raises law j's chi-square over the
leader's by

    (mu_lead(x) - mu_j(x))^2 / (s^2(x) / n + var_j(x)),

exactly for laws that are linear in their constants. So a route can be planned a few runs at a
time, each where it does most for the goal, with no fitting: until every rival is out by the margin
and a little more (`name`), or until the envelope is inside the tolerance (`know`). Its length is
the price. It is an expectation: the leader may be wrong and the runs may fall badly, so the loop
does only part of a route before it looks again.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from kepler import Ranking, lack_of_fit, predict_covariance, rank
from scipy import stats

from research_loop.analysis import fit_laws, runs_of, usable
from research_loop.experiment import Observation
from research_loop.question import Question

LACK_OF_FIT = 0.01  # a law that fits everything measured worse than this does not stand
SIMPLER = 2.0  # a law with fewer constants leads one that is ahead by less than this (BIC)
SURE = 0.84  # a route aims this many standard deviations past the margin: 80% of the time
ROUNDING = 1e-9  # a law this near an exact outcome, as a share of it, is exactly right
SCAN = 3.0  # laws further than this many margins behind the best are not looked at further


@dataclass(frozen=True)
class Menu:
    """The settings the loop may choose from, and how far apart they are: on a log scale when
    they are all above zero (`where` is then log x)."""

    settings: tuple[float, ...]
    where: np.ndarray = field(repr=False)
    logarithmic: bool

    @classmethod
    def of(cls, settings: Sequence[float]) -> Menu:
        xs = tuple(sorted(float(x) for x in settings))
        log = xs[0] > 0
        return cls(xs, np.log(xs) if log else np.array(xs), log)

    def index(self, x: float) -> int:
        return self.settings.index(float(x))

    def step(self, factor: float) -> float:
        """The distance that a factor makes; in a range that takes in zero, a ninth of it."""
        return math.log(factor) if self.logarithmic else (self.where[-1] - self.where[0]) / 9

    def across(self, factor: float) -> tuple[float, ...]:
        """The fewest settings that cover the range in steps of at most `factor`, both ends
        included (a longer step only where the menu has nothing in between)."""
        out, most = [0], self.step(factor) + 1e-9
        while out[-1] < len(self.settings) - 1:
            here = out[-1]
            near = np.flatnonzero(self.where - self.where[here] <= most)
            out.append(max(int(near[-1]), here + 1))
        return tuple(self.settings[i] for i in out)

    def gaps(self, measured: Sequence[float], allowed: np.ndarray) -> list[tuple[float, float]]:
        """(distance to the nearest measured setting, setting) for every allowed setting that has
        not been measured, the furthest first."""
        have = np.array([math.log(x) if self.logarithmic else x for x in measured])
        out = [
            (float(np.min(np.abs(have - self.where[i]))), x)
            for i, x in enumerate(self.settings)
            if allowed[i] and x not in set(measured)
        ]
        return sorted(out, key=lambda t: (-t[0], t[1]))


@dataclass
class Route:
    goal: str  # "name" or "know"
    steps: list[tuple[float, int]]  # (setting, runs), in the order planned
    cost: float
    arrives: bool  # whether it reaches the goal within what it was allowed

    @property
    def runs(self) -> int:
        return sum(n for _, n in self.steps)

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


class Picture:
    """See the module docstring. `laws` are the names in play; `rows` one observation a setting."""

    def __init__(
        self, question: Question, laws: Sequence[str], rows: Sequence[Observation], space: str,
        menu: Menu, tolerance: float,
    ) -> None:  # fmt: skip
        self.question, self.space, self.menu, self.tolerance = question, space, menu, tolerance
        self.rows = usable(rows, space)
        self.measured = {o.x: o.n for o in self.rows}
        self.runs = runs_of(self.rows, space)
        self.exact = bool(np.any(self.runs.counts > 1)) and not (self.runs.variance or 0) > 0
        self.laws = [name for name in laws if name != "constant" or name in question.laws]
        self.ranking: Ranking = rank(fit_laws(question, self.laws, self.rows, space))
        self.bics = {e.name: self._bic(e) for e in self.ranking.entries if e.eligible}
        self.eligible = sorted(
            (e for e in self.ranking.entries if e.eligible), key=lambda e: self.bics[e.name]
        )
        self.fits_all = {}  # each law's lack-of-fit p over everything measured
        lowest = self.bics[self.eligible[0].name] if self.eligible else 0.0
        for e in self.eligible:
            if self.exact:  # nothing is noise: a law that misses anywhere by more than is allowed
                self.fits_all[e.name] = float(self._farthest(e.fit) <= tolerance)  # does not fit
            elif self.bics[e.name] - lowest < SCAN * question.decisive_bic:
                test = lack_of_fit(e.fit, self.runs)
                self.fits_all[e.name] = None if test is None else test.p
        fine = [e for e in self.eligible if self._fits(e.name)]
        self.standing, centre, cov = [], [], []
        for e in fine:
            if self.bics[e.name] - self.bics[fine[0].name] >= question.decisive_bic:
                break
            c, v = predict_covariance(e.fit, list(menu.settings))
            c, v = np.asarray(c, dtype=float), np.asarray(v, dtype=float)
            if np.all(np.isfinite(c)) and np.all(np.isfinite(v)):
                self.standing.append(e)
                centre.append(c)
                cov.append(v)
        if not self.standing:
            return
        self.centre, self.cov = np.array(centre), np.array(cov)
        self.bic = np.array([self.bics[e.name] for e in self.standing])
        self.constants = np.array([e.n_constants for e in self.standing])
        self.lead = 0
        for i, e in enumerate(self.standing):
            if e.n_constants < self.constants[self.lead] and self.bic[i] - self.bic[0] < SIMPLER:
                self.lead = i
        dof = [max(e.fit.error_dof or 1.0, 1.0) for e in self.standing]
        self.reach = np.sqrt(self.constants * stats.f.isf(0.05, self.constants, dof))
        self.scale = self._scale()
        self.variance = self._one_run()
        self.apart = self._apart()

    def _farthest(self, fit) -> float:
        """The largest miss of a law over the measured settings, as a share of y (no finer than a
        tenth of the largest y)."""
        told, _ = predict_covariance(fit, [o.x for o in self.rows])
        told = np.asarray(told, dtype=float)
        seen = np.array([o.centre(self.space) for o in self.rows], dtype=float)
        if self.space == "log":
            return float(np.max(np.abs(np.expm1(told - seen))))
        size = np.maximum(np.abs(seen), max(0.1 * float(np.max(np.abs(seen))), 1e-300))
        return float(np.max(np.abs(told - seen) / size))

    def _bic(self, entry) -> float:
        """Kepler's BIC. For an outcome that repeats exactly, laws that are right to within
        rounding are equally right, and only their constants count: left to the arithmetic, which
        of them is ahead would be an accident of the last digit."""
        if not self.exact:
            return float(entry.bic)
        n = len(self.rows)
        y = np.array([o.centre(self.space) for o in self.rows], dtype=float)
        told, _ = predict_covariance(entry.fit, [o.x for o in self.rows])
        size = 1.0 if self.space == "log" else max(float(np.max(np.abs(y))), 1e-300)
        off = float(np.mean((np.asarray(told, dtype=float) - y) ** 2)) / size**2
        return n * math.log(max(off, ROUNDING**2)) + entry.n_constants * math.log(n)

    def _fits(self, name: str) -> bool:
        p = self.fits_all.get(name, 0.0)
        return p is None or p >= LACK_OF_FIT

    def _scale(self) -> np.ndarray:
        """What turns a distance on the fit scale into a share of y, at each setting: 1 on the log
        scale; on the linear one 1 / |y|, and no finer than a tenth of the largest |y| where it
        passes near zero."""
        if self.space == "log":
            return np.ones(len(self.menu.settings))
        size = np.abs(self.centre[self.lead])
        return 1.0 / np.maximum(size, max(0.1 * float(np.max(size)), 1e-300))

    def _one_run(self) -> np.ndarray:
        """One run's variance at each setting of the menu, on the fit scale: Kepler's variance that
        follows the mean, no further out than twice what the measured settings show. For an
        outcome that repeats exactly, the scatter of the settings about the leading law."""
        fit = self.standing[self.lead].fit
        design = getattr(fit, "dispersion_design", None) or {}
        level = float(fit.noise_variance or 0.0)
        if design.get("kind") != "values" or not design.get("b"):
            return np.full(len(self.menu.settings), level)
        a, b, middle = design["a"], design["b"], design["zbar"]
        mean = self.centre[self.lead]
        z = mean if self.space == "log" else np.log(np.maximum(np.abs(mean), 1e-300))
        seen = np.exp(a + b * (np.array(design["z"]) - middle))
        there = np.exp(np.clip(a + b * (z - middle), -700, 700))
        return np.clip(there, 0.5 * float(np.min(seen)), 2.0 * float(np.max(seen)))

    # ---- what can be said ------------------------------------------------------------------------

    @property
    def leader(self):
        return self.standing[self.lead]

    @property
    def allowance(self) -> float:
        """The tolerance as a distance on the fit scale, after `scale`."""
        return math.log1p(self.tolerance) if self.space == "log" else self.tolerance

    def _sd(self, cov: np.ndarray | None = None) -> np.ndarray:
        cov = self.cov if cov is None else cov
        return np.sqrt(np.maximum(np.diagonal(cov, axis1=1, axis2=2), 0.0))

    def envelope(self) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and the highest that any standing law's band allows at each setting."""
        far = self.reach[:, None] * self._sd()
        return np.min(self.centre - far, axis=0), np.max(self.centre + far, axis=0)

    def band(self, i: int) -> tuple[np.ndarray, np.ndarray]:
        far = self.reach[i] * self._sd()[i]
        return self.centre[i] - far, self.centre[i] + far

    def share(self, low: np.ndarray, high: np.ndarray) -> float:
        """The half-width of a band where it is widest, as a share of y."""
        half = float(np.max((high - low) / 2 * self.scale))
        return math.expm1(min(half, 700.0)) if self.space == "log" else half

    @property
    def width(self) -> float:
        return self.share(*self.envelope())

    def _apart(self) -> np.ndarray:
        """Which standing laws differ from the leader by more than the question's `equivalence`
        at some measured setting, allowing for both laws' errors: the loop's rule for whether a
        richer law makes a practical difference (research_loop.analysis.equivalent)."""
        at = np.array([x in self.measured for x in self.menu.settings])
        sd = self._sd()[:, at]
        gap = np.abs(self.centre[:, at] - self.centre[self.lead, at])
        gap = gap + 1.96 * np.hypot(sd, sd[self.lead])
        most = self.question.equivalence
        if self.space == "log":
            return np.max(gap, axis=1) > math.log1p(most)
        return np.max(gap * self.scale[at], axis=1) > most

    def blocking(self) -> np.ndarray:
        """The standing laws that keep the leader from being named: as simple as it, or richer and
        not practically the same."""
        out = (self.constants <= self.constants[self.lead]) | self.apart
        out[self.lead] = False
        return out

    def carried_by_one(self) -> float | None:
        """The setting whose removal would let another law, as simple, lead; None when the lead does
        not hang on any one setting."""
        leader = self.leader
        if self.exact:  # nothing here is a low draw
            return None
        rivals = [e.name for e in self.eligible[:5] if e.name != leader.name][:4]
        for i, o in enumerate(self.rows):
            rest = [*self.rows[:i], *self.rows[i + 1 :]]
            if len(rest) < self.question.min_points:
                return None
            left = rank(fit_laws(self.question, [leader.name, *rivals], rest, self.space)).entries
            first = min((e for e in left if e.eligible), key=lambda e: e.bic, default=None)
            if first is None:
                return o.x
            if first.name != leader.name and first.n_constants <= leader.n_constants:
                return o.x
        return None

    def misses(self) -> list[tuple[float, float]]:
        """(setting, how far its mean lies from the best law, in standard errors)."""
        best = self.eligible[0].fit
        centre, _ = predict_covariance(best, [o.x for o in self.rows])
        variance = float(self.runs.variance or best.noise_variance or 0.0)
        if variance <= 0:
            return [(o.x, 0.0) for o in self.rows]
        return [
            (o.x, float((o.centre(self.space) - c) / math.sqrt(variance / o.n)))
            for o, c in zip(self.rows, np.asarray(centre, dtype=float), strict=True)
        ]

    # ---- what would say more ---------------------------------------------------------------------

    def needed(self, precision: float, x: float) -> float:
        """Runs for the mean at a setting to have a standard error of tolerance over `precision`,
        from what one run scatters there (from the runs' pooled scatter, when no law stands)."""
        want = (self.allowance / precision) ** 2
        if not self.standing:
            one = float(self.runs.variance or 0.0)
            if self.space != "log":
                near = min(self.rows, key=lambda o: abs(o.x - x))
                largest = max(abs(o.y) for o in self.rows)
                one /= max(abs(near.y), 0.1 * largest, 1e-300) ** 2
        else:
            i = self.menu.index(x)
            one = float(self.variance[i] * self.scale[i] ** 2)
        return max(one / want - 1e-9, 1.0)

    def route(self, goal: str, unit: int, most: float, allowed: np.ndarray, cost: np.ndarray):
        """The route to a goal (module docstring) through the `allowed` settings, `unit` runs or
        more at a time, costing at most `most`; `cost` is what one run costs at each setting. An
        outcome that repeats exactly is measured once at a setting, and not again."""
        allowed = np.array(allowed)
        lead, margin = self.lead, self.question.decisive_bic
        centre, cov, bic = self.centre.copy(), self.cov.copy(), self.bic.copy()
        truth = centre[lead].copy()
        block = self.blocking()
        z = 2 * SURE
        behind = np.maximum(margin - (bic - bic[lead]), 0.0)
        need = np.where(block, ((z + np.sqrt(z * z + 4 * behind)) / 2) ** 2, 0.0)
        grown = np.zeros(len(bic))
        steps: list[tuple[float, int]] = []
        used, taken = 0.0, 0
        while True:
            sd = self._sd(cov)
            stand = bic - bic.min() < margin
            if goal == "name":
                there = bool(np.all(grown[block] >= need[block]))
            else:
                half = self._half(centre, sd, stand)
                there = bool(np.max(half) <= 0.95 * self.allowance)
            if there or used >= most:
                return Route(goal, steps, used, there)
            # longer steps on a longer route
            n = 1 if self.exact else unit * max(1, taken // (6 * unit))
            total = sd**2 + self.variance / n
            gap = truth[None] - centre
            gain = gap**2 / np.maximum(total, 1e-300)
            if goal == "name":
                missing = np.maximum(need - grown, 0.0)
                open_ = block & (missing > 0)
                score = np.sum(np.minimum(gain[open_] / missing[open_][:, None], 1.0), axis=0)
            else:
                score = self._narrower(half, centre, cov, sd, bic, total, gap, gain)
            score = np.where(allowed, score / cost, -np.inf)
            i = int(np.argmax(score))
            if not score[i] > 1e-9 / float(np.max(cost)):
                return Route(goal, steps, used, False)
            steps.append((self.menu.settings[i], n))
            allowed[i] = not self.exact
            used, taken = used + n * float(cost[i]), taken + n
            pull = cov[:, :, i] / total[:, i][:, None]
            centre = centre + pull * gap[:, i][:, None]
            cov = cov - pull[:, :, None] * cov[:, i, :][:, None, :]
            bic, grown = bic + gain[:, i], grown + gain[:, i]

    def _half(self, centre: np.ndarray, sd: np.ndarray, stand: np.ndarray) -> np.ndarray:
        """The envelope's half-width at each setting, on the scale of `allowance`."""
        far = self.reach[:, None] * sd
        low = np.min((centre - far)[stand], axis=0)
        high = np.max((centre + far)[stand], axis=0)
        return (high - low) / 2 * self.scale

    def _narrower(self, half, centre, cov, sd, bic, total, gap, gain) -> np.ndarray:
        """How much narrower the envelope gets with the next runs at each setting: the fall in the
        log of its half-width, taken over the range with most weight where it is widest."""
        pull = cov / total[:, None, :]  # law, setting looked at, setting measured
        after = centre[:, :, None] + pull * gap[:, None, :]
        left = np.sqrt(np.maximum(sd[:, :, None] ** 2 - pull**2 * total[:, None, :], 0.0))
        then = bic[:, None] + gain
        stand = (then - then.min(axis=0) < self.question.decisive_bic)[:, None, :]
        far = self.reach[:, None, None] * left
        low = np.min(np.where(stand, after - far, np.inf), axis=0)
        high = np.max(np.where(stand, after + far, -np.inf), axis=0)
        new = (high - low) / 2 * self.scale[:, None]
        now = np.max(half)
        return (np.log(np.mean((half / now) ** 6)) - np.log(np.mean((new / now) ** 6, axis=0))) / 6
