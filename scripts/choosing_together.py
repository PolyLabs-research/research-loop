"""Are the settings of a round better chosen together?

    python scripts/choosing_together.py ask  OUT.jsonl --salt S --each-truth N [--first K]
    python scripts/choosing_together.py tell OUT.jsonl...

`lab ask` scores each setting that it could measure next by the one pair of laws that it separates
best, and takes the first three. They nearly always lie side by side at the far end, where every
pair differs most, and what the three say together is not looked at. Here the same questions are
asked with three ways of choosing, the same number of settings and the same runs at a setting:

    now       the loop's own planner (research_loop.planner)
    joint     one after the other: each time the setting with which all pairs of the laws still in
              play come nearest to being decided, given what those chosen before it already tell. A
              pair is decided when, whichever of the two is true, the other is expected to fall
              `decisive_bic` points behind
    spread    no law is asked: the furthest setting, the one half-way (on a log scale) between it
              and the furthest measured so far, and the nearest beyond that one; when there is none
              beyond, those in the largest gaps

and it is noted, for the first round, whether this would have chosen other settings than now does:

    in_turn   the first setting as now, each next one by the pair that is separated best among those
              that the settings before it do not decide

The questions are those of scripts/missing_law.py: five truths on the list of laws and six off it,
two sizes of scatter, the first seven settings at 8 to 32. The pool has fourteen settings, 9 to 128,
and three are taken a round, for at most two rounds. Counted are the right names, and the wrong ones
that mislead: the truth at 256 lies outside the 95% band that the named law gives there.
"""

from __future__ import annotations

import argparse
import dataclasses
import itertools
import json
import math
import warnings
from pathlib import Path

import missing_law as bench
import numpy as np
from kepler import predict, predict_covariance

from research_loop import loop, planner
from research_loop.analysis import fit_laws, usable
from research_loop.experiment import Observation, observe
from research_loop.ledger import Ledger
from research_loop.selfcheck import synthetic_question

ARMS = ("now", "joint", "spread")
POOL = (9.0, 11.0, 14.0, 18.0, 22.0, 28.0, 36.0, 40.0, 48.0, 56.0, 64.0, 80.0, 96.0, 128.0)


class Expected:
    """What the laws in play say of the settings that could be measured, and of each other there."""

    def __init__(self, question, entries, fit_obs, pool, space):
        self.xs = [float(x) for x in pool]
        self.decisive = question.decisive_bic
        noise = planner._one_setting(question, entries[0].fit, usable(fit_obs, space), space)
        self.noise = max(noise or 0.0, 1e-300)
        told = [predict_covariance(e.fit, self.xs) for e in entries]
        self.centre = np.array([t[0] for t in told], float)
        self.cov = np.array([t[1] for t in told], float)
        self.bic = np.array([e.bic for e in entries])
        speak = [
            i for i in range(len(told)) if np.isfinite(self.centre[i].sum() + self.cov[i].sum())
        ]
        self.pairs = list(itertools.combinations(speak, 2))

    def ahead(self, i: int, j: int, chosen) -> float:
        """How many BIC points the true one of two laws is expected to be ahead once these settings
        are measured, in the harder case of the two."""
        s, out = np.array(sorted(chosen), int), []
        d = self.centre[i, s] - self.centre[j, s]
        for true, false in ((i, j), (j, i)):
            v = self.cov[false][np.ix_(s, s)] + self.noise * np.eye(len(s))
            out.append(self.bic[false] - self.bic[true] + float(d @ np.linalg.solve(v, d)))
        return min(out)

    def apart(self, k: int, pairs) -> float:
        """How far the best-separated of these pairs is apart at one setting, in its own errors."""
        return max(
            abs(self.centre[i, k] - self.centre[j, k])
            / math.sqrt(self.cov[i][k, k] + self.cov[j][k, k] + 2 * self.noise)
            for i, j in pairs
        )

    def jointly(self, many: int) -> list[float]:
        def near(chosen):
            return sum(min(self.ahead(i, j, chosen), self.decisive) for i, j in self.pairs)

        chosen: list[int] = []
        while len(chosen) < many:
            free = [k for k in range(len(self.xs)) if k not in chosen]
            chosen.append(max(free, key=lambda k: (near([*chosen, k]), self.xs[k])))
        return sorted(self.xs[k] for k in chosen)

    def in_turn(self, many: int) -> list[float]:
        chosen: list[int] = []
        while len(chosen) < many:
            left = [p for p in self.pairs if not chosen or self.ahead(*p, chosen) < self.decisive]
            free = [k for k in range(len(self.xs)) if k not in chosen]
            chosen.append(max(free, key=lambda k: (self.apart(k, left or self.pairs), self.xs[k])))
        return sorted(self.xs[k] for k in chosen)


def spread(pool, measured, many: int) -> list[float]:
    left, seen, out = [float(x) for x in pool], [float(x) for x in measured], []
    base, top = max(seen), max(left)
    while left and len(out) < many:
        if not out:
            x = top if top > base else None
        else:
            beyond = [v for v in left if v > base]
            goal = math.sqrt(base * top) if len(out) == 1 else base
            x = min(beyond, key=lambda v: abs(math.log(v / goal))) if beyond else None
        if x is None:  # nothing beyond: the setting that lies furthest from all that was measured
            x = max(left, key=lambda v: min(abs(math.log(v / s)) for s in [*seen, *out]))
        out.append(x)
        left.remove(x)
    return sorted(out)


class Same:
    """An experiment whose runs hang on the question and the setting alone, not on their order."""

    def __init__(self, truth, repeats: int, sd: float, key: list[int]):
        self.truth, self.repeats, self.sd, self.key = truth, repeats, sd, key

    def offset(self) -> int:
        return 0

    def measure(self, labels, since):
        rows = []
        for label in sorted(labels):
            rng = np.random.default_rng([*self.key, round(1000 * float(label))])
            level = self.truth(float(label))
            some = [{"y": math.exp(level + self.sd * z)} for z in rng.normal(size=self.repeats)]
            rows.append(observe(label, some))
        return bench.Measurement(rows, runs=self.repeats * len(rows))


def planned_by(arm: str, same: list):
    """The loop's planner, with the settings chosen as `arm` says; `same` keeps what `in_turn` came
    to in the first round."""
    own = planner.plan_heldout

    def plan_heldout(question, ranking, fit_obs, pool, space, runs_left):
        plan = own(question, ranking, fit_obs, pool, space, runs_left)
        entries, many = planner.contenders(question, ranking), len(plan["chosen"])
        said, mine = [c["label"] for c in plan["candidates"]], None
        if not many:
            return plan
        if arm != "spread" and len(entries) >= 2:
            expected = Expected(question, entries, fit_obs, said, space)
            if arm == "joint" and expected.pairs:
                mine = expected.jointly(many)
            if arm == "now" and not same:
                same.append(expected.in_turn(many) == sorted(map(float, plan["chosen"])))
        if arm == "spread":
            mine = spread(said, [o.x for o in fit_obs], many)
        if mine is not None:
            design = planner.design_check(question, entries, fit_obs, mine, space)
            plan |= {"chosen": mine, "design": design}
        return plan

    return plan_heldout


def one(name: str, regime: str, k: int, salt: int) -> dict:
    """One question, asked in each way."""
    setting, index = bench.REGIMES[regime], [*bench.ON_LIST, *bench.OFF_LIST].index(name)
    key = [3000 + index, k, setting["repeats"], salt]
    truth = bench.make_truth(name, np.random.default_rng(key))
    question = synthetic_question("linear", setting["repeats"])
    question = dataclasses.replace(question, heldout_pool=POOL)
    row = {"truth": name, "on": name in bench.ON_LIST, "regime": regime, "k": k, "salt": salt}
    same: list[bool] = []
    for arm in ARMS:
        loop.plan_heldout = planned_by(arm, same)
        ledger = Ledger(None)
        runs = Same(truth, setting["repeats"], setting["spread"], key)
        try:
            came = loop.ask(question, runs, ledger)
        finally:
            loop.plan_heldout = planner.plan_heldout
        row[arm] = told = {"verdict": came.verdict, "law": came.law, "runs": came.runs}
        told["chosen"] = [e["body"]["chosen"] for e in ledger.of("plan")]
        if came.law is not None:
            kept = [r for e in ledger.of("observations") for r in e["body"]["rows"]]
            rows = usable([Observation.from_json(r) for r in kept], "log")
            fit = fit_laws(question, [came.law], rows, "log")[0]
            _, low, high = (float(v[0]) for v in predict(fit, [bench.TARGET]))
            held = math.isfinite(low + high) and low <= math.exp(truth(bench.TARGET)) <= high
            told |= {"right": came.law == name, "misleads": not held}
    row["in_turn_same"] = same[0] if same else None
    return row


def ask(args) -> None:
    names = [*bench.ON_LIST, *bench.OFF_LIST]
    with args.files[0].open("a", encoding="utf-8") as out:
        for k in range(args.first, args.first + args.each_truth):
            for regime, name in itertools.product(bench.REGIMES, names):
                out.write(json.dumps(one(name, regime, k, args.salt)) + "\n")
                out.flush()


def tell(args) -> None:
    rows = [json.loads(line) for f in args.files for line in f.read_text().splitlines()]
    if len({(r["truth"], r["regime"], r["k"], r["salt"]) for r in rows}) != len(rows):
        raise SystemExit("a question is there twice")

    def right(r, arm):
        return bool(r[arm].get("right"))

    def bad(r, arm):
        return bool(r[arm].get("misleads")) and not right(r, arm)

    on, off = [r for r in rows if r["on"]], [r for r in rows if not r["on"]]
    heads = (
        "Way of choosing", f"Right names, of {len(on)}", f"Wrong names off the list, of {len(off)}",
        "Misleading names, of all", "Runs a question",
    )  # fmt: skip
    print("| " + " | ".join(heads) + " |\n|" + " --- |" * len(heads))
    for arm in ARMS:
        cells = (
            arm, sum(right(r, arm) for r in on), sum(r[arm]["law"] is not None for r in off),
            sum(bad(r, arm) for r in rows), round(sum(r[arm]["runs"] for r in rows) / len(rows)),
        )  # fmt: skip
        print("| " + " | ".join(map(str, cells)) + " |")
    for one_, other in itertools.combinations(ARMS, 2):
        for what, is_so in (("right", right), ("misleading", bad)):
            a = sum(is_so(r, one_) and not is_so(r, other) for r in rows)
            b = sum(is_so(r, other) and not is_so(r, one_) for r in rows)
            n, k = a + b, min(a, b)
            p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)
            print(f"{what} with {one_} alone {a}, with {other} alone {b} (p = {p:.2g})")
    first = [r for r in rows if r["in_turn_same"] is not None]
    apart = sum(sorted(r["now"]["chosen"][0]) != sorted(r["joint"]["chosen"][0]) for r in first)
    turned = sum(not r["in_turn_same"] for r in first)
    print(f"first rounds with two laws or more in play: {len(first)}")
    print(f"other settings than now in the first round: joint {apart}, in_turn {turned}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    p.add_argument("do", choices=("ask", "tell"))
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--salt", type=int, default=2829)
    p.add_argument("--each-truth", type=int, default=1)
    p.add_argument("--first", type=int, default=0)
    args = p.parse_args()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        (ask if args.do == "ask" else tell)(args)


if __name__ == "__main__":
    main()
