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

The decision (`decide`). Nothing held out was measured: inconclusive. Every law rejected: none
fits (the true law is outside the library, or the data are odd). Otherwise the surviving laws
are refitted to all the data and ranked by BIC with an Occam window; the best is named,
"found", only when every other survivor is either `decisive_bic` points worse, or richer and
practically the same law over the measured settings (within +-`equivalence` of the best
everywhere, with 95% confidence). Otherwise inconclusive. Held-out tests decide which laws stay
in play; BIC on all the data then picks among those that passed.

Fragility. A found law is recomputed with the smallest setting dropped, the two smallest
dropped, and each fitted setting left out in turn. If any variant leads with another law, or
rejects the found one, the verdict is "fragile", not found.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Sequence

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
    predict,
    predict_covariance,
    rank,
    sharing_verdict,
    summarise,
    tally_heldout_statistic,
    varying_heldout_statistic,
)
from kepler.runs import MEDIAN_MIN_RUNS, median_error_dof
from scipy import stats

from research_loop.experiment import Observation
from research_loop.question import Question, xkey

Z95 = 1.959963984540054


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
    return Runs.from_summaries(
        [o.x for o in rows], [o.n for o in rows], [o.centre(space) for o in rows], within, space
    )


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
) -> list[Fit]:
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
    return [_fit_one(law, runs, varying) for law in laws]


def _fit_one(law: str, runs: Runs, varying: bool) -> Fit:
    """Kepler's fit. One whose errors are beyond the arithmetic (constants that send the law out
    of range) is a fit that failed, and does not end the question for the other laws."""
    try:
        return fit_runs(law, runs, varying=varying)
    except np.linalg.LinAlgError as exc:
        why = f"its errors could not be worked out ({exc})"
        return dataclasses.replace(fit_runs(law, runs), success=False, message=why)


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
    steps = [1e-6 * max(abs(x), 1e-6) for x in xs]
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
    }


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
    at = [index[xkey(o.label)] for o in rows]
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
        total = cov + np.diag(se**2)
        r = observed - centre
        if not (np.all(np.isfinite(total)) and np.all(np.isfinite(r))):
            return {**untested, "note": "the prediction was not finite at these settings"}
        d2 = float(r @ np.linalg.lstsq(total, r, rcond=None)[0])
        p, q, reference = float(stats.chi2.sf(d2, len(r))), Z95, "chi2"
        sd = np.sqrt(np.diag(total))
    elif errors in ("varying", "median"):
        # a variance that follows the setting's value: fitted again to the fit settings'
        # estimates (recorded with the prediction) and these, and the p by simulation
        # (kepler.runs); for medians the estimates are their Maritz-Jarrett errors
        parts = np.asarray(prediction["parts"], dtype=float)[:, at]
        new = runs_of(rows, space, summary="median" if errors == "median" else "mean")
        if errors == "median":
            observed = np.asarray(new.centre, dtype=float)
            r = observed - centre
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
        if not test.tested:
            return {**untested, "note": test.note}
        d2, p, reference = test.d2, test.p, test.reference
        z = np.array([np.nan if pt["z"] is None else pt["z"] for pt in test.points], dtype=float)
        inside = np.array([pt["inside"] for pt in test.points], dtype=bool)
    else:
        unit = prediction.get("noise_unit")
        counts = [o.n for o in rows] if unit != "setting" else [1] * len(rows)
        test = heldout_statistic(
            centre, cov, observed, counts, prediction.get("noise_variance"),
            prediction.get("error_dof"),
        )  # fmt: skip
        if not test.tested:
            return {**untested, "note": test.note}
        d2, p, reference = test.d2, test.p, test.reference
        r = observed - centre
        variance = prediction["noise_variance"]
        sd = np.sqrt(np.diag(cov) + variance / np.asarray(counts, dtype=float))
        q = float(stats.t.ppf(0.975, prediction["error_dof"]))
    if errors not in ("varying", "median"):
        inside = np.abs(r) <= q * sd
        with np.errstate(all="ignore"):
            z = np.where(sd > 0, r / sd, np.nan)
    points = []
    for k, o in enumerate(rows):
        i = at[k]
        points.append(
            {
                "label": o.label,
                "observed": math.exp(observed[k]) if space == "log" else observed[k],
                "predicted": prediction["y"][i],
                "band_low": prediction["low"][i],
                "band_high": prediction["high"][i],
                "z": float(z[k]) if np.isfinite(z[k]) else None,
                "inside": bool(inside[k]),
            }
        )
    return {
        **result,
        "status": "consistent" if p >= question.alpha else "rejected",
        "d2": d2,
        "p": p,
        "reference": reference,
        "errors": errors,
        "inside": int(inside.sum()),
        "points": points,
    }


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
    )  # fmt: skip
    if not test.tested:
        return {**untested, "note": test.note}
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
        "status": "consistent" if test.p >= question.alpha else "rejected",
        "d2": test.d2, "p": test.p, "reference": test.reference, "errors": "tallies",
        "inside": sum(p["inside"] for p in points), "points": points,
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
    whose bound is smallest is the closest. None without settings that say how uncertain they
    are."""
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
        if any(key not in centre or not math.isfinite(centre[key]) for key, *_ in rows):
            continue
        points = []
        for (key, where, value, _, _), r in zip(rows, reach, strict=True):
            miss, bound = _relative(centre[key], value, r, space)
            points.append({**where, "miss": miss, "bound": bound})
        worst = max(points, key=lambda p: abs(p["miss"]))
        laws.append({
            "law": law,
            "worst_miss": worst["miss"],
            "bound": max(p["bound"] for p in points),
            "points": points,
        })  # fmt: skip
    if not laws:
        return None
    laws.sort(key=lambda e: e["bound"])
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
    centres = {}
    for law, p in predictions.items():
        centres[law] = {xkey(x): _finite(c) for x, c in zip(p["labels"], p["centre"], strict=True)}
    return closeness_of(rows, centres, space)


def within_tolerance(question: Question, close: dict | None) -> str | None:
    """The law the question may name as approximate: the closest, when its bound is inside the
    question's tolerance (see Question.tolerance)."""
    if question.tolerance is None or not close or close["bound"] > question.tolerance:
        return None
    return close["closest"]


def closeness_note(close: dict | None, tolerance: float | None = None) -> str:
    """One sentence: which law came closest and how close, for a verdict's note."""
    if not close:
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


def decide(
    question: Question,
    fit_obs: Sequence[Observation],
    heldout: Sequence[Observation],
    predictions: dict[str, dict],
    space: str,
) -> dict:
    """A round's verdict from the recorded predictions and the held-out measurements."""
    tests = [judge_prediction(question, p, heldout, space) for p in predictions.values()]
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
    if not survivors:
        return none_fits(question, base, close, f"(p < {question.alpha:g})")
    everything = usable([*fit_obs, *heldout], space)
    combined = fit_laws(question, survivors, everything, space)
    ranking = rank(combined)
    base.update(
        survivors=survivors,
        combined_ranking=ranking.to_dict(),
        combined_fits={f.name: f.to_dict() for f in combined},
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
    return {**base, "verdict": "found", "law": best.name, "note": note}


def none_fits(question: Question, base: dict, close: dict | None, why: str) -> dict:
    """The verdict when every law's held-out predictions were rejected: "none fits", or, when
    the question set a tolerance and the closest law's recorded predictions provably came within
    it, "approximate" with that law named."""
    named = within_tolerance(question, close)
    rejected = f"every candidate's held-out predictions were rejected {why}"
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
        if decision["verdict"] == "approximate":
            agrees = variant.get("law") == decision["law"]
        else:
            agrees = (
                variant["leading"] == decision["law"] and decision["law"] in variant["survivors"]
            )
        out.append(
            {
                "variant": name,
                "left_out": dropped,
                "verdict": variant["verdict"],
                "leading": variant["leading"],
                "survivors": variant["survivors"],
                "agrees": agrees,
            }
        )
    return out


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
        out = {}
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
