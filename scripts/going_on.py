"""
Does it pay to let the loop choose its own next data, and is what it says true?

    python scripts/going_on.py --salts 101,102 --per-salt 4 --out docs/going-on-look
    python scripts/going_on.py --judge docs/going-on-registered.json

Every question is an experiment whose truth is known to this script and not to the loop: settings
from 8 to 256, runs that scatter about the truth on a log scale, and a number of runs that may be
spent. The same questions are put in three ways (`--arms`):

    go        `lab go`: the loop chooses every setting and every number of runs
    planned   the settings fixed beforehand (fourteen, 8 to 256), with as many runs as `go` used on
              the same question, shared evenly; then read once, by the same analysis and the same
              rules for naming a law and for calling y known. It has fewer hurdles than `go`: it
              writes down no prediction, makes no last test, and is not asked to have measured each
              setting to a set accuracy. So it settles more easily than `go` on the same data
    ask       `lab ask` as it stands: the same fourteen settings, the furthest kept aside
              (`confirm_at`), the question's own `repeats`, two rounds

Truths. On the log scale each starts at a level at x = 8 and rises by h to x = 32, drawn afresh for
each question (the ranges of scripts/missing_law.py). Five are on the question's list of laws and
six are off it. `--worlds FILE` takes the truths from another file instead: a Python file with
`TRUTHS`, a dict of name -> make(rng), which returns log y as a function of x, and `SAME`, a dict
of name -> the laws and curves that are that truth exactly.

What is counted, for each question:

    settled    a law was named ("found"), or y was said to be known to 10% everywhere ("known")
    good       settled, and what was said of y is within 10% of the truth at every whole number
               from 8 to 256
    bad        settled, and it is not (`far`: off by more than 20% somewhere)
    right      the true law was named; `wrong`: a law on the question's list was, and is not the
               truth; `described`: a stand-in curve was that is not the truth, which the answer
               itself calls a description with no reason behind it
    holds      the truth lies inside the stated band at every setting of the loop's menu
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
from research_loop.experiment import Measurement, Observation, mixed, observe
from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.menu import menu_for
from research_loop.picture import Picture
from research_loop.question import Question

sys.path.insert(0, str(Path(__file__).resolve().parent))
from missing_law import OFF_LIST, ON_LIST, make_truth  # noqa: E402

FIT_AT = (8, 10, 12, 16, 20, 24, 32)
POOL = (40, 48, 64, 96, 128, 192)
FURTHEST = 256
EVERY = range(8, FURTHEST + 1)
CLOSE, FAR = 0.10, 0.20
REGIMES = {  # runs a setting gets at first, one run's spread, runs that may be spent
    "normal": {"repeats": 20, "spread": 0.35, "budget": 2000},
    "thin": {"repeats": 4, "spread": 0.60, "budget": 6000},
    "precise": {"repeats": 3, "spread": 0.05, "budget": 200},
}
SAME = {"root": ["exp_root"], "x1.5": ["exp_three_halves"], "offset": ["line_in_square"],
        "levelling": ["relaxation"]}  # fmt: skip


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

    def measure(self, labels, since: int, runs=None, stop_after=math.inf) -> Measurement:
        runs = runs or {x: (1, self.repeats) for x in labels}
        wanted = [(float(x), runs[x][0] + i) for x in sorted(labels) for i in range(runs[x][1])]
        taken = [(x, seed, self.one(x, seed)) for x, seed in mixed(wanted)]  # as experiments do
        mine: dict[float, list[dict]] = {float(x): [] for x in sorted(labels)}
        for x, _, y in sorted(taken):
            mine[x].append({"y": y})
        rows = [observe(x, found) for x, found in mine.items()]
        return Measurement(rows, runs=len(taken), taken=taken)


def question_for(regime: str, **more) -> Question:
    return Question(**{
        "id": "going-on", "fit_at": FIT_AT, "heldout_pool": (*POOL, FURTHEST),
        "repeats": REGIMES[regime]["repeats"],
        "experiment": {"kind": "function", "function": "synthetic:law"}, **more,
    })  # fmt: skip


# ---- the arms ----------------------------------------------------------------------------------


def run_go(world: World, regime: str) -> dict:
    question = question_for(regime, range=(8.0, float(FURTHEST)))
    out = going.go(question, world, Ledger(None), runs=REGIMES[regime]["budget"])
    body = out.body
    band = body.get("over_the_range")
    if band is None and out.verdict == going.KNOWN:  # no law stands, and one comes near enough
        t = going.TOLERANCE
        band = [{"x": x, "y": y, "low": y / (1 + t), "high": y * (1 + t)}
                for x, y in body["nearest"]]  # fmt: skip
    return {
        "verdict": out.verdict, "law": out.law, "runs": out.runs, "rounds": out.rounds,
        "width": body.get("width"), "by_the_runs": body.get("by_the_runs_alone"), "band": band,
        "misses": (body.get("misses") or {}).get("kind"), "note": out.note,
        "beyond": body.get("beyond_the_range") if out.law else None,
        "says": written_out(body["constants"]) if body.get("constants") else None,
    }  # fmt: skip


def written_out(law: dict) -> list[float]:
    """What a law with these constants says at every whole number of the range."""
    names = {"x": np.array(EVERY, dtype=float), "exp": np.exp, "log": np.log, "sqrt": np.sqrt}
    y = eval(law["formula"], {"__builtins__": {}}, {**names, **law["params"]})  # noqa: S307
    return np.broadcast_to(y, len(EVERY)).tolist()


def says(fit) -> list[float]:
    return [float(v) for v in predict(fit, [float(x) for x in EVERY])[0]]


def said_beyond(fit) -> list[dict]:
    """What a named law says at twice the furthest setting, as `lab go` records it."""
    y, low, high = (float(v[0]) for v in predict(fit, [2.0 * FURTHEST]))
    if not all(map(math.isfinite, (y, low, high))):
        return []
    return [{"x": 2.0 * FURTHEST, "y": y, "low": low, "high": high}]


def _band(picture: Picture, low, high) -> list[dict]:
    return [
        {"x": x, "y": math.exp(y), "low": math.exp(a), "high": math.exp(b)}
        for x, y, a, b in zip(
            picture.menu.settings, picture.centre[picture.lead], low, high, strict=True)
    ]  # fmt: skip


def run_planned(world: World, regime: str, runs: int) -> dict:
    question = question_for(regime, range=(8.0, float(FURTHEST)))
    settings = (*FIT_AT, *POOL, FURTHEST)
    each = max(2, round(runs / len(settings)))
    got = world.measure([float(x) for x in settings], 0, {float(x): (1, each) for x in settings})
    menu = menu_for(question)
    names = (*question.laws, *curves.stand_ins(menu.low, menu.high, "log"))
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
    beyond = said_beyond(picture.leader.fit) if named else None
    return {**out, "verdict": verdict, "law": named, "width": picture.width,
            "band": _band(picture, low, high), "beyond": beyond,
            "says": says(picture.leader.fit)}  # fmt: skip


def run_ask(world: World, regime: str) -> dict:
    question = question_for(regime, heldout_pool=POOL, confirm_at=(FURTHEST,))
    ledger = Ledger(None)
    out = ask(question, world, ledger)
    told = {"verdict": out.verdict, "law": out.law, "runs": out.runs, "rounds": out.rounds,
            "width": None, "band": None, "beyond": None}  # fmt: skip
    if out.law is None:
        return told
    rows = [Observation.from_json(r) for e in ledger.of("observations") for r in e["body"]["rows"]]
    menu = menu_for(question_for(regime, range=(8.0, float(FURTHEST))))
    picture = Picture(question, [out.law], usable(rows, "log"), "log", menu, going.TOLERANCE)
    if not picture.standing:  # it does not fit all of its own data: there is no band to state
        fit = fit_laws(question, [out.law], usable(rows, "log"), "log")[0]
        y = predict(fit, list(menu.settings))[0]
        band = [{"x": x, "y": float(v), "low": float(v), "high": float(v)}
                for x, v in zip(menu.settings, y, strict=True)]  # fmt: skip
        return {**told, "beyond": said_beyond(fit), "band": band, "says": says(fit)}
    return {**told, "width": picture.width, "band": _band(picture, *picture.band(0)),
            "beyond": said_beyond(picture.leader.fit),
            "says": says(picture.leader.fit)}  # fmt: skip


# ---- scoring -----------------------------------------------------------------------------------


def score(world: World, name: str, same: dict, told: dict) -> dict:
    out = {k: told.get(k) for k in ("verdict", "law", "runs", "rounds", "width", "by_the_runs",
                                    "misses")}  # fmt: skip
    law, band = told["law"], told["band"]
    out["right"] = law is not None and (law == name or law in same.get(name, ()))
    listed = law in question_for("normal").laws
    out["wrong"] = law is not None and not out["right"] and listed
    out["described"] = law is not None and not out["right"] and not listed
    out["settled"] = told["verdict"] in (going.FOUND, going.KNOWN)
    out["holds"] = out["off"] = None
    if band:
        slack = 1 + 1e-9
        out["holds"] = all(
            b["low"] / slack <= math.exp(world.truth(b["x"])) <= b["high"] * slack for b in band
        )
        truth = np.array([world.truth(float(x)) for x in EVERY])
        with np.errstate(all="ignore"):
            off = np.max(np.abs(np.expm1(np.log(np.array(told["says"])) - truth)))
        out["off"] = float(off) if math.isfinite(off) else math.inf
    out["good"] = out["settled"] and out["off"] is not None and out["off"] <= CLOSE
    out["bad"] = out["settled"] and not out["good"]
    out["far"] = out["bad"] and (out["off"] is None or out["off"] > FAR)
    far = next((b for b in told.get("beyond") or [] if b["x"] == 2 * FURTHEST), None)
    out["misleads"] = None
    if law is not None:
        actual = world.truth(2.0 * FURTHEST)
        out["misleads"] = far is not None and not (
            math.log(max(far["low"], 1e-300)) <= actual <= math.log(far["high"]))  # fmt: skip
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
    for arm in sorted(arms, key=lambda a: a != "go"):  # `planned` gets as many runs as `go` used
        if arm == "go":
            told = run_go(world, regime)
            runs = told["runs"]
        else:
            told = run_planned(world, regime, runs) if arm == "planned" else run_ask(world, regime)
        out.append({
            "arm": arm, "truth": name, "regime": regime, "replicate": replicate, "salt": salt,
            "note": told.get("note"), **score(world, name, same, told),
        })  # fmt: skip
    return out


# ---- the table ---------------------------------------------------------------------------------


def tally(rows: list[dict]) -> dict:
    out = {k: sum(bool(r[k]) for r in rows)
           for k in ("settled", "good", "bad", "far", "right", "wrong", "described",
                     "misleads")}  # fmt: skip
    return {
        "questions": len(rows), "runs": float(np.mean([r["runs"] for r in rows])), **out,
        "known": sum(r["verdict"] == going.KNOWN for r in rows),
        "none_fits": sum(r["verdict"] == going.NONE for r in rows),
        "holds": sum(bool(r["holds"]) for r in rows if r["settled"]),
    }  # fmt: skip


COLUMNS = (
    ("Runs a question", "runs", ".0f"), ("Settled, and within 10% everywhere", "good", "d"),
    ("Settled, and off by more", "bad", "d"), ("of those, by over 20%", "far", "d"),
    ("Right name", "right", "d"), ("Wrong name", "wrong", "d"),
    ("Another curve named", "described", "d"), ("Known, no name", "known", "d"),
    ("None fits", "none_fits", "d"), ("Settled and the band holds", "holds", "d"),
    ("Name misleads at 512", "misleads", "d"),
)  # fmt: skip


def table(rows: list[dict], on_list: set[str]) -> str:
    lines = [
        "| Noise | True law | Way of asking | Questions | "
        + " | ".join(c[0] for c in COLUMNS)
        + " |",
        "| --- | --- | --- | --- |" + " --- |" * len(COLUMNS),
    ]
    some = [(r, True) for r in dict.fromkeys(r["regime"] for r in rows)]
    cells = [(r, on) for r, _ in some for on in (True, False)] + [(None, True), (None, False)]
    for regime, on in cells:
        for arm in dict.fromkeys(r["arm"] for r in rows):
            mine = [
                r for r in rows if r["arm"] == arm and (r["truth"] in on_list) == on
                and (regime is None or r["regime"] == regime)
            ]  # fmt: skip
            if mine:
                t = tally(mine)
                told = " | ".join(format(t[k], f) for _, k, f in COLUMNS)
                where = "on the list" if on else "off it"
                lines.append(f"| {regime or '**all**'} | {where} | {arm} | {len(mine)} | {told} |")
    return "\n".join(lines)


def by_truth(rows: list[dict], arm: str = "go") -> str:
    out = []
    for name in dict.fromkeys(r["truth"] for r in rows):
        mine = [r for r in rows if r["truth"] == name and r["arm"] == arm]
        t = tally(mine)
        laws = sorted({r["law"] for r in mine if r["wrong"] or r["described"]})
        out.append(
            f"{name}: {len(mine)} questions, {t['good']} good, {t['bad']} bad ({t['far']} by over "
            f"20%), {t['right']} right names, {t['wrong']} wrong, {t['described']} described"
            f"{f' ({chr(44).join(laws)})' if laws else ''}, {t['none_fits']} none fits, "
            f"{len(mine) - t['settled'] - t['none_fits']} open"
        )
    return "\n".join(out)


def judge(path: str) -> int:
    told = json.loads(Path(path).read_text())
    marks = tomllib.loads(
        (Path(research_loop.__file__).parent / "thresholds.toml").read_text()
    )["going_on"]  # fmt: skip
    rows = told["rows"]
    print(table(rows, set(told["on_list"])), "\n\n" + by_truth(rows))
    print("\n| Mark | Measured | Required | |\n| --- | --- | --- | --- |")
    good = True
    for what, value, sense, mark in measured_against(rows, marks):
        ok = value <= mark if sense == "<=" else value >= mark
        good &= ok
        print(f"| {what} | {value:.3f} | {sense} {mark:g} | {'passed' if ok else 'MISSED'} |")
    return 0 if good else 1


def measured_against(rows: list[dict], marks: dict) -> list[tuple]:
    t = {a: tally([r for r in rows if r["arm"] == a]) for a in ("go", "planned", "ask")}
    go_, over = t["go"], lambda a, b: a / max(b, 1)
    return [
        ("go: settled and within 10% everywhere, over the same for planned",
         over(go_["good"], t["planned"]["good"]), ">=", marks["min_good_over_planned"]),
        ("go: settled and within 10% everywhere, over the same for ask",
         over(go_["good"], t["ask"]["good"]), ">=", marks["min_good_over_ask"]),
        ("go: off by more than 10% somewhere, of the settled",
         over(go_["bad"], go_["settled"]), "<=", marks["max_bad"]),
        ("go: off by more than 20% somewhere, of the settled",
         over(go_["far"], go_["settled"]), "<=", marks["max_far"]),
        ("go: a law on the list named that is not the truth, of all names",
         over(go_["wrong"], go_["right"] + go_["wrong"] + go_["described"]), "<=",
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
                f"{a} {t['good']}+{t['bad']}/{t['questions']} ({t['right']}r {t['wrong']}w "
                f"{t['known']}k {t['none_fits']}n) {t['runs']:.0f}"
                for a in arms for t in [tally([r for r in mine if r["arm"] == a])]
            ), flush=True)  # fmt: skip
            if args.out:
                Path(args.out + ".json").write_text(json.dumps({
                    "arms": arms, "salts": args.salts, "per_salt": args.per_salt,
                    "worlds": args.worlds, "on_list": sorted(on_list), "rows": rows,
                }, indent=0))  # fmt: skip
    print("\n" + table(rows, on_list) + "\n\n" + by_truth(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
