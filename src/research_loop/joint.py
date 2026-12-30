"""The loop with the groups pooled: one law for every group, found from all of them at once.

    ask_joint(question, make, ledger)

Asking each group on its own (research_loop.groups) wastes what the groups have in common. If
they follow one law, each with constants of its own, then every group's settings are evidence
for that law, and three groups that each leave two laws standing may settle it together. Here
the unit is the law across the groups:

1. Record the question (`question` entry, naming the groups and their records files).
2. Measure the fit settings in every group (`run_started`, `observations`, one of each a group).
3. Each round:
   a. Fit every law to every group at once, nothing shared: a set of constants for each group,
      and errors made from all the groups' runs (kepler.fit_group_runs).
   b. Rank the laws by that joint fit's BIC, with an Occam window.
   c. Choose the held-out settings, the same in every group, where the laws still in play
      disagree most, the groups' disagreements added in quadrature (`plan`).
   d. Pre-register: every eligible law's predictions at those settings in every group, with
      what the joint test needs, before anything is measured there (`prediction`).
   e. Measure the held-out settings in every group.
   f. Judge each law by one test over every group's held-out settings at once
      (kepler.group_heldout_statistic), then decide as the loop does: the laws that passed are
      fitted to all the data, and a law is named only when every rival is rejected, decisively
      worse by BIC, or practically the same law in every group. A law found is checked for
      fragility, the same settings left out of every group.
   g. A law found, or every law rejected, ends the question. Otherwise the held-out settings
      join the fit and another round starts.
4. With a law found, compare which of its constants the groups share (`sharing` entry), as
   research_loop.groups does, and record the verdict.

What pooling assumes: that the groups follow the same form of law. If they do not, no law
passes the joint test, the verdict is "none fits", and each law's test is also given group by
group, which shows the group that disagrees. `pool_groups = false` asks each group on its own.

It needs repeated runs (the joint errors are made from them) and plain values. Like the loop,
every step looks in the ledger for its own entry first, so the question can be asked again
after a stop, or once a person has added measurements.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from kepler import (
    LAWS,
    Runs,
    fit_group_runs,
    group_heldout_statistic,
    group_parts,
    predict,
    predict_covariance,
    rank,
    separation,
    stack_order,
)
from kepler.runs import without_the_open

from research_loop import own_laws
from research_loop.analysis import (
    FLOOR,
    RIGHT,
    asked_again,
    beside,
    but_for_the_refused,
    choose_space,
    closeness_of,
    could_not_ask,
    equivalent,
    last_digits,
    misfit,
    near_or_unknown,
    none_fits,
    not_tested,
    own_interval,
    refused,
    runs_of,
    sharing_body,
    unsaid,
    usable,
    with_bounds,
    with_variants,
)
from research_loop.experiment import Experimenter, Observation, Pending
from research_loop.ledger import Ledger
from research_loop.loop import AWAITING, FINAL, NAMED, PASSED
from research_loop.planner import _reach, contenders, left_out, why_none
from research_loop.question import Question, xkey

Groups = dict[str, list[Observation]]


@dataclass(eq=False)
class JointFit:
    """One law fitted to every group at once, nothing shared, with what kepler.rank reads of a
    fit. `group_fit` is Kepler's GroupFit (None when the law could not be fitted at all)."""

    name: str
    group_fit: object | None
    success: bool
    message: str
    n: int
    n_constants: int
    bic: float
    neg2loglik: float
    r2_fit: float | None
    ill_conditioned: bool
    space: str
    rss: float = math.nan
    weighted: bool = True
    absolute_sigma: bool = True
    likelihood: str = "gaussian"
    inflate: bool = False

    @property
    def n_obs(self) -> int:
        return self.n

    @property
    def dof(self) -> int:
        return self.n - self.n_constants

    @property
    def param_expression(self):
        return LAWS[self.name].parametrized()[0]

    @property
    def variables(self) -> tuple[str, ...]:
        return LAWS[self.name].variables

    @property
    def design(self) -> dict | None:
        return None if self.group_fit is None else self.group_fit.dispersion_design

    def to_dict(self) -> dict:
        g = self.group_fit
        design = self.design or {}
        return {
            "name": self.name,
            "success": self.success,
            "message": self.message,
            "n": self.n,
            "n_constants": self.n_constants,
            "bic": self.bic,
            "r2_fit": self.r2_fit,
            "space": self.space,
            "params": {} if g is None else dict(zip(g.param_names, g.params, strict=True)),
            "stderr": {} if g is None else dict(zip(g.param_names, g.stderr, strict=True)),
            **({} if g is None else with_bounds(g)),
            "error_dof": None if g is None else g.error_dof,
            "scatter_terms": design.get("terms"),
            "scatter_beta": design.get("beta"),
        }


def joint_runs(by_group: Groups, space: str) -> dict[str, Runs]:
    """Each group's complete settings as kepler Runs (plain means), in the groups' order. Where
    the runs of one group are all the same and those of another differ, the one is known to a
    millionth, as any exact outcome is (`analysis.RIGHT`): errors of nothing but rounding would
    refuse the true law. So is the other, when it is but the last digits that they differ in."""
    runs = {g: runs_of(usable(rows, space), space) for g, rows in by_group.items()}
    if any(o.scatter(space) for rows in by_group.values() for o in usable(rows, space)):
        exact = [g for g, r in runs.items() if not r.within.any()]
        if exact and all(last_digits(r) for r in runs.values()):
            exact = list(runs)
        runs = {g: _to_a_millionth(r, space) if g in exact else r for g, r in runs.items()}
    return runs


def _to_a_millionth(r: Runs, space: str) -> Runs:
    y = np.abs(r.centre)
    size = 1.0 if space == "log" else np.maximum(y, FLOOR * np.max(y))
    within = (RIGHT * size) ** 2 * (np.asarray(r.counts) - 1)
    return Runs.from_summaries(r.x, r.counts, r.centre, within, space)


def _r2(group_fit, runs: dict[str, Runs]) -> float | None:
    """1 - (count-weighted squares about the law) / (about each group's own mean), on the fit
    scale: how kepler.rank tells a fit that is worse than no law at all."""
    about_law = about_mean = 0.0
    for g, r in runs.items():
        centre, _ = predict_covariance(group_fit.fit_for(g), r.x)
        about_law += float(np.sum(r.counts * (r.centre - centre) ** 2))
        mean = float(np.sum(r.counts * r.centre) / np.sum(r.counts))
        about_mean += float(np.sum(r.counts * (r.centre - mean) ** 2))
    if not math.isfinite(about_law):
        return None
    if about_mean <= 1e-300:
        return 1.0 if about_law <= 1e-300 else 0.0
    return 1.0 - about_law / about_mean


def fit_joint(
    question: Question, laws: Sequence[str], by_group: Groups, space: str
) -> list[JointFit]:
    """Every law fitted to every group at once, nothing shared (module docstring)."""
    own_laws.register(question.own_laws)  # (another question may begin elsewhere)
    runs = joint_runs(by_group, space)
    n = sum(r.settings for r in runs.values())
    out = []
    for law in laws:
        try:
            g = fit_group_runs(law, runs, shared=(), scatter=question.scatter)
        except (ValueError, np.linalg.LinAlgError) as exc:
            out.append(
                JointFit(law, None, False, str(exc), n, 0, math.nan, math.nan, None, False, space)
            )
            continue
        ok = bool(g.success)
        message = g.message
        if ok and g.dispersion_design is None:
            ok, message = False, "no repeated runs to make the joint errors from"
        out.append(
            JointFit(
                law,
                g,
                ok,
                message,
                n,
                g.n_constants,
                g.bic,
                g.neg2loglik,
                _r2(g, runs) if g.success else None,
                bool(g.ill_conditioned),
                space,
                rss=g.rss,
            )
        )
    return out


# =============================================================================
# Choosing the held-out settings
# =============================================================================


def _design(question: Question, entries, runs: dict[str, Runs], chosen, space: str) -> dict | None:
    """Whether the fitted settings plus `chosen`, in every group, can separate the two leading
    contenders: the BIC difference expected between them, the groups' added, taking each law in
    turn as the truth and keeping the harder case (research_loop.planner, for one group)."""
    named = [e for e in entries if e.name in LAWS]
    if len(named) < 2 or not chosen:
        return None
    a, b = named[0], named[1]
    repeats = question.repeats if question.kind != "table" else 1
    totals = []
    for truth, rival in ((a, b), (b, a)):
        total = 0.0
        for g, r in runs.items():
            one = truth.fit.group_fit.fit_for(g)
            noise = one.noise_variance
            if noise is None or not math.isfinite(noise):
                return None
            sd = [math.sqrt(noise / n) for n in r.counts] + [math.sqrt(noise / repeats)] * len(
                chosen
            )
            xs = [*r.x.tolist(), *[float(c) for c in chosen]]
            errors = {"relative": sd} if space == "log" else {"sigma": sd}
            try:
                sep = separation(
                    one, rival.name, xs, space=space, margin=question.decisive_bic, **errors
                )
            except ValueError:
                return None
            total += sep.expected_delta_bic
        totals.append(total)
    worst = min(totals)
    return {
        "pair": [a.name, b.name],
        "expected_delta_bic": worst,
        "margin": question.decisive_bic,
        "sufficient": worst >= question.decisive_bic,
        "repeat_factor": question.decisive_bic / worst if worst > 0 else None,
        "n_settings": sum(r.settings for r in runs.values()) + len(chosen) * len(runs),
    }


def plan_joint(
    question: Question,
    ranking,
    by_group: Groups,
    pool: Sequence[float],
    space: str,
    runs_left: float,
) -> dict:
    """The held-out settings for the next round, the same in every group: those where the
    contenders disagree most, each group's disagreement in units of its errors and the groups'
    added in quadrature. With one contender, the settings furthest from anything fitted. A law need
    not speak of a setting in every group (each may jump in another place); a setting that none
    speaks of in any is left out."""
    entries = contenders(question, ranking)
    runs = joint_runs(by_group, space)
    repeats = question.repeats if question.kind != "table" else 1
    fitted = sorted({float(x) for r in runs.values() for x in r.x})
    candidates = []
    for label in pool:
        x = float(label)
        predicted: dict[str, list[tuple[float, float, float]]] = {}
        for entry in entries:
            rows = []
            for g in runs:
                one = entry.fit.group_fit.fit_for(g)
                centre, cov = predict_covariance(one, [x])
                noise = (one.noise_variance or 0.0) / repeats
                rows.append((float(centre[0]), float(cov[0, 0]), noise))
            if any(math.isfinite(c + v) for c, v, _ in rows):
                predicted[entry.name] = rows
        if not predicted:
            continue
        if len(predicted) >= 2:
            score = 0.0
            for one, other in itertools.combinations(predicted.values(), 2):
                squared = sum(
                    (ci - cj) ** 2 / max(vi + vj + 2 * noise, 1e-300)
                    for (ci, vi, noise), (cj, vj, _) in zip(one, other, strict=True)
                    if math.isfinite(ci + vi + cj + vj)
                )
                score = max(score, math.sqrt(squared))
        else:
            score = _reach(x, fitted)
        candidates.append(
            {
                "label": label,
                "x": x,
                "score": score,
                "cost": question.cost([label]) * len(runs),
                "predicted": {
                    name: {
                        g: (math.exp(c) if space == "log" else c)
                        for g, (c, v, _) in zip(runs, rows, strict=True)
                        if math.isfinite(c + v)
                    }
                    for name, rows in predicted.items()
                },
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
        "design": _design(question, entries, runs, chosen, space),
        "candidates": candidates,
        "left_out": left_out(pool, candidates),
    }


# =============================================================================
# Predicting, judging, deciding
# =============================================================================


def joint_prediction_body(joint: JointFit, labels: Sequence[float], space: str) -> dict:
    """A law's predictions at the held-out settings in every group, as the ledger records them:
    everything the joint held-out test will use except the measurements."""
    g = joint.group_fit
    xs = sorted(float(label) for label in labels)
    blank = {
        name: Runs.from_summaries(xs, [1] * len(xs), [0.0] * len(xs), [0.0] * len(xs), space)
        for name in g.groups
    }
    centre, parts = group_parts(g, blank)
    order = stack_order(blank, g.groups)
    y, low, high, gaps = [], [], [], {}
    for name in g.groups:
        one = g.fit_for(name)
        value, lo, hi = predict(one, xs)
        gaps[name] = [list(gap) for gap in one.gaps]
        y += list(np.atleast_1d(value))
        low += list(np.atleast_1d(lo))
        high += list(np.atleast_1d(hi))
    return {
        "law": joint.name,
        "formula": LAWS[joint.name].formula,
        "space": space,
        "groups": list(g.groups),
        "labels": xs,
        "order": [[name, x] for name, x in order],
        "centre": centre,
        "parts": np.asarray(parts).tolist(),
        "y": y,
        "low": low,
        "high": high,
        "params": dict(zip(g.param_names, g.params, strict=True)),
        "stderr": dict(zip(g.param_names, g.stderr, strict=True)),
        "fit_n": joint.n,
        "bic": joint.bic,
        "r2_fit": joint.r2_fit,
        "errors": "runs",
        "error_dof": g.error_dof,
        "dispersion_design": g.dispersion_design,
        **({"gaps": gaps} if any(gaps.values()) else {}),
        **with_bounds(g),
    }


def _said_nothing(prediction: dict) -> set[tuple[str, str]]:
    """The held-out settings, each with its group, of which a recorded prediction says nothing
    (as `analysis.says_nothing`; whether its error has an end is told by its last `parts`)."""
    fitted, gaps = len(prediction["dispersion_design"]["counts"]), prediction.get("gaps") or {}
    told = without_the_open(prediction["parts"], fitted)[2]
    return {
        (g, xkey(x))
        for (g, x), said in zip(prediction["order"], told, strict=True)
        if not said or unsaid(gaps.get(g), float(x))
    }


def judge_joint(question: Question, prediction: dict, heldout: Groups, space: str) -> dict:
    """The joint held-out test of one recorded prediction: every group's held-out settings at
    once, and each group's on its own, which shows where a law fails."""
    index = {(name, xkey(x)): i for i, (name, x) in enumerate(prediction["order"])}
    new, skipped = {}, []
    for name in prediction["groups"]:
        rows = heldout.get(name, [])
        skipped += [f"{name}: {o.label:g}" for o in rows if not o.complete]
        keep = [o for o in usable(rows, space) if (name, xkey(o.label)) in index]
        if keep:
            new[name] = runs_of(keep, space)
    m = sum(r.settings for r in new.values())
    result = {"law": prediction["law"], "m": m, "skipped": skipped}
    untested = {
        **result,
        "status": "untested",
        "d2": None,
        "p": None,
        "inside": 0,
        "points": [],
        "by_group": {},
    }
    if not new:
        return untested
    centre = np.asarray(prediction["centre"], dtype=float)
    parts = np.asarray(prediction["parts"], dtype=float)
    design = prediction["dispersion_design"]

    def test(some: dict[str, Runs]):
        at = [index[(name, xkey(x))] for name, x in stack_order(some, prediction["groups"])]
        return at, group_heldout_statistic(centre[at], parts[:, at], some, design)

    try:
        at, whole = test(new)
    except np.linalg.LinAlgError:  # as in analysis.judge
        note = "the scatter does not follow the mean in any way that could be fitted"
        return {**untested, "note": f'{note}; ask with scatter = "pooled"'}
    if not whole.tested:
        still = _said_nothing(prediction)
        silent = all((g, xkey(x)) in still for g, r in new.items() for x in r.x)
        return {**untested, "note": whole.note, **({"silent": True} if silent else {})}
    points = []
    for i, point in zip(at, whole.points, strict=True):
        name, x = prediction["order"][i]
        observed = point["observed"]
        points.append(
            {
                "group": name,
                "label": x,
                "observed": math.exp(observed) if space == "log" else observed,
                "predicted": prediction["y"][i],
                "band_low": prediction["low"][i],
                "band_high": prediction["high"][i],
                "z": point["z"],
                "inside": bool(point["inside"]),
            }
        )
    by_group = {}
    for name, runs in new.items():
        _, own = test({name: runs})
        tested = own.m if own.tested else 0  # (a setting that nothing is said of is left out)
        inside = sum(p["inside"] for p in points if p["group"] == name)
        by_group[name] = {
            "m": tested,
            "p": own.p,
            "inside": inside - (runs.settings - tested),
        }
    return {
        **result,
        "m": whole.m,
        "status": "consistent" if whole.p >= question.alpha else "rejected",
        "d2": whole.d2,
        "p": whole.p,
        "reference": whole.reference,
        "errors": "runs",
        "inside": sum(p["inside"] for p in points) - (m - whole.m),
        "points": points,
        "by_group": by_group,
        **({"note": whole.note} if whole.note else {}),
    }


def _together(fit_obs: Groups, heldout: Groups, space: str) -> Groups:
    return {g: usable([*rows, *heldout.get(g, [])], space) for g, rows in fit_obs.items()}


def _same_everywhere(
    richer: JointFit, simpler: JointFit, by_group: Groups, space: str, tolerance: float
) -> bool:
    """Whether the richer law stays within the tolerance of the simpler one in every group."""
    return all(
        equivalent(
            richer.group_fit.fit_for(g),
            simpler.group_fit.fit_for(g),
            sorted({o.x for o in rows}),
            space,
            tolerance,
        )
        for g, rows in by_group.items()
    )


def closeness_joint(
    question: Question, predictions: dict[str, dict], heldout: Groups, space: str
) -> dict | None:
    """How close each law's recorded predictions came to every group's held-out settings
    (research_loop.analysis.closeness_of, every setting of every group at once)."""
    if question.data != "values" or question.robust:
        return None
    rows = []
    for group, obs in heldout.items():
        for o in usable(obs, space):
            own = own_interval(o, space)
            if own is not None:
                rows.append(((group, xkey(o.label)), {"group": group, "label": o.label}, *own))
    centres, silent = {}, {}
    for law, p in predictions.items():
        centres[law] = {
            (group, xkey(x)): math.nan if c is None else float(c)
            for (group, x), c in zip(p["order"], p["centre"], strict=True)
        }
        silent[law] = _said_nothing(p)
    return closeness_of(rows, centres, space, silent)


def decide_joint(
    question: Question, fit_obs: Groups, heldout: Groups, predictions: dict[str, dict], space: str
) -> dict:
    """A round's verdict from the recorded predictions and every group's held-out measurements
    (research_loop.analysis.decide, with the law across the groups as the unit)."""
    everything = _together(fit_obs, heldout, space)
    tests = []
    for law, p in predictions.items():
        still = _said_nothing(p)
        quiet = [(g, o.label) for g, rows in heldout.items() for o in usable(rows, space)
                 if (g, xkey(o.label)) in still]  # fmt: skip
        tests.append(asked_again(
            question, judge_joint(question, p, heldout, space), [f"{x:g} in {g}" for g, x in quiet],
            lambda law=law, quiet=quiet: _misfit(question, law, quiet, everything, space),
        ))  # fmt: skip
    close = closeness_joint(question, predictions, heldout, space)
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
    if not any(o.complete for rows in heldout.values() for o in rows):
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
        why = f"over all the groups (p < {question.alpha:g})"
        said = not_tested(base, tests) or none_fits(question, base, close, why)
        parts = list(everything.values())
        return but_for_the_refused(question, said, predictions, parts, space)
    combined = fit_joint(question, survivors, everything, space)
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
    rivals = [
        e.name
        for e in ranking.entries
        if e is not best
        and e.eligible
        and e.bic - best.bic < question.decisive_bic
        and (
            e.n_constants <= best.n_constants
            or not _same_everywhere(e.fit, best.fit, everything, space, question.equivalence)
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
            f"close to rule out on all the groups' data (BIC {gaps})",
        }
    if left := [t["law"] for t in tests if t.get("silent")]:
        again = rank(fit_joint(question, left, everything, space)).entries
        near = {e.name for e in again if near_or_unknown(e, best, question)}
        silent = [t for t in tests if t["law"] in near]
        if told := not_tested(base, silent, leader=best.name):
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
                "at every measured setting of every group"
            )
    note = f"{best.name} passed its held-out test over all the groups; " + (
        "; ".join(also) if also else "every other law was rejected"
    )
    fitted = best.fit.group_fit
    if where := [f"between {low:g} and {high:g} in {g}"
                 for g in fitted.groups for low, high in fitted.fit_for(g).gaps]:  # fmt: skip
        note += f"; it leaves open how {question.y} goes {' and '.join(where)}"
    return {**base, "verdict": "found", "law": best.name, "note": note}


def _misfit(question: Question, law: str, quiet, everything: Groups, space: str) -> float | None:
    """`analysis.misfit` in each group where a law had said nothing of a held-out setting: the
    constants there are the group's own, and only its own settings bear on them."""
    asked = []
    for g in dict.fromkeys(g for g, _ in quiet):
        p = misfit(question, law, [x for group, x in quiet if group == g], everything[g], space)
        if p is not None:
            asked.append(p)
    return min(1.0, len(asked) * min(asked)) if asked else None


def predictions_joint(
    question: Question, fits: Sequence[JointFit], labels, space: str
) -> dict[str, dict]:
    ranking = rank(fits)
    return {
        e.name: joint_prediction_body(e.fit, labels, space) for e in ranking.entries if e.eligible
    }


def fragility_joint(
    question: Question, fit_obs: Groups, heldout: Groups, decision: dict, space: str
) -> list[dict]:
    """The found law's verdict recomputed with settings left out of every group's fit: the one
    or two smallest, and each in turn."""
    labels = sorted({o.label for rows in heldout.values() for o in rows})
    settings = sorted({o.x for rows in fit_obs.values() for o in usable(rows, space)})
    fewest = min(len(usable(rows, space)) for rows in fit_obs.values())
    variants: list[tuple[str, set]] = []
    for k in (1, 2):
        if fewest - k >= question.min_points:
            variants.append((f"without the {k} smallest", set(settings[:k])))
    if fewest - 1 >= question.min_points:
        variants += [(f"without {x:g}", {x}) for x in settings]
    out = []
    for name, dropped in variants:
        subset = {g: [o for o in rows if o.x not in dropped] for g, rows in fit_obs.items()}
        fits = fit_joint(question, question.laws, subset, space)
        variant = decide_joint(
            question, subset, heldout, predictions_joint(question, fits, labels, space), space
        )
        out.append({"variant": name, "left_out": sorted(dropped), **beside(decision, variant)})
    return out


# =============================================================================
# The loop
# =============================================================================


def ask_joint(
    question: Question,
    make: Callable[[Question, int], tuple[Experimenter, str | None]],
    ledger: Ledger,
    *,
    provenance: dict | None = None,
    log: Callable[[str], None] | None = None,
    resume: dict | None = None,
):
    """`make(group_question, seq)`: the experimenter for one group and where its records go.
    `resume`: the question entry of an earlier call to carry on from. Returns a GroupOutcome."""
    from research_loop.groups import GroupOutcome

    log = log or (lambda message: None)
    groups = list(question.groups)
    made = {
        g: make(question.for_group(g), resume["seq"] if resume else len(ledger)) for g in groups
    }
    if resume is None:
        files = {g: made[g][1] for g in groups}
        resume = ledger.append(
            "question",
            {
                "id": question.id,
                "title": question.heading(),
                "spec": question.to_dict(),
                "provenance": provenance or {},
                "records_file": None,
                "records_files": files,
                "questions_asked_before": len(ledger.questions()),
                "groups": groups,
                "pooled": True,
            },
        )
    qh = resume["hash"]
    files = resume["body"].get("records_files") or {}
    experimenters = {g: made[g][0] for g in groups}

    def mine(kind: str, **match) -> list[dict]:
        return [
            e
            for e in ledger.of(kind)
            if e["body"].get("question") == qh
            and all(e["body"].get(k) == v for k, v in match.items())
        ]

    def record(kind: str, body: dict) -> dict:
        return ledger.append(kind, {"question": qh, **body})

    def spent() -> int:
        return sum(e["body"].get("runs", 0) for e in mine("observations"))

    def outcome_of(entry: dict) -> GroupOutcome:
        body = entry["body"]
        return GroupOutcome(
            question,
            qh,
            body["verdict"],
            body.get("law"),
            body["note"],
            body["round"],
            spent(),
            entry["hash"],
            {},
            body.get("sharing"),
        )

    def finish(round_no: int, verdict: str, note: str, **body) -> GroupOutcome:
        body.setdefault("final", True)
        entry = record(
            "verdict",
            {
                "round": round_no,
                "verdict": verdict,
                "note": note,
                "law": body.pop("law", None),
                "runs": spent(),
                **body,
            },
        )
        log(f"verdict: {verdict}" + (f" ({entry['body']['law']})" if entry["body"]["law"] else ""))
        return outcome_of(entry)

    def measured(round_no: int, role: str, labels: list[float]) -> tuple[dict, dict]:
        """Every group's run and observations entries for these settings, made if missing. A
        group that is waiting on a person does not stop the others being asked."""
        runs, seen, waiting = {}, {}, []
        for g in groups:
            found = mine("run_started", round=round_no, role=role, group=g)
            run = (
                found[0]
                if found
                else record(
                    "run_started",
                    {
                        "round": round_no,
                        "role": role,
                        "group": g,
                        "labels": labels,
                        "records_file": files.get(g),
                        "records_offset": experimenters[g].offset(),
                    },
                )
            )
            runs[g] = run
            have = mine("observations", run=run["hash"])
            if have:
                seen[g] = have[0]
                continue
            try:
                result = experimenters[g].measure(
                    run["body"]["labels"], run["body"]["records_offset"]
                )
            except Pending as pending:
                waiting.append(pending.request)
                continue
            seen[g] = record(
                "observations",
                {
                    "round": round_no,
                    "role": role,
                    "group": g,
                    "run": run["hash"],
                    "rows": [o.to_json() for o in result.observations],
                    "records": result.records,
                    "runs": result.runs,
                    "notes": result.notes,
                },
            )
        if waiting:
            raise Pending("\n\n".join(waiting))
        return runs, seen

    def rows(entries: dict) -> Groups:
        return {
            g: [Observation.from_json(r) for r in e["body"]["rows"]] for g, e in entries.items()
        }

    def hashes(entries: dict) -> dict:
        return {g: e["hash"] for g, e in entries.items()}

    for verdict in mine("verdict", final=True):
        return outcome_of(verdict)

    def awaiting(round_no: int, pending: Pending) -> GroupOutcome:
        log("waiting for measurements")
        return GroupOutcome(
            question, qh, AWAITING, None, pending.request, round_no, spent(), None, {}, None
        )

    cost = question.cost(question.fit_at) * len(groups)
    if not mine("run_started", round=0) and cost > question.max_runs:
        return finish(
            0, "inconclusive", "max_runs does not cover one measurement of fit_at in every group"
        )

    log(f"measuring the fit settings {list(question.fit_at)} in {len(groups)} groups")
    try:
        _, fit_entries = measured(0, "fit", list(question.fit_at))
    except Pending as pending:
        return awaiting(0, pending)
    fit_obs = {g: [o for o in obs if o.complete] for g, obs in rows(fit_entries).items()}
    fit_cites = [hashes(fit_entries)]
    if not any(o.n >= 2 for obs in fit_obs.values() for o in obs):
        return finish(
            0,
            "inconclusive",
            "the groups can be pooled only with repeated runs at each setting, to make the joint "
            "errors from; pool_groups = false asks each group on its own",
            cites={"fit_observations": fit_cites},
        )
    pool = list(question.heldout_pool)
    space = choose_space(question, [o for obs in fit_obs.values() for o in obs])
    if not any(o.scatter(space) for obs in fit_obs.values() for o in obs):
        return finish(
            0,
            "inconclusive",
            "every run of a setting gave the same, and the groups can be pooled only by how far "
            "runs differ, which the joint errors are made from; pool_groups = false asks each "
            "group on its own",
            cites={"fit_observations": fit_cites},
        )

    def absorb(held_entries: dict) -> None:
        nonlocal fit_obs, pool
        heldout = rows(held_entries)
        fit_obs = _together(fit_obs, heldout, space)
        fit_cites.append(hashes(held_entries))
        done = {xkey(o.label) for obs in heldout.values() for o in obs}
        pool = [label for label in pool if xkey(label) not in done]

    outcome = None
    for round_no in range(1, question.max_rounds + 1):
        earlier = mine("verdict", round=round_no)
        if earlier:  # judged in an earlier call, and not the last round
            outcome = outcome_of(earlier[0])
            absorb({g: ledger.get(h) for g, h in earlier[0]["body"]["cites"]["heldout"].items()})
            continue
        fewest = min(len(usable(obs, space)) for obs in fit_obs.values())
        if fewest < question.min_points:
            return finish(
                round_no,
                "inconclusive",
                f"a group has only {fewest} settings measured completely; "
                f"{question.min_points} are needed to fit",
                cites={"fit_observations": fit_cites},
            )

        plans = mine("plan", round=round_no)
        if not mine("run_started", round=round_no, role="heldout"):
            fits = fit_joint(question, question.laws, fit_obs, space)
            ranking = rank(fits)
            fits_json = {f.name: f.to_dict() for f in fits}
            if ranking.best is None:
                left = refused(question, {}, list(fit_obs.values()), space)
                return finish(
                    round_no,
                    "inconclusive" if left else "none fits",
                    could_not_ask(left, sharp=False) if left else ranking.note,
                    ranking=ranking.to_dict(),
                    fits=fits_json,
                    cites={"fit_observations": fit_cites},
                )
            if not plans:
                plan = plan_joint(
                    question, ranking, fit_obs, pool, space, question.max_runs - spent()
                )
                plans = [
                    record(
                        "plan",
                        {
                            "round": round_no,
                            "space": space,
                            "fit_labels": {g: [o.label for o in obs] for g, obs in fit_obs.items()},
                            "ranking": ranking.to_dict(),
                            "fits": fits_json,
                            **plan,
                        },
                    )
                ]
            labels = plans[0]["body"]["chosen"]
            log(f"round {round_no}: {ranking.note}; held-out settings {labels}")
            if not labels:
                return finish(
                    round_no,
                    "inconclusive",
                    why_none(question, plans[0]["body"], pool, outcome),
                    ranking=ranking.to_dict(),
                    cites={"fit_observations": fit_cites, "plan": plans[0]["hash"]},
                )
            written = {e["body"]["law"] for e in mine("prediction", round=round_no)}
            for entry in ranking.entries:
                if entry.eligible and entry.name not in written:
                    record(
                        "prediction",
                        {
                            "round": round_no,
                            "plan": plans[0]["hash"],
                            **joint_prediction_body(entry.fit, labels, space),
                        },
                    )
        plan_entry = plans[0]
        labels = plan_entry["body"]["chosen"]
        registered = mine("prediction", round=round_no)
        predictions = {e["body"]["law"]: e["body"] for e in registered}

        try:
            runs, held_entries = measured(round_no, "heldout", labels)
        except Pending as pending:
            return awaiting(round_no, pending)
        heldout = rows(held_entries)

        decision = decide_joint(question, fit_obs, heldout, predictions, space)
        verdict, note = decision["verdict"], decision["note"]
        everything = _together(fit_obs, heldout, space)
        context = rank(fit_joint(question, question.laws, everything, space))
        variants = []
        if verdict in NAMED:
            variants = fragility_joint(question, fit_obs, heldout, decision, space)
            verdict, note = with_variants(decision, variants, PASSED[decision["verdict"]])
        last_round = round_no == question.max_rounds or verdict in FINAL
        cites = {
            "predictions": [e["hash"] for e in registered],
            "runs": hashes(runs),
            "heldout": hashes(held_entries),
            "fit_observations": list(fit_cites),
            "plan": plan_entry["hash"],
        }
        supported, why_not = None, None
        if verdict == "found":
            try:
                body = sharing_body(question, decision["law"], everything, space)
            except (ValueError, np.linalg.LinAlgError) as exc:
                why_not = f"the groups' constants could not be compared ({exc})"
            else:
                used = [h for part in [*fit_cites, hashes(held_entries)] for h in part.values()]
                entry = record("sharing", {**body, "cites": {"observations": used}})
                cites["sharing"] = entry["hash"]
                supported = body["verdict"]
                log(f"sharing: {supported['note']}")
            note = f"{note}; " + (supported["note"] if supported else why_not)
        outcome = finish(
            round_no,
            verdict,
            note,
            law=decision["law"] if verdict in NAMED else None,
            leading=decision["leading"],
            tests=decision["tests"],
            survivors=decision["survivors"],
            rivals=decision["rivals"],
            combined_ranking=decision["combined_ranking"],
            combined_fits=decision["combined_fits"],
            closeness=decision.get("closeness"),
            all_data_ranking=context.to_dict(),
            fit_ranking=plan_entry["body"]["ranking"],
            fits=plan_entry["body"]["fits"],
            robustness=variants,
            space=space,
            final=last_round,
            sharing=supported,
            sharing_not_compared=why_not,
            cites=cites,
        )
        if last_round:
            return outcome
        absorb(held_entries)
        log(f"round {round_no} settled nothing; its held-out settings join the fit")
    return outcome
