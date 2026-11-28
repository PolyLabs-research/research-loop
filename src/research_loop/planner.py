"""Choosing the next experiment: which held-out settings to measure.

Runs are spent where the laws still in play disagree. For each setting left in the pool, every
contender (an eligible law within `contender_window` BIC points of the best) predicts the value
with an uncertainty; the setting's score is the largest separation between two contenders, in
units of their combined prediction and expected measurement error:

    score(x) = max over pairs |mu_i(x) - mu_j(x)| / sqrt(var_i(x) + var_j(x) + 2 var_obs)

where var_obs is a typical squared error of one measured value (from the fitted settings, or
from the points' scatter about the leading law when they carry no errors of their own). With a
single contender there is nothing to separate, and the settings furthest from anything fitted,
the longest reach and so the hardest test, come first. Settings are taken by score while the
question's `max_runs` allows; each costs `repeats` runs (nothing, for a table).

Before the run, the plan also says whether it can decide (`design`): for the two leading
contenders, Kepler's `separation` gives the BIC difference expected between them over every
setting measured so far plus the chosen ones, taking each law in turn as the truth and keeping
the harder case. Below the decisive margin, the round can still reject laws but is unlikely to
name one; `repeat_factor` says how many times the repeats would reach the margin.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence

import numpy as np
from kepler import LAWS, Ranking, predict_covariance, separation

from research_loop.analysis import (
    MEDIAN_EFFICIENCY,
    errors,
    pooled_spread,
    residual_noise,
)
from research_loop.experiment import Observation
from research_loop.question import Question


def contenders(question: Question, ranking: Ranking) -> list:
    eligible = [e for e in ranking.entries if e.eligible]
    if not eligible:
        return []
    best = min(e.bic for e in eligible)
    return [e for e in eligible if e.bic - best <= question.contender_window]


def design_check(question: Question, entries, fit_obs, chosen, space: str) -> dict | None:
    """Whether the fitted settings plus `chosen` can separate the two leading contenders
    (module docstring). None when there are fewer than two named contenders, nothing to add, or
    the points carry no errors of their own."""
    named = [e for e in entries if e.name in LAWS]
    pooled = pooled_spread(fit_obs)
    se = errors(fit_obs, space, pooled, question)
    if len(named) < 2 or not chosen or se is None:
        return None
    a, b = named[0], named[1]
    xs = [o.x for o in fit_obs] + [float(label) for label in chosen]
    efficiency = MEDIAN_EFFICIENCY if question.statistic == "median" else 1.0
    relative = [
        e if space == "log" else e / abs(o.y) for e, o in zip(se, fit_obs, strict=True) if o.y
    ]
    typical = float(np.median(relative)) if relative else 0.1
    if pooled and question.kind != "table":
        typical = max(efficiency * pooled / math.sqrt(question.repeats), question.error_floor)
    results = []
    for truth, rival in ((a, b), (b, a)):
        try:
            if space == "log":
                sep = separation(
                    truth.fit,
                    rival.name,
                    xs,
                    relative=[*se, *([typical] * len(chosen))],
                    space=space,
                    margin=question.decisive_bic,
                )
            else:
                centre, _ = predict_covariance(truth.fit, [float(label) for label in chosen])
                smallest = float(np.min(se))
                sigma = [*se, *(max(typical * abs(c), smallest) for c in centre)]
                sep = separation(
                    truth.fit,
                    rival.name,
                    xs,
                    sigma=sigma,
                    space=space,
                    margin=question.decisive_bic,
                )
        except ValueError:
            return None
        results.append(sep)
    worst = min(results, key=lambda s: s.expected_delta_bic)
    factors = [s.seed_factor for s in results]
    return {
        "pair": [a.name, b.name],
        "expected_delta_bic": worst.expected_delta_bic,
        "margin": question.decisive_bic,
        "sufficient": all(s.sufficient for s in results),
        "repeat_factor": None if any(f is None for f in factors) else max(factors),
        "n_settings": len(xs),
    }


def _reach(x: float, fitted: Sequence[float]) -> float:
    """How far a setting lies from anything fitted, as a share of the fitted range (on a log
    scale when every setting is positive)."""
    values = [x, *fitted]
    if all(v > 0 for v in values):
        x, fitted = math.log(x), [math.log(v) for v in fitted]
    span = (max(fitted) - min(fitted)) or 1.0
    return min(abs(x - v) for v in fitted) / span


def plan_heldout(
    question: Question,
    ranking: Ranking,
    fit_obs: Sequence[Observation],
    pool: Sequence[float],
    space: str,
    runs_left: float,
) -> dict:
    """The held-out settings for the next round, with every setting's score and cost."""
    entries = contenders(question, ranking)
    usable = [o for o in fit_obs if o.complete]
    se = errors(usable, space, pooled_spread(usable), question)
    relative = var_obs = None
    if se is None:  # no errors of their own: the scatter about the leading law stands in
        noise = residual_noise(entries[0].fit, usable, space)[0] if entries else None
        var_obs = (noise or 0.0) ** 2
        source = {"residual_variance": var_obs}
    elif space == "log":
        var_obs = float(np.median(np.square(se)))
        source = {"log_variance": var_obs}
    else:
        shares = [e / abs(o.y) for e, o in zip(se, usable, strict=True) if o.y]
        relative = float(np.median(shares)) if shares else 0.0
        source = {"relative": relative}

    candidates = []
    for label in pool:
        x = float(label)
        predicted = {}
        for entry in entries:
            centre, cov = predict_covariance(entry.fit, [x])
            if np.isfinite(centre[0]) and np.isfinite(cov[0, 0]):
                predicted[entry.name] = (float(centre[0]), float(cov[0, 0]))
        if not predicted:
            continue
        values = [math.exp(c) if space == "log" else c for c, _ in predicted.values()]
        if len(predicted) >= 2:
            score = 0.0
            for (ci, vi), (cj, vj) in itertools.combinations(predicted.values(), 2):
                if relative is None:
                    noise = 2 * var_obs
                else:
                    noise = 2 * (relative * (abs(ci) + abs(cj)) / 2) ** 2
                score = max(score, abs(ci - cj) / math.sqrt(max(vi + vj + noise, 1e-300)))
        else:
            score = _reach(x, [o.x for o in usable])
        candidates.append(
            {
                "label": label,
                "x": x,
                "score": score,
                "cost": question.cost([label]),
                "predicted": {name: v for name, v in zip(predicted, values, strict=True)},
            }
        )

    chosen, spent = [], 0.0
    for c in sorted(candidates, key=lambda c: (-c["score"], -c["x"])):
        if len(chosen) == question.heldout_per_round:
            break
        if spent + c["cost"] <= runs_left:
            chosen.append(c["label"])
            spent += c["cost"]
    chosen.sort()
    return {
        "chosen": chosen,
        "estimated_runs": spent,
        "contenders": [e.name for e in entries],
        "design": design_check(question, entries, usable, chosen, space),
        "candidates": candidates,
        "measurement_error": source,
    }
