"""Fit, predict, judge, and check that a verdict does not hang on a few settings.

This is lattice-lab's analysis, with torus sizes and settling times replaced by any x and y.

Errors. Each setting's value (the median or mean of its runs) needs an uncertainty, and it
comes from one of three places, in this order:

    given     the experiment reported a standard error with its one run (`y_err`)
    measured  two or more runs: the scatter of the runs over the square root of their number
              (times 1.2533 for a median). The scatter used is the larger of that setting's
              own and the median relative scatter over all settings: pooling keeps the error
              honest at a few runs and when a setting's runs happen to bunch
    scatter   one run and no error given: nothing is known about any single point, so the fit
              is unweighted and the points' scatter about the fitted law stands for the error

Given and measured errors are taken as absolute, and the constants' covariance is widened when
the points scatter more than they allow, never narrowed when they scatter less (Kepler's
`inflate`). If any setting has no error of its own, every point is treated as "scatter".

Fitting. Each candidate law is fitted with Kepler to the complete settings. In log space (the
default when every value is positive) residuals are relative, which suits values spanning
decades and scatter that grows with the value.

Predictions. Before a held-out setting is measured, every eligible law's prediction there is
written to the ledger: the value, a 95% band, and the covariance of its predictions at all the
chosen settings (they share the same constants and err together).

Judging. A law's held-out test compares its recorded predictions with the measurements,
jointly: d^2 = r^T (P + S)^-1 r, where r is observed minus predicted (in the fit space), P the
prediction covariance and S the measurements' own squared errors. With given or measured
errors d^2 follows a chi-square distribution with one degree of freedom per held-out setting.
With scatter errors S is the residual variance of the law's own fit, recorded with the
prediction, and d^2 over the number of settings follows an F distribution, since that variance
is itself an estimate from a few points. A p-value below `alpha` (0.01 by default) rejects the
law. An incomplete setting is left out of every test.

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

import math
from collections.abc import Sequence

import numpy as np
from kepler import Fit, fit, predict, predict_covariance, rank
from scipy import stats

from research_loop.experiment import Observation
from research_loop.question import Question, xkey

Z95 = 1.959963984540054
MEDIAN_EFFICIENCY = 1.2533  # sd of a median of n normal draws, in units of sd / sqrt(n)


def choose_space(question: Question, observations: Sequence[Observation]) -> str:
    if question.space != "auto":
        return question.space
    values = [o.y for o in observations if o.complete]
    return "log" if values and all(v > 0 for v in values) else "linear"


def pooled_spread(observations: Sequence[Observation]) -> float | None:
    """The median relative scatter of the runs over the complete settings, or None."""
    spreads = []
    for o in observations:
        if not o.complete or o.n < 2:
            continue
        if o.spread_log is not None:
            spreads.append(o.spread_log)
        elif o.spread is not None and o.y:
            spreads.append(o.spread / abs(o.y))
    return float(np.median(spreads)) if spreads else None


def standard_error(
    o: Observation, space: str, pooled: float | None, question: Question
) -> float | None:
    """One setting's standard error in the fit space, or None when nothing says what it is
    (module docstring). Never below the question's `error_floor`: every run agreeing does not
    make a value exact."""
    if o.y is None:
        return None
    floor = question.error_floor
    efficiency = MEDIAN_EFFICIENCY if question.statistic == "median" else 1.0
    if o.n >= 2 and o.spread is not None:
        root = math.sqrt(o.n)
        if o.spread_log is not None:
            relative = o.spread_log
        elif o.y:
            relative = o.spread / abs(o.y)
        else:  # a value of exactly zero has no relative scatter
            se = efficiency * o.spread / root
            return se if space == "linear" and se > 0 else None
        se = max(efficiency * max(relative, pooled or 0.0) / root, floor)
    elif o.se is not None and o.y:
        se = max(o.se / abs(o.y), floor)
    elif o.se is not None:
        return o.se if space == "linear" and o.se > 0 else None
    else:
        return None
    if se <= 0:
        return None
    return se if space == "log" else se * abs(o.y)


def errors(
    observations: Sequence[Observation], space: str, pooled: float | None, question: Question
) -> np.ndarray | None:
    """Every setting's standard error in the fit space, or None when any one is unknown."""
    out = [standard_error(o, space, pooled, question) for o in observations]
    return None if any(e is None for e in out) else np.array(out)


def _link(o: Observation, space: str) -> float:
    return math.log(o.y) if space == "log" else o.y


def fit_laws(
    question: Question,
    laws: Sequence[str],
    observations: Sequence[Observation],
    space: str,
    pooled: float | None = None,
) -> list[Fit]:
    usable = sorted((o for o in observations if o.complete), key=lambda o: o.x)
    if space == "log" and any(o.y <= 0 for o in usable):
        raise ValueError("a fit in log space needs every value above zero")
    if pooled is None:
        pooled = pooled_spread(usable)
    x = np.array([o.x for o in usable])
    y = np.array([o.y for o in usable])
    se = errors(usable, space, pooled, question)
    if se is None:
        return [fit(law, x, y, space=space) for law in laws]
    sigma = se * y if space == "log" else se  # Kepler takes sigma in y's units
    # The sigmas are real error estimates: absolute, widened (never narrowed) by excess scatter.
    return [
        fit(law, x, y, sigma=sigma, space=space, absolute_sigma=True, inflate=True) for law in laws
    ]


def residual_noise(law_fit: Fit, observations: Sequence[Observation], space: str):
    """(the standard deviation of the points about a fitted law in the fit space, its degrees
    of freedom), or (None, 0) when the fit leaves none."""
    usable = [o for o in observations if o.complete]
    dof = len(usable) - len(law_fit.params)
    if dof < 1:
        return None, 0
    centre, _ = predict_covariance(law_fit, [o.x for o in usable])
    r = np.array([_link(o, space) for o in usable]) - centre
    if not np.all(np.isfinite(r)):
        return None, 0
    return float(math.sqrt(float(r @ r) / dof)), dof


def prediction_body(
    law_fit: Fit, labels: Sequence[float], fit_obs: Sequence[Observation], space: str
) -> dict:
    """A law's predictions at the held-out settings, as the ledger records them."""
    xs = [float(label) for label in labels]
    centre, cov = predict_covariance(law_fit, xs)
    y, low, high = predict(law_fit, xs)
    noise, dof = residual_noise(law_fit, fit_obs, space)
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
        "covariance": law_fit.covariance,
        "fit_n": law_fit.n,
        "bic": law_fit.bic,
        "r2_fit": law_fit.r2_fit,
        "residual_sd": noise,
        "residual_dof": dof,
    }


def judge_prediction(
    question: Question,
    prediction: dict,
    heldout: Sequence[Observation],
    space: str,
    pooled: float | None = None,
) -> dict:
    """The joint held-out test of one recorded prediction (see the module docstring)."""
    index = {xkey(label): i for i, label in enumerate(prediction["labels"])}
    usable = [o for o in heldout if o.complete and xkey(o.label) in index]
    skipped = [o.label for o in heldout if not o.complete]
    result = {"law": prediction["law"], "m": len(usable), "skipped": skipped}
    untested = {**result, "status": "untested", "d2": None, "p": None, "inside": 0, "points": []}
    if not usable:
        return untested
    if space == "log" and any(o.y <= 0 for o in usable):
        return {**untested, "note": "a held-out value was not above zero, in a log-space fit"}
    rows = [index[xkey(o.label)] for o in usable]
    centre = np.array([prediction["centre"][i] for i in rows], dtype=float)
    cov = np.array([[prediction["cov"][i][j] for j in rows] for i in rows], dtype=float)
    if not (np.all(np.isfinite(centre)) and np.all(np.isfinite(cov))):
        return {**untested, "note": "the prediction was not finite at these settings"}
    observed = np.array([_link(o, space) for o in usable], dtype=float)
    if pooled is None:
        pooled = pooled_spread(usable)
    se = errors(usable, space, pooled, question)
    errors_from = "measured"
    if se is None:
        noise = prediction.get("residual_sd")
        if not noise:
            return {**untested, "note": "nothing says how uncertain these measurements are"}
        se = np.full(len(usable), float(noise))
        errors_from = "scatter"
    total = cov + np.diag(se**2)
    r = observed - centre
    d2 = float(r @ np.linalg.lstsq(total, r, rcond=None)[0])
    if errors_from == "scatter":
        p = float(stats.f.sf(d2 / len(r), len(r), prediction["residual_dof"]))
    else:
        p = float(stats.chi2.sf(d2, len(r)))
    sd = np.sqrt(np.diag(total))
    inside = np.abs(r) <= Z95 * sd
    points = []
    for k, o in enumerate(usable):
        i = rows[k]
        points.append(
            {
                "label": o.label,
                "observed": o.y,
                "observed_low": o.low,
                "observed_high": o.high,
                "predicted": prediction["y"][i],
                "band_low": prediction["low"][i],
                "band_high": prediction["high"][i],
                "z": float(r[k] / sd[k]),
                "inside": bool(inside[k]),
            }
        )
    return {
        **result,
        "status": "consistent" if p >= question.alpha else "rejected",
        "d2": d2,
        "p": p,
        "errors": errors_from,
        "inside": int(inside.sum()),
        "points": points,
    }


def decide(
    question: Question,
    fit_obs: Sequence[Observation],
    heldout: Sequence[Observation],
    predictions: dict[str, dict],
    space: str,
) -> dict:
    """A round's verdict from the recorded predictions and the held-out measurements."""
    pooled = pooled_spread([*fit_obs, *heldout])
    tests = [judge_prediction(question, p, heldout, space, pooled) for p in predictions.values()]
    base = {
        "tests": tests,
        "survivors": [],
        "rivals": [],
        "leading": None,
        "law": None,
        "combined_ranking": None,
        "combined_fits": {},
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
        return {
            **base,
            "verdict": "none fits",
            "note": "every candidate's held-out predictions were rejected "
            f"(p < {question.alpha:g})",
        }
    usable = [o for o in [*fit_obs, *heldout] if o.complete and (space != "log" or o.y > 0)]
    combined = fit_laws(question, survivors, usable, space, pooled)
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
    xs = sorted({o.x for o in usable})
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


def equivalent(
    richer: Fit, simpler: Fit, xs: Sequence[float], space: str, tolerance: float
) -> bool:
    """Whether `richer` stays within +-`tolerance` (relative) of `simpler` at every x, with
    95% confidence: the richer law's extra freedom makes no practical difference there."""
    c_r, cov_r = predict_covariance(richer, xs)
    c_s, cov_s = predict_covariance(simpler, xs)
    sd = np.sqrt(np.maximum(np.diag(cov_r) + np.diag(cov_s), 0.0))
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
    usable = sorted((o for o in fit_obs if o.complete), key=lambda o: o.x)
    labels = [o.label for o in heldout]
    n = len(usable)
    variants: list[tuple[str, list[Observation], list]] = []
    for k in (1, 2):
        if n - k >= question.min_points:
            dropped = [o.label for o in usable[:k]]
            variants.append((f"without the {k} smallest", usable[k:], dropped))
    if n - 1 >= question.min_points:
        for o in usable:
            variants.append((f"without {o.label:g}", [u for u in usable if u is not o], [o.label]))
    out = []
    for name, subset, dropped in variants:
        fits = fit_laws(question, question.laws, subset, space)
        variant = decide(
            question, subset, heldout, predictions_for(fits, labels, subset, space), space
        )
        agrees = variant["leading"] == decision["law"] and decision["law"] in variant["survivors"]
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
