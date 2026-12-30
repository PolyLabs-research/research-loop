"""
Does the last step of `lab go` let right answers through, and stop wrong ones?

    python scripts/findings_check.py --salts 123,124 --out docs/findings-check
    python scripts/findings_check.py --judge docs/findings-check.jsonl

Every question is an experiment whose truth is known to this script and not to the loop, as in
scripts/going_on.py: settings from 8 to 256, runs that scatter about the truth on a log scale, a
number of runs that may be spent. The whole of `lab go` is run on it: an answer, then fresh runs to
try it on, and when they speak against it the question again, with those runs.

Truths: the sixteen of scripts/going_on_hidden.py, and the five on the question's own list of laws
with a *feature*: y is higher or lower by a share drawn from 20% to 60% over a stretch of the range
drawn from a factor of 1.15 to 1.45, with its middle anywhere from 10 to 220. The loop's check goes
through the range in steps of up to 1.5, so such a stretch can lie between two of its settings: it
is the kind of thing that an answer can be wrong about without knowing.

What is counted, for the first answer to each question and for the last:

    good     y as the answer gives it is within 10% of the truth at every whole number of the range
    bad      it is not
    right    a law is named, and it is the truth
    stopped  the fresh runs spoke against it
    kept     of a finding: y is nowhere further from the truth than it says that y is known to

Beside the trial that is made, every first answer has two others, each in a copy of its lab:

    seen     as many fresh runs, at settings that had been measured before
    higher   the same settings, and an experiment that gives a tenth more in the fresh runs

The first shows what it is worth that the settings are new; the second, that a test which stops few
right answers would stop them if y were otherwise. Every question is a line of a .jsonl file, and
one that is there already is not asked again.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import shutil
import sys
import tempfile
import time
import warnings
from pathlib import Path

import numpy as np

import research_loop
from research_loop import findings, trial
from research_loop import go as going
from research_loop.chain import Chain
from research_loop.ledger import check_order
from research_loop.trial import FAILED, HELD, known_to

sys.path.insert(0, str(Path(__file__).resolve().parent))
import going_on  # noqa: E402

LISTED = ("power", "exponential", "exponential_area", "linear", "logarithmic")


def with_feature(make):
    def truth(rng):
        base = make(rng)
        size = math.log1p(rng.uniform(0.2, 0.6)) * rng.choice([-1, 1])
        half = math.log(rng.uniform(1.15, 1.45)) / 2
        middle = rng.uniform(math.log(10), math.log(220))
        return lambda x: base(x) + (size if abs(math.log(x) - middle) <= half else 0.0)

    return truth


class World(going_on.World):
    """The simulated experiment, with what a chain asks of one beside. `more`: how much more it
    gives in the fresh runs of an answer, as a share of y."""

    forgiving = True
    more = 0.0

    def one(self, x: float, seed: int) -> float:
        return super().one(x, seed) * (1 + self.more)

    def again(self, runs, stop_after=math.inf):
        return [(x, seed, self.one(x, seed), 0.0) for x, seed in runs]


class Simulated(Chain):
    """`more`: what the experiment gives in the fresh runs of an answer (`World`); `arms`: names of
    folders beside the lab, each to get a copy of it as it is when there is an answer."""

    def __init__(
        self, lab: Path, world: World, more: float = 0.0, arms: tuple[str, ...] = ()
    ) -> None:  # fmt: skip
        super().__init__(lab)
        self.world, self.more, self.arms = world, more, arms

    def _write_up(self, asked, share, results) -> None:
        for arm in self.arms:
            shutil.copytree(self.lab, self.lab.with_name(arm))
        super()._write_up(asked, share, results)

    def experimenter(self, question, records, results):
        world = copy.copy(self.world)
        world.question = question
        world.more = self.more if ".fresh-" in records else 0.0
        return world


def told(asked) -> dict:
    """An answer in the form that going_on.score takes."""
    body = asked.body
    band = body.get("over_the_range")
    if band is None and asked.verdict == going.KNOWN:
        t = going.TOLERANCE
        band = [{"x": x, "y": y, "low": y / (1 + t), "high": y * (1 + t)}
                for x, y in body["nearest"]]  # fmt: skip
    return {
        "verdict": asked.verdict, "law": asked.law, "runs": asked.runs, "band": band,
        "rounds": body.get("round"), "width": body.get("width"), "by_the_runs": None,
        "misses": None, "beyond": body.get("beyond_the_range") if asked.law else None,
        "says": going_on.written_out(body["constants"]) if body.get("constants") else None,
    }  # fmt: skip


def control(lab: Path, world: World, question_hash: str, limits, arm: str) -> str:
    """How an answer's trial comes out in a copy of its lab, made the way that `arm` says."""
    chain = Simulated(lab, world, 0.1 if arm == "higher" else 0.0)
    asked = chain.recall(chain.ledger.get(question_hash))
    unseen = trial.unseen
    if arm == "seen":
        trial.unseen = lambda now, most, dead=frozenset(): []
    try:
        return trial.try_afresh(chain, asked, limits.less(asked.runs, 0.0)).outcome
    finally:
        trial.unseen = unseen


def one_question(make, name, number, replicate, salt, regime, same) -> dict:
    world = World(make, number, replicate, salt, regime)
    question = going_on.question_for(regime, range=(8.0, float(going_on.FURTHEST)))
    limits, controls = going.Limits(going_on.REGIMES[regime]["budget"]), {}
    with tempfile.TemporaryDirectory() as folder:
        lab, arms = Path(folder) / "lab", ("seen", "higher")
        chain = Simulated(lab, world, arms=arms)
        last = chain.run(question, limits)[0]
        first = last.instead_of or last
        for arm in arms if first.verdict in (going.FOUND, going.KNOWN) else ():
            controls[arm] = control(lab.with_name(arm), world, first.hash, limits, arm)
        problems = chain.ledger.verify() + check_order(chain.ledger, lab)
        problems += findings.check(chain.ledger, lab)[0]
        tried, judged = first.written and first.written.trial, {}
        if tried and tried.entry:
            judged = next(v["body"] for v in chain.ledger.of("verdict")
                          if v["body"].get("question") == tried.entry["hash"])  # fmt: skip
    keep = ("verdict", "law", "runs", "right", "settled", "good", "bad", "off")
    score = lambda a: {k: v for k, v in going_on.score(world, name, same, told(a)).items()  # noqa: E731
                       if k in keep}  # fmt: skip
    finding = last.written and last.written.entry
    claim, came = known_to(last.body) if finding else None, score(last)
    return {
        "truth": name, "regime": regime, "replicate": replicate, "salt": salt,
        "first": score(first), "last": came, "asked_again": last is not first,
        "trial": tried.outcome if tried else None, "why": tried.why if tried else None,
        "p": judged.get("p"), "p_beyond": judged.get("p_beyond"), "controls": controls,
        "fresh": tried.runs if tried else 0, "finding": bool(finding), "claim": claim,
        "problems": problems, "spent": last.spent[0],
    }  # fmt: skip


# ---- what it comes to ----------------------------------------------------------------------------


def featured(r: dict) -> bool:
    return r["truth"].endswith("+")


def tried_ones(rows: list[dict]) -> list[dict]:
    return [r for r in rows if r["trial"] in (HELD, FAILED)]


def share(some: list, holds) -> float | None:
    """How many of some rows, in percent."""
    return 100 * sum(bool(holds(r)) for r in some) / len(some) if some else None


def measures(rows: list[dict]) -> dict[str, tuple]:
    """{id: (value, control, of how many)} for the predictions (docs/findings-predictions.md)."""
    tried = tried_ones(rows)
    right = [r for r in tried if r["first"]["right"]]
    good = [r for r in tried if r["first"]["good"]]
    bad = [r for r in tried if r["first"]["bad"]]
    stopped = lambda r: r["trial"] == FAILED  # noqa: E731
    arm = lambda name: lambda r: r["controls"].get(name) == FAILED  # noqa: E731
    plain = [r for r in rows if r["claim"] is not None and not featured(r)]
    kept = lambda part: lambda r: (  # noqa: E731
        r["last"]["off"] is not None and r["last"]["off"] <= part * r["claim"])  # fmt: skip
    written = [r for r in rows if r["finding"]]
    settled = [r for r in rows if r["first"]["settled"]]
    return {
        "D1": (float(sum(len(r["problems"]) for r in rows)), None, len(rows)),
        "G1": (share(right, stopped), share(right, arm("higher")), len(right)),
        "G2": (share(good, stopped), share(good, arm("higher")), len(good)),
        "G3": (share(bad, stopped), share(bad, arm("seen")), len(bad)),
        "G4": (share(plain, kept(1.0)), share(plain, kept(0.5)), len(plain)),
        "G5": (share(written, lambda r: r["last"]["bad"]),
               share(settled, lambda r: r["first"]["bad"]), len(written)),
    }  # fmt: skip


def rows_of(rows: list[dict]) -> list[list]:
    """The table's rows: every kind of truth, for each noise."""
    out = []
    kinds = (("on the list", lambda r: r["truth"] in LISTED),
             ("on no list", lambda r: not featured(r) and r["truth"] not in LISTED),
             ("on the list, with a feature", featured))  # fmt: skip
    for regime in dict.fromkeys(r["regime"] for r in rows):
        for kind, mine in kinds:
            some = [r for r in rows if r["regime"] == regime and mine(r)]
            tried = tried_ones(some)
            if not some:
                continue
            many = lambda some, k: sum(bool(r["first"][k]) for r in some)  # noqa: E731
            stopped = [r for r in tried if r["trial"] == FAILED]
            of = [f"{many(stopped, k)} of {many(tried, k)}" for k in ("right", "good", "bad")]
            written = [r for r in some if r["finding"]]
            out.append([
                regime, kind, len(some), sum(r["first"]["settled"] for r in some), *of,
                f"{sum(r['last']['bad'] for r in written)} of {len(written)}",
                f"{np.mean([r['fresh'] / max(r['first']['runs'], 1) for r in tried]):.0%}"
                if tried else "-",
            ])  # fmt: skip
    return out


HEAD = ("Noise", "Truth", "Questions", "Settled at first", "Right name, stopped",
        "Good answer, stopped", "Bad answer, stopped", "Findings that are bad",
        "Fresh runs, of the answer's")  # fmt: skip


def render(rows: list[dict]) -> str:
    line = lambda cells: "| " + " | ".join(str(c) for c in cells) + " |"  # noqa: E731
    right = [r["p"] for r in rows if r["first"]["right"] and r["p"] is not None]
    low = {a: sum(p < a for p in right) for a in (0.01, 0.05, 0.2)}
    salts = ", ".join(map(str, sorted({r["salt"] for r in rows})))
    fmt = lambda v: "-" if v is None else f"{v:.1f}"  # noqa: E731
    return "\n".join([
        "# Answers tried on fresh runs", "",
        f"research-loop {research_loop.__version__}, salts {salts}, {len(rows)} questions.", "",
        line(HEAD), line(["---"] * len(HEAD)), *(line(row) for row in rows_of(rows)), "",
        "The same by the predictions' measures, in percent (D1 counts problems):", "",
        line(["", "Came out", "Control", "Of"]), line(["---"] * 4),
        *(line([k, fmt(v), fmt(c), n]) for k, (v, c, n) in measures(rows).items()), "",
        f"Of {len(right)} answers that named the truth, the test of the fresh runs gave p below "
        + ", ".join(f"{a} to {n} ({n / max(len(right), 1):.1%})" for a, n in low.items()) + ".", "",
    ])  # fmt: skip


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--salts", help="as 123,124")
    parser.add_argument("--per-salt", type=int, default=2)
    parser.add_argument("--regimes", default="normal,precise")
    parser.add_argument("--truths", default="", help="some of them, as power,b1,power+")
    parser.add_argument("--out", type=Path, help="where the rows go, without its .jsonl")
    parser.add_argument("--judge", type=Path, nargs="+", help="rows to read, and what they come to")
    args = parser.parse_args()
    if args.judge:
        rows = [r for path in args.judge for r in read(path)]
        print(render(rows))
        for k, (value, against, _) in measures(rows).items():
            print(f"RESULT {k} {value:.3f}" if value is not None else f"no measure of {k}")
            if against is not None:
                print(f"CONTROL {k} {against:.3f}")
        return 0
    warnings.filterwarnings("ignore")
    began, path = time.time(), args.out.with_suffix(".jsonl")
    hidden, same = going_on.truths(str(Path(__file__).with_name("going_on_hidden.py")))
    truths = {**hidden, **{f"{n}+": with_feature(hidden[n]) for n in LISTED}}
    names = args.truths.split(",") if args.truths else list(truths)
    there = {(r["truth"], r["replicate"], r["salt"], r["regime"]) for r in read(path)}
    for salt in map(int, args.salts.split(",")):
        for replicate in range(args.per_salt):
            for regime in args.regimes.split(","):
                for name in names:
                    if (name, replicate, salt, regime) in there:
                        continue
                    row = one_question(
                        truths[name], name, list(truths).index(name), replicate, salt, regime, same
                    )
                    with path.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                    print(f"{time.time() - began:6.0f} s {salt} {regime:8} {name:18} "
                          f"{row['first']['verdict']} {row['first']['law']} good "
                          f"{row['first']['good']} trial {row['trial']} {row['controls']}",
                          flush=True)  # fmt: skip
    print(render(read(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
