"""Is `lab go` better than a plan fixed beforehand that the same analysis reads and may stop?

    python scripts/plans_study.py ask  --worlds scripts/going_on_hidden.py --salts 2831,2832
                                       --per-salt 2 --out FILE.jsonl
    python scripts/plans_study.py tell docs/plans-registered.jsonl

In the registered test of docs/going-on.md the plan beside `lab go` had one number of settings,
fourteen, was read once, and got as many runs as `lab go` had used on that question. Here a plan has
7, 10, 14, 20 or 28 settings, evenly spaced on the logarithm from 8 to 256. All of them are measured
round after round, and after a round the same analysis is asked for its verdict, until it is settled
(`once`), or has said the same twice running (`twice`), or the runs that were allowed are spent.
When every law is ruled out it reads straight lines between its settings, as in
docs/lines-results.md, and knows y when 3.5 of its own standard errors come to no more than 10%.

A question is settled when a law is named ("found") or y is said to be known to 10% ("known"), and
the answer speaks of nine tenths of the settings at least. It is good when y as told is within 10%
of the truth at every whole number from 8 to 256 that is spoken of, and bad when it is not. `right`:
the true law was named, or a curve that is the same thing. `wrong`: a law of the question's list was
named that is not the truth.
"""

import argparse
import json
import math
import time
import warnings
from math import comb
from pathlib import Path

import going_on
import lines_study as study
import numpy as np

from research_loop import curves
from research_loop import go as going
from research_loop.experiment import observe
from research_loop.ledger import Ledger
from research_loop.menu import menu_for
from research_loop.picture import Picture

MANY = (7, 10, 14, 20, 28)
LOOKS = (
    1,
    2,
    3,
    4,
    5,
    6,
    8,
    10,
    12,
    15,
    18,
    22,
    27,
    33,
    40,
    50,
    62,
    77,
    95,
    118,
    147,
    183,
    228,
    285,
)
STRICT = 3.5
SPOKEN = 0.9  # of the settings: an answer that leaves more open is not taken for one
RIVAL = "7 twice"  # the best plan of the look (salts 9931 and 9932), named before the run


def same_truth(name, law, same) -> bool:
    return law is not None and (law == name or law in same.get(name, ()))


def score(world, name, same, listed, told) -> dict:
    """`told`: verdict, law, runs, says ({x: y as told} at the whole numbers that are spoken of)."""
    says = told.pop("says")
    settled = told["verdict"] in ("found", "known") and len(says) >= SPOKEN * 249
    off = max(
        (
            abs(math.expm1(math.log(y) - world.truth(float(x)))) if y > 0 else math.inf
            for x, y in says.items()
        ),
        default=math.inf,
    )
    right = same_truth(name, told["law"], same)
    return {
        **told,
        "settled": settled,
        "off": float(f"{off:.5g}"),
        "spoken": len(says),
        "good": settled and off <= 0.10,
        "bad": settled and off > 0.10,
        "right": right,
        "wrong": told["law"] is not None and not right and told["law"] in listed,
    }


def run_go(world, regime) -> dict:
    question = going_on.question_for(regime, range=(8.0, 256.0))
    out = going.go(question, world, Ledger(None), runs=going_on.REGIMES[regime]["budget"])
    says = (
        study.read(out.body, [float(x) for x in going_on.EVERY])
        if out.verdict in ("found", "known")
        else {}
    )
    return {
        "verdict": out.verdict,
        "law": out.law,
        "runs": out.runs,
        "by_lines": bool(out.body.get("lines")),
        "says": says,
    }


def read_once(question, menu, rows) -> dict | None:
    """What the loop's analysis makes of these observations: None when none stands."""
    names = (*question.laws, *curves.stand_ins(menu.low, menu.high, "log"))
    picture = Picture(question, names, rows, "log", menu, going.TOLERANCE)
    if not picture.standing:
        return None
    named = None
    if not picture.blocking().any() and picture.carried_by_one() is None:
        named = picture.leader.name
    known = picture.width <= going.TOLERANCE
    verdict = "found" if named else "known" if known else "inconclusive"
    says = (
        dict(zip(map(float, going_on.EVERY), going_on.says(picture.leader.fit), strict=True))
        if verdict != "inconclusive"
        else {}
    )
    return {"verdict": verdict, "law": named, "by_lines": False, "says": says}


def run_plan(world, regime, many) -> dict:
    """{"once": ..., "twice": ...}: what a plan of so many settings says when it stops at the first
    verdict, and at the second alike."""
    question = going_on.question_for(regime, range=(8.0, 256.0))
    menu, settings = menu_for(question), study.apart(8, 256, many)
    each, allowed = going_on.REGIMES[regime]["repeats"], going_on.REGIMES[regime]["budget"]
    most = max(1, allowed // (each * len(settings)))
    runs = {x: [world.one(x, seed) for seed in range(1, most * each + 1)] for x in settings}
    every = [float(x) for x in going_on.EVERY]
    out, before, told = {}, None, None
    for k in sorted({*(n for n in LOOKS if n < most), most}):
        taken = {x: v[: k * each] for x, v in runs.items()}
        told = read_once(
            question, menu, [observe(x, [{"y": y} for y in v]) for x, v in taken.items()]
        )
        if told is None:
            line = study.Even(8, 256, taken)
            steps = line.steps()
            sure = line.sure(STRICT)
            says = (
                {x: y for x, y in line.says(every).items() if not any(a < x < b for a, b in steps)}
                if sure
                else {}
            )
            told = {
                "verdict": "known" if len(says) >= SPOKEN * len(every) else "none fits",
                "law": None,
                "by_lines": True,
                "says": says,
            }
        told["runs"] = k * each * len(settings)
        now = (told["verdict"], told["law"])
        if told["verdict"] in ("found", "known"):
            out.setdefault("once", dict(told))
            if now == before:
                out["twice"] = dict(told)
                break
        before = now
    return {
        way: out.get(way)
        or {
            **told,
            "verdict": told["verdict"] if way == "once" else "not twice",
            "law": None,
            "says": {},
        }
        for way in ("once", "twice")
    }


def ask(args) -> int:

    warnings.filterwarnings("ignore")
    made, same = going_on.truths(args.worlds)
    listed = set(going_on.question_for("normal").laws)
    out = Path(args.out)
    done = (
        {tuple(json.loads(line)["id"]) for line in out.read_text().splitlines()}
        if out.exists()
        else set()
    )
    with out.open("a") as f:
        for salt in map(int, args.salts.split(",")):
            for replicate in range(args.per_salt):
                for number, name in enumerate(made):
                    for regime in args.regimes.split(","):
                        if (name, regime, salt, replicate) in done:
                            continue
                        world = going_on.World(made[name], number, replicate, salt, regime)
                        t0 = time.process_time()
                        rows = {"go": score(world, name, same, listed, run_go(world, regime))}
                        t1 = time.process_time()
                        for many in MANY:
                            for way, told in run_plan(world, regime, many).items():
                                rows[f"{many} {way}"] = score(world, name, same, listed, told)
                        t2 = time.process_time()
                        row = {
                            "id": [name, regime, salt, replicate],
                            "listed": name in listed or name in same,
                            "cpu": [round(t1 - t0, 1), round(t2 - t1, 1)],
                            "rows": rows,
                        }
                        f.write(json.dumps(row, default=float) + "\n")
                        f.flush()
    print("all asked:", out)
    return 0


def sign(a, b) -> float:
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0


def tell(args) -> int:
    asked = [json.loads(line) for f in args.files for line in open(f)]
    ids = dict(v.split("=") for v in args.ids)
    seconds = [np.mean([r["cpu"][i] for r in asked]) for i in range(2)]
    print(f"{len(asked)} questions; seconds of processor time a question: "
          f"go {seconds[0]:.0f}, plans {seconds[1]:.0f}")  # fmt: skip
    ways = ["go", *(f"{n} {way}" for way in ("once", "twice") for n in MANY)]
    for title, some in (
        ("all", asked),
        ("a law or a curve that the loop knows", [r for r in asked if r["listed"]]),
        ("no such law", [r for r in asked if not r["listed"]]),
        *(
            (regime, [r for r in asked if r["id"][1] == regime])
            for regime in dict.fromkeys(r["id"][1] for r in asked)
        ),
    ):
        if not some:
            continue
        print(f"\n{title}: {len(some)} questions\n| Way | Settled, right to 10% everywhere "
              "| Settled, not so | Right name | Wrong name | Runs a question "
              "| right alone: go, plan (p) | wrong alone: go, plan (p) |")  # fmt: skip
        print("|" + " --- |" * 8)
        for way in ways:
            t = [r["rows"][way] for r in some]
            pairs = [(r["rows"]["go"], r["rows"][way]) for r in some]
            a, b = (
                sum(x["good"] and not y["good"] for x, y in pairs),
                sum(y["good"] and not x["good"] for x, y in pairs),
            )
            c, d = (
                sum(x["bad"] and not y["bad"] for x, y in pairs),
                sum(y["bad"] and not x["bad"] for x, y in pairs),
            )
            beside = (
                f"{a}, {b} ({sign(a, b):.2g}) | {c}, {d} ({sign(c, d):.2g})"
                if way != "go"
                else "| "
            )
            counts = [sum(x[key] for x in t) for key in ("good", "bad", "right", "wrong")]
            runs = np.mean([x["runs"] for x in t])
            print(f"| {way} | {' | '.join(map(str, counts))} | {runs:,.0f} | {beside} |")
    knows, others = [r for r in asked if r["listed"]], [r for r in asked if not r["listed"]]

    def count(way, what, some=asked):
        return sum(r["rows"][way][what] for r in some)

    plans = ways[1:]
    ranked = sorted((count(w, "good") for w in plans), reverse=True)
    values = {
        "over_rival": (
            count("go", "good") - count(RIVAL, "good"),
            count("14 once", "good") - count(RIVAL, "good"),
        ),
        "over_best": (count("go", "good") - ranked[0], ranked[0] - ranked[1]),
        "bad": (
            100 * count("go", "bad") / max(1, count("go", "settled")),
            100 * count(RIVAL, "bad") / max(1, count(RIVAL, "settled")),
        ),
        "known_laws": (
            count("go", "good", knows) - count(RIVAL, "good", knows),
            count("go", "good", others) - count(RIVAL, "good", others),
        ),
        "names": (
            count("go", "right") - count(RIVAL, "right"),
            count("go", "right") - count("28 twice", "right"),
        ),
        "runs": tuple(
            100 * count("go", "runs", some) / count(RIVAL, "runs", some) if some else math.nan
            for some in (knows, others)
        ),
    }
    print(
        "\nthe plan named beforehand:",
        RIVAL,
        "| the best by right less twice wrong:",
        max(plans, key=lambda w: count(w, "good") - 2 * count(w, "bad")),
    )
    for name, (value, control) in values.items():
        print(f"{name}: {value:.4g} (beside it {control:.4g})")
        if name in ids:
            print(f"RESULT {ids[name]} {value:.4g}\nCONTROL {ids[name]} {control:.4g}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="do", required=True)
    a = sub.add_parser("ask")
    a.add_argument("--salts", required=True)
    a.add_argument("--per-salt", type=int, default=1)
    a.add_argument("--regimes", default="normal,thin,precise")
    a.add_argument("--worlds", default=None)
    a.add_argument("--out", required=True)
    t = sub.add_parser("tell")
    t.add_argument("files", nargs="+")
    t.add_argument("--ids", nargs="*", default=[])
    args = ap.parse_args()
    with np.errstate(all="ignore"):
        return {"ask": ask, "tell": tell}[args.do](args)


if __name__ == "__main__":
    raise SystemExit(main())
