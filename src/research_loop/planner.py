"""Choosing the next experiment: which held-out settings to measure.

Runs are spent where the laws still in play disagree. For each setting left in the pool, every
contender (an eligible law within `contender_window` BIC points of the best) predicts the value
on the fit scale with an uncertainty; the setting's score is the largest separation between two
contenders, in units of their combined prediction and expected measurement error:

    score(x) = max over pairs |mu_i(x) - mu_j(x)| / sqrt(var_i(x) + var_j(x) + 2 var_obs)

where var_obs is the expected variance of a new setting's mean: one run's variance on the fit
scale (Kepler's pooled scatter, or the scatter about the leading law when there is only one
run per setting) over the runs a setting gets. With a single contender there is nothing to
separate, and the settings furthest from anything fitted, the longest reach and so the hardest
test, come first. A setting that no contender says anything of (between the two on either side of
a jump, where the data left it open) tests nothing and is left out. Settings are taken by score
while the question's `max_runs` allows; each costs `repeats` runs (nothing, for a table).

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

from research_loop.analysis import given_errors, usable
from research_loop.experiment import Observation
from research_loop.question import Question, xkey


def contenders(question: Question, ranking: Ranking) -> list:
    eligible = [e for e in ranking.entries if e.eligible]
    if not eligible:
        return []
    best = min(e.bic for e in eligible)
    return [e for e in eligible if e.bic - best <= question.contender_window]


def _one_setting(question: Question, law_fit, rows, space: str) -> float | None:
    """The expected variance of a new setting's mean on the fit scale (module docstring)."""
    if given_errors(rows):
        se = [o.se / o.y if space == "log" else o.se for o in rows]
        return float(np.median(np.square(se)))
    noise = law_fit.noise_variance
    if noise is None or not math.isfinite(noise):
        return None
    runs = question.repeats if question.kind != "table" else 1
    return noise if law_fit.noise_unit == "setting" else noise / runs


def _tally_variance(question: Question, law_fit, rows, x: float) -> float:
    """The expected variance, on the logit (log) scale, of a new setting's tally: phi over its
    expected binomial (Poisson) information, with the trials (exposure) a setting has had."""
    each = float(np.median([o.size / o.n for o in rows if o.size and o.n])) if rows else 1.0
    size = each * (question.repeats if question.kind != "table" else 1)
    centre, _ = predict_covariance(law_fit, [x])
    phi = law_fit.noise_variance or 1.0
    if law_fit.likelihood == "binomial":
        mu = 1.0 / (1.0 + math.exp(-float(centre[0])))
        information = size * mu * (1.0 - mu)
    else:
        information = size * math.exp(float(centre[0]))
    return phi / information if information > 0 and math.isfinite(information) else 0.0


def design_check(question: Question, entries, fit_obs, chosen, space: str) -> dict | None:
    """Whether the fitted settings plus `chosen` can separate the two leading contenders
    (module docstring). None when there are fewer than two named contenders, nothing to add, or
    nothing says how large the errors are."""
    named = [e for e in entries if e.name in LAWS]
    rows = usable(fit_obs, space)
    if len(named) < 2 or not chosen or not rows:
        return None
    if getattr(named[0].fit, "likelihood", "gaussian") != "gaussian":
        return None  # counts and successes: not yet designed for
    a, b = named[0], named[1]
    new = _one_setting(question, a.fit, rows, space)
    if new is None:
        return None
    if given_errors(rows):
        sd = [o.se / o.y if space == "log" else o.se for o in rows]
    elif a.fit.noise_unit == "setting":
        sd = [math.sqrt(a.fit.noise_variance)] * len(rows)
    else:
        sd = [math.sqrt(a.fit.noise_variance / o.n) for o in rows]
    sd = [*sd, *([math.sqrt(new)] * len(chosen))]
    xs = [o.x for o in rows] + [float(label) for label in chosen]
    results = []
    for truth, rival in ((a, b), (b, a)):
        errors = {"relative": sd} if space == "log" else {"sigma": sd}
        try:
            sep = separation(
                truth.fit, rival.name, xs, space=space, margin=question.decisive_bic, **errors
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


def why_none(question: Question, plan: dict, pool: Sequence[float], before=None) -> str:
    """Why a plan (`plan_heldout`, `joint.plan_joint`) chose no held-out setting; and what the
    round `before` it (an Outcome) had come to, since that is what has been left unsettled."""
    if not pool:
        why = "no held-out setting is left in the pool"
    elif plan["candidates"]:
        why = "none of the held-out settings left in the pool fits within max_runs"
    else:
        why = f"{say_nothing(question.y, plan['contenders'], pool)}, so nothing was tested"
    if before is None:
        return why
    return f"{why}. Round {before.rounds} had come to this: {before.note}"


def say_nothing(y: str, names: Sequence[str], left: Sequence[float]) -> str:
    """That laws say nothing of y at some of the held-out settings."""
    where = ", ".join(f"{float(x):g}" for x in left) if len(left) <= 6 else f"{len(left)} settings"
    return (
        f"{' and '.join(names)} say{'s' if len(names) == 1 else ''} nothing of {y} at the held-out "
        f"settings left in the pool ({where})"
    )


def left_out(pool: Sequence[float], candidates: Sequence[dict]) -> list[float]:
    """The held-out settings of which no contender says anything."""
    said = {xkey(c["label"]) for c in candidates}
    return [x for x in pool if xkey(x) not in said]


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
    rows = usable(fit_obs, space)
    tallied = bool(entries) and getattr(entries[0].fit, "likelihood", "gaussian") != "gaussian"
    var_obs = 0.0
    if entries and not tallied:
        var_obs = _one_setting(question, entries[0].fit, rows, space) or 0.0
    source = {
        "one_setting_variance": var_obs if not tallied else "from each setting's predicted tally"
    }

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
        if tallied:
            var_obs = _tally_variance(question, entries[0].fit, rows, x)
        if len(predicted) >= 2:
            score = 0.0
            for (ci, vi), (cj, vj) in itertools.combinations(predicted.values(), 2):
                spread = math.sqrt(max(vi + vj + 2 * var_obs, 1e-300))
                score = max(score, abs(ci - cj) / spread)
        else:
            score = _reach(x, [o.x for o in rows])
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
    # (nine figures: which of two equal scores is larger by its last digit is a matter of the unit)
    for c in sorted(candidates, key=lambda c: (-float(f"{c['score']:.9g}"), -c["x"])):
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
        "design": design_check(question, entries, fit_obs, chosen, space),
        "candidates": candidates,
        "left_out": left_out(pool, candidates),
        "measurement_error": source,
    }
