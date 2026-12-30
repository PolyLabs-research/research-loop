"""How runs scatter, and laws fitted with it, for `lab go`.

Kepler (kepler.runs) lets a run's variance be a power of its setting's mean, fitted to the runs. It
takes a law's constants from a fit weighted by the numbers of runs, and works out its score from
the variances. Over a fixed set of settings that is a careful choice. `lab go` puts most of its runs
where they tell laws apart, and there it goes wrong in three ways, which this module mends.

**The constants are the best ones for the score.** A reading proportional to x with the same error
everywhere scatters far more, as a share of it, where x is small. Weighted by numbers of runs, a
straight line is pulled about by those settings and then blamed for missing the quiet ones; a law
with one more constant is not, and the true one was ruled out in 6 of 18 such questions. Here every
setting's mean is weighted by its own variance, the one the score is worked out with.

**A setting's own runs have a say in its variance.** A power of the mean cannot describe an outcome
that levels off (a percentage near 100 hardly scatters). When the settings' own scatter disagrees
with the power by more than chance allows (1%), each setting's variance becomes a mean of the two,

    v = (d f + nu s^2) / (d + nu),

with f the power's, s^2 the setting's own on nu degrees of freedom, and d what the power is worth,
worked out from how far the settings disagree with it (Smyth's moderated variance, 2004). Unlike
his, the power is fitted to s^2 and not to its log. One wild setting then makes the ones beside it
look noisy, which costs runs; but s^2 is right on average whatever the runs' distribution, where the
log of a few runs' s^2 is far too low for an outcome that is mostly the same and rarely not. With
the log, 50 of 300 true laws failed their held-out test on such an outcome.

**Visits may differ.** Runs made in one round can share an error that runs made in another do not:
the instrument was set up anew, the machine was busy. When runs of the same setting made at
different times differ by more than runs made together (1 in 1,000), each visit is given an error of
its own, and a setting's mean is known no better than its visits allow (`visit`). All settings of
one round may share such an error, which no run at another of them averages away; so what is said of
a law's constants and of y takes it to be shared (`common`), and whether a law fits is asked as if
it were not, which is the more lenient there. When what a setting gives goes with when it was
measured, the experiment drifts, and no law of x describes it (`drift`).

The tests are made by simulation, as Kepler's are: means drawn about the law, the settings' scatter
drawn about their variances, the variances worked out again, and the statistic with them.

**A law may be at its limit.** The settings on either side of a step do not say how y goes between
them, and Kepler names such gaps (`Fit.gaps`). The law stands, and y is as good as unknown there
(`predicted`): that sends the next runs into the gap. No test counts what a run in it gave
(`judge`).
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Sequence

import numpy as np
from kepler import Fit, Runs, covariance_parts, fit, information, predict_covariance
from kepler.fitting import _influence, _on_link, as_good_at, at_its_limit, directions, in_columns
from kepler.runs import _covariate, _function_dof, _variance_fit, not_said, without_the_open
from scipy import optimize, special, stats

from research_loop.menu import number

DRAWS = 4000  # simulated sets of runs
STRETCH = 5  # the most neighbouring settings whose misses are added up
UNLIKE = 0.01  # how sure to be that a power of the mean does not describe the settings' scatter
VISITS = 0.001  # and that visits differ
SINGLE = 0.05  # and the same where single settings speak for themselves (`Scatter.looser`)
DIFFERENT, MANY = 3, 5  # values, or settings with one of two, that say y repeats exactly


# each setting's runs by the measurement that made them; each run as (its place in the order that
# all runs were made in, y)
Visits = dict[float, dict[object, list[tuple[int, float]]]]
MOST_ABOVE = 2.0  # times the largest scatter that any setting's runs show: no power goes beyond
WITHIN = 1.96  # standard errors that a bound is: 95% of what may be lies nearer
FEW_SCATTER = 2.0  # what a power is worth when few settings scatter and it does not describe them


class Scatter:
    """One run's variance at each setting of some runs, on the fit scale (`variance`), and the
    variance of each setting's mean (`per`). `one`: what the settings are counted in, when they are
    whole numbers of a step."""

    def __init__(
        self, runs: Runs, follows: bool = True, visits: Visits | None = None,
        one: float | None = None,
    ) -> None:  # fmt: skip
        self.runs, self.one = runs, one
        self.counts = runs.counts.astype(float)
        self.nu = self.counts - 1.0
        self.own = np.where(self.nu > 0, runs.within / np.maximum(self.nu, 1.0), 0.0)
        z = _covariate(runs.space, runs.centre) if follows else None
        self.follows = z is not None
        self.z = np.zeros(runs.settings) if z is None else z
        a, b, zbar = _variance_fit(self.own, self.z, self.nu)
        self.a, self.b, self.zbar = float(a), float(b), float(zbar)
        self.rng = np.random.default_rng([runs.settings, int(np.sum(self.counts)), 17])
        self.prior = self._smyth() if follows and self._unlike() else math.inf
        self.variance = self._moderated(self.function(self.z), self.own)
        self.told = (0.0, 0.0, 0.0)  # what the visits show of an error of their own (`_visits`)
        visit, self.visit_p, self.visit_guess = self._visits(visits or {})
        self._made = visits or {}
        self._take(visit)

    @classmethod
    def of(cls, runs: Runs, follows: bool = True, visits=None, one=None) -> Scatter | None:
        """None where nothing scatters: one run a setting, or runs that repeat exactly."""
        return cls(runs, follows, visits, one) if (runs.variance or 0.0) > 0 else None

    def _take(self, visit: float) -> None:
        """Give every visit an error of its own, of variance `visit`."""
        # what share of each setting's mean each visit made: `common` is the visits' error that two
        # settings have in common, `shares` what is left of it in a mean over visits of unlike sizes
        made = _made_by(self._made if visit else {}, self.runs.x)
        self.visit, self.shares = visit, np.sum(made**2, axis=1)
        self.common = visit * (made @ made.T) * (1 - np.eye(self.runs.settings))
        self._drawn: tuple[np.ndarray, np.ndarray] | None = None

    def looser(self, sure: float = SINGLE) -> Scatter:
        """The same, where visits are taken to have an error of their own as soon as that shows at
        `sure`. A law's constants are made of many visits; what rests on single settings, visited a
        time or two each, has such an error in full."""
        if self.visit or self.visit_p >= sure:
            return self
        out = object.__new__(Scatter)
        out.__dict__.update(self.__dict__)
        out._take(self.visit_guess)
        return out

    # ---- the variances ---------------------------------------------------------------------------

    def function(self, z: np.ndarray) -> np.ndarray:
        """The power of the mean: one run's variance where the (log of the) mean is z, and never
        far above what the runs of any setting show."""
        top = math.log(MOST_ABOVE * max(float(np.max(self.own)), 1e-290))
        return np.exp(np.clip(self.a + self.b * (z - self.zbar), -690, top))

    def _moderated(self, f: np.ndarray, own: np.ndarray) -> np.ndarray:
        if math.isinf(self.prior):
            return f
        return (self.prior * f + self.nu * own) / (self.prior + self.nu)

    def _unlike(self) -> bool:
        """Whether the settings' own scatter disagrees with the power of the mean by more than
        chance has it."""
        here = self.nu > 0
        nu, own, z = self.nu[here], self.own[here], self.z[here]
        if len(nu) < 5:
            return False

        def apart(s2: np.ndarray, f: np.ndarray) -> np.ndarray:
            r = np.maximum(s2 / f, 1e-12)
            return np.sum(nu * (r - 1 - np.log(r)), axis=-1)

        f = self.function(z)
        drawn = f * self.rng.chisquare(nu, (1000, len(nu))) / nu
        a, b, zbar = _variance_fit(drawn, z, nu)
        again = np.exp(np.clip(a[:, None] + b[:, None] * (z - zbar), -690, 690))
        return (1 + np.sum(apart(drawn, again) >= apart(own, f))) / 1001 < UNLIKE

    def _smyth(self) -> float:
        """What the power is worth, as degrees of freedom: a setting's log s^2 spreads about it by
        more than its own few runs explain, and the excess says how little (Smyth's estimate)."""
        here = self.nu > 0
        nu, own, z = self.nu[here], self.own[here], self.z[here] - self.zbar
        level = special.digamma(nu / 2) - np.log(nu / 2)  # the mean of log s^2 / sigma^2
        spread = special.polygamma(1, nu / 2)
        seen = own > 0
        if np.sum(seen) < 5:
            return FEW_SCATTER

        def about_a_line(told: np.ndarray, at: np.ndarray) -> np.ndarray:
            g = np.column_stack([np.ones(len(z)), z if self.b != 0.0 else np.zeros(len(z))])
            root = np.sqrt(1 / spread[at])
            return g @ np.linalg.lstsq(g[at] * root[:, None], told * root, rcond=None)[0]

        # runs that agree by the coarseness of what was read say little: a fiftieth at the least
        line = about_a_line(np.log(own[seen]) - level[seen], seen)
        told = np.log(np.maximum(own, 0.02 * np.exp(line))) - level
        off = told - about_a_line(told, np.ones(len(nu), dtype=bool))
        spare = len(nu) / (len(nu) - 1 - (self.b != 0.0))
        more = float(np.average(off**2 * spare - spread, weights=1 / spread**2))
        if more <= 1e-3:
            return math.inf
        d = optimize.brentq(lambda d: special.polygamma(1, d / 2) - more, 1e-3, 1e7)
        return float(np.clip(d, 0.5, 1e6))

    def _visits(self, visits: Visits) -> tuple[float, float, float]:
        """(the variance of a visit's own error, 0 when none shows; how likely visits as unlike as
        these are if they have none; what the variance would be, whether it shows or not), from the
        settings that were visited twice or more."""
        place = {float(x): i for i, x in enumerate(self.runs.x)}
        q = first = total = squares = second = 0.0
        for x, many in visits.items():
            many = [np.array([y for _, y in v], dtype=float) for v in many.values() if len(v) >= 2]
            if len(many) < 2 or x not in place:
                continue
            if self.runs.space == "log":
                many = [np.log(v) for v in many]
            variance = self.variance[place[x]]
            weight = np.array([len(v) for v in many]) / variance
            means = np.array([np.mean(v) for v in many])
            q += float(np.sum(weight * (means - np.average(means, weights=weight)) ** 2))
            first += len(many) - 1
            total += float(np.sum(weight) - np.sum(weight**2) / np.sum(weight))
            squares += 1
            second += float(np.sum([len(v) - 1 for v in many]))
        self.told = (q, first, total)
        if first < 2 or squares < 2 or total <= 0:
            return 0.0, 1.0, 0.0
        p, guess = float(stats.f.sf(q / first, first, max(second, 1.0))), (q - first) / total
        return (max(0.0, guess) if p < VISITS else 0.0), p, max(0.0, guess)

    @property
    def per(self) -> np.ndarray:
        """The variance of each setting's mean."""
        return self.variance / self.counts + self.visit * self.shares

    def at_most(self, sure: float = 0.1) -> np.ndarray:
        """The variance of each setting's mean, were visits as unlike as the runs leave room for at
        that level; infinite when no setting was visited twice with more than one run."""
        q, first, total = self.told
        if not (first and total > 0):
            return np.full(self.runs.settings, math.inf)
        visit = max((q / stats.chi2.ppf(sure, first) - 1) * first / total, self.visit, 0.0)
        shares = np.sum(_made_by(self._made, self.runs.x) ** 2, axis=1)
        return self.variance / self.counts + visit * shares

    def only(self, keep: np.ndarray) -> Scatter:
        """The same scatter for some of the settings."""
        out = object.__new__(Scatter)
        out.__dict__.update(self.__dict__)
        for name in ("counts", "nu", "own", "z", "variance", "shares"):
            setattr(out, name, getattr(self, name)[keep])
        out.common = self.common[np.ix_(keep, keep)]
        r = self.runs
        out.runs = dataclasses.replace(
            r, x=r.x[keep], counts=r.counts[keep], centre=r.centre[keep], within=r.within[keep]
        )
        out._drawn = None if self._drawn is None else tuple(d[:, keep] for d in self._drawn)
        return out

    # ---- a law fitted ----------------------------------------------------------------------------

    def fit(self, law: str) -> Fit:
        """A law fitted to the settings' means, each weighted by its own variance. The Fit carries
        what a held-out test needs in `dispersion_design`, as Kepler's does."""
        runs, per = self.runs, self.per
        sd = np.sqrt(per)
        out = fit(law, runs.x, runs.y, sigma=sd * runs.y if runs.space == "log" else sd,
                  space=runs.space, absolute_sigma=True, inflate=False)  # fmt: skip
        if not out.success:
            return out
        whole = np.diag(per) + self.common
        try:
            _, link, g = _on_link(out, [runs.x])
            told, open_ = directions(out)  # what the settings tell of its constants, and what not
            influence = _influence(g, 1.0 / per, told)
            covariance, spread = influence.T @ whole @ influence, out.spread
            if told is not None:
                root = influence.T @ np.linalg.cholesky(whole)
                spread = np.column_stack([in_columns(root, told.shape[1]), open_])
                covariance = spread @ spread.T
        except np.linalg.LinAlgError as exc:
            why = f"its errors could not be worked out ({exc})"
            return dataclasses.replace(out, success=False, message=why)
        rss = float(np.sum((runs.centre - link) ** 2 / per))
        bic, aicc = information(rss, out.n_obs, out.n_fitted)
        # of the curve at the settings, and not of the constants: which of those knows the least
        # hangs on the unit of x (an amplitude is y where x is 1)
        dof = min(self._dof(row**2 * per) for row in g @ influence.T)
        return dataclasses.replace(
            out, covariance=covariance, spread=spread,
            rss=rss, neg2loglik=rss, bic=bic, aicc=aicc,
            stderr=tuple(math.sqrt(max(c, 0.0)) for c in np.diag(covariance)),
            noise_variance=float(runs.variance), error_dof=float(dof), noise_unit="run",
            dispersion_design=self._design(influence),
        )  # fmt: skip

    def _dof(self, parts: np.ndarray) -> float:
        """The degrees of freedom of a sum of the settings' variances with these parts in it
        (Satterthwaite): those of the power's two numbers, and, where the settings have a say of
        their own, of what each says."""
        whole = float(np.sum(parts))
        total = float(np.sum(self.nu))
        if not whole > 0:
            return total
        power = _function_dof(self.z, self.nu, self.zbar, parts, self.b != 0.0)
        if math.isinf(self.prior):
            return max(power, 1.0)
        own = float(np.sum((parts / whole) ** 2 / (self.prior + self.nu)))
        lean = float(np.average(self.prior / (self.prior + self.nu), weights=parts))
        return max(1.0 / (lean**2 / power + own), 1.0)

    def _design(self, influence: np.ndarray) -> dict:
        return {
            "kind": "values", "space": self.runs.space, "follows_mean": self.follows,
            "summary": "mean", "z": self.z.tolist(), "s2": self.own.tolist(),
            "nu": self.nu.tolist(), "counts": self.counts.tolist(), "a": self.a, "b": self.b,
            "zbar": self.zbar, "influence": influence.tolist(), "variance": self.variance.tolist(),
            "per": self.per.tolist(), "visit": self.visit, "visit_guess": self.visit_guess,
            "common": self.common.tolist() if self.visit else None,
            "prior": None if math.isinf(self.prior) else self.prior,
        }  # fmt: skip

    # ---- whether a law fits ----------------------------------------------------------------------

    def _simulated(self) -> tuple[np.ndarray, np.ndarray]:
        """(errors of the settings' means, the variance that each mean would be given), one row a
        simulated set of runs."""
        if self._drawn is None:
            per = self.per
            errors = self.rng.normal(size=(DRAWS, len(per))) * np.sqrt(per)
            nu = np.maximum(self.nu, 1.0)
            own = np.where(self.nu > 0, self.rng.chisquare(nu, (DRAWS, len(per))) / nu, 0.0)
            own = own * self.variance
            if math.isinf(self.prior):
                a, b, zbar = _variance_fit(own, self.z, self.nu)
                f = np.exp(np.clip(a[:, None] + b[:, None] * (self.z - zbar), -690, 690))
            else:
                f = self._moderated(np.broadcast_to(self.function(self.z), own.shape), own)
            self._drawn = errors, f / self.counts + self.visit * self.shares
        return self._drawn

    def asks(self, law_fit: Fit) -> list[float]:
        """Whether a law fits these settings, asked in up to three ways; each a chance, if the law
        is right, of misses as bad as these: of all of them together; of the largest sum over one
        to `STRETCH` neighbouring settings; and, where the settings are whole numbers of a step with
        three odd and three even ones among them, of odd ones that miss as differently from even
        ones."""
        runs = self.runs
        design = law_fit.dispersion_design or {}
        spare = runs.settings - (law_fit.n_constants - law_fit.loose)
        if spare < 1 or "influence" not in design:
            return []
        _, link, g = _on_link(law_fit, [runs.x])
        hat = g @ np.asarray(design["influence"], dtype=float).T
        errors, per = self._simulated()
        left = (errors - errors @ hat.T) / np.sqrt(per)
        seen = ((runs.centre - link) / np.sqrt(self.per))[None, :]
        if not np.all(np.isfinite(seen)):
            return [0.0]

        def chance(drawn: np.ndarray, told: float) -> float:
            return float((1 + np.sum(drawn >= told * (1 - 1e-12))) / (DRAWS + 1))

        out = [chance(np.sum(left**2, axis=1), float(np.sum(seen**2)))]
        if spare < 2:
            return out
        out.append(chance(largest_sum(left), float(largest_sum(seen)[0])))
        odd = self.odd()
        if odd is not None and min(np.sum(odd == 0), np.sum(odd == 1)) >= 3:
            weight = 1 / np.sqrt(self.per)  # of z: the mean miss of each kind, weighted
            of = [np.where(odd == r, weight, 0) / np.sum(weight[odd == r] ** 2) for r in (0, 1)]
            apart = of[1] - of[0]
            out.append(chance(np.abs(left @ apart), abs(float((seen @ apart)[0]))))
        return out

    def odd(self) -> np.ndarray | None:
        """1 for each setting that is an odd number of steps, 0 for an even one; None where they
        are not whole numbers of a step."""
        if self.one is None:
            return None
        told = [number(float(x), self.one) for x in self.runs.x]
        return None if None in told else np.array([n % 2 for n in told])


def predicted(law_fit: Fit, xs: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    """(a law at some settings, the covariance of its errors there), on the fit scale. For a law
    fitted by `Scatter.fit` from what each prediction owes to each fitted setting, and not by way
    of the errors of its constants: where two of those are hardly told apart, their covariance holds
    numbers far larger than the answer, which is then what is left of their last digits.

    Where the settings do not say how a law at its limit goes, its error is as large as whatever may
    happen there (`_may_be`: that is as far as y goes, so `WITHIN` standard errors) and as the
    errors on either side, and not without end: the law stands, and what is asked is how many runs
    there it takes."""
    centre, cov = _by_parts(law_fit, xs)
    if at_its_limit(law_fit) and np.any(unsaid := np.diag(cov) == math.inf):
        at, xs = np.flatnonzero(unsaid), np.asarray(xs, dtype=float)
        far = _may_be(law_fit, xs, centre)[at] / WITHIN
        cov[at, at] = far**2 + _beside(law_fit, xs[at])
    return centre, cov


def _by_parts(law_fit: Fit, xs: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    """`predicted`, with an error without end where the settings do not say how the law goes."""
    centre, cov = (np.asarray(v, dtype=float) for v in predict_covariance(law_fit, list(xs)))
    design = law_fit.dispersion_design or {}
    if "per" in design:
        fitted = np.asarray(design["per"], dtype=float)
        parts, own, _ = without_the_open(covariance_parts(law_fit, list(xs)), len(fitted))
        of = np.diag(fitted)
        if design.get("common") is not None:
            of = of + np.asarray(design["common"], dtype=float)
        unsaid = np.diag(cov) == math.inf
        cov = parts @ of @ parts.T
        cov[np.diag_indices(len(cov))] += np.where(unsaid, math.inf, own)
    return centre, cov


def _beside(law_fit: Fit, xs: np.ndarray) -> np.ndarray:
    """The larger variance of a law at the two settings on either side of each of these (of one
    of them, where a curve that passes the settings as well has no end at the other)."""
    out = np.zeros(len(xs))
    for low, high in law_fit.gaps:
        ends = np.diag(_by_parts(law_fit, [low, high])[1])
        most = float(np.max(np.where(np.isfinite(ends), ends, 0.0)))
        out = np.where((xs > low) & (xs < high), np.maximum(out, most), out)
    return out


def _may_be(law_fit: Fit, xs: np.ndarray, centre: np.ndarray) -> np.ndarray:
    """How far y may be from a law at its limit where the settings do not say how it goes, on the
    fit scale: as far as any curve that passes the settings as well as the law does is from it
    there, and between two settings no less than y changes by from one to the other."""
    out = np.zeros(len(xs))
    for low, high in law_fit.gaps:
        ends = predict_covariance(law_fit, [low, high])[0]
        inside = (xs > low) & (xs < high)
        out = np.where(inside, np.maximum(out, abs(float(ends[1] - ends[0]))), out)
    with np.errstate(all="ignore"):
        for there in as_good_at(law_fit, xs):
            out = np.fmax(out, np.abs(there - centre))
    # (a curve without end there: as far as makes no difference)
    return np.where((out > 0) & (out < math.inf), out, 1e3 * np.maximum(np.abs(centre), 1.0))


@dataclasses.dataclass(frozen=True)
class Drift:
    """Runs of one setting go with when they were made. `size`: how far apart, on the fit scale,
    the trend puts the earliest and the latest (upwards when positive); `settles`: most of the
    change came in the first half of the runs, as in a warm-up."""

    p: float
    size: float
    settles: bool


def drift(
    runs: Runs, variance: np.ndarray, visits: Visits, in_order: bool = True
) -> Drift | None:  # fmt: skip
    """Whether what a setting gives goes with when it was measured. Only runs of one setting are
    compared with each other, so nothing is taken for granted about x. The trend is a line in the
    run's place in time and in its logarithm, which follows a slow change and a warm-up; it is
    looked for within measurements, where the settings are mixed, and between them, next to what is
    left of the differences once it is taken away: a visit with an error of its own is no drift.
    `in_order`: whether the runs of one measurement stand in the order they were made in; somebody
    who writes them down may have sorted them. None when there is too little to tell by."""
    place = {float(x): i for i, x in enumerate(runs.x)}
    last = max((t for many in visits.values() for v in many.values() for t, _ in v), default=0)
    if last < 2:
        return None
    clock = lambda t: np.column_stack([t / last, np.log1p(t)])  # noqa: E731
    within, between, lone, spare = [], [], 0, 0
    for x, many in visits.items():
        if x not in place or not (var := float(variance[place[x]])) > 0:
            continue
        means, weights = [], []
        for v in many.values():
            t, y = np.array([r[0] for r in v], dtype=float), np.array([r[1] for r in v])
            told = np.column_stack([np.log(y) if runs.space == "log" else y, clock(t)])
            means.append(np.mean(told, axis=0))
            weights.append(len(v) / var)
            within.append((told - means[-1]) / math.sqrt(var))
            lone += len(v) - 1
        w = np.array(weights)
        off = np.array(means) - np.average(means, axis=0, weights=w)
        between.append(off * np.sqrt(w)[:, None])
        spare += len(many) - 1

    def trend(parts: list, dof: int, least: float) -> tuple[float, np.ndarray, float]:
        """(p, the trend's two numbers, what is left of the spread, for each degree of freedom)"""
        if dof < 5:
            return 1.0, np.zeros(2), 0.0
        rows = np.concatenate(parts)
        beta = np.linalg.lstsq(rows[:, 1:], rows[:, 0], rcond=1e-9)[0]
        gone = float(np.sum((rows[:, 1:] @ beta) ** 2))
        left = max(float(np.sum(rows[:, 0] ** 2)) - gone, 0.0) / (dof - 2)
        size = max(left, least)
        return (float(stats.f.sf(gone / 2 / size, 2, dof - 2)) if size > 0 else 1.0), beta, left

    one = trend(within, lone if in_order else 0, 0.0)
    two = trend(between, spare, one[2])
    p, beta, _ = min(one, two, key=lambda told: told[0])
    first, middle, end = clock(np.array([1.0, (1 + last) / 2, last])) @ beta
    return Drift(min(1.0, 2 * p), end - first, abs(end - middle) < abs(middle - first) / 2)


def _made_by(visits: Visits, xs: Sequence[float]) -> np.ndarray:
    """What share of each setting's mean each visit made (settings by visits); one visit of its
    own for a setting that nothing is known of."""
    names = list(dict.fromkeys(v for many in visits.values() for v in many)) or [None]
    out = np.zeros((len(xs), len(names)))
    for i, x in enumerate(xs):
        for v, some in visits.get(float(x), {}).items():
            out[i, names.index(v)] = len(some)
    whole = np.sum(out, axis=1, keepdims=True)
    return np.where(whole > 0, out / np.maximum(whole, 1.0), 0.0)


def same_every_time(values: Sequence[float]) -> bool:
    """Whether these, each of them what all the runs of one setting gave, show that y repeats
    exactly: three different values, or two at no fewer than MANY settings. (Where every setting
    gives the same, what differs may be a rare thing not yet seen. And an outcome that falls on one
    of two values by chance agrees with itself at so many settings, two runs at each and both
    values among them, in fewer than 1 in 25 cases.)"""
    different = len({f"{v:.9g}" for v in values})
    return different >= DIFFERENT or (different == 2 and len(values) >= MANY)


def without_repeats(law_fit: Fit, runs: Runs) -> list[float]:
    """The same question where no setting was measured twice, and the scatter of the settings about
    the law has to stand for that of the runs: only whether neighbours miss together, next to the
    misses' own size. Asked in two ways, each a chance if the law is right: of a sum over two to
    `STRETCH` neighbours as large as the largest, which sees a hump; and of the misses of all pairs
    of neighbours agreeing (or disagreeing) as much, which sees a bend over the whole range."""
    if not law_fit.success:
        return []
    _, link, g = _on_link(law_fit, [runs.x])
    if (told := directions(law_fit)[0]) is not None:  # (what the settings tell of its constants)
        g = g @ told
    n, k = runs.settings, g.shape[1]
    if n - k < 5:
        return []
    off = runs.centre - link
    if not (np.all(np.isfinite(g)) and np.all(np.isfinite(off))) or not np.any(off):
        return []
    size = np.max(np.abs(g), axis=0)  # (a column's size goes with the unit of its constant)
    g = g / np.where(size > 0, size, 1.0)
    left = np.eye(n) - g @ np.linalg.pinv(g)
    drawn = np.random.default_rng([n, k, 29]).normal(size=(DRAWS, n)) @ left.T

    drawn = drawn / np.sqrt(np.sum(drawn**2, axis=1, keepdims=True) / (n - k))
    seen = (off / np.sqrt(np.sum(off**2) / (n - k)))[None, :]
    chance = lambda at_least: float((1 + np.sum(at_least)) / (DRAWS + 1))  # noqa: E731
    hump, most = largest_sum(drawn, shortest=2), float(largest_sum(seen, shortest=2)[0])
    pairs = lambda z: np.sum(z[:, 1:] * z[:, :-1], axis=1)  # noqa: E731
    agree, told = pairs(drawn), float(pairs(seen)[0])  # (in units of the misses' own size)
    both = 2 * min(chance(agree >= told - 1e-12), chance(agree <= told + 1e-12))
    return [chance(hump >= most * (1 - 1e-12)), min(1.0, both)]


def largest_sum(z: np.ndarray, shortest: int = 1) -> np.ndarray:
    """For each row, the largest of |sum| / sqrt(length) over `shortest` to `STRETCH` neighbours."""
    total = np.cumsum(np.concatenate([np.zeros((len(z), 1)), z], axis=1), axis=1)
    best = np.zeros(len(z))
    for length in range(shortest, min(STRETCH, z.shape[1]) + 1):
        sums = np.abs(total[:, length:] - total[:, :-length]) / math.sqrt(length)
        best = np.maximum(best, np.max(sums, axis=1))
    return best


def errors_of(prediction: dict, new: Runs, visit: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Each new setting's standard error on the fit scale, as `judge` takes it, and the degrees of
    freedom behind it: from the scatter that the prediction was recorded with, at that setting's
    mean, and from the setting's own runs. `visit`: at least so much for the round's own error."""
    design, nu = prediction["dispersion_design"], new.counts.astype(float) - 1.0
    own = np.where(nu > 0, new.within / np.maximum(nu, 1.0), 0.0)
    z = _covariate(new.space, new.centre) if design["follows_mean"] else None
    z = np.full(new.settings, design["zbar"]) if z is None else z
    top = math.log(MOST_ABOVE * max(float(np.max(design["s2"])), 1e-290))
    f = np.exp(np.clip(design["a"] + design["b"] * (z - design["zbar"]), -690, top))
    worth = float(np.sum(design["nu"])) if design["prior"] is None else float(design["prior"])
    variance = (worth * f + nu * own) / (worth + nu) / new.counts + max(design["visit"], visit)
    return np.sqrt(variance), worth + nu


def judge(
    prediction: dict, x: Sequence[float], new: Runs, visit: float = 0.0,
    shows: tuple[float, Sequence[float]] | None = None,
) -> dict:  # fmt: skip
    """A recorded prediction (research_loop.analysis.prediction_body of a law fitted here) against
    new runs at the settings `x` of it: {"d2", "p", "m"}. The new settings' variances come from the
    power as it was recorded and from their own runs, as the fitted ones' do; every visit's own
    error is added, once as if each setting had its own and once as if the round shared one, and the
    larger p is told; and p comes from simulating the whole, the power fitted again among it.

    Of a law at its limit a prediction has an error of its own besides, and a setting where the
    fitted ones do not say how the curve goes is left out, with a note.

    `visit`: the least that a round's own error is taken for, whether or not it showed. `shows`:
    (alpha, what a share of y is at each setting, on the fit scale); then also "one" and "all", the
    shares by which y would have to be off, at whichever one of the settings or at all of them, for
    these runs to give p below alpha four times in five."""
    design = dict(prediction["dispersion_design"])
    design["visit"] = max(design["visit"], visit)
    at = [prediction["labels"].index(v) for v in x]
    fitted = np.asarray(design["per"], dtype=float)
    parts = np.asarray(prediction["parts"], dtype=float)[:, at]
    parts, alone_in, said = without_the_open(parts, len(fitted))  # new settings x fitted ones
    if not np.all(said):
        note = not_said([f"{v:g}" for v, known in zip(x, said, strict=True) if not known])
        if not np.any(said):
            return {"m": 0, "d2": None, "p": None, "note": note}
        keep = [i for i, known in enumerate(said) if known]
        some = {k: getattr(new, k)[keep] for k in ("x", "counts", "centre", "within")}
        new, x = dataclasses.replace(new, **some), [x[i] for i in keep]
        shows = shows and (shows[0], [shows[1][i] for i in keep])
        return {**judge(prediction, x, new, visit, shows), "note": note}
    centre = np.array([prediction["centre"][i] for i in at], dtype=float)
    m, counts = new.settings, new.counts.astype(float)
    nu = counts - 1.0
    own = np.where(nu > 0, new.within / np.maximum(nu, 1.0), 0.0)
    z = _covariate(new.space, new.centre) if design["follows_mean"] else np.zeros(m)
    z = np.zeros(m) + design["zbar"] if z is None else z
    top = math.log(MOST_ABOVE * max(float(np.max(design["s2"])), 1e-290))
    power = lambda a, b, zbar: np.exp(np.clip(a + b * (z - zbar), -690, top))  # noqa: E731
    f = power(design["a"], design["b"], design["zbar"])
    common = np.zeros((len(fitted), len(fitted)))
    if design.get("common") is not None:
        common = np.asarray(design["common"], dtype=float)
    # the power is worth no more here than the runs it came from; at a new mean, often less
    worth = float(np.sum(design["nu"])) if design["prior"] is None else float(design["prior"])

    def variance(s2: np.ndarray, f: np.ndarray) -> np.ndarray:
        return (worth * f + nu * s2) / (worth + nu) / counts + design["visit"]

    def covariance(per: np.ndarray, shared: float) -> np.ndarray:
        whole = parts @ (np.diag(fitted) + common) @ parts.T + shared * (1 - np.eye(m))
        cov = np.broadcast_to(whole, (len(per), m, m)).copy()
        cov[:, np.arange(m), np.arange(m)] += per + alone_in
        return cov

    def distance(d: np.ndarray, per: np.ndarray, shared: float) -> np.ndarray:
        solved = np.linalg.solve(covariance(per, shared), d[..., None])[..., 0]
        return np.einsum("ij,ij->i", d, solved)

    if not (np.all(np.isfinite(centre)) and np.all(np.isfinite(parts))):
        return {"m": m, "d2": None, "p": None, "note": "the prediction was not finite there"}
    chi = lambda n: np.where(  # noqa: E731
        n > 0, rng.chisquare(np.maximum(n, 1), (DRAWS, len(n))) / np.maximum(n, 1), 0
    )
    told = []
    try:
        for shared in dict.fromkeys((0.0, design["visit"] if m > 1 else 0.0)):
            rng = np.random.default_rng([m, int(np.sum(counts)), 23])
            off, true = (new.centre - centre)[None, :], variance(own, f)
            d2 = float(distance(off, true[None, :], shared)[0])
            again = f
            if design["prior"] is None:
                nu_fit, z_fit = (np.asarray(design[k], dtype=float) for k in ("nu", "z"))
                scattered = np.asarray(design["variance"]) * chi(nu_fit)
                a, b, zbar = _variance_fit(scattered, z_fit, nu_fit)
                again = power(a[:, None], b[:, None], zbar)
            one = np.maximum(true - design["visit"], 1e-300) * counts
            root = np.linalg.cholesky(np.diag(fitted) + common + 1e-12 * np.diag(fitted))
            together = rng.normal(size=(DRAWS, 1)) * math.sqrt(shared)
            alone = rng.normal(size=(DRAWS, m)) * np.sqrt(np.maximum(true - shared, 0.0))
            errors, per = rng.normal(size=(DRAWS, len(fitted))) @ root.T, variance(
                one * chi(nu), again)  # fmt: skip
            off = (alone + together) - errors @ parts.T
            if np.any(alone_in):
                off = off + rng.normal(size=(DRAWS, m)) * np.sqrt(alone_in)
            drawn = distance(off, per, shared)
            p = float((1 + np.sum(drawn >= d2 * (1 - 1e-12))) / (DRAWS + 1))
            told.append({"m": m, "d2": d2, "p": p})
            if shows:
                told[-1] |= _would_show(off, drawn, covariance(per, shared), *shows)
    except np.linalg.LinAlgError:
        return {"m": m, "d2": None, "p": None, "note": "the errors there could not be worked out"}
    out = max(told, key=lambda one: one["p"])
    if shows:  # (the more careful of the two ways for each)
        out |= {k: max(t[k] for t in told) for k in ("one", "all")}
    return out


def _would_show(
    off: np.ndarray, drawn: np.ndarray, cov: np.ndarray, alpha: float, size: Sequence[float]
) -> dict:  # fmt: skip
    """How far off y has to be for simulated runs (`off`: their distances from what was said, with
    `drawn` the statistic of each, and `cov` what each would be judged by) to be told from a right
    answer at `alpha` in four cases of five: at whichever one of the settings, and at all of them
    the same way. In what a share of y is at each setting (`size`)."""
    limit, inverse = float(np.quantile(drawn, 1 - alpha)), np.linalg.inv(cov)
    pull = np.einsum("ij,ijk->ik", off, inverse)

    def needed(way: np.ndarray) -> float:
        """How far along `way`; the statistic of each set of runs is a parabola in that."""
        b, c = 2 * pull @ way, np.einsum("j,ijk,k->i", way, inverse, way)
        missed = lambda t: 0.8 - float(np.mean(drawn + t * (b + t * c) >= limit))  # noqa: E731
        top = 4.0 * math.sqrt(limit / float(np.median(c)))
        while missed(top) > 0 and top < 1e6:
            top *= 2.0
        return float(optimize.brentq(missed, 0.0, top, xtol=1e-6 * top)) if missed(top) <= 0 else (
            math.inf)  # fmt: skip

    size = np.asarray(size, dtype=float)
    return {"one": max(needed(way) for way in np.diag(size)), "all": needed(size)}
