"""What the runs made so far say, and which further runs would say more.

`Picture` is the analysis `lab go` makes after every round: each law on the question's list and
each stand-in curve (`research_loop.curves`) fitted to everything measured; which of them still
stand; how well y is known over the range whichever of those is right; and what keeps the leading
law from being named. `Picture.route` then plans the runs that would settle it.

**Standing.** A law stands when it fits everything measured, at 1%, and is within `decisive_bic`
points of the best that does. Whether it fits is asked in up to three ways, with the level shared
between them: Kepler's lack-of-fit test, which adds up the misses of every setting against the
runs' own scatter; the largest sum of misses over one to five neighbouring settings, which sees a
hump that the first spreads too thin to notice; and, where the settings are whole numbers, whether
the odd ones miss otherwise than the even ones, the commonest way for a law of size alone to be
wrong (`_patterns`).

**Outcomes that repeat exactly** have no scatter to hide behind. When at least three settings were
measured twice or more and gave the same every time, a law is judged by the largest share of y by
which it misses a measured setting: it stands when that is inside the tolerance, and it is right
only when it is nothing (`right`).

**How well y is known.** Each standing law has a band that holds over the whole range at once with
95% confidence (Scheffe's: the reach is sqrt(k F) for k constants). The envelope of those bands is
what can be said of y without choosing a law, and `width` is its half-width where it is widest, as
a share of y. That takes one of the laws to be right. `direct` does not: it is how far y can be
from the leading law at the settings that were measured, by their own runs.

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
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from kepler import Ranking, lack_of_fit, predict_covariance, rank
from scipy import stats

from research_loop.analysis import Z95, fit_laws, runs_of, usable
from research_loop.experiment import Observation
from research_loop.menu import Menu
from research_loop.question import Question

LACK_OF_FIT = 0.01  # a law that fits everything measured worse than this does not stand
SIMPLER = 2.0  # a law with fewer constants leads one that is ahead by less than this (BIC)
SURE = 0.84  # a route aims this many standard deviations past the margin: 80% of the time
CHECK = 2.0  # a check measures a setting until its standard error is the accuracy over this
SCAN = 3.0  # laws further than this many margins behind the best are not looked at further
STRETCH = 5  # the most neighbouring settings whose misses are added up
DRAWS = 4000  # simulated sets of misses, for the level of that sum
EXACT = 3  # settings whose runs agree exactly, before an outcome is taken to repeat
RIGHT = 1e-6  # a law this near every exact outcome, as a share of it, is right
ROUNDING = 1e-9  # and below this it is the arithmetic that differs
FLOOR = 0.1  # on the linear scale: a share of y, but of no less than this share of the largest y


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


class Picture:
    """See the module docstring. `laws` are the names in play; `rows` one observation a setting."""

    def __init__(
        self, question: Question, laws: Sequence[str], rows: Sequence[Observation], space: str,
        menu: Menu, tolerance: float,
    ) -> None:  # fmt: skip
        self.question, self.space, self.menu, self.tolerance = question, space, menu, tolerance
        self.rows = usable(rows, space)
        self.xs = [o.x for o in self.rows]
        self.seen = np.array([o.centre(space) for o in self.rows], dtype=float)
        self.runs = runs_of(self.rows, space)
        self.counts = dict(zip(self.xs, (o.n for o in self.rows), strict=True))
        self.largest = 1.0 if space == "log" else float(np.max(np.abs(self.seen))) or 1.0
        repeated = [c for o, c in zip(self.rows, self.seen, strict=True) if o.n > 1]
        self.exact = not (self.runs.variance or 0) > 0 and len(repeated) >= EXACT
        # runs that agree where every setting gives the same may be a rare thing not yet seen
        self.repeats = self.exact and len({float(f"{c:.9g}") for c in repeated}) >= EXACT
        self.laws = tuple(dict.fromkeys(laws))
        self.ranking: Ranking = rank(fit_laws(question, self.laws, self.rows, space))
        self.bics = {e.name: self._bic(e) for e in self.ranking.entries if e.eligible}
        self.eligible = sorted(
            (e for e in self.ranking.entries if e.eligible), key=lambda e: self.bics[e.name]
        )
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

    # ---- which stand -----------------------------------------------------------------------------

    def _bic(self, entry) -> float:
        """Kepler's BIC. For an outcome that repeats exactly, laws that are right to within
        rounding are equally right, and only their constants count: left to the arithmetic, which
        of them is ahead would be an accident of the last digit."""
        if not self.exact:
            return float(entry.bic)
        n = len(self.rows)
        off = float(np.sqrt(np.mean(self._share(self._off(entry.fit)) ** 2)))
        return 2 * n * math.log(max(off, ROUNDING)) + entry.n_constants * math.log(n)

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
        whole = lack_of_fit(fit, self.runs)
        if whole is None:
            return None
        asked = [whole.p, *self._patterns(fit)]
        return min(1.0, len(asked) * min(asked))

    def _patterns(self, fit) -> list[float]:
        """The chance, if a law is right, of a sum of misses over one to `STRETCH` neighbouring
        settings as large as the largest there is; and of odd settings that miss as differently
        from even ones as these do, where there are three of each. By simulation: runs are drawn
        about the law, and what a fit takes up of them (its constants, weighted by the counts) is
        taken out."""
        n, k = len(self.rows), fit.n_constants
        centre, cov = predict_covariance(fit, self.xs)
        centre, cov = np.asarray(centre, dtype=float), np.asarray(cov, dtype=float)
        if n - k < 2 or not (np.all(np.isfinite(centre)) and np.all(np.isfinite(cov))):
            return [1.0]
        counts = np.array([o.n for o in self.rows], dtype=float)
        sd = np.sqrt(self._spread(fit, centre) / counts)
        if not np.all(sd > 0):
            return [1.0]
        span = np.linalg.eigh(cov)[1][:, -k:]  # the directions the constants can move the law in
        taken = span @ np.linalg.pinv((span.T * counts) @ span) @ (span.T * counts)
        left = (np.eye(n) - taken) * sd[None, :] / sd[:, None]
        rng = np.random.default_rng([n, k, 11])
        dof = max(self.runs.error_dof, 1.0)
        off = np.sqrt(rng.chisquare(dof, DRAWS) / dof)[:, None]
        drawn = rng.normal(size=(DRAWS, n)) @ left.T / off
        seen = ((self.seen - centre) / sd)[None, :]
        out = [float((1 + np.sum(_largest_sum(drawn) >= _largest_sum(seen)[0])) / (DRAWS + 1))]
        odd = np.array([x % 2 for x in self.xs])
        if np.all((odd == 0) | (odd == 1)) and min(np.sum(odd == 0), np.sum(odd == 1)) >= 3:
            # the mean miss of each kind, every setting weighted by how well it was measured
            weigh = [np.where(odd == r, 1 / sd, 0) / np.sum(1 / sd[odd == r] ** 2) for r in (0, 1)]
            apart = np.abs(drawn @ (weigh[1] - weigh[0]))
            told = abs(float((seen @ (weigh[1] - weigh[0]))[0]))
            out.append(float((1 + np.sum(apart >= told)) / (DRAWS + 1)))
        return out

    def fits(self, name: str) -> bool:
        """Whether a law fits everything measured."""
        if self.exact:
            return self.miss.get(name, math.inf) <= self.tolerance
        p = self.p.get(name, 0.0)
        return p is None or p >= LACK_OF_FIT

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
            c, v = predict_covariance(e.fit, list(self.menu.settings))
            c, v = np.asarray(c, dtype=float), np.asarray(v, dtype=float)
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
        self.lead = 0
        for i, e in enumerate(self.standing):
            if e.n_constants < self.constants[self.lead] and self.bic[i] - self.bic[0] < SIMPLER:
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

    def names(self, which: np.ndarray | None = None) -> list[str]:
        keep = np.ones(len(self.standing), dtype=bool) if which is None else which
        return [e.name for e, k in zip(self.standing, keep, strict=True) if k]

    def _spread(self, fit, centre: np.ndarray) -> np.ndarray:
        """One run's variance about a law where it says `centre`: Kepler's variance that follows
        the mean, or the pooled one. Without repeats, the scatter of the settings about the law."""
        design = getattr(fit, "dispersion_design", None) or {}
        level = float(fit.noise_variance or self.runs.variance or 0.0)
        if design.get("kind") != "values" or not design.get("b"):
            return np.full(len(centre), level)
        z = centre if self.space == "log" else np.log(np.maximum(np.abs(centre), 1e-300))
        return np.exp(np.clip(design["a"] + design["b"] * (z - design["zbar"]), -690, 690))

    def _one_run(self) -> np.ndarray:
        """One run's variance at each setting of the menu, about the leading law. Where there are
        runs it is held to what they themselves allow (a chi-square interval that errs one time in
        a thousand); elsewhere to within a factor of two of the measured settings'."""
        fit = self.leader.fit
        out = self._spread(fit, self.centre[self.lead])
        if self.exact or not (self.runs.variance or 0) > 0:
            return out
        there = []
        for o in self.rows:
            if o.x not in self.menu:
                continue
            i, dof = self.menu.index(o.x), o.n - 1
            within = float((o.log_within if self.space == "log" else o.within) or 0.0)
            if dof > 0 and within > 0:
                low, high = within / stats.chi2.ppf([0.9995, 0.0005], dof)
                out[i] = min(max(out[i], low), high)
            there.append(i)
        measured = out[there] if there else out
        free = np.setdiff1d(np.arange(len(out)), there)
        out[free] = np.clip(out[free], 0.5 * np.min(measured), 2.0 * np.max(measured))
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
            rest = [*self.rows[:i], *self.rows[i + 1 :]]
            left = rank(fit_laws(self.question, [leader.name, *rivals], rest, self.space)).entries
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
        """The half-width of a band at each setting of the menu, as a share of y."""
        half = (high - low) / 2 * self.scale
        return np.expm1(np.minimum(half, 700.0)) if self.space == "log" else half

    @property
    def width(self) -> float:
        """How well y is known over the range, as a share of it: the envelope where it is widest;
        for an exact outcome no better than the leading law's own largest miss."""
        out = float(np.max(self.widths(*self.envelope())))
        return max(out, self.miss[self.leader.name]) if self.exact else out

    def direct(self, entry=None) -> list[tuple[float, float, float]] | None:
        """(setting, a law's miss there as a share of y, how far y itself can be from the law
        there): by each setting's own runs, at every measured setting at once with 95% confidence,
        whether or not any law is right. For the leading law, or the one given; None when nothing
        was measured twice."""
        fit = (entry or self.leader).fit
        off = -self._off(fit)  # how far y lies above the law
        if self.exact:
            told = self._share(off)
            return [(x, float(m), abs(float(m))) for x, m in zip(self.xs, told, strict=True)]
        if not (self.runs.variance or 0) > 0:
            return None
        far = self._reach_of_one() * self._errors(fit)
        most = self._share(np.abs(off) + far)
        return [(x, float(m), float(b))
                for x, m, b in zip(self.xs, self._share(off), most, strict=True)]  # fmt: skip

    def _reach_of_one(self) -> float:
        """Standard errors from a setting's mean to where y can be, at every setting at once."""
        return float(stats.t.isf(0.025 / len(self.rows), max(self.runs.error_dof, 1.0)))

    def _errors(self, fit) -> np.ndarray:
        """The standard error of each measured setting's mean, about a law."""
        centre = np.asarray(predict_covariance(fit, self.xs)[0], dtype=float)
        counts = np.array([o.n for o in self.rows], dtype=float)
        return np.sqrt(self._spread(fit, centre) / counts)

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
        own = [o for o in self.rows if o.x == x and o.n > 1] or [
            min(self.rows, key=lambda o: abs(self.menu.at(o.x) - self.menu.at(x)))
        ]
        one = float(self.runs.variance or 0.0)
        if self.space != "log":
            one /= max(abs(own[0].y), FLOOR * self.largest) ** 2
        return one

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
        return {x: self.one_run(x) * (far / r) ** 2 for x, r in zip(self.xs, room, strict=True)}

    def route(
        self, goal: str, unit: int, most: float, allowed: np.ndarray, cost: np.ndarray,
        level: float | None = None,
    ) -> Route:  # fmt: skip
        """The route to a goal (module docstring) through the `allowed` settings, `unit` runs or
        more at a time, costing at most `most`; `cost` is what one run costs at each setting, and
        `level` how well y is to be known. An outcome that repeats exactly is measured once at a
        setting, and not again."""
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
                half = self._half(centre, sd, bic - bic.min() < margin)
                there = bool(np.max(half) <= 0.95 * want)
            if there or used >= most:
                return Route(goal, steps, used, there)
            # longer steps on a longer route
            n = 1 if self.exact else unit * max(1, taken // (6 * unit))
            total = np.maximum(sd**2 + self.variance / n, 1e-300)
            gap = truth[None] - centre
            gain = gap**2 / total
            if goal == "name":
                part = np.minimum(gain / np.maximum(need - grown, 1e-12)[:, None], 1.0)
                nearer = self._nearer(centre, cov, sd, total, gap, at)
                part = np.where(richer[:, None], np.maximum(part, nearer), part)
                score = np.sum(part[still], axis=0)
            else:
                score = self._narrower(half, centre, cov, sd, bic, total, gap, gain)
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
        now = max(float(np.max(half)), 1e-300)
        old, new = np.mean((half / now) ** 6), np.mean((new / now) ** 6, axis=0)
        return (np.log(np.maximum(old, 1e-300)) - np.log(np.maximum(new, 1e-300))) / 6


def _as_rich(one, other) -> bool:
    return one.n_constants == other.n_constants and one.name != other.name


def _largest_sum(z: np.ndarray) -> np.ndarray:
    """For each row, the largest of |sum| / sqrt(length) over one to `STRETCH` neighbours."""
    total = np.cumsum(np.concatenate([np.zeros((len(z), 1)), z], axis=1), axis=1)
    best = np.zeros(len(z))
    for length in range(1, min(STRETCH, z.shape[1]) + 1):
        sums = np.abs(total[:, length:] - total[:, :-length]) / math.sqrt(length)
        best = np.maximum(best, np.max(sums, axis=1))
    return best
