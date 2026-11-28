"""
A study of the loop's decision rule, now that its error bars are honest.

    python scripts/decision_rule.py --out docs/decision-rule

Why. With Kepler's error bars (research-loop 9363534) the self-check passed, but with 20 runs
per setting it named a true power law as another law 2.9% of the time on independent streams
(the old, wider error bars: 0.8%), while naming the right law far more often. Of seven such
cases, three were the true law failing its held-out test by chance while a similar wrong law
passed, and four were the true law passing but BIC on all the data preferring the wrong law by
more than 6 points (docs/selfcheck-history.md, run 2). The rule's settings, alpha 0.01 in each
round and a 6-point margin, were chosen in lattice-lab with the old error bars.

The variants, each a setting of the question's own `alpha` and `decisive_bic`, written down
before any was run:

    V0  alpha 0.01,  margin 6     the rule as it is
    V1  alpha 0.005, margin 6     the 1% level split over the two rounds (Bonferroni), so that a
                                  true law fails a held-out test in either round at most 1% of
                                  the time; aimed at the first kind of case
    V2  alpha 0.01,  margin 10    "very strong" evidence on Kass and Raftery's scale, where 6 is
                                  "strong"; aimed at the second kind
    V3  alpha 0.005, margin 10    both
    V4  alpha 0.01,  no margin    a law is named only when every other law that passed is
                                  practically the same law: the pre-registered held-out tests
                                  decide, and BIC never does

The data: the self-check's six laws and three regimes (20 runs per setting at spread 0.35, 4 at
0.6, and one run at 0.08), on development streams (salts 7 to 12, 40 questions each: 240 per law
and regime), never on the self-check's own stream.

The rule for choosing, written down before any was run: among the variants whose worst wrong
rate, over the six laws, is at most 2% in each of the three regimes, the one with the highest
mean correct rate on normal data; ties to the smaller change (V0, then V1 and V2, then V3, then
V4). At 2%, a stream of 20 questions reaches the self-check's 5% mark (two wrong) about 6% of the
time. If no variant qualifies, the rule stays as it is. The variant chosen is then run once on
the self-check's own stream against its unchanged marks.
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
from research_loop.selfcheck import TRUE_LAWS, SyntheticExperimenter, synthetic_question

VARIANTS = {
    "V0": {"alpha": 0.01, "decisive_bic": 6.0},
    "V1": {"alpha": 0.005, "decisive_bic": 6.0},
    "V2": {"alpha": 0.01, "decisive_bic": 10.0},
    "V3": {"alpha": 0.005, "decisive_bic": 10.0},
    "V4": {"alpha": 0.01, "decisive_bic": math.inf},
}
REGIMES = {"normal": (20, 0.35), "thin": (4, 0.6), "single": (1, 0.08)}
SALTS = range(7, 13)
PER_SALT = 40
MAX_WRONG = 0.02


def run(variant: dict, law: str, repeats: int, spread: float) -> dict:
    question = dataclasses.replace(synthetic_question(law, repeats), **variant)
    law_index = list(TRUE_LAWS).index(law)
    out = {
        "correct": 0,
        "wrong": 0,
        "fragile": 0,
        "inconclusive": 0,
        "none_fits": 0,
        "wrong_laws": {},
    }
    for salt in SALTS:
        for replicate in range(PER_SALT):
            rng = np.random.default_rng([law_index, replicate, repeats, salt])
            experimenter = SyntheticExperimenter(law, TRUE_LAWS[law], question, spread, rng)
            outcome = ask(question, experimenter, Ledger(None))
            if outcome.verdict == "found":
                if outcome.law == law:
                    out["correct"] += 1
                else:
                    out["wrong"] += 1
                    out["wrong_laws"][outcome.law] = out["wrong_laws"].get(outcome.law, 0) + 1
            elif outcome.verdict == "fragile":
                out["fragile"] += 1
            elif outcome.verdict == "none fits":
                out["none_fits"] += 1
            else:
                out["inconclusive"] += 1
    out["questions"] = len(SALTS) * PER_SALT
    return out


def choose(results: dict) -> dict:
    """The rule in the module docstring."""
    summary = {}
    for name, regimes in results.items():
        worst = {
            r: max(cell["wrong"] / cell["questions"] for cell in laws.values())
            for r, laws in regimes.items()
        }
        correct = float(
            np.mean([c["correct"] / c["questions"] for c in regimes["normal"].values()])
        )
        summary[name] = {
            "worst_wrong": worst,
            "normal_correct": correct,
            "qualifies": all(v <= MAX_WRONG for v in worst.values()),
        }
    order = list(VARIANTS)
    eligible = [v for v in order if summary[v]["qualifies"]]
    if not eligible:
        return {
            "chosen": "V0",
            "why": "no variant qualified: the rule stays as it is",
            "summary": summary,
        }
    best = max(summary[v]["normal_correct"] for v in eligible)
    tied = [v for v in eligible if summary[v]["normal_correct"] == best]
    rank = {"V0": 0, "V1": 1, "V2": 1, "V3": 2, "V4": 3}
    chosen = min(tied, key=lambda v: (rank[v], order.index(v)))
    return {
        "chosen": chosen,
        "why": "highest normal-data correct rate among those qualifying",
        "summary": summary,
    }


def render(result: dict) -> str:
    lines = [
        "# The decision rule, studied on development streams",
        "",
        "Salts 7 to 12, 240 questions per law and regime. Written by "
        "scripts/decision_rule.py; the variants and the rule for choosing are in its "
        "docstring, committed before the run.",
        "",
    ]
    choice = result["choice"]
    lines += [
        f"**Chosen: {choice['chosen']}** ({choice['why']}).",
        "",
        "| Variant | alpha | margin | Worst wrong: normal | thin | single | Qualifies | Mean correct, normal |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, s in choice["summary"].items():
        v = VARIANTS[name]
        margin = "none" if math.isinf(v["decisive_bic"]) else f"{v['decisive_bic']:g}"
        w = s["worst_wrong"]
        lines.append(
            f"| {name} | {v['alpha']} | {margin} | {w['normal']:.3f} | {w['thin']:.3f} | "
            f"{w['single']:.3f} | {'yes' if s['qualifies'] else 'no'} | {s['normal_correct']:.3f} |"
        )
    for regime in REGIMES:
        lines += [
            "",
            f"## {regime}",
            "",
            "| Law | " + " | ".join(f"{v} right / wrong" for v in VARIANTS) + " |",
            "| --- | " + " | ".join("---" for _ in VARIANTS) + " |",
        ]
        for law in TRUE_LAWS:
            cells = [result["results"][v][regime][law] for v in VARIANTS]
            lines.append(
                f"| {law} | " + " | ".join(f"{c['correct']} / {c['wrong']}" for c in cells) + " |"
            )
    lines += ["", f"{result['seconds']:.0f} s.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    began = time.time()
    results = {}
    for name, variant in VARIANTS.items():
        results[name] = {}
        for regime, (repeats, spread) in REGIMES.items():
            results[name][regime] = {}
            for law in TRUE_LAWS:
                results[name][regime][law] = run(variant, law, repeats, spread)
                cell = results[name][regime][law]
                print(
                    f"{name} {regime} {law}: right {cell['correct']} wrong {cell['wrong']}",
                    file=sys.stderr,
                    flush=True,
                )
    result = {
        "variants": {
            k: {**v, "decisive_bic": None if math.isinf(v["decisive_bic"]) else v["decisive_bic"]}
            for k, v in VARIANTS.items()
        },
        "results": results,
        "seconds": time.time() - began,
    }
    result["choice"] = choose(results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    args.out.with_suffix(".md").write_text(render(result))
    print(render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
