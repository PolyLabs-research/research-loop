"""Fit, predict, judge, and check that a verdict does not hang on a few settings.

This is lattice-lab's analysis with any x and y in place of torus sizes and settling times, and
with its error bars made by Kepler from the runs (kepler.runs), which keeps the tests honest
when there are few runs at each setting.

Errors. On the fit scale (log y in log space, y otherwise) each run is taken to scatter about
the law with one standard deviation s at every setting. s is estimated from where it can be:

    runs      two or more runs somewhere: the scatter of the runs about their own setting's
              mean, pooled over the settings, on N - K degrees of freedom. It does not depend
              on any law, so every law is fitted and ranked with the same errors
    scatter   one run at each setting and no error given: the scatter of the settings about
              each law, on K - k degrees of freedom, which takes that law to be right
    given     one run at each setting, each with a standard error the experiment reported:
              taken as exact

A setting's mean has standard error s / sqrt(n). Why not each setting's own scatter, as
lattice-lab did: with four runs it is off by a factor of 1.6 either way one time in ten, and an
error bar built from it and treated as exact makes a true law fail its held-out test several
times as often as the nominal rate (16 times as often at three runs; Kepler's
benchmark/calibration.py measures it).

Fitting. Each candidate law is fitted with Kepler to the settings' means, weighted by their
counts. In log space (the default when every run is positive) the scatter is relative, which
suits values spanning decades.

Predictions. Before a held-out setting is measured, every eligible law's prediction there is
written to the ledger: the value on the fit scale, a 95% band, the covariance of its
predictions at all the chosen settings (they share the same constants and err together), and
the estimate of s with its degrees of freedom. Everything the held-out test will use, except
the measurements themselves, is then on record.

Judging. A law's held-out test compares its recorded predictions with the new settings' means,
jointly: d^2 = r^T (C + s^2 D)^-1 r with C the predictions' covariance and D = diag(1 / n).
With s estimated, d^2 / m follows F(m, nu); with errors given, d^2 follows chi-square(m). A
p-value below `alpha` (0.01 by default) rejects the law. An incomplete setting is left out.

A law at its limit. Where y jumps between two settings, a step passes them the better the
steeper it is: the runs only bound such a constant, and leave open how y goes between the two
(Kepler says so). The law's prediction has no band there; nor has it beyond the last setting, when
that alone sees y rise. It is not tested at such a held-out setting (`says_nothing`); but when no
curve of the law goes through what was measured there as well as through the rest, it is rejected
all the same (`asked_again`). A law that says nothing at any held-out setting is not tested, and
nothing is said against it.

The decision (`decide`). Nothing held out was measured: inconclusive. Every law rejected: none
fits (the true law is outside the library, or the data are odd), unless one that could not be
tested fits everything measured, or may, for with one run a setting nothing says whether it does
(`refused`): inconclusive. Otherwise the surviving laws
are refitted to all the data and ranked by BIC with an Occam window; the best is named,
"found", only when every other survivor is either `decisive_bic` points worse, or richer and
practically the same law over the measured settings (within +-`equivalence` of the best
everywhere, with 95% confidence). Otherwise inconclusive; and so is it while a law that was
rejected, that could not be tested, or whose constants cannot be told, fits all the data that much
better than the best, and by more than chance gives a law with more constants (`outdone`).
Held-out tests decide which laws stay in play; BIC on all the data then picks among those that
passed.

Fragility. A found law is recomputed with the smallest setting dropped, the two smallest
dropped, and each fitted setting left out in turn. If any variant leads with another law, or
rejects the found one, the verdict is "fragile", not found. (A variant that says nothing at the
held-out settings, as when the setting beside a jump is left out, asks nothing: that is noted.)
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable, Sequence

import numpy as np
from kepler import (
    LAWS,
    Fit,
    Runs,
    Tallies,
    anchor_point,
    anchored_law,
    compare_sharing_runs,
    covariance_parts,
    fit,
    fit_runs,
    fit_tally,
    heldout_statistic,
    intervals,
    lack_of_fit,
    predict,
    predict_covariance,
    rank,
    sharing_verdict,
    summarise,
    tally_heldout_statistic,
    varying_heldout_statistic,
)
from kepler.fitting import (
    _on_link,
    at_its_limit,
    effective_sigma,
    judged_again,
    linear_in,
    own_scale,
    rate_of,
)
from kepler.joint import GroupFit
from kepler.likelihoods import rates_apart
from kepler.runs import MEDIAN_MIN_RUNS, _function_dof, median_error_dof
from kepler.tallies import FLOOR as LEAST_DISPERSION
from scipy import stats

from research_loop import own_laws
from research_loop.experiment import EQUAL, Observation
from research_loop.question import Question, xkey

Z95 = 1.959963984540054
RIGHT = 1e-6  # a law this near every exact outcome, as a share of it, is right
FLOOR = 0.1  # on the linear scale: a share of y, but of no less than this share of the largest y
BY_CHANCE = 0.05  # a richer law is held against the one that is found when chance does less often


def choose_space(question: Question, observations: Sequence[Observation]) -> str:
    """The question's space, or log when every run of every complete setting is positive.
    Counts and successes have their own scale (their likelihood's), and are linear here."""
    if question.data != "values":
        return "linear"
    if question.space != "auto":
        return question.space
    usable = [o for o in observations if o.complete]
    return "log" if usable and all(o.log_mean is not None for o in usable) else "linear"


def usable(observations: Sequence[Observation], space: str) -> list[Observation]:
    """The complete settings that have a mean on the fit scale, in order of x."""
    return sorted(
        (o for o in observations if o.complete and o.centre(space) is not None),
        key=lambda o: o.x,
    )


def _robust_runs(rows: Sequence[Observation], space: str, scale: float | None = None) -> Runs:
    """Huber locations with a shared scale (kepler.runs), from the runs' own values."""
    if any(o.values is None for o in rows):
        raise ValueError("a robust fit needs every run's value, and these observations lack them")
    x = [o.x for o in rows for _ in o.values]
    y = [v for o in rows for v in o.values]
    return summarise(x, y, space=space, robust=True, scale=scale)


def runs_of(
    observations: Sequence[Observation], space: str, robust: bool = False, summary: str = "mean"
) -> Runs:
    rows = usable(observations, space)
    if not rows:
        raise ValueError("no complete setting to fit")
    if robust:
        return _robust_runs(rows, space)
    if summary == "median":
        if any(o.values is None for o in rows):
            raise ValueError("a median needs every run's value, and these observations lack them")
        x = [o.x for o in rows for _ in o.values]
        y = [v for o in rows for v in o.values]
        return summarise(x, y, space=space, summary="median")
    within = [(o.log_within if space == "log" else o.within) or 0.0 for o in rows]
    if any(within):
        within = [w or _to_the_last_digit(o, space) for o, w in zip(rows, within, strict=True)]
    runs = Runs.from_summaries(
        [o.x for o in rows], [o.n for o in rows], [o.centre(space) for o in rows], within, space
    )
    if not runs.within.all() and last_digits(runs):  # (of a y that goes through 0: Kepler takes
        return dataclasses.replace(runs, within=np.zeros(len(rows)))  # some for rounding, not all)
    return runs


def last_digits(runs: Runs) -> bool:
    """Whether the runs of every setting differ by nothing but the last digits: by no more than
    `experiment.EQUAL` of the largest y."""
    size = 1.0 if runs.space == "log" else float(np.max(np.abs(runs.centre)))
    return bool(np.all(runs.within <= runs.counts * (EQUAL * size) ** 2))


def _to_the_last_digit(one: Observation, space: str) -> float:
    """The sum of squares of runs that count as equal, since they differ by no more than the last
    digits (`experiment.EQUAL`), where those of another setting differ by more: to take the one
    for exact and not the other would make the errors of all too small."""
    y = np.log(one.values) if one.values and space == "log" else np.array(one.values or [])
    return float(np.sum((y - np.mean(y)) ** 2)) if len(set(y)) > 1 else 0.0


def tallies_of(observations: Sequence[Observation], kind: str) -> Tallies:
    """Each complete setting's tally (kepler.tallies), from its observation."""
    rows = [o for o in observations if o.complete and o.total is not None]
    if not rows:
        raise ValueError("no complete setting to fit")
    return Tallies.from_summaries(
        kind, [o.x for o in rows], [o.n for o in rows], [o.total for o in rows],
        [o.size for o in rows], [o.pearson for o in rows], [bool(o.informative) for o in rows],
    )  # fmt: skip


def is_tally(law_fit) -> bool:
    return getattr(law_fit, "likelihood", "gaussian") in ("binomial", "poisson")


def given_errors(observations: Sequence[Observation]) -> bool:
    """One run at every setting, each with a standard error the experiment reported."""
    rows = [o for o in observations if o.complete]
    return bool(rows) and all(o.n == 1 and o.se is not None and o.se > 0 for o in rows)


def errors_from(law_fit: Fit) -> str:
    """Where a fit's error came from: "given", "runs" (pooled over the settings), "varying"
    (runs, with a variance that follows the setting's mean), "median" (the settings' medians,
    their errors pooled the same way), "scatter" or "tallies"."""
    if is_tally(law_fit):
        return "tallies"
    if law_fit.noise_unit == "median":
        return "median"
    if (getattr(law_fit, "dispersion_design", None) or {}).get("kind") == "values":
        return "varying"
    if law_fit.error_dof is not None and math.isinf(law_fit.error_dof):
        return "given"
    return "runs" if law_fit.weighted else "scatter"


def fit_laws(
    question: Question, laws: Sequence[str], observations: Sequence[Observation], space: str
) -> list[Fit]:  # fmt: skip
    """Kepler's fits; of a law that gives an exact outcome exactly with every stretch that it
    leaves open (`with_every_gap`)."""
    own_laws.register(question.own_laws)  # (another question may begin elsewhere)
    if question.data != "values":
        tallies = tallies_of(observations, question.data)
        return [fit_tally(law, tallies) for law in laws]
    rows = usable(observations, space)
    if given_errors(rows):
        x = np.array([o.x for o in rows])
        y = np.array([o.y for o in rows])
        sigma = np.array([o.se for o in rows])
        x_errors = {}
        if all(o.x_se is not None and o.x_se >= 0 for o in rows):
            x_errors = {"sigma_x": np.array([o.x_se for o in rows])}
        return [
            dataclasses.replace(
                fit(law, x, y, sigma=sigma, space=space, absolute_sigma=True, **x_errors),
                error_dof=math.inf,
            )
            for law in laws
        ]
    runs = runs_of(rows, space, robust=question.robust, summary=question.summary)
    varying = question.scatter == "varying" and question.summary == "mean"
    return [with_every_gap(_fit_one(law, runs, varying), rows, space) for law in laws]


def _fit_one(law: str, runs: Runs, varying: bool) -> Fit:
    """Kepler's fit. One whose errors are beyond the arithmetic (constants that send the law out
    of range) is a fit that failed, and does not end the question for the other laws."""
    try:
        return fit_runs(law, runs, varying=varying)
    except np.linalg.LinAlgError as exc:
        why = f"its errors could not be worked out ({exc})"
        return dataclasses.replace(fit_runs(law, runs), success=False, message=why)


def _no_scatter(rows: Sequence[Observation], space: str, left: float | None) -> bool:
    """Whether an outcome has no scatter: the runs of every setting are all the same, or, where none
    was run twice, what a law leaves of them (`left`: one's variance about it) is but the last
    digits. A scatter that is small beside y is one: a clock's 10 MHz are known to 0.01 Hz."""
    if any(o.n > 1 for o in rows) and not any(o.scatter(space) for o in rows):
        return True
    size = 1.0 if space == "log" else max(abs(o.centre(space)) for o in rows)
    return left is not None and math.sqrt(max(left, 0.0)) <= EQUAL * size


def to_a_millionth(
    law_fit: Fit, told: Sequence[float], seen: Sequence[float], space: str
) -> np.ndarray | None:
    """The variances of an exact outcome's values that a law gives exactly (`told` at each setting,
    for the outcome `seen`, on the fit scale): they are known to a millionth (`RIGHT`). None when it
    does not, or there is no fit."""
    told, seen = np.asarray(told, dtype=float), np.asarray(seen, dtype=float)
    size = np.abs(seen) if space != "log" else np.ones(len(seen))
    size = np.maximum(size, FLOOR * np.max(size))
    if not (law_fit.success and 0 < np.min(size)):  # (or y is 0 everywhere)
        return None
    return (RIGHT * size) ** 2 if np.max(np.abs(told - seen) / size) <= RIGHT else None


def with_every_gap(law_fit: Fit, rows: Sequence[Observation], space: str) -> Fit:
    """A law that gives an exact outcome exactly, with what the settings say of it when each is
    known to a millionth and no better: the errors of its constants; and, when it is at its limit,
    over which stretches between two of them they leave open how it goes (kepler's `Fit.gaps`), and
    which constants they only bound. By themselves the errors are those of rounding, and in the last
    digits the sides of a steep step seem to say where it is and how steep; but that y has such
    sides nobody knows."""
    if not _no_scatter(rows, space, law_fit.noise_variance):
        return law_fit
    xs, seen = [o.x for o in rows], [o.centre(space) for o in rows]
    per = to_a_millionth(law_fit, predict_covariance(law_fit, xs)[0], seen, space)
    return law_fit if per is None else with_errors(law_fit, xs, seen, per, space)


def with_errors(
    law_fit: Fit, xs: Sequence[float], seen: Sequence[float], per: np.ndarray, space: str
) -> Fit:
    """A law as it was fitted, with what the settings say of its constants when what they gave
    (`seen`, on the fit scale) has the variances `per`."""
    if not np.min(per) > 0:
        return law_fit
    x, y = np.array(xs, dtype=float), np.array(seen, dtype=float)
    again = judged_again(law_fit, x, y, per)
    if at_its_limit(again):
        return with_its_errors(again)
    y, sd = (np.exp(y), np.sqrt(per) * np.exp(y)) if space == "log" else (y, np.sqrt(per))
    known = _fitted(law_fit.name, x, {"y": y, "sigma": sd}, law_fit.params,
                    space=space, absolute_sigma=True)  # fmt: skip
    if known is None or not np.all(np.isfinite(known.covariance)):
        return law_fit
    # (its errors, and all that says how they are to be read: it may be at its limit)
    goes = ["covariance", "stderr", "spread", "loose", "gaps", "as_good", "curves"]
    goes += ["message"] * at_its_limit(known)
    return dataclasses.replace(law_fit, **{name: getattr(known, name) for name in goes})


def _fitted(
    law: str, x: np.ndarray, data: dict, start: Sequence[float] | None = None, **how
) -> Fit | None:
    """Kepler's fit of a law to rows with errors of their own; None for one that failed."""
    try:
        one = fit(law, x, **data, p0=start, **how)
    except np.linalg.LinAlgError:  # (as in `_fit_one`)
        return None
    return one if one.success and math.isfinite(one.rss) else None


def with_its_errors(law_fit):
    """A law at its limit (a Fit or a GroupFit) with the errors of its constants that go with what
    is said of it (`spread`)."""
    cov = np.asarray(law_fit.spread, dtype=float) @ np.asarray(law_fit.spread, dtype=float).T
    errors = tuple(float(v) for v in np.sqrt(np.diag(cov)))
    return dataclasses.replace(law_fit, covariance=cov, stderr=errors)


def scatter_summary(question: Question, observations: Sequence[Observation], space: str) -> dict:
    """How these settings' runs scatter on the fit scale, for the plan, the verdict and the
    report: whether a run's variance follows its setting's mean (the fitted power, and the
    chance of one this far from 0 if the settings scatter alike: kepler's `scatter_trend`),
    and the largest standard deviation over the smallest, beside the question's `scatter`.
    Empty where it does not apply."""
    if question.data != "values" or question.robust:
        return {}
    rows = usable(observations, space)
    if not rows or given_errors(rows):
        return {}
    runs = runs_of(rows, space)
    trend, alike = runs.scatter_trend(), runs.homogeneity()
    return {
        "mode": question.scatter,
        "settings": runs.settings,
        "power": None if trend is None else trend.power,
        "power_se": None if trend is None else trend.stderr,
        "trend_p": None if trend is None else trend.p,
        "sd_ratio": None if alike is None else alike.ratio,
    }


def prediction_body(
    law_fit: Fit, labels: Sequence[float], fit_obs: Sequence[Observation], space: str
) -> dict:
    """A law's predictions at the held-out settings, as the ledger records them: everything
    the held-out test will use except the measurements."""
    xs = [float(label) for label in labels]
    centre, cov = predict_covariance(law_fit, xs)
    y, low, high = predict(law_fit, xs)
    # the law's slope on the fit scale at each setting, for errors in x (fixed before the run)
    size = max((abs(o.x) for o in fit_obs), default=0.0) or 1.0
    steps = [1e-6 * (abs(x) or size) for x in xs]
    up, _ = predict_covariance(law_fit, [x + h for x, h in zip(xs, steps, strict=True)])
    down, _ = predict_covariance(law_fit, [x - h for x, h in zip(xs, steps, strict=True)])
    slopes = [(u - d) / (2 * h) for u, d, h in zip(up, down, steps, strict=True)]
    # for counts whose dispersion may grow, and values whose scatter follows the mean: what
    # recomputes the predictions' covariance under any dispersion or variances (a row per fit
    # setting, a column per label); None for every other fit
    parts = covariance_parts(law_fit, xs)
    return {
        "law": law_fit.name,
        "formula": law_fit.formula,
        "space": law_fit.space,
        "labels": xs,
        "x": xs,
        "centre": centre,
        "cov": cov,
        "y": y,
        "low": low,
        "high": high,
        "params": dict(zip(law_fit.param_names, law_fit.params, strict=True)),
        "stderr": dict(zip(law_fit.param_names, law_fit.stderr, strict=True)),
        "intervals": intervals(law_fit),
        "covariance": law_fit.covariance,
        "fit_n": law_fit.n,
        "bic": law_fit.bic,
        "r2_fit": law_fit.r2_fit,
        "errors": errors_from(law_fit),
        "noise_variance": law_fit.noise_variance,
        "error_dof": law_fit.error_dof,
        "noise_unit": law_fit.noise_unit,
        "robust_scale": getattr(law_fit, "robust_scale", None),
        "slopes": slopes,
        "likelihood": getattr(law_fit, "likelihood", "gaussian"),
        "dispersion_design": getattr(law_fit, "dispersion_design", None),
        "parts": None if parts is None else np.asarray(parts).tolist(),
        **({"gaps": [list(gap) for gap in law_fit.gaps]} if law_fit.gaps else {}),
        **with_bounds(law_fit),
        # (where next to nothing is expected, the error of its log may stand for the rate's own)
        **({"own_scale": own.tolist()} if np.any(own := own_scale(law_fit, xs)) else {}),
    }


def unsaid(gaps: Sequence[Sequence[float]] | None, x: float) -> bool:
    """Whether a setting lies where the fitted ones do not say how a law at its limit goes: between
    the two on either side of a jump (kepler's `Fit.gaps`, the "gaps" of a recorded prediction)."""
    return any(low < x < high for low, high in gaps or ())


def says_nothing(prediction: dict, label: float) -> bool:
    """Whether a recorded prediction says nothing of y at a held-out setting: it lies where the
    fitted ones leave open how the law goes (`unsaid`); or beyond the last of them, and the law may
    go anywhere from there: its error has no end."""
    if unsaid(prediction.get("gaps"), float(label)):
        return True
    at = [i for i, x in enumerate(prediction["labels"]) if xkey(x) == xkey(label)]
    error = {i: _finite(prediction["cov"][i][i]) for i in at if "cov" in prediction}
    return any(math.isfinite(_finite(prediction["centre"][i])) and not math.isfinite(v)
               for i, v in error.items())  # fmt: skip


def open_by(prediction: dict, x: float, largest: float) -> float:
    """The error of a recorded prediction at a setting, as a share of y (or of `FLOOR` of the
    largest, where y is less), for a law that gave an exact outcome exactly (to a millionth)
    wherever it was fitted: there may be more than one set of constants that does. 0 for any other
    law, and for what is no law (research_loop.joined)."""
    if "noise_variance" not in prediction:
        return 0.0
    size = 1.0 if prediction["space"] == "log" else largest or 1.0
    if not math.sqrt(max(prediction["noise_variance"] or 0.0, 0.0)) <= RIGHT * size:
        return 0.0
    if x not in prediction["labels"]:
        return 0.0
    i = prediction["labels"].index(x)
    if prediction["space"] != "log":
        size = max(abs(prediction["y"][i] or 0.0), FLOOR * size)
    return math.sqrt(max(prediction["cov"][i][i] or 0.0, 0.0)) / size


BOUND = "the data only bound "  # what kepler says of a law at its limit, and then which constants
OPEN = "the data do not say how it goes "  # and then between which settings
SEPARATED = "perfect separation"  # and of successes that go from never to always at once


def _bounds_told(message: str) -> list[str]:
    """The constants that a fit's message says that the data only bound."""
    told = [part for part in message.split("; ") if part.startswith(BOUND)]
    return told[0].removeprefix(BOUND).partition(": ")[0].split(", ") if told else []


def _left_open(law_fit) -> list[tuple[float, float]]:
    """The stretches between two settings that a law at its limit leaves open: kepler's `gaps`,
    of a Fit, or of all the groups of a GroupFit."""
    if isinstance(law_fit, GroupFit):
        return [gap for gaps in law_fit.gaps for gap in gaps]
    return list(law_fit.gaps)


def only_bounded(law_fit) -> list[str]:
    """The constants of a law at its limit (a Fit or a GroupFit) that the data only bound: those
    that it says itself (`Fit.message`); and those that hardly differ among the curves that are as
    good (`Fit.as_good`) beside what their own errors leave open. (A step between two settings lies
    somewhere between them. But at either it is level, wherever it lies, and by that alone it could
    lie anywhere.) And those that these curves have all along a stretch that is left open: a place
    in it, however far from 0. And of successes that go from never to always at once, all whose
    errors say nothing of them."""
    if SEPARATED in law_fit.message:
        told = zip(law_fit.param_names, law_fit.params, law_fit.stderr, strict=True)
        return [name for name, v, error in told if not error <= 100 * abs(v)]
    if not at_its_limit(law_fit):
        return []
    names = _bounds_told(law_fit.message)
    if law_fit.as_good:
        values, others = (np.array(v, dtype=float) for v in (law_fit.params, law_fit.as_good))
        with np.errstate(all="ignore"):
            far = np.max(np.abs(others - values), axis=0)
            loose = np.array(law_fit.stderr, dtype=float) > 10 * far
        some = loose & (far > 1e-6 * np.abs(values))
        least, most = np.min(others, axis=0), np.max(others, axis=0)
        for low, high in _left_open(law_fit):
            near = 0.1 * (high - low)
            some |= (low <= least) & (least <= low + near) & (high - near <= most) & (most <= high)
        names += [law_fit.param_names[i] for i in np.flatnonzero(some)]
    return [name for name in law_fit.param_names if name in names]


def bounded_to(law_fit) -> dict[str, tuple[float, float]]:
    """{each of these constants: (the least, the most) that it is among the curves as good}. One
    that is between the same two settings in all of them may be anywhere from the one to the
    other; any other that the fit itself names has no end."""
    out, endless = {}, _bounds_told(law_fit.message)
    for name in only_bounded(law_fit):
        i, out[name] = law_fit.param_names.index(name), (-math.inf, math.inf)
        told = [float(params[i]) for params in (law_fit.params, *law_fit.as_good)]
        for low, high in _left_open(law_fit):
            if low <= min(told) and max(told) <= high:
                out[name] = low, high
                break
        else:
            if law_fit.as_good and name not in endless:
                out[name] = min(told), max(told)
    return out


def with_bounds(law_fit) -> dict:
    """What the record of a fit keeps of that: {"bounded": [the constants]}, or {} for none."""
    names = only_bounded(law_fit)
    return {"bounded": names} if names else {}


def limit_of(law_fit) -> str:
    """The same in a sentence, as Kepler has it; "" when there are none."""
    names = only_bounded(law_fit)
    return f"{BOUND}{', '.join(names)}: the curve is at its limit there" if names else ""


def judge_prediction(
    question: Question, prediction: dict, heldout: Sequence[Observation], space: str
) -> dict:
    """The joint held-out test of one recorded prediction (see the module docstring)."""
    if prediction.get("likelihood") in ("binomial", "poisson"):
        return _judge_tallies(question, prediction, heldout)
    index = {xkey(label): i for i, label in enumerate(prediction["labels"])}
    rows = sorted((o for o in usable(heldout, space) if xkey(o.label) in index), key=lambda o: o.x)
    skipped = [o.label for o in heldout if not o.complete]
    result = {"law": prediction["law"], "m": len(rows), "skipped": skipped}
    untested = {**result, "status": "untested", "d2": None, "p": None, "inside": 0, "points": []}
    if not rows:
        missing = [o for o in heldout if o.complete and o.centre(space) is None]
        why = "a held-out value was not above zero, in a log-space fit" if missing else ""
        return {**untested, "note": why} if why else untested
    at, xs = [index[xkey(o.label)] for o in rows], [o.x for o in rows]
    centre = np.array([prediction["centre"][i] for i in at], dtype=float)
    cov = np.array([[prediction["cov"][i][j] for j in at] for i in at], dtype=float)
    scale = prediction.get("robust_scale")
    if scale is not None:  # held-out runs summarised with the fit's own scale, fixed beforehand
        observed = _robust_runs(rows, space, scale=scale).centre
    else:
        observed = np.array([o.centre(space) for o in rows], dtype=float)
    errors = prediction.get("errors", "runs")
    if errors == "given":
        if not all(o.se for o in rows):
            return {**untested, "note": "the held-out settings report no errors of their own"}
        se = np.array([o.se / o.y if space == "log" else o.se for o in rows])
        slopes = prediction.get("slopes")
        if slopes is not None and all(o.x_se is not None for o in rows):
            # errors in x carried into y through the law's slope, recorded before the run
            slope = np.array([slopes[i] for i in at], dtype=float)
            se = np.sqrt(se**2 + (slope * np.array([o.x_se for o in rows])) ** 2)
        if not np.all(np.isfinite(se)):
            return {**untested, "note": "the prediction was not finite at these settings"}
        test = heldout_statistic(
            centre, cov, observed, [1] * len(rows), None, None, xs, variances=se**2
        )
    elif errors in ("varying", "median"):
        # a variance that follows the setting's value: fitted again to the fit settings'
        # estimates (recorded with the prediction) and these, and the p by simulation
        # (kepler.runs); for medians the estimates are their Maritz-Jarrett errors
        parts = np.asarray(prediction["parts"], dtype=float)[:, at]
        new = runs_of(rows, space, summary="median" if errors == "median" else "mean")
        if errors == "median":
            observed = np.asarray(new.centre, dtype=float)
            own = np.asarray(new.own_variance, dtype=float)
            if not np.all(np.isfinite(own)) or np.any(own <= 0):
                note = "a held-out setting has too few runs for its median's error"
                return {**untested, "note": note}
        try:
            test = varying_heldout_statistic(centre, parts, new, prediction["dispersion_design"])
        except np.linalg.LinAlgError:
            # means that scatter about zero have no logarithm for the variance to follow, and the
            # fitted variances can then differ beyond what the arithmetic holds
            note = "the scatter does not follow the mean in any way that could be fitted"
            return {**untested, "note": f'{note}; ask with scatter = "pooled"'}
    else:
        unit = prediction.get("noise_unit")
        counts = [o.n for o in rows] if unit != "setting" else [1] * len(rows)
        test = heldout_statistic(
            centre, cov, observed, counts, prediction.get("noise_variance"),
            prediction.get("error_dof"), xs,
        )  # fmt: skip
    if not test.tested:
        return {**untested, "note": test.note, **_silent(prediction, rows)}
    points = []
    for k, (o, told) in enumerate(zip(rows, test.points, strict=True)):
        i = at[k]
        points.append(
            {
                "label": o.label,
                "observed": math.exp(observed[k]) if space == "log" else observed[k],
                "predicted": prediction["y"][i],
                "band_low": prediction["low"][i],
                "band_high": prediction["high"][i],
                "z": told["z"],
                "inside": bool(told["inside"]),
            }
        )
    return {
        **result,
        "m": test.m,
        "status": "consistent" if test.p >= question.alpha else "rejected",
        "d2": test.d2,
        "p": test.p,
        "reference": test.reference,
        "errors": errors,
        # (a setting that the prediction says nothing of is not tested, and counts as neither)
        "inside": sum(p["inside"] for p in points) - (len(rows) - test.m),
        "points": points,
        **({"note": test.note} if test.note else {}),
    }


def _silent(prediction: dict, rows: Sequence[Observation]) -> dict:
    """{"silent": True} for a prediction that says nothing at any of these settings."""
    return {"silent": True} if rows and all(says_nothing(prediction, o.label) for o in rows) else {}


def _judge_tallies(question: Question, prediction: dict, heldout: Sequence[Observation]) -> dict:
    """The held-out test of a law for a probability or a rate, from the recorded prediction
    (its centre and covariance on the logit or log scale, the dispersion and its degrees of
    freedom) and the held-out settings' tallies (kepler.tallies)."""
    kind = "successes" if prediction["likelihood"] == "binomial" else "counts"
    index = {xkey(label): i for i, label in enumerate(prediction["labels"])}
    rows = sorted(
        (o for o in heldout if o.complete and o.total is not None and xkey(o.label) in index),
        key=lambda o: o.x,
    )  # in the order kepler's summaries keep
    skipped = [o.label for o in heldout if not o.complete]
    result = {"law": prediction["law"], "m": len(rows), "skipped": skipped}
    untested = {**result, "status": "untested", "d2": None, "p": None, "inside": 0, "points": []}
    if not rows:
        return untested
    at = [index[xkey(o.label)] for o in rows]
    centre = np.array([prediction["centre"][i] for i in at], dtype=float)
    cov = np.array([[prediction["cov"][i][j] for j in at] for i in at], dtype=float)
    new = tallies_of(rows, kind)
    error_dof = prediction.get("error_dof")
    dispersion = prediction.get("noise_variance")  # 0 is a value (a dispersion through the origin)
    parts = prediction.get("parts")
    test = tally_heldout_statistic(
        kind, centre, cov, new, 1.0 if dispersion is None else dispersion,
        math.inf if error_dof is None else error_dof,
        design=prediction.get("dispersion_design"),
        parts=None if parts is None else np.asarray(parts, dtype=float)[:, at],
        on_own_scale=[own[i] for i in at] if (own := prediction.get("own_scale")) else None,
    )  # fmt: skip
    if not test.tested:
        return {**untested, "note": test.note, **_silent(prediction, rows)}
    points = []
    for k, o in enumerate(rows):
        i = at[k]
        point = test.points[k] if k < len(test.points) else {}
        points.append({
            "label": o.label, "observed": o.y, "predicted": prediction["y"][i],
            "band_low": prediction["low"][i], "band_high": prediction["high"][i],
            "z": point.get("z"), "inside": bool(point.get("inside", False)),
        })  # fmt: skip
    return {
        **result,
        "m": test.m,
        "status": "consistent" if test.p >= question.alpha else "rejected",
        "d2": test.d2, "p": test.p, "reference": test.reference, "errors": "tallies",
        "inside": sum(p["inside"] for p in points) - (len(rows) - test.m), "points": points,
        **({"note": test.note} if test.note else {}),
    }  # fmt: skip


CLOSENESS_LEVEL = 0.95  # every held-out setting's true value inside its interval at once


def own_interval(
    o: Observation, space: str, summary: str = "mean"
) -> tuple[float, float, float] | None:
    """(the setting's value on the fit scale, its standard error from its own runs, the degrees
    of freedom of that error): its runs' scatter over the root of their number, on n - 1; or the
    error a single run reported, taken as exact; or, for a median, the median of its runs and
    Maritz and Jarrett's error (Kepler's, corrected for its bias at few runs), on the degrees of
    freedom Kepler gives it. None when none of these is there."""
    value = o.centre(space)
    if value is None or not o.complete:
        return None
    if summary == "median":
        if not o.values or o.n < MEDIAN_MIN_RUNS:
            return None
        one = summarise([o.x] * len(o.values), o.values, space=space, summary="median")
        var = float(one.own_variance[0])
        dof = float(median_error_dof(o.n))
        return (float(one.centre[0]), math.sqrt(var), dof) if var > 0 else None
    if o.n >= 2:
        within = o.log_within if space == "log" else o.within
        if within is None or within <= 0:
            return None
        return value, math.sqrt(within / (o.n - 1) / o.n), float(o.n - 1)
    if o.se is not None and o.se > 0 and o.y:
        return value, (o.se / abs(o.y) if space == "log" else o.se), math.inf
    return None


def _relative(predicted: float, value: float, reach: float, space: str) -> tuple[float, float]:
    """(the prediction's miss as a share of the setting's value, the most it can miss the true
    value by as a share of it): `reach` is how far the true value can lie from `value` on the
    fit scale."""
    if space == "log":
        gap = abs(predicted - value) + reach
        return math.expm1(predicted - value), math.expm1(gap)
    gap = abs(predicted - value) + reach
    floor = abs(value) - reach
    miss = (predicted - value) / value if value else math.inf
    return miss, (gap / floor if floor > 0 else math.inf)


def _finite(value) -> float:
    """A recorded number, or NaN where the ledger holds none (a prediction that was not finite,
    which the ledger keeps as null): a law with such a prediction gets no bound."""
    return math.nan if value is None else float(value)


def closeness_of(
    rows: Sequence[tuple[object, dict, float, float, float]],
    centres: dict[str, dict],
    space: str,
    silent: dict[str, set] | None = None,
) -> dict | None:
    """How close each law's recorded predictions came to the held-out settings' true values.

    `rows`: (key, what to record of the setting, its value on the fit scale, its standard error
    from its own runs, the degrees of freedom of that error), one per held-out setting;
    `centres`: each law's recorded prediction on the fit scale, by the same keys.

    Each setting's true value lies within q standard errors of its measured value, with q
    Student's t for all the settings at once (Bonferroni: 1 - 0.05 / 2m for m settings). Those
    intervals do not depend on any law, so when they all hold, every law's bound holds: how far
    its recorded predictions can be from the truth is its observed miss plus that reach, at
    every setting, and the bounds of all the laws hold together with 95% confidence. The law
    whose bound is smallest is the closest. Where a law said nothing (`silent`: the keys of such
    settings, by law; see `says_nothing`) it has no miss: its bound is of the others, and it comes
    after the laws that spoke of them all. None without settings that say how uncertain they are."""
    m = len(rows)
    if m == 0:
        return None
    tail = (1.0 - CLOSENESS_LEVEL) / (2 * m)
    reach = [
        se * (float(stats.norm.isf(tail)) if math.isinf(dof) else float(stats.t.isf(tail, dof)))
        for _, _, _, se, dof in rows
    ]
    laws = []
    for law, centre in centres.items():
        still = (silent or {}).get(law, ())
        spoken = [(row, r) for row, r in zip(rows, reach, strict=True) if row[0] not in still]
        if not spoken or any(
            key not in centre or not math.isfinite(centre[key]) for (key, *_), _ in spoken
        ):
            continue
        points = []
        for (key, where, value, _, _), r in spoken:
            miss, bound = _relative(centre[key], value, r, space)
            points.append({**where, "miss": miss, "bound": bound})
        worst = max(points, key=lambda p: abs(p["miss"]))
        laws.append({
            "law": law,
            "worst_miss": worst["miss"],
            "bound": max(p["bound"] for p in points),
            "points": points,
            **({"silent": [row[1] for row in rows if row[0] in still]} if len(spoken) < m else {}),
        })  # fmt: skip
    if not laws:
        return None
    laws.sort(key=lambda e: ("silent" in e, e["bound"]))
    return {
        "level": CLOSENESS_LEVEL,
        "settings": m,
        "laws": laws,
        "closest": laws[0]["law"],
        "bound": laws[0]["bound"],
    }


def closeness(
    question: Question, predictions: dict[str, dict], heldout: Sequence[Observation], space: str
) -> dict | None:
    """closeness_of for one question's held-out settings (values with plain means only)."""
    if question.data != "values" or question.robust:
        return None
    rows = []
    for o in usable(heldout, space):
        own = own_interval(o, space, question.summary)
        if own is not None:
            rows.append((xkey(o.label), {"label": o.label}, *own))
    centres, silent = {}, {}
    for law, p in predictions.items():
        centres[law] = {xkey(x): _finite(c) for x, c in zip(p["labels"], p["centre"], strict=True)}
        silent[law] = {xkey(x) for x in p["labels"] if says_nothing(p, x)}
    return closeness_of(rows, centres, space, silent)


def nearness(
    question: Question, said: Sequence[dict], rows: Sequence[Observation], space: str,
    about: Sequence[float] | None, least: float,
) -> dict[str, float]:  # fmt: skip
    """The most that y can be from what each law (`said`: the bodies of its predictions) had written
    down of it, as a share of y, or of `least` where y is smaller: 95%, by the runs of each setting
    alone, for all the settings at once. `about`: the settings that this is asked of, when it is not
    all of them. The others were only come back to, with a few runs that show whether anything has
    changed; they count by no more than what they show to be off. One that a law had said nothing of
    (`says_nothing`) does not count for it."""
    if question.data != "values" or question.robust:
        return {}
    some = [(o, *own) for o in rows if (own := own_interval(o, space, question.summary))]
    asked = [about is None or o.x in about for o, *_ in some]
    if not any(asked):
        return {}
    reach = [
        float(stats.t.isf((1 - CLOSENESS_LEVEL) / 2 / asked.count(new), dof)) * error
        for (_, _, error, dof), new in zip(some, asked, strict=True)
    ]
    out = {}
    for body in said:
        told = {xkey(x): _finite(c) for x, c in zip(body["labels"], body["centre"], strict=True)}
        far = []
        for (o, value, *_), r, new in zip(some, reach, asked, strict=True):
            if says_nothing(body, o.label):
                continue
            size = 1.0 if space == "log" else 1 / (max(abs(value), least) or 1.0)
            off = abs(told.get(xkey(o.label), math.nan) - value)
            far.append((off + r if new else off - r) * size)
        if far and all(map(math.isfinite, far)):
            most = max(0.0, *far)
            out[body["law"]] = math.expm1(min(most, 700.0)) if space == "log" else most
    return out


def within_tolerance(question: Question, close: dict | None) -> str | None:
    """The law the question may name as approximate: the closest, when its bound is inside the
    question's tolerance (see Question.tolerance) and it said something of every setting."""
    if question.tolerance is None or not close or close["bound"] > question.tolerance:
        return None
    if "silent" in close["laws"][0]:
        return None
    return close["closest"]


def closeness_note(close: dict | None, tolerance: float | None = None) -> str:
    """One sentence: which law came closest and how close, for a verdict's note."""
    if not close or "silent" in close["laws"][0]:
        return ""
    bound = close["bound"]
    reach = "no finite bound" if not math.isfinite(bound) else f"within {bound:.1%}"
    text = (
        f"the closest, {close['closest']}, came {reach} of every held-out setting's true value "
        f"({close['level']:.0%}, every law at once)"
    )
    if tolerance is not None and math.isfinite(bound) and bound > tolerance:
        text += f", outside the question's tolerance of {tolerance:.1%}"
    return text


def misfit(
    question: Question, law: str, quiet: Sequence[float], rows: Sequence[Observation], space: str
) -> float | None:
    """How often a right law would miss by as much as `law` what came out at the settings `quiet`,
    of which it had said nothing: its misses there once it is fitted to everything measured
    (`rows`), in units of the runs' scatter and of what that fit leaves of such a miss (its
    constants give way to one: `_taken_up`). What it misses elsewhere is not theirs. Nor is by how
    much the squares grow with them, though of a law that is sure of its constants that is the same:
    rid of a setting in the jump, a step's edge takes up what chance did at the one beside it. Where
    no run was repeated, or every one gives the same, the unit is how the others lie about the law.
    None when it cannot be told."""
    own_laws.register(question.own_laws)
    late, rows = {xkey(x) for x in quiet}, usable(rows, space)
    new = np.array([xkey(o.label) in late for o in rows])
    x = np.array([o.x for o in rows], dtype=float)
    data, how, dof = _with_own_errors(question, law, rows, space)
    # (begun from where the others alone would have it too: it is not to be the worse for its start)
    alone = _fitted(law, x[~new], {name: v[~new] for name, v in data.items()}, **how)
    ends = [_fitted(law, x, data, start, **how) for start in (None, alone and alone.params)]
    whole = min((one for one in ends if one), key=lambda one: one.rss, default=None)
    if whole is None:
        return None
    off, error = _misses(whole, x, data)
    least = 0.0  # (of the others' misses: rounding is none)
    if dof is None:
        seen = np.log(data["y"]) if space == "log" else data["y"]
        finest = RIGHT if any(o.n > 1 for o in rows) else EQUAL
        least = (finest * (1.0 if space == "log" else float(np.max(np.abs(seen))))) ** 2
        unit = max(whole.rss / max(len(rows) - whole.n_constants, 1), least)
        if not unit:
            return 1.0  # (y is 0 everywhere, and so is the law)
        off, error, least = off / math.sqrt(unit), error * math.sqrt(unit), least / unit
        whole = judged_again(whole, x, seen, error**2)
    left, ways = np.linalg.eigh(np.eye(int(np.sum(new))) - _taken_up(whole, x, error)[new][:, new])
    asked = left > 1e-4  # (not where the others leave y open to a hundred errors and more)
    m = int(np.sum(asked))
    if not m:
        return 1.0
    more = float(np.sum((ways[:, asked].T @ off[new]) ** 2 / left[asked]))
    if dof is None:
        dof = len(rows) - m - (whole.n_constants - whole.loose)
        if dof < 1:
            return None
        more /= max((float(off @ off) - more) / dof, least)
    else:
        dof = float(np.min(dof[new]))
    return float(stats.chi2.sf(more, m) if math.isinf(dof) else stats.f.sf(more / m, m, dof))


def _with_own_errors(
    question: Question, law: str, rows: Sequence[Observation], space: str
) -> tuple[dict[str, np.ndarray], dict, np.ndarray | None]:
    """(the rows as Kepler's `fit` takes them, each with the error that the loop's fits of `law`
    give it; how it is to fit them; the degrees of freedom behind each of those errors: None, and
    every run with one of 1, where no run says how much one scatters)."""
    if question.data != "values":
        told, chance = tallies_of(rows, question.data), question.data == "successes"
        one = fit_tally(law, told)
        grows = (one.dispersion_design or {}).get("psi") or 0.0
        each = np.maximum(one.noise_variance + grows * told.mean_run, LEAST_DISPERSION)
        data = {"y": told.total / each, "trials" if chance else "exposure": told.size / each}
        how = {"likelihood": "binomial" if chance else "poisson"}
        return data, how, np.full(len(each), one.error_dof, dtype=float)
    how = {"space": space, "absolute_sigma": True}
    if given_errors(rows):
        data = {"y": np.array([o.y for o in rows]), "sigma": np.array([o.se for o in rows])}
        if all(o.x_se is not None and o.x_se >= 0 for o in rows):
            data["sigma_x"] = np.array([o.x_se for o in rows])
        return data, how, np.full(len(rows), math.inf)
    runs = runs_of(rows, space, robust=question.robust, summary=question.summary)
    one_run, dof = _one_run(question, law, rows, runs, space)
    sd = np.sqrt(one_run / runs.counts)
    return {"y": runs.y, "sigma": sd * runs.y if space == "log" else sd}, how, dof


def _misses(law_fit: Fit, x: np.ndarray, data: dict) -> tuple[np.ndarray, np.ndarray]:
    """(how far each row is from the law, in errors of its own; those errors, on the scale of the
    law's predictions). Of a tally the first is the root of what it adds to the deviance."""
    told, y = predict_covariance(law_fit, x)[0], data["y"]
    if is_tally(law_fit):
        chance = "trials" in data
        size = data["trials" if chance else "exposure"]
        with np.errstate(all="ignore"):
            rate, slope = rate_of(chance, told)
            return rates_apart(y / size, rate, size, chance)[0], 1.0 / np.sqrt(size * slope)
    log = law_fit.space == "log"
    error = data["sigma"] / y if log else data["sigma"]
    if "sigma_x" in data:
        error = effective_sigma(law_fit, x, data["sigma"], data["sigma_x"])
    return (told - (np.log(y) if log else y)) / error, error


def _taken_up(law_fit: Fit, x: np.ndarray, error: np.ndarray) -> np.ndarray:
    """How much a law fitted to the settings `x` moves at each of them (a row) for a miss of one
    error at another (a column). One at its limit does by the constants that it is linear in, the
    levels of a step: its edge, of which the runs do not say where it is, is taken to stay."""
    with np.errstate(all="ignore"):
        slopes = np.nan_to_num(_on_link(law_fit, [x])[2] / error[:, None], posinf=0.0, neginf=0.0)
    if at_its_limit(law_fit):
        slopes = slopes[:, linear_in(law_fit.param_expression, law_fit.param_symbols)]
    size = np.linalg.norm(slopes, axis=0)
    ways, much, _ = np.linalg.svd(slopes[:, size > 0] / size[size > 0], full_matrices=False)
    ways = ways[:, much > 1e-9]
    return ways @ ways.T


def _one_run(
    question: Question, law: str, rows: Sequence[Observation], runs: Runs, space: str
) -> tuple[np.ndarray, np.ndarray | None]:
    """(one run's variance at each setting, the degrees of freedom of each) as the loop's fits have
    it (`errors_from`): no matter of the law, though its fit is where Kepler keeps it. One that
    follows y is known less well at the largest y and the smallest. All alike, and None, where no
    run says how much one scatters."""
    design = {}
    if question.scatter == "varying" or question.summary == "median":
        design = fit_laws(question, [law], rows, space)[0].dispersion_design or {}
    if design.get("kind") == "values":
        z, nu, power, middle = np.array(design["z"]), design["nu"], design["b"], design["zbar"]
        known = [_function_dof(z, nu, middle, one, bool(power)) for one in np.eye(len(z))]
        return np.exp(design["a"] + power * (z - middle)), np.array(known)
    if runs.variance:
        return np.full(len(rows), runs.variance), np.full(len(rows), float(runs.error_dof))
    return np.ones(len(rows)), None


def asked_again(
    question: Question, test: dict, quiet: Sequence[str], chance: Callable[[], float | None]
) -> dict:
    """The test of a law that had said nothing of some of the held-out settings (`quiet`, in words;
    see `says_nothing`), with what came out there: do any constants of its own fit that and the
    rest? `chance`: how often a right law would miss it by as much (`misfit`). One that has none is
    rejected."""
    if test["status"] == "rejected" or not quiet:
        return test
    p = chance()
    if p is None or p >= question.alpha:
        return test
    where = ", ".join(quiet)
    note = (
        f"nothing was said of {where} beforehand, and no constants fit what came out there as well "
        f"as the rest (p = {p:.2g})"
    )
    kept = {k: v for k, v in test.items() if k != "silent"}
    return {**kept, "status": "rejected", "p": p, "note": note, "refuted_at": list(quiet)}


def not_asked(
    question: Question, laws: Sequence[str], fit_obs: Sequence[Observation],
    rows: Sequence[Observation], space: str,
) -> list[str]:  # fmt: skip
    """Those of the laws that predicted nothing because the data only bound how sharp they are
    (successes that go from never to always, or back, from one setting to the next), and that all
    that was measured (`rows`) does not rule out."""
    if question.data != "successes":
        return []
    first = [f.name for f in fit_laws(question, laws, fit_obs, space) if SEPARATED in f.message]
    out = []
    for one in fit_laws(question, first, rows, space):
        lack = None
        if one.success and SEPARATED not in one.message:
            lack = lack_of_fit(one, tallies_of(rows, question.data))
        if one.success and (lack is None or lack.p >= question.alpha):
            out.append(one.name)
    return out


def gives_all(
    question: Question, law: str, rows: Sequence[Observation], space: str,
    start: Sequence[float] | None = None,
) -> bool:  # fmt: skip
    """Whether a law, fitted to everything measured of an outcome that repeats exactly, gives every
    value there is (to a millionth), with settings to spare. `start`: the constants that it had
    before; it is not to be the worse for where it begins (as in `misfit`). Where nothing was run
    twice, that it repeats shows in what the law leaves of the values: their last digits."""
    rows = [o for o in rows if o.centre(space) is not None]  # (a 0 on a log scale is in no fit)
    if question.data != "values" or not rows or any(o.n > 1 and o.scatter(space) for o in rows):
        return False
    x, seen = np.array([o.x for o in rows]), np.array([o.centre(space) for o in rows])
    y = np.exp(seen) if space == "log" else seen
    size = np.maximum(np.abs(y), (0.0 if space == "log" else FLOOR) * np.max(np.abs(y)))
    ends = fit_laws(question, [law], rows, space)
    if not np.any(y):  # (nothing ever happens: a group that was not treated)
        return any(one.success and np.max(np.abs(predict_covariance(one, x)[0])) <= EQUAL
                   for one in ends)  # fmt: skip
    if start is not None and np.min(size) > 0:
        ends.append(_fitted(law, x, {"y": y, "sigma": RIGHT * size}, start, space=space,
                            absolute_sigma=True))  # fmt: skip
    return any(
        one is not None and one.success and len(rows) > one.n_constants
        and _no_scatter(rows, space, one.noise_variance)
        and to_a_millionth(one, predict_covariance(one, x)[0], seen, space) is not None
        for one in ends
    )  # fmt: skip


def were_open(test: dict) -> dict:
    """The test of a law that was off at the held-out settings of an exact outcome, and that fitted
    to those as well gives every value there is (`gives_all`). When one setting has caught the last
    of a step's edge, steps of every steepness go through it, each with its place; and how far the
    others are from the one that was fitted, its errors do not tell. It is not refuted."""
    note = ("fitted to these settings as well it gives every value exactly: the others had left "
            "its constants open")  # fmt: skip
    return {**test, "status": "untested", "d2": None, "p": None, "inside": 0, "points": [],
            "silent": True, "were_open": True, "note": note}  # fmt: skip


def decide(
    question: Question,
    fit_obs: Sequence[Observation],
    heldout: Sequence[Observation],
    predictions: dict[str, dict],
    space: str,
) -> dict:
    """A round's verdict from the recorded predictions and the held-out measurements."""
    everything = usable([*fit_obs, *heldout], space)
    tests = []
    for law, p in predictions.items():
        quiet = [o.label for o in usable(heldout, space) if says_nothing(p, o.label)]
        test = asked_again(
            question, judge_prediction(question, p, heldout, space), [f"{x:g}" for x in quiet],
            lambda law=law, quiet=quiet: misfit(question, law, quiet, everything, space),
        )  # fmt: skip
        if test["status"] == "rejected":
            before = [p["params"][name] for name in LAWS[law].params]
            if gives_all(question, law, everything, space, before):
                test = were_open(test)
        tests.append(test)
    close = closeness(question, predictions, heldout, space)
    base = {
        "tests": tests,
        "survivors": [],
        "rivals": [],
        "leading": None,
        "law": None,
        "combined_ranking": None,
        "combined_fits": {},
        "closeness": close,
    }
    if not any(o.complete for o in heldout):
        return {
            **base,
            "verdict": "inconclusive",
            "note": "no held-out setting was measured completely, so nothing was tested",
        }
    if all(t["status"] == "untested" for t in tests):
        notes = sorted({t.get("note", "") for t in tests} - {""})
        return {
            **base,
            "verdict": "inconclusive",
            "note": "no law could be tested" + (f": {notes[0]}" if notes else ""),
        }
    survivors = [t["law"] for t in tests if t["status"] == "consistent"]
    missing = [law for law in question.laws if law not in predictions]
    if missing := not_asked(question, missing, fit_obs, everything, space):
        base["not_asked"] = missing
    if not survivors:
        why = f"(p < {question.alpha:g})"
        said = not_tested(base, tests, missing) or none_fits(question, base, close, why)
        return but_for_the_refused(question, said, predictions, [everything], space)
    combined = fit_laws(question, survivors, everything, space)
    ranking = rank(combined)
    base.update(
        survivors=survivors,
        combined_ranking=ranking.to_dict(),
        combined_fits={f.name: {**f.to_dict(), **with_bounds(f)} for f in combined},
    )
    if ranking.best is None:
        return {
            **base,
            "verdict": "inconclusive",
            "note": "the laws that passed held-out tests do not fit all the data together",
        }
    best = ranking.best
    xs = sorted({o.x for o in everything})
    rivals = [
        e.name
        for e in ranking.entries
        if e is not best
        and e.eligible
        and e.bic - best.bic < question.decisive_bic
        and (
            e.n_constants <= best.n_constants
            or not equivalent(e.fit, best.fit, xs, space, question.equivalence)
        )
    ]
    base.update(leading=best.name, rivals=rivals)
    if rivals:
        gaps = ", ".join(
            f"{e.name} {e.bic - best.bic:+.1f}" for e in ranking.entries if e.name in rivals
        )
        return {
            **base,
            "verdict": "inconclusive",
            "note": f"{best.name} leads, but {len(rivals)} rival(s) that also passed are too "
            f"close to rule out on all the data (BIC {gaps})",
        }
    if left := [*(t["law"] for t in tests if t.get("silent")), *missing]:
        again = rank(fit_laws(question, left, everything, space)).entries
        near = {e.name for e in again if near_or_unknown(e, best, question, missing)}
        silent = [t for t in tests if t["law"] in near]
        if told := not_tested(base, silent, [law for law in missing if law in near], best.name):
            return told
    also = []
    for e in ranking.entries:
        if e is best or e.name not in survivors:
            continue
        if not e.eligible:
            also.append(f"{e.name} also passed but does not fit all the data ({e.reason})")
            continue
        gap = e.bic - best.bic
        if gap >= question.decisive_bic:
            also.append(f"{e.name} also passed but fits all the data {gap:.1f} BIC points worse")
        else:
            also.append(
                f"{e.name} also passed and stays within {question.equivalence:.0%} of it "
                "at every measured setting"
            )
    note = f"{best.name} passed its held-out test; " + (
        "; ".join(also) if also else "every other law was rejected"
    )
    if best.fit.gaps:
        where = " and ".join(f"between {low:g} and {high:g}" for low, high in best.fit.gaps)
        note += f"; it leaves open how {question.y} goes {where}"
    return {**base, "verdict": "found", "law": best.name, "note": note}


def outdone(question: Question, decision: dict, everything) -> dict:
    """A round's verdict once every law was fitted to all that was measured (`everything`: Kepler's
    ranking of them). None is "found" while another fits all of it far better: one that was
    rejected, that nothing could be predicted from, or that no ranking takes because its constants
    cannot be told. Where no run says how much one scatters, a law's errors are how far the settings
    lie from it, and a poor one passes for expecting so little. (On a few such settings one with
    many constants is ahead by chance alone, and that is not held against it: `by_chance`.)"""
    if decision["verdict"] != "found":
        return decision
    law, status = decision["law"], {t["law"]: t["status"] for t in decision["tests"]}
    fits = {e.name: e for e in everything.entries if e.bic is not None and math.isfinite(e.bic)}
    if law not in fits:
        return decision
    ahead = {
        name: fits[law].bic - e.bic
        for name, e in fits.items()
        if not (name in decision["survivors"] and e.eligible)  # (those were compared: `decide`)
        and far_better(e, fits[law], question)
    }
    if not ahead:
        return decision
    why = {"rejected": "which was rejected", "consistent": "whose constants cannot be told"}
    told = " and ".join(
        f"{name}, {why.get(status.get(name), 'which could not be tested')}," for name in ahead
    )
    fit_, more = ("fit", " and more") if len(ahead) > 1 else ("fits", "")
    note = (
        f"{law} passed its held-out test, but {told} {fit_} all the data far better "
        f"(by {min(ahead.values()):.0f} BIC points{more})"
    )
    return {**decision, "verdict": "inconclusive", "law": None, "leading": None, "note": note}


def far_better(one, other, question: Question) -> bool:
    """Whether a law fits the same settings better than another by `decisive_bic` (both as Kepler
    ranks them), and not by what chance alone gives one with more constants."""
    return bool(
        one.fit.n > one.fit.n_constants
        and other.bic - one.bic >= question.decisive_bic
        and by_chance(other.fit, one.fit) < BY_CHANCE
    )


def by_chance(right: Fit, richer: Fit) -> float:
    """How often a law with more constants leaves by so much less of the data than the right one,
    where nothing but what a law leaves of them says how much they scatter (an F test). BIC does not
    see that: seven settings run once each had one of five constants ten points ahead of the true
    line in one draw of six."""
    more, left = richer.n_constants - right.n_constants, richer.n - richer.n_constants
    if more <= 0 or right.absolute_sigma or not richer.rss > 0:
        return 0.0
    return float(stats.f.sf((right.rss - richer.rss) / more / (richer.rss / left), more, left))


def near_or_unknown(entry, best, question: Question, missing: Sequence[str] = ()) -> bool:
    """Whether a law that was not tested may be as good as the best of those that passed, both
    fitted to all the data; and so may one that no fit to all of it was found for. Of one whose
    constants cannot be told it takes more: it has to be better. `missing`: laws that no ranking has
    as eligible (`not_asked`)."""
    if entry.bic is None or not math.isfinite(entry.bic):
        return True
    worse = entry.bic - best.bic
    return worse < (question.decisive_bic if entry.eligible or entry.name in missing else 0.0)


def not_tested(
    base: dict, tests: Sequence[dict], missing: Sequence[str] = (), leader: str | None = None
) -> dict | None:
    """The verdict when a law could not be tested, and so is not ruled out: the held-out settings
    lay where it is at its limit and says nothing (`says_nothing`), or its constants had been open
    (`were_open`), or it predicted nothing at all (`missing`, see `not_asked`). None when there is
    no such law. `leader`: the best of those that passed, if any did."""
    left = [t for t in tests if t.get("silent")]
    if not left and not missing:
        return None
    off = [t for t in left if t.get("were_open")]
    quiet = [t for t in left if not t.get("were_open")]
    first = f"{leader} passed" if leader else "every law that could be tested was rejected"
    told = []
    for some, how in ((quiet, "said nothing"), (off, "were off" if len(off) > 1 else "was off")):
        if some:
            told.append(
                f"{' and '.join(t['law'] for t in some)} {how} at these settings and "
                f"{'are' if len(some) > 1 else 'is'} not ruled out ({some[0]['note']})"
            )
    if missing:
        told.append(could_not_ask(missing))
    return {**base, "verdict": "inconclusive", "note": f"{first}, but {'; '.join(told)}"}


def could_not_ask(laws: Sequence[str] | dict[str, bool], sharp: bool = True) -> str:
    """Why nothing was asked of laws of a chance that goes at once from never to always, or back
    (`sharp`), or of those that no ranking takes (`refused`, which says whether they fit)."""
    several = len(laws) > 1
    why = "from one fit setting to the next it goes from never to always, or back: they only bound "
    why += "how sharply"
    if not sharp:
        of, fit = ("their", "they fit") if several else ("its", "it fits")
        why = f"{of} constants could not be told, and " + (
            f"{fit} everything measured" if all(laws.values()) else
            f"with one run a setting nothing says whether {fit}")  # fmt: skip
    return (
        f"{' and '.join(laws)} could not be tested and {'are' if several else 'is'} not ruled out "
        f"({why})"
    )


def refused(
    question: Question, predictions: dict[str, dict], parts: Sequence[Sequence[Observation]],
    space: str,
) -> dict[str, bool]:  # fmt: skip
    """The laws that predicted nothing, for their constants could not be told from the settings
    that they were fitted to, and that everything measured does not rule out (`parts`: all of it,
    or each group's), with whether they fit it: by a misfit no rarer than `alpha`, or as they give
    every value of an exact outcome. Where no setting was run twice nothing says that, and only a
    law that fits far better rules one out."""
    left = {law: True for law in question.laws if law not in predictions}
    for rows in parts:
        ranked = rank(fit_laws(question, question.laws, rows, space)).entries
        fits = {e.name: e for e in ranked if e.fit.success}
        chance = {law: _chance_of_all(question, fits[law].fit, rows, space)
                  for law in left if law in fits}  # fmt: skip
        fit = [law for law, p in chance.items()
               if (p is not None and p >= question.alpha / len(parts))
               or (p is None and gives_all(question, law, rows, space))]  # fmt: skip
        said = [e for e in fits.values() if e.bic is not None and e.fit.n > e.n_constants]
        open_ = [] if fit or any(o.n > 1 for o in rows) else [
            e.name for e in said if chance.get(e.name, 0.0) is None and e.fit.ill_conditioned
            and (e.r2 or -1.0) > 0.0 and not any(far_better(b, e, question) for b in said)
        ]  # fmt: skip
        left = {law: left[law] and law in fit for law in left if law in fit or law in open_}
    return left


def _chance_of_all(
    question: Question, law_fit: Fit, rows: Sequence[Observation], space: str
) -> float | None:
    """How often a right law misses all that it was fitted to by as much as this one; None where no
    run says how much one scatters."""
    if question.data != "values":
        runs = tallies_of(rows, question.data)
    elif given_errors(rows):
        free = len(rows) - (law_fit.n_constants - law_fit.loose)
        return float(stats.chi2.sf(law_fit.rss, free)) if free > 0 else None
    else:
        runs = runs_of(rows, space, robust=question.robust, summary=question.summary)
    lack = lack_of_fit(law_fit, runs)
    return None if lack is None else lack.p


def but_for_the_refused(
    question: Question, said: dict, predictions: dict[str, dict],
    parts: Sequence[Sequence[Observation]], space: str,
) -> dict:  # fmt: skip
    """That no law fits is not said while one that could not be tested may (`refused`)."""
    if said["verdict"] != "none fits" or not (left := refused(question, predictions, parts, space)):
        return said
    note = f"every law that could be tested was rejected, but {could_not_ask(left, sharp=False)}"
    return {**said, "verdict": "inconclusive", "refused": list(left), "note": note}


def none_fits(question: Question, base: dict, close: dict | None, why: str) -> dict:
    """The verdict when every law's held-out predictions were rejected: "none fits", or, when
    the question set a tolerance and the closest law's recorded predictions provably came within
    it, "approximate" with that law named."""
    named = within_tolerance(question, close)
    rejected = f"every candidate's held-out predictions were rejected {why}"
    if late := [t for t in base["tests"] if t.get("refuted_at")]:
        at = ", ".join(dict.fromkeys(x for t in late for x in t["refuted_at"]))
        rejected += (
            f", those of {' and '.join(t['law'] for t in late)} by what came out at {at}, of which "
            "nothing had been said"
        )
    if named is not None:
        note = (
            f"{rejected}, but {named}'s recorded predictions came within {close['bound']:.1%} "
            f"of every held-out setting's true value ({close['level']:.0%}), inside the "
            f"question's tolerance of {question.tolerance:.1%}"
        )
        return {**base, "verdict": "approximate", "law": named, "leading": named, "note": note}
    told = closeness_note(close, question.tolerance)
    return {**base, "verdict": "none fits", "note": rejected + (f"; {told}" if told else "")}


def equivalent(
    richer: Fit, simpler: Fit, xs: Sequence[float], space: str, tolerance: float
) -> bool:
    """Whether `richer` stays within +-`tolerance` (relative) of `simpler` at every x, with
    95% confidence: the richer law's extra freedom makes no practical difference there."""
    c_r, cov_r = predict_covariance(richer, xs)
    c_s, cov_s = predict_covariance(simpler, xs)
    sd = np.sqrt(np.maximum(np.diag(cov_r) + np.diag(cov_s), 0.0))
    if is_tally(richer):  # compare the probabilities (rates) themselves, not their logits
        if richer.likelihood == "binomial":
            to = lambda c: 1.0 / (1.0 + np.exp(-c))  # noqa: E731
            slope = lambda m: m * (1.0 - m)  # noqa: E731
        else:
            to, slope = np.exp, (lambda m: m)
        m_r, m_s = to(c_r), to(c_s)
        sd_r = slope(m_r) * np.sqrt(np.maximum(np.diag(cov_r), 0.0))
        sd_s = slope(m_s) * np.sqrt(np.maximum(np.diag(cov_s), 0.0))
        with np.errstate(all="ignore"):
            worst = (np.abs(m_r - m_s) + Z95 * np.hypot(sd_r, sd_s)) / np.abs(m_s)
        return bool(np.all(np.isfinite(worst)) and np.all(worst <= tolerance))
    if space == "log":
        diff, bound = c_r - c_s, math.log1p(tolerance)
    else:
        scale = np.abs(c_s)
        with np.errstate(all="ignore"):
            diff, sd, bound = (c_r - c_s) / scale, sd / scale, tolerance
    worst = np.abs(diff) + Z95 * sd
    return bool(np.all(np.isfinite(worst)) and np.all(worst <= bound))


def predictions_for(
    fits: Sequence[Fit], labels: Sequence[float], fit_obs: Sequence[Observation], space: str
) -> dict[str, dict]:
    """Predictions of every law eligible in the ranking of `fits` (in rank order)."""
    ranking = rank(fits)
    return {
        e.name: prediction_body(e.fit, labels, fit_obs, space)
        for e in ranking.entries
        if e.eligible
    }


def fragility(
    question: Question,
    fit_obs: Sequence[Observation],
    heldout: Sequence[Observation],
    decision: dict,
    space: str,
) -> list[dict]:
    """The found law's verdict recomputed on reduced fit sets (see the module docstring)."""
    rows = usable(fit_obs, space)
    labels = [o.label for o in heldout]
    n = len(rows)
    variants: list[tuple[str, list[Observation], list]] = []
    for k in (1, 2):
        if n - k >= question.min_points:
            dropped = [o.label for o in rows[:k]]
            variants.append((f"without the {k} smallest", rows[k:], dropped))
    if n - 1 >= question.min_points:
        for o in rows:
            variants.append((f"without {o.label:g}", [u for u in rows if u is not o], [o.label]))
    out = []
    for name, subset, dropped in variants:
        fits = fit_laws(question, question.laws, subset, space)
        variant = decide(
            question, subset, heldout, predictions_for(fits, labels, subset, space), space
        )
        out.append({"variant": name, "left_out": dropped, **beside(decision, variant)})
    return out


def beside(decision: dict, variant: dict) -> dict:
    """How the verdict on a reduced fit goes with the one on all of it, as the ledger keeps it. When
    the law that was named says nothing at the held-out settings without a setting beside its jump,
    and no other law leads, that is no other verdict: it could not be asked (`unasked`). One whose
    constants cannot be told without what was left out (`refused`) hangs on just that."""
    law = decision["law"]
    if decision["verdict"] == "approximate":
        agrees = variant.get("law") == law
    else:
        agrees = variant["leading"] == law and law in variant["survivors"]
    silent = any(t["law"] == law and t.get("silent") for t in variant["tests"])
    silent = silent or law in variant.get("not_asked", ())
    unasked = silent and not (agrees or variant["leading"] or variant["law"])
    return {
        "verdict": variant["verdict"],
        "leading": variant["leading"],
        "survivors": variant["survivors"],
        "agrees": agrees or unasked,
        **({"unasked": True} if unasked else {}),
    }


def with_variants(decision: dict, variants: Sequence[dict], how: str) -> tuple[str, str]:
    """(verdict, note) of a round once its reduced fits are known (`fragility`): "fragile" when the
    verdict flips in any. `how` the law that was named came out."""
    law, verdict, note = decision["law"], decision["verdict"], decision["note"]
    if flips := [v for v in variants if not v["agrees"]]:
        some = "; ".join(f"{v['variant']} ({v['leading'] or v['verdict']})" for v in flips)
        return "fragile", f"{law} {how}, but the verdict flips {some}"
    if some := [v["variant"] for v in variants if v.get("unasked")]:
        note += f"; {' or '.join(some)} it says nothing at the held-out settings and is not asked"
    return verdict, note


def sharing_body(
    question: Question, law: str, by_group: dict[str, Sequence[Observation]], space: str
) -> dict:
    """Which of `law`'s constants the groups share, from every complete setting of every group
    (kepler.groups): the patterns with their tests, what the tests support at the question's
    alpha, and each group's constants. The ledger's `sharing` entry holds it.

    The law is written about a point inside the data (the question's `compare_at`, or the
    middle of the settings), so that the constant that scales or shifts it is the law's value
    there: the groups' level is compared where they were measured, not at x = 1 or x = 0, where
    an amplitude and an exponent cannot be told apart."""
    runs = {g: runs_of(usable(rows, space), space) for g, rows in by_group.items()}
    names = list(LAWS[law].params)
    at = question.compare_at if question.compare_at is not None else anchor_point(runs)
    about, anchor = anchored_law(law, at)
    labels = {}
    if anchor:
        labels[anchor["constant"]] = f"the level at {question.x} = {at:g} ({anchor['constant']})"
    sharing = compare_sharing_runs(about, runs, scatter=question.scatter)
    verdict = sharing_verdict(
        sharing, names, alpha=question.alpha, margin=question.decisive_bic, labels=labels
    )
    free = sharing.entry(()).fit
    from_runs = free.dispersion_design is not None

    def constants(group_fit) -> dict:
        out, bounded = {}, set(only_bounded(group_fit))
        for g in group_fit.groups:
            one = group_fit.fit_for(g)
            bounds = intervals(one)
            out[g] = {
                name: {
                    "value": one.value(name),
                    "se": one.error(name),
                    "low": bounds[name][0],
                    "high": bounds[name][1],
                    "shared": name in group_fit.shared,
                    **({"bounded": True} if {name, f"{name}[{g}]"} & bounded else {}),
                }
                for name in names
            }
        return out

    named = sharing.entry(verdict.shared).fit if verdict.shared is not None else None
    return {
        "law": law,
        "formula": about.formula,
        "anchor": anchor,
        "labels": labels,
        "space": space,
        "scatter": question.scatter if from_runs else None,
        "errors": "runs" if from_runs else "scatter",
        "alpha": question.alpha,
        "margin": question.decisive_bic,
        "groups": list(runs),
        "constants": names,
        "settings": {g: r.settings for g, r in runs.items()},
        "runs": {g: r.n_runs for g, r in runs.items()},
        "patterns": [e.to_dict() for e in sharing.entries],
        "note": sharing.note,
        "verdict": verdict.to_dict(),
        "free": constants(free) if free.success else None,
        "named": constants(named) if named is not None and named.success else None,
    }
