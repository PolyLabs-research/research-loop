"""
Does it pay to let the loop choose its own next data?

    python scripts/going_on.py --salts 101,102 --per-salt 4 --out docs/going-on-look
    python scripts/going_on.py --judge docs/going-on-registered.json

Every question is an experiment whose truth is known to this script and not to the loop: settings
from 8 to 256, runs that scatter about the truth on a log scale, and a number of runs that may be
spent. The same questions are put in several ways (`--arms`):

    go        `lab go`: the loop chooses every setting and every number of runs
    planned   the settings fixed beforehand (the question's own fourteen, 8 to 256), with as many
              runs as `go` used on the same question, shared evenly; then read once, by the same
              analysis and the same rules for naming a law and for calling y known
    ask       `lab ask` as it stands: the same fourteen settings, the furthest kept aside
              (`confirm_at`), the question's own `repeats`, two rounds
    even      `lab go` with its choice of data taken away: each round's runs go to the settings
              measured least, and it stops by the same rules or when the runs are spent
    random    the same with settings drawn at random

Truths. On the log scale each starts at a level at x = 8 and rises by h to x = 32, drawn afresh for
each question (the ranges of scripts/missing_law.py). Five are on the question's list of laws and
six are off it. `--worlds FILE` takes the truths from another file instead: a Python file with
`TRUTHS`, a dict of name -> make(rng), which returns log y as a function of x, and `SAME`, a dict
of name -> the laws and curves that are that truth exactly.

What is counted, for each question:

    named      a law or curve was named; `right` when it is the true one
    known      no law was named, and y was said to be known to within the tolerance (10%)
    settled    either of these
    holds      the truth lies inside the stated band at every setting of the range
    off        the largest error of the central statement anywhere in the range
    misleads   the truth at x = 512, twice the furthest setting, lies outside the 95% band that a
               named law gives there

Draws are seeded by (truth, replicate, salt, setting, seed), so a run has the same outcome in every
arm that makes it.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import time
import tomllib
import warnings
from pathlib import Path

import numpy as np
from kepler import predict

import research_loop
from research_loop import curves
from research_loop import go as going
from research_loop.analysis import fit_laws, usable
from research_loop.experiment import Measurement, Observation, observe
from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.picture import Picture
from research_loop.question import Question

sys.path.insert(0, str(Path(__file__).resolve().parent))
from missing_law import OFF_LIST, ON_LIST, make_truth  # noqa: E402

FIT_AT = (8, 10, 12, 16, 20, 24, 32)
POOL = (40, 48, 64, 96, 128, 192)
FURTHEST = 256
REGIMES = {  # runs a setting gets at first, one run's spread, runs that may be spent
    "normal": {"repeats": 20, "spread": 0.35, "budget": 2000},
    "thin": {"repeats": 4, "spread": 0.60, "budget": 6000},
    "precise": {"repeats": 3, "spread": 0.05, "budget": 200},
}
SAME = {"root": ["exp_root"], "x1.5": ["exp_three_halves"], "offset": ["line_in_square"],
        "levelling": ["relaxation"]}  # fmt: skip
ARMS = ("go", "planned", "ask", "even", "random")


class World:
    """An experimenter whose runs are drawn about a truth given as log y."""

    def __init__(self, make, number: int, replicate: int, salt: int, regime: str) -> None:
        self.key = [number, replicate, salt]
        self.truth = make(np.random.default_rng([31, *self.key]))
        self.repeats, self.spread = REGIMES[regime]["repeats"], REGIMES[regime]["spread"]

    def offset(self) -> int:
        return 0

    def one(self, x: float, seed: int) -> float:
        rng = np.random.default_rng([32, *self.key, int(round(x * 1000)), seed])
        return math.exp(self.truth(x) + self.spread * rng.normal())

    def measure(self, labels, since: int, runs=None) -> Measurement:
        runs = runs or {x: (1, self.repeats) for x in labels}
        rows, taken = [], []
        for x in sorted(labels):
            first, count = runs[x]
            mine = [(float(x), seed, self.one(x, seed)) for seed in range(first, first + count)]
            taken += mine
            rows.append(observe(x, [{"y": y} for _, _, y in mine]))
        return Measurement(rows, runs=len(taken), taken=taken)


def question_for(regime: str, **more) -> Question:
    return Question(**{
        "id": "going-on", "fit_at": FIT_AT, "heldout_pool": (*POOL, FURTHEST),
        "repeats": REGIMES[regime]["repeats"],
        "experiment": {"kind": "function", "function": "synthetic:law"}, **more,
    })  # fmt: skip


# ---- the arms ----------------------------------------------------------------------------------


class _Without(going._Going):
    """`lab go` with the choice of data taken away (`even`, `random`): the same reading, the same
    rules for naming, for calling y known, for the check and for the last test."""

    how, rng = "even", None

    def decide(self, picture):
        ahead = super().decide(picture)
        choosing = isinstance(ahead, going.Step) and ahead.kind in (going.NAME, going.KNOW)
        if not (choosing or (isinstance(ahead, going.End) and ahead.verdict == going.OPEN)):
            return ahead
        after = {**self.missing, **self.last_test(picture)}
        size = max(self.unit, int(0.3 * self.spent / self.unit) * self.unit)
        size = min(size, int((self.left() - sum(after.values())) // self.unit) * self.unit)
        if size < self.unit or self.rounds >= going.MOST_ROUNDS:
            return ahead if isinstance(ahead, going.End) else going.End(going.OPEN, "spent")
        allowed = [x for x, a in zip(self.menu.settings, self.allowed(), strict=True) if a]
        batch, have = {}, {x: self.runs.count(x) for x in allowed}
        for _ in range(size // self.unit):
            if self.how == "random":
                x = float(self.rng.choice(allowed))
            else:
                x = min(allowed, key=lambda v: (have[v], v))
            have[x] += self.unit
            batch[x] = batch.get(x, 0) + self.unit
        return going.Step(going.KNOW, self.how, batch)


def run_go(world: World, regime: str, how: str | None = None) -> dict:
    question, budget = question_for(regime), REGIMES[regime]["budget"]
    kept = going._Going
    if how:
        rng = np.random.default_rng([33, *world.key])
        going._Going = type("Without", (_Without,), {"how": how, "rng": rng})
    ledger = Ledger(None)
    try:
        out = going.go(question, world, ledger, runs=budget)
    finally:
        going._Going = kept
    body = out.body
    return {
        "quoted": quoted(ledger),
        "verdict": out.verdict, "law": out.law, "runs": out.runs, "rounds": out.rounds,
        "width": body.get("width"), "band": body.get("over_the_range"),
        "beyond": body.get("beyond_the_range") if out.law else None,
        "prices": {k: (v["runs"], v["arrives"]) for k, v in body.get("prices", {}).items()},
    }  # fmt: skip


def said_beyond(fit) -> list[dict]:
    """What a named law says at twice the furthest setting, as `lab go` records it."""
    y, low, high = (float(v[0]) for v in predict(fit, [2.0 * FURTHEST]))
    if not all(map(math.isfinite, (y, low, high))):
        return []
    return [{"x": 2.0 * FURTHEST, "y": y, "low": low, "high": high}]


def quoted(ledger: Ledger) -> float | None:
    """What the loop first said an answer would take in all: the runs made when it first took a
    route, the route, the check across the range and the last test."""
    for entry in ledger.of("plan"):
        plan = entry["body"]
        goal = {going.NAME: "name", going.KNOW: "know"}.get(plan["step"])
        if goal:
            after = sum(plan["unchecked"].values())
            return plan["spent"] + plan["prices"][goal]["runs"] + after
    return None


def run_planned(world: World, regime: str, runs: int) -> dict:
    question = question_for(regime)
    settings = (*FIT_AT, *POOL, FURTHEST)
    each = max(2, round(runs / len(settings)))
    got = world.measure([float(x) for x in settings], 0, {float(x): (1, each) for x in settings})
    menu = going.menu_for(question)
    names = (*question.laws, *curves.stand_ins(menu.settings[0], menu.settings[-1], "log"))
    picture = Picture(question, names, got.observations, "log", menu, going.TOLERANCE)
    out = {"verdict": going.NONE, "law": None, "runs": got.runs, "rounds": 1, "width": None,
           "band": None, "beyond": None}  # fmt: skip
    if not picture.standing:
        return out
    named = None
    if not picture.blocking().any() and picture.carried_by_one() is None:
        named = picture.leader.name
    low, high = picture.band(picture.lead) if named else picture.envelope()
    known = picture.width <= going.TOLERANCE
    verdict = going.FOUND if named else going.KNOWN if known else going.OPEN
    band = [
        {"x": x, "y": math.exp(y), "low": math.exp(a), "high": math.exp(b)}
        for x, y, a, b in zip(menu.settings, picture.centre[picture.lead], low, high, strict=True)
    ]
    beyond = said_beyond(picture.leader.fit) if named else None
    return {**out, "verdict": verdict, "law": named, "width": picture.width, "band": band,
            "beyond": beyond}  # fmt: skip


def run_ask(world: World, regime: str) -> dict:
    question = question_for(regime, heldout_pool=POOL, confirm_at=(FURTHEST,))
    ledger = Ledger(None)
    out = ask(question, world, ledger)
    told = {"verdict": out.verdict, "law": out.law, "runs": out.runs, "rounds": out.rounds,
            "width": None, "band": None, "beyond": None}  # fmt: skip
    if out.law is None:
        return told
    rows = [Observation.from_json(r) for e in ledger.of("observations") for r in e["body"]["rows"]]
    menu = going.menu_for(question)
    picture = Picture(question, [out.law], usable(rows, "log"), "log", menu, going.TOLERANCE)
    if not picture.standing:
        fit = fit_laws(question, [out.law], usable(rows, "log"), "log")[0]
        return {**told, "beyond": said_beyond(fit), "band": []}
    low, high = picture.band(0)
    band = [
        {"x": x, "y": math.exp(y), "low": math.exp(a), "high": math.exp(b)}
        for x, y, a, b in zip(menu.settings, picture.centre[0], low, high, strict=True)
    ]
    return {**told, "width": picture.width, "band": band,
            "beyond": said_beyond(picture.leader.fit)}  # fmt: skip


# ---- scoring -----------------------------------------------------------------------------------


def score(world: World, name: str, same: dict, told: dict) -> dict:
    out = {k: told[k] for k in ("verdict", "law", "runs", "rounds", "width")}
    out["prices"], out["quoted"] = told.get("prices"), told.get("quoted")
    law = told["law"]
    out["right"] = law is not None and (law == name or law in same.get(name, ()))
    out["wrong"] = law is not None and not out["right"]
    out["settled"] = law is not None or told["verdict"] == going.KNOWN
    band = told["band"]
    out["holds"] = out["off"] = None
    if band:
        truth = [math.exp(world.truth(b["x"])) for b in band]
        out["holds"] = all(
            b["low"] <= t <= b["high"] for b, t in zip(band, truth, strict=True)
        )  # fmt: skip
        out["off"] = max(abs(b["y"] / t - 1) for b, t in zip(band, truth, strict=True))
        out["claim"] = max(math.sqrt(b["high"] / b["low"]) - 1 for b in band)
    far = next((b for b in told.get("beyond") or [] if b["x"] == 2 * FURTHEST), None)
    out["misleads"] = None
    if law is not None:  # a band that is not finite says nothing, which misleads too
        actual = math.exp(world.truth(2.0 * FURTHEST))
        out["misleads"] = far is None or not far["low"] <= actual <= far["high"]
        out["far_off"] = None if far is None else abs(far["y"] / actual - 1)
    return out


def truths(path: str | None) -> tuple[dict, dict]:
    if path is None:
        return {n: (lambda rng, n=n: make_truth(n, rng)) for n in (*ON_LIST, *OFF_LIST)}, SAME
    spec = importlib.util.spec_from_file_location("worlds", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TRUTHS, module.SAME


def one_question(make, name, number, replicate, salt, regime, arms, same) -> list[dict]:
    world = World(make, number, replicate, salt, regime)
    out, runs = [], None
    for arm in arms:
        if arm == "go":
            told = run_go(world, regime)
            runs = told["runs"]
        elif arm == "planned":
            told = run_planned(world, regime, runs)
        elif arm == "ask":
            told = run_ask(world, regime)
        else:
            told = run_go(world, regime, how=arm)
        out.append({"arm": arm, "truth": name, "regime": regime, "replicate": replicate,
                    "salt": salt, **score(world, name, same, told)})  # fmt: skip
    return out


# ---- the table ---------------------------------------------------------------------------------


def tally(rows: list[dict]) -> dict:
    settled = [r for r in rows if r["settled"]]
    return {
        "questions": len(rows),
        "runs": float(np.mean([r["runs"] for r in rows])),
        "rounds": float(np.mean([r["rounds"] for r in rows])),
        "settled": len(settled),
        "right": sum(r["right"] for r in rows),
        "wrong": sum(r["wrong"] for r in rows),
        "known": sum(r["verdict"] == going.KNOWN for r in rows),
        "none_fits": sum(r["verdict"] == going.NONE for r in rows),
        "holds": sum(bool(r["holds"]) for r in settled),
        "misleads": sum(bool(r["misleads"]) for r in rows),
        "off_10": sum(r["off"] is not None and r["off"] > 0.10 for r in settled),
        "off_20": sum(r["off"] is not None and r["off"] > 0.20 for r in settled),
    }


COLUMNS = (
    ("Runs a question", "runs", ".0f"), ("Settled", "settled", "d"),
    ("Right name", "right", "d"), ("Wrong name", "wrong", "d"), ("Known, no name", "known", "d"),
    ("None fits", "none_fits", "d"), ("Settled and the band holds", "holds", "d"),
    ("Settled and off by over 10%", "off_10", "d"), ("Name misleads", "misleads", "d"),
)  # fmt: skip


def table(rows: list[dict], on_list: set[str]) -> str:
    lines = [
        "| Noise | True law | Way of asking | Questions | "
        + " | ".join(c[0] for c in COLUMNS)
        + " |",
        "| --- | --- | --- | --- |" + " --- |" * len(COLUMNS),
    ]
    regimes = list(dict.fromkeys(r["regime"] for r in rows))
    for regime in regimes:
        for on in (True, False):
            for arm in dict.fromkeys(r["arm"] for r in rows):
                mine = [
                    r for r in rows
                    if r["regime"] == regime and r["arm"] == arm and (r["truth"] in on_list) == on
                ]  # fmt: skip
                if mine:
                    t = tally(mine)
                    cells = " | ".join(format(t[k], f) for _, k, f in COLUMNS)
                    where = "on the list" if on else "off it"
                    lines.append(f"| {regime} | {where} | {arm} | {t['questions']} | {cells} |")
    return "\n".join(lines)


def by_truth(rows: list[dict], arm: str) -> str:
    out = []
    for name in dict.fromkeys(r["truth"] for r in rows):
        mine = [r for r in rows if r["truth"] == name and r["arm"] == arm]
        t = tally(mine)
        laws = ", ".join(sorted({r["law"] for r in mine if r["wrong"]}))
        out.append(
            f"{name}: {t['right']} right, {t['wrong']} wrong{f' ({laws})' if laws else ''}, "
            f"{t['known']} known, {t['none_fits']} none fits, "
            f"{t['questions'] - t['settled'] - t['none_fits']} open"
        )
    return "\n".join(out)


def judge(path: str) -> int:
    told = json.loads(Path(path).read_text())
    marks = tomllib.loads(
        (Path(research_loop.__file__).parent / "thresholds.toml").read_text()
    )["going_on"]  # fmt: skip
    rows = told["rows"]
    print(table(rows, set(told["on_list"])))
    print("\n| Mark | Measured | Required | |\n| --- | --- | --- | --- |")
    good = True
    for what, value, sense, mark in measured_against(rows, marks):
        ok = value <= mark if sense == "<=" else value >= mark
        good &= ok
        print(f"| {what} | {value:.3f} | {sense} {mark:g} | {'passed' if ok else 'MISSED'} |")
    return 0 if good else 1


def measured_against(rows: list[dict], marks: dict) -> list[tuple]:
    arm = {a: [r for r in rows if r["arm"] == a] for a in dict.fromkeys(r["arm"] for r in rows)}
    share = lambda some, of: sum(map(bool, some)) / max(len(of), 1)  # noqa: E731
    settled = {a: [r for r in rs if r["settled"]] for a, rs in arm.items()}
    go_, planned = settled["go"], settled["planned"]
    return [
        ("settled by go, over settled by planned", len(go_) / max(len(planned), 1), ">=",
         marks["min_settled_over_planned"]),
        ("go: the band holds, of the settled", share([r["holds"] for r in go_], go_), ">=",
         marks["min_holds"]),
        ("go: off by more than 20% somewhere, of the settled",
         share([(r["off"] or 0) > 0.20 for r in go_], go_), "<=", marks["max_far_off"]),
        ("go: wrong names, of all", share([r["wrong"] for r in arm["go"]], arm["go"]), "<=",
         marks["max_wrong"]),
    ]  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--salts", default="101,102")
    parser.add_argument("--per-salt", type=int, default=4)
    parser.add_argument("--regimes", default="normal,thin,precise")
    parser.add_argument("--arms", default="go,planned,ask")
    parser.add_argument("--truths", default=None, help="some of the truths, by name")
    parser.add_argument("--worlds", default=None, help="a file with other truths (see above)")
    parser.add_argument("--out", default=None)
    parser.add_argument("--judge", default=None, metavar="FILE")
    args = parser.parse_args()
    if args.judge:
        return judge(args.judge)
    warnings.filterwarnings("ignore")
    made, same = truths(args.worlds)
    on_list = {n for n in made if n in question_for("normal").laws}
    wanted = args.truths.split(",") if args.truths else list(made)
    arms, started, rows = args.arms.split(","), time.time(), []
    for regime in args.regimes.split(","):
        for name in wanted:
            for salt in args.salts.split(","):
                for replicate in range(args.per_salt):
                    number = list(made).index(name)
                    rows += one_question(
                        made[name], name, number, replicate, int(salt), regime, arms, same
                    )
            mine = [r for r in rows if r["truth"] == name and r["regime"] == regime]
            print(f"{regime} {name} [{time.time() - started:.0f}s]: " + "; ".join(
                f"{a} {t['settled']}/{t['questions']} ({t['right']}r {t['wrong']}w {t['known']}k "
                f"{t['none_fits']}n) {t['runs']:.0f}"
                for a in arms for t in [tally([r for r in mine if r["arm"] == a])]
            ), flush=True)  # fmt: skip
            if args.out:
                Path(args.out + ".json").write_text(json.dumps({
                    "arms": arms, "salts": args.salts, "per_salt": args.per_salt,
                    "worlds": args.worlds, "on_list": sorted(on_list), "rows": rows,
                }, indent=0))  # fmt: skip
    print("\n" + table(rows, on_list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
