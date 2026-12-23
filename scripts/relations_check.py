"""
Does `lab relate` find a relation when there is one, stay quiet when there is none, and name the
measurement that settles a target? A check on synthetic outcomes whose truth is known.

    python scripts/relations_check.py --salts 91,92 --per-salt 100 --out docs/relations-look

Worlds. Every world is a set of true values M(x) on the log scale, asked with the same settings:

    double    M(2x) = q M(x) + c for every x, and nothing else ties two settings together: every
              odd number starts a class with a level of its own, normal about log 30 with spread
              0.5
    triple    the same with 3 in place of 2, so that the same question needs a different setting
    none      every setting has a level of its own
    trend     a power law with an offset of its own at every setting (spread 0.5)
    smooth    a power law: every multiplier holds

q is 1 in half of the worlds and uniform from 0.8 to 1.25 in the rest; c is uniform from 0.2 to
1. Three regimes: exact (one run, no noise), normal (20 runs of spread 0.35, a standard error
of 0.08) and thin (4 runs of spread 0.6, a standard error of 0.3).

Two targets, 104 = 8 x 13 and 117 = 9 x 13, are never measured before they are predicted, and
nothing with a factor 13 is measured at first. In a doubling world 104 is settled by 13, 26 or
52 and 117 by nothing in the pool; in a tripling world 117 is settled by 13 or 39 and 104 by
nothing. 100, 96, 108 and 120, the nearest settings, are in the pool and help with neither.

Counted, for each world and regime: how often a multiplier was named; how often one that does not
hold there was; how often each target got the right advice, no advice, or wrong advice; and,
where a target was predicted, how often its 95% band (its 1% reach, when exact) held the truth,
and its median error beside that of the nearest setting's own reading.

Draws are seeded by (world, regime, replicate, salt). With `--judge` the run is compared with the
marks of thresholds.toml, [relations].
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import tomllib
from pathlib import Path

import numpy as np

import research_loop
from research_loop.experiment import Measurement, observe
from research_loop.ledger import Ledger
from research_loop.question import Question
from research_loop.relations import ask_relations

WORLDS = ("double", "triple", "none", "trend", "smooth")
REGIMES = {"exact": (1, 0.0), "normal": (20, 0.35), "thin": (4, 0.6)}
FIT_AT = (8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 27, 30, 33, 36)
POOL = (13, 26, 28, 32, 39, 40, 42, 44, 48, 52, 54, 60, 66, 72, 96, 100, 108, 120)
TARGETS = {104: 100, 117: 120}  # each target and the pool's nearest setting to it
SETTLED_BY = {"double": {104: {13, 26, 52}, 117: set()}, "triple": {104: set(), 117: {13, 39}}}
HOLDS = {"double": {2, 4, 8}, "triple": {3, 9}, "none": set(), "trend": set(),
         "smooth": set(range(2, 13))}  # fmt: skip


def make_world(name: str, rng: np.random.Generator):
    """M(x), the true value on the log scale (module docstring)."""
    q = 1.0 if rng.random() < 0.5 else rng.uniform(0.8, 1.25)
    c, level, slope = rng.uniform(0.2, 1.0), math.log(30), rng.uniform(0.3, 1.5)
    own: dict[int, float] = {}

    def start(m: int) -> float:
        if m not in own:
            own[m] = float(rng.normal(0.0, 0.5))
        return own[m]

    def tied(k: int):
        def value(x: int) -> float:
            steps = 0
            while x % k == 0:
                x, steps = x // k, steps + 1
            z = level + start(x)
            for _ in range(steps):
                z = q * z + (c if q == 1.0 else c + (1.0 - q) * level)
            return z

        return value

    if name == "double":
        return tied(2)
    if name == "triple":
        return tied(3)
    if name == "none":
        return lambda x: level + start(x)
    trend = lambda x: level + slope * math.log(x / 8)  # noqa: E731
    return trend if name == "smooth" else lambda x: trend(x) + start(x)


class WorldExperimenter:
    def __init__(self, world, runs: int, spread: float, rng) -> None:
        self.world, self.runs, self.spread, self.rng = world, runs, spread, rng

    def offset(self) -> int:
        return 0

    def measure(self, labels, since: int) -> Measurement:
        rows = []
        for x in sorted(labels):
            centre = self.world(int(x))
            rows.append(observe(x, [
                {"x": x, "seed": s, "y": math.exp(centre + self.spread * self.rng.normal())}
                for s in range(1, self.runs + 1)
            ]))  # fmt: skip
        return Measurement(rows, runs=self.runs * len(rows))


def one(world: str, regime: str, replicate: int, salt: int) -> dict:
    runs, spread = REGIMES[regime]
    seed = [WORLDS.index(world), list(REGIMES).index(regime), replicate, salt]
    truth = make_world(world, np.random.default_rng([3000, *seed]))
    order = sorted({*FIT_AT, *POOL, *TARGETS})
    values = {x: truth(x) for x in order}  # drawn once, in one order, whatever is measured
    rng = np.random.default_rng([4000, *seed])
    question = Question(
        id=f"{world}-{regime}", fit_at=FIT_AT, heldout_pool=POOL, repeats=runs,
        experiment={"kind": "function", "function": "synthetic:world"},
    )  # fmt: skip
    experimenter = WorldExperimenter(values.__getitem__, runs, spread, rng)
    outcome = ask_relations(question, experimenter, Ledger(None), targets=list(TARGETS))
    named = [r.multiplier for r in outcome.relations]
    row = {"world": world, "regime": regime, "verdict": outcome.verdict, "named": named,
           "false": [k for k in named if k not in HOLDS[world]], "runs": outcome.runs,
           "targets": {}}  # fmt: skip
    advice = {int(a["target"]): a for a in outcome.targets}
    for target, nearest in TARGETS.items():
        a = advice.get(target, {"status": "none", "by": None})
        told = a.get("predicted")
        near = math.exp(values[nearest] + rng.normal() * spread / math.sqrt(runs))
        true = math.exp(values[target])
        entry = {"status": a["status"], "by": a["by"], "near_error": abs(math.log(near / true))}
        if told is not None:
            low = a.get("low", told / 1.01)
            high = a.get("high", told * 1.01)
            entry |= {"error": abs(math.log(told / true)), "held": bool(low <= true <= high)}
        if world in SETTLED_BY:
            can = SETTLED_BY[world][target]
            if a["status"] in ("measure", "settled"):
                entry["advice"] = "right" if a["by"] in can else "wrong"
            elif a["status"] == "out of reach" and not can and named:
                entry["advice"] = "right"
            else:
                entry["advice"] = "none"
        row["targets"][target] = entry
    return row


def tally(rows: list[dict]) -> dict:
    n = len(rows)
    out = {"questions": n, "named": sum(bool(r["named"]) for r in rows),
           "false": sum(bool(r["false"]) for r in rows),
           "multipliers": {}}  # fmt: skip
    for r in rows:
        for k in r["named"]:
            out["multipliers"][k] = out["multipliers"].get(k, 0) + 1
    for t in TARGETS:
        mine = [r["targets"][t] for r in rows]
        told = [e for e in mine if "error" in e]
        out[f"target {t}"] = {
            "advice": {
                a: sum(e.get("advice") == a for e in mine) for a in ("right", "none", "wrong")
            },
            "predicted": len(told),
            "held": sum(e["held"] for e in told),
            "median error": float(np.median([e["error"] for e in told])) if told else None,
            "median error, nearest setting": float(np.median([e["near_error"] for e in mine])),
        }
    return out


def judge(table: dict) -> int:
    """The run against the marks. Exit status 1 when a mark is missed."""
    marks = tomllib.loads(
        (Path(research_loop.__file__).parent / "thresholds.toml").read_text()
    )["relations"]  # fmt: skip

    def right(regime: str) -> float:
        return min(
            table[f"{regime}/{w}"][f"target {t}"]["advice"]["right"]
            / table[f"{regime}/{w}"]["questions"]
            for w in SETTLED_BY for t in TARGETS
        )  # fmt: skip

    told = [
        table[f"{r}/{w}"][f"target {t}"]
        for r in ("exact", "normal") for w in SETTLED_BY for t in TARGETS if SETTLED_BY[w][t]
    ]  # fmt: skip
    noisy = [table[f"normal/{w}"][f"target {t}"] for w in SETTLED_BY for t in TARGETS
             if SETTLED_BY[w][t]]  # fmt: skip
    asked = sum(c["questions"] for c in table.values())
    found = [
        ("questions in which a multiplier that does not hold was named",
         sum(c["false"] for c in table.values()) / asked, "<=", marks["max_false_rate"]),
        ("right advice, exact outcomes, worst world and target", right("exact"), ">=",
         marks["min_right_exact"]),
        ("right advice, normal noise, worst world and target", right("normal"), ">=",
         marks["min_right_normal"]),
        ("bands that held the truth, exact and normal",
         sum(e["held"] for e in told) / sum(e["predicted"] for e in told), ">=",
         marks["min_band_coverage"]),
        ("median error over the nearest setting's, normal noise, worst world",
         max(e["median error"] / e["median error, nearest setting"] for e in noisy), "<=",
         marks["max_error_ratio"]),
    ]  # fmt: skip
    print(f"\n{asked} questions\n\n| Mark | Measured | Required | |\n| --- | --- | --- | --- |")
    good = True
    for what, value, sense, mark in found:
        ok = value <= mark if sense == "<=" else value >= mark
        good &= ok
        print(f"| {what} | {value:.4f} | {sense} {mark:g} | {'passed' if ok else 'MISSED'} |")
    return 0 if good else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--salts", default="91,92")
    parser.add_argument("--per-salt", type=int, default=100)
    parser.add_argument("--out", default=None)
    parser.add_argument("--judge", action="store_true", help="compare with the marks")
    args = parser.parse_args()
    started, table = time.time(), {}
    for regime in REGIMES:
        for world in WORLDS:
            rows = [
                one(world, regime, k, int(s))
                for s in args.salts.split(",")
                for k in range(args.per_salt)
            ]
            t = table[f"{regime}/{world}"] = tally(rows)
            text = ""
            for target in TARGETS:
                e = t[f"target {target}"]
                if world in SETTLED_BY:
                    a = e["advice"]
                    text += f" | {target}: advice {a['right']}/{a['none']}/{a['wrong']}"
                if e["predicted"]:
                    text += (
                        f" band held {e['held']}/{e['predicted']}, error {e['median error']:.3f} "
                        f"(nearest {e['median error, nearest setting']:.3f})"
                    )
            print(
                f"{regime:6s} {world:7s} n {t['questions']}  named {t['named']:3d}  "
                f"false {t['false']:3d}  {t['multipliers']}{text}  [{time.time() - started:.0f}s]",
                flush=True,
            )
    if args.out:
        Path(args.out + ".json").write_text(
            json.dumps({"salts": args.salts, "per_salt": args.per_salt, "table": table}, indent=1)
        )
    return judge(table) if args.judge else 0


if __name__ == "__main__":
    sys.exit(main())
