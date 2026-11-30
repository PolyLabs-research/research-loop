"""
Do the closeness bounds hold? A check on synthetic questions whose true law is known.

    python scripts/closeness_check.py --salts 21,22 --per-salt 20 --out docs/closeness-look

Every verdict on values records, for every law, a bound on how far its recorded predictions
can be from the held-out settings' true values (research_loop.analysis.closeness_of), meant to
hold for every law at once at least 95% of the time. Here the truth is known, so each bound can
be checked: in each question, did every law's recorded predictions lie within their bounds of
the true values at every held-out setting? And with a tolerance set, how often is a law named
"approximate" whose recorded predictions in truth missed by more than the tolerance?

The questions are the self-check's: its six laws as the truth, settings 8 to 32 fitted and 40
to 128 held out, log-normal scatter. Each truth is asked two ways, with its own law in the
library and without it (the five others), so that "none fits" and near misses are common. Three
regimes by default: normal (20 runs per setting, spread 0.35), thin (4 runs, spread 0.6) and
many (100 runs, spread 0.35, where exact tests reject laws that are close); and, with
`--regimes precise`, precise (40 runs, spread 0.05), where the held-out values are known to a
few percent and a law that is close but not exact can be named approximate. With three groups
pooled (an `a` of their own each), on the first regime given. Every question has
`tolerance = 0.10`.

With `--near`, the truths are instead near misses: a logarithm whose slope eases at large x,
25 ln x - 20 - k (ln x / ln 8)^2, asked with the six laws. A logarithm fitted at 8 to 32 then
misses the held-out settings by a known amount, which grows with k (at x = 128: 2% for k = 2,
7% for k = 5, 14% for k = 8, 22% for k = 10), on either side of the 10% tolerance. These are
the questions in which a law can be named approximate, rightly or wrongly.

Draws are seeded by (law, replicate, runs, salt), and for groups by the group too.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.selfcheck import (
    GROUP_SCALES,
    TRUE_LAWS,
    SyntheticExperimenter,
    synthetic_question,
)

TOLERANCE = 0.10
NEAR = {"bent2": 2.0, "bent5": 5.0, "bent8": 8.0, "bent10": 10.0}  # k of the near misses


def bent(k: float, scale: float = 1.0):
    """The near-miss truth: a logarithm whose slope eases at large x (module docstring)."""
    return lambda x: scale * (25.0 * math.log(x) - 20.0 - k * (math.log(x) / math.log(8)) ** 2)


class NearExperimenter(SyntheticExperimenter):
    """SyntheticExperimenter with a near-miss truth in place of a library law."""

    def __init__(self, truth, question, spread, rng) -> None:
        super().__init__("logarithmic", TRUE_LAWS["logarithmic"], question, spread, rng)
        self._truth = truth

    def truth(self, x: float) -> float:
        return float(self._truth(float(x)))


REGIMES = {
    "normal": {"repeats": 20, "spread": 0.35},
    "thin": {"repeats": 4, "spread": 0.6},
    "many": {"repeats": 100, "spread": 0.35},
    # precise measurements: the held-out values are known to a few percent, so a law that is
    # close but not exact is rejected by the exact test and can be named approximate
    "precise": {"repeats": 40, "spread": 0.05},
}
LIBRARIES = ("with its own law", "without it")


def _truth(law: str, scale: float = 1.0):
    if law in NEAR:
        return bent(NEAR[law], scale)
    probe = SyntheticExperimenter(
        law, {**TRUE_LAWS[law], "a": TRUE_LAWS[law]["a"] * scale},
        synthetic_question(law, 1), 0.0, np.random.default_rng(0),
    )  # fmt: skip
    return probe.truth


def _question(law: str, repeats: int, library: str, groups: bool):
    laws = tuple(TRUE_LAWS) if library == LIBRARIES[0] else tuple(k for k in TRUE_LAWS if k != law)
    if law in NEAR:
        return dataclasses.replace(
            synthetic_question("logarithmic", repeats), id=f"closeness-{law}", tolerance=TOLERANCE,
            **({"groups": tuple(GROUP_SCALES), "pool_groups": True} if groups else {}),
        )  # fmt: skip
    extra = {"groups": tuple(GROUP_SCALES), "pool_groups": True} if groups else {}
    return dataclasses.replace(
        synthetic_question(law, repeats), laws=laws, tolerance=TOLERANCE, **extra
    )


def _check(ledger: Ledger, verdict: dict, truths: dict, space: str) -> dict | None:
    """Whether every law's bound held at every held-out setting, and how far the named law (if
    any) in truth missed."""
    close = verdict.get("closeness")
    if not close:
        return None
    by_law = {
        ledger.get(h)["body"]["law"]: ledger.get(h)["body"] for h in verdict["cites"]["predictions"]
    }
    held, worst_true = True, {}
    for entry in close["laws"]:
        p = by_law[entry["law"]]
        if "order" in p:  # pooled groups
            centre = {(g, float(x)): c for (g, x), c in zip(p["order"], p["centre"], strict=True)}
        else:
            centre = {(None, float(x)): c for x, c in zip(p["labels"], p["centre"], strict=True)}
        misses = []
        for point in entry["points"]:
            group = point.get("group")
            truth = truths[group](float(point["label"]))
            c = centre[(group, float(point["label"]))]
            miss = math.expm1(c - math.log(truth)) if space == "log" else c / truth - 1.0
            misses.append(abs(miss))
            held = held and abs(miss) <= point["bound"] * (1 + 1e-12)
        worst_true[entry["law"]] = max(misses)
    return {
        "held": held,
        "worst_true": worst_true,
        "closest": close["closest"],
        "bound": close["bound"],
    }


def run(law: str, regime: str, library: str, replicates: int, salt: int, groups: bool) -> dict:
    setting = REGIMES[regime]
    question = _question(law, setting["repeats"], library, groups)
    law_index = [*TRUE_LAWS, *NEAR].index(law)
    out = {"questions": 0, "checked": 0, "held": 0, "verdicts": {}, "approximate": 0,
           "approximate_beyond": 0, "closest_within": 0, "bounds": []}  # fmt: skip
    bounds = out["bounds"]
    for replicate in range(replicates):
        ledger = Ledger(None)
        if groups:
            from research_loop.groups import ask_groups

            def make(part, seq, replicate=replicate):
                index = list(GROUP_SCALES).index(part.group)
                rng = np.random.default_rng([law_index, replicate, setting["repeats"], salt, index])
                if law in NEAR:
                    truth = bent(NEAR[law], GROUP_SCALES[part.group])
                    return NearExperimenter(truth, part, setting["spread"], rng), None
                params = {**TRUE_LAWS[law], "a": TRUE_LAWS[law]["a"] * GROUP_SCALES[part.group]}
                return SyntheticExperimenter(law, params, part, setting["spread"], rng), None

            outcome = ask_groups(question, make, ledger)
            truths = {g: _truth(law, s) for g, s in GROUP_SCALES.items()}
        else:
            rng = np.random.default_rng([law_index, replicate, setting["repeats"], salt])
            if law in NEAR:
                experimenter = NearExperimenter(bent(NEAR[law]), question, setting["spread"], rng)
            else:
                experimenter = SyntheticExperimenter(
                    law, TRUE_LAWS[law], question, setting["spread"], rng
                )
            outcome = ask(question, experimenter, ledger)
            truths = {None: _truth(law)}
        out["questions"] += 1
        out["verdicts"][outcome.verdict] = out["verdicts"].get(outcome.verdict, 0) + 1
        final = ledger.get(outcome.verdict_hash)["body"] if outcome.verdict_hash else {}
        space = final.get("space", "log")
        checked = _check(ledger, final, truths, space) if final else None
        if checked is None:
            continue
        out["checked"] += 1
        out["held"] += checked["held"]
        bounds.append(checked["bound"])
        out["closest_within"] += checked["worst_true"][checked["closest"]] <= TOLERANCE
        if outcome.verdict == "approximate":
            out["approximate"] += 1
            out["approximate_beyond"] += checked["worst_true"][outcome.law] > TOLERANCE
    return out


def render(result: dict) -> str:
    lines = [
        "# Closeness bounds: a check on synthetic questions",
        "",
        f"Salts {result['salts']}, {result['per_salt']} questions a cell each; tolerance "
        f"{TOLERANCE:.0%}. `Held`: the questions in which every law's bound held at every held-out "
        "setting (it should be at least 95%). `Approximate, beyond`: a law named approximate "
        "whose recorded predictions in truth missed by more than the tolerance somewhere.",
        "",
        "| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | "
        "Approximate | Approximate, beyond | Closest bound (median) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for c in result["cells"]:
        held = f"{c['held'] / c['checked']:.3f}" if c["checked"] else "-"
        verdicts = ", ".join(f"{k} {v}" for k, v in sorted(c["verdicts"].items()))
        finite = [b for b in c["bounds"] if math.isfinite(b)]
        median = f"{np.median(finite):.1%}" if finite else "-"
        lines.append(
            f"| {c['law']}{' (3 groups)' if c['groups'] else ''} | {c['regime']} | "
            f"{c['library']} | "
            f"{c['questions']} | {c['checked']} | {held} | {verdicts} | {c['approximate']} | "
            f"{c['approximate_beyond']} | {median} |"
        )
    total = {
        k: sum(c[k] for c in result["cells"])
        for k in ("checked", "held", "approximate", "approximate_beyond")
    }
    lines += [
        "",
        f"All cells: bounds held in {total['held']} of {total['checked']} questions "
        f"({total['held'] / max(total['checked'], 1):.3f}); "
        f"{total['approximate']} named approximate, "
        f"{total['approximate_beyond']} of them in truth beyond the tolerance.",
        "",
        f"{result['seconds']:.0f} s.",
        "",
    ]
    return "\n".join(lines)


def judge(parts: list[dict], marks: dict) -> dict:
    """The registered run (its three parts) against thresholds.toml [closeness]."""
    cells = [c for part in parts for c in part["cells"]]
    near = [c for part in parts if part.get("near") for c in part["cells"]]
    groups = [c for c in cells if c["groups"]]
    share = lambda rows, k, n: sum(c[k] for c in rows) / max(sum(c[n] for c in rows), 1)  # noqa: E731
    close_in = [c for c in near if NEAR[c["law"]] <= 5.0]
    named = sum(
        c["verdicts"].get("found", 0) + c["verdicts"].get("approximate", 0) for c in close_in
    )
    approximate = sum(c["approximate"] for c in cells)
    checks = {
        "coverage_all": (share(cells, "held", "checked"), ">=", marks["coverage_all_min"]),
        "coverage_groups": (share(groups, "held", "checked"), ">=", marks["coverage_groups_min"]),
        "coverage_near": (share(near, "held", "checked"), ">=", marks["coverage_near_min"]),
        "approximate_beyond": (
            sum(c["approximate_beyond"] for c in cells) / max(approximate, 1), "<=",
            marks["approximate_beyond_max"],
        ),
        "near_named": (named / max(sum(c["questions"] for c in close_in), 1), ">=",
                       marks["near_named_min"]),
    }  # fmt: skip
    out = {
        name: {"value": v, "op": op, "mark": m, "passed": bool(v >= m if op == ">=" else v <= m)}
        for name, (v, op, m) in checks.items()
    }
    return {"passed": all(c["passed"] for c in out.values()), "checks": out,
            "questions": sum(c["questions"] for c in cells),
            "approximate": approximate}  # fmt: skip


def render_judged(judged: dict, files: list[str]) -> str:
    lines = [
        "# The closeness check, registered run",
        "",
        f"**{'PASSED' if judged['passed'] else 'FAILED'}** against thresholds.toml [closeness], "
        f"{judged['questions']} questions, {judged['approximate']} named approximate. The parts: "
        + ", ".join(f"[{Path(f).name}]({Path(f).name})" for f in files)
        + ".",
        "",
        "| Check | Value | Mark | |",
        "| --- | --- | --- | --- |",
    ]
    for name, c in judged["checks"].items():
        lines.append(
            f"| {name} | {c['value']:.4f} | {c['op']} {c['mark']} | "
            f"{'pass' if c['passed'] else 'FAIL'} |"
        )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--salts", default="21,22")
    parser.add_argument("--per-salt", type=int, default=20)
    parser.add_argument("--groups-per-salt", type=int, default=None)
    parser.add_argument("--regimes", default="normal,thin,many")
    parser.add_argument("--near", action="store_true", help="the near-miss truths instead")
    parser.add_argument(
        "--judge",
        nargs="+",
        default=None,
        help="judge these result files (.json) against the marks, write --out",
    )
    args = parser.parse_args(argv)
    if args.judge:
        from research_loop.selfcheck import load_thresholds

        parts = [json.loads(Path(f).read_text()) for f in args.judge]
        judged = judge(parts, load_thresholds()["closeness"])
        args.out.with_suffix(".json").write_text(json.dumps(judged, indent=1))
        args.out.with_suffix(".md").write_text(render_judged(judged, args.judge))
        print(render_judged(judged, args.judge))
        return 0 if judged["passed"] else 1
    regimes = [r for r in args.regimes.split(",") if r]
    salts = [int(v) for v in args.salts.split(",")]
    grouped = (
        args.groups_per_salt if args.groups_per_salt is not None else max(args.per_salt // 2, 1)
    )
    began = time.time()
    cells = []
    truths = list(NEAR) if args.near else list(TRUE_LAWS)
    libraries = LIBRARIES[:1] if args.near else LIBRARIES  # the six laws, the logarithm close
    plan = [(law, regime, library, False, args.per_salt) for law in truths
            for regime in regimes for library in libraries]  # fmt: skip
    if grouped:
        plan += [(law, regimes[0], library, True, grouped) for law in truths
                 for library in libraries]  # fmt: skip
    for law, regime, library, groups, per_salt in plan:
        total = None
        for salt in salts:
            part = run(law, regime, library, per_salt, salt, groups)
            if total is None:
                total = part
                continue
            for k in (
                "questions",
                "checked",
                "held",
                "approximate",
                "approximate_beyond",
                "closest_within",
            ):
                total[k] += part[k]
            total["bounds"] += part["bounds"]
            for k, v in part["verdicts"].items():
                total["verdicts"][k] = total["verdicts"].get(k, 0) + v
        cells.append({"law": law, "regime": regime, "library": library, "groups": groups, **total})
        print(
            f"{law} {regime} {library}{' groups' if groups else ''}: held {total['held']} of "
            f"{total['checked']}; approximate {total['approximate']}, "
            f"beyond {total['approximate_beyond']}",
            file=sys.stderr,
            flush=True,
        )
    result = {
        "salts": salts,
        "per_salt": args.per_salt,
        "regimes": regimes,
        "near": args.near,
        "cells": cells,
        "seconds": time.time() - began,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    args.out.with_suffix(".md").write_text(render(result))
    print(render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
