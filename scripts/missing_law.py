"""
What does the loop do when the true law is not on its list?

    python scripts/missing_law.py --arm confirm --salts 71,72 --per-salt 15 --out docs/look

The self-check (research_loop.selfcheck) only asks about laws that are in the library. Here the
truth is sometimes one the loop has never heard of, and every question is asked as it would be
in practice: the full default library, the loop's own planner, its own fragility check.

Truths. On the log scale every truth starts at a level a at x = 8 and rises by h to x = 32,
drawn afresh for each question: a uniform from log 10 to log 100, h log-uniform from 0.15 to
1.45 (the ranges of the missing-law study this follows). In between and beyond, the shape is

    on the list     power, exponential, exponential_area, linear, logarithmic
    off the list    root        log y straight in x^0.5
                    x1.5        log y straight in x^1.5
                    offset      y = c + a x^2, a constant floor under a growing part
                    levelling   y rises to a ceiling, 1 - exp(-x / 20)
                    slowing     exponential to x = 32, then a power law of exponent 0.2
                    wiggle      a power law times a ripple that repeats at every doubling of x

What is counted, for each truth: the verdict; whether a law was named; whether the named law is
the true one; and, where a law was named, whether it misleads: the true value at x = 256, twice
the largest setting of the pool, lies outside the 95% band the named law gives there, refitted to
all the data. For the true law that should happen 1 time in 20.

Ways to catch a missing law are measured beside it, on the same questions, without changing the
loop. They apply only where the loop named a law, and test it at 1%:

    fit       no new runs: do all the settings together lie about the law no further than the
              runs' own scatter allows (F on K - k and N - K degrees of freedom)?
    shape     no new runs: is there curvature left over? One term, (log x)^2, is added to the
              law and tested against the runs' own scatter on all the data (F on 1 degree of
              freedom). It is Ramsey's test for a missing form, with errors from the repeats
    far       one more setting, x = 192, kept aside from the start and measured only now: does
              the law, refitted to all the data, predict it?

And two changes to the questions, each with the same further setting (`--arm`):

    today     the pool ends at 128; 192 is measured only for "far", outside the loop
    reach     192 is in the pool from the start, so that the planner may choose it
    confirm   192 is kept aside (`confirm_at`): measured only once a law has been named, which
              is found only if it is found again there

Draws are seeded by (truth, replicate, runs, salt).

    python scripts/missing_law.py --judge OUT-today.json OUT-reach.json OUT-confirm.json

compares the arms with the marks of thresholds.toml, [missing_law].
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
import time
import tomllib
from pathlib import Path

import numpy as np
from kepler import predict, predict_covariance
from scipy import stats

import research_loop
from research_loop.analysis import fit_laws, runs_of, usable
from research_loop.experiment import Measurement, Observation, observe
from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.selfcheck import synthetic_question

ON_LIST = ("power", "exponential", "exponential_area", "linear", "logarithmic")
OFF_LIST = ("root", "x1.5", "offset", "levelling", "slowing", "wiggle")
REGIMES = {"normal": {"repeats": 20, "spread": 0.35}, "thin": {"repeats": 4, "spread": 0.6}}
FAR, TARGET, ALPHA = 192.0, 256.0, 0.01
RIPPLE = 0.15
ARMS = ("today", "reach", "confirm")
CHECKS = {
    "fit": ("fit_p",), "shape": ("shape_p",), "far": ("far_p",), "shape+far": ("shape_p", "far_p"),
}  # fmt: skip


def make_truth(name: str, rng: np.random.Generator):
    """log y as a function of x (module docstring)."""
    a = rng.uniform(math.log(10), math.log(100))
    h = math.exp(rng.uniform(math.log(0.15), math.log(1.45)))
    low, high = math.exp(a), math.exp(a + h)
    by_x = lambda beta: (  # noqa: E731
        lambda x: (
            a + h * ((x / 8) ** beta - 1) / (4**beta - 1)
            if beta
            else a + h * math.log(x / 8) / math.log(4)
        )
    )
    straight = lambda u: (  # noqa: E731
        lambda x: math.log(low + (high - low) * (u(x) - u(8)) / (u(32) - u(8)))
    )
    if name == "power":
        return by_x(0)
    if name == "exponential":
        return by_x(1)
    if name == "exponential_area":
        return by_x(2)
    if name == "linear":
        return straight(lambda x: x)
    if name == "logarithmic":
        return straight(math.log)
    if name == "root":
        return by_x(0.5)
    if name == "x1.5":
        return by_x(1.5)
    if name == "offset":
        return straight(lambda x: x * x)
    if name == "levelling":
        return straight(lambda x: 1 - math.exp(-x / 20))
    if name == "slowing":
        rising = by_x(1)
        return lambda x: rising(x) if x <= 32 else a + h + 0.2 * math.log(x / 32)
    if name == "wiggle":
        base, phase = by_x(0), rng.uniform(0, 2 * math.pi)
        return lambda x: base(x) + RIPPLE * math.cos(2 * math.pi * math.log2(x) + phase)
    raise ValueError(name)


class TruthExperimenter:
    """Runs drawn about a truth given as log y (module docstring)."""

    def __init__(self, truth, repeats: int, spread: float, rng) -> None:
        self._truth, self.repeats, self.spread, self.rng = truth, repeats, spread, rng

    def offset(self) -> int:
        return 0

    def one(self, label) -> Observation:
        centre = self._truth(float(label))
        return observe(label, [
            {"x": label, "seed": s, "y": math.exp(centre + self.spread * self.rng.normal())}
            for s in range(1, self.repeats + 1)
        ])  # fmt: skip

    def measure(self, labels, since: int) -> Measurement:
        rows = [self.one(label) for label in sorted(labels)]
        return Measurement(rows, runs=self.repeats * len(rows))


def leftovers(law_fit, rows, space) -> tuple[float | None, float | None]:
    """The p-values of "fit" and "shape" (module docstring) for the named law."""
    runs = runs_of(rows, space)
    x, y, n = runs.x, runs.centre, runs.counts.astype(float)
    variance, dof = runs.variance, runs.error_dof
    if not variance:
        return None, None
    centre, _ = predict_covariance(law_fit, x)
    centre = np.asarray(centre, float)
    values = np.asarray(law_fit.params, float)
    columns = []
    for i, v in enumerate(values):
        step = 1e-5 * max(abs(v), 1e-5)
        moved = values.copy()
        moved[i] = v + step
        columns.append((_at(law_fit, moved, x, space) - centre) / step)
    design = np.column_stack(columns)
    extra = np.log(x) ** 2
    root = np.sqrt(n)
    basis, _ = np.linalg.qr(design * root[:, None])
    left = extra * root - basis @ (basis.T @ (extra * root))
    size, spare = float(left @ left), len(x) - design.shape[1]
    misfit = float(np.sum(n * (y - centre) ** 2)) / variance
    whole = float(stats.f.sf(misfit / spare, spare, dof)) if spare > 0 else None
    if size <= 1e-12:
        return whole, None
    f = float(left @ ((y - centre) * root)) ** 2 / size / variance
    return whole, float(stats.f.sf(f, 1, dof))


def _at(law_fit, params, x, space):
    import sympy
    from kepler import LAWS

    expr, symbols = LAWS[law_fit.name].parametrized()
    f = sympy.lambdify([sympy.Symbol("x"), *symbols], expr, "numpy")
    with np.errstate(all="ignore"):
        y = np.broadcast_to(np.asarray(f(x, *params), float), x.shape)
        return np.log(y) if space == "log" else y


def far_check(question, law_fit, rows, new: Observation, space) -> float | None:
    """The p-value of the named law's prediction at the setting kept aside."""
    runs = runs_of(rows, space)
    variance, dof = runs.variance, runs.error_dof
    if not variance:
        return None
    centre, cov = predict_covariance(law_fit, [new.x])
    sd = math.sqrt(float(cov[0][0]) + variance / new.n)
    if not math.isfinite(sd) or not math.isfinite(float(centre[0])):
        return 0.0
    return float(2 * stats.t.sf(abs(new.centre(space) - float(centre[0])) / sd, dof))


def one_question(name: str, regime: str, replicate: int, salt: int, arm: str = "today") -> dict:
    setting = REGIMES[regime]
    index = [*ON_LIST, *OFF_LIST].index(name)
    rng = np.random.default_rng([1000 + index, replicate, setting["repeats"], salt])
    truth = make_truth(name, rng)
    experimenter = TruthExperimenter(truth, setting["repeats"], setting["spread"], rng)
    question = synthetic_question("linear", setting["repeats"])
    if arm == "reach":
        question = dataclasses.replace(question, heldout_pool=(*question.heldout_pool, FAR))
    if arm == "confirm":
        question = dataclasses.replace(question, confirm_at=(FAR,))
    ledger = Ledger(None)
    outcome = ask(question, experimenter, ledger)
    out = {"truth": name, "regime": regime, "replicate": replicate, "salt": salt,
           "verdict": outcome.verdict, "law": outcome.law, "rounds": outcome.rounds,
           "runs": outcome.runs}  # fmt: skip
    if outcome.law is None:
        return out
    rows = [Observation.from_json(r) for e in ledger.of("observations") for r in e["body"]["rows"]]
    space = "log"
    rows = usable(rows, space)
    law_fit = fit_laws(question, [outcome.law], rows, space)[0]
    value, low, high = (float(v[0]) for v in predict(law_fit, [TARGET]))
    actual = math.exp(truth(TARGET))
    spare = np.random.default_rng([2000 + index, replicate, setting["repeats"], salt])
    far = TruthExperimenter(truth, setting["repeats"], setting["spread"], spare).one(FAR)
    fit_p, shape_p = leftovers(law_fit, rows, space)
    out.update(
        right=outcome.law == name,
        miss=value / actual - 1 if math.isfinite(value) else None,
        misleads=not (math.isfinite(low) and math.isfinite(high) and low <= actual <= high),
        fit_p=fit_p,
        shape_p=shape_p,
        far_p=far_check(question, law_fit, rows, far, space) if arm == "today" else None,
    )
    return out


def tally(rows: list[dict]) -> dict:
    named = [r for r in rows if r["law"]]
    caught = lambda r, *keys: any(r[k] is not None and r[k] < ALPHA for k in keys)  # noqa: E731
    out = {
        "questions": len(rows),
        "runs": sum(r["runs"] for r in rows),
        "verdicts": {
            v: sum(r["verdict"] == v for r in rows) for v in sorted({r["verdict"] for r in rows})
        },
        "named": len(named),
        "right": sum(r["right"] for r in named),
        "wrong": sum(not r["right"] for r in named),
        "misleads": sum(r["misleads"] for r in named),
        "laws": {k: sum(r["law"] == k for r in named) for k in sorted({r["law"] for r in named})},
    }
    for label, keys in CHECKS.items():
        kept = [r for r in named if not caught(r, *keys)]
        out[label] = {
            "right": sum(r["right"] for r in kept),
            "wrong": sum(not r["right"] for r in kept),
            "misleads": sum(r["misleads"] for r in kept),
        }
    return out


def judge(paths: list[str]) -> int:
    """The three arms side by side, against the marks. Exit status 1 when a mark is missed."""
    arms = {}
    for path in paths:
        told = json.loads(Path(path).read_text())
        arms[told["arm"]] = told["rows"]
    if set(arms) != set(ARMS):
        raise SystemExit(f"judging needs one file for each of {', '.join(ARMS)}")

    def total(arm: str, where: tuple[str, ...], key: str, passed: str | None = None) -> int:
        return sum(
            bool(r.get(key)) for r in arms[arm]
            if r["truth"] in where and r["law"]
            and (passed is None or r[passed] is None or r[passed] >= ALPHA)
        )  # fmt: skip

    def wrong(arm: str, where: tuple[str, ...]) -> int:
        return sum(
            r["truth"] in where and bool(r["law"]) and not r["right"] for r in arms[arm]
        )  # fmt: skip

    asked = {w: sum(r["truth"] in w for r in arms["today"]) for w in (ON_LIST, OFF_LIST)}
    print(
        f"| Arm | Runs per question | Right names, of {asked[ON_LIST]} | Wrong names, on the list "
        f"| Wrong names, off it, of {asked[OFF_LIST]} | Of those, misleading |"
    )
    print("| --- | --- | --- | --- | --- | --- |")
    for arm in ARMS:
        cost = sum(r["runs"] for r in arms[arm]) / len(arms[arm])
        print(
            f"| {arm} | {cost:.0f} | {total(arm, ON_LIST, 'right')} | {wrong(arm, ON_LIST)} | "
            f"{wrong(arm, OFF_LIST)} | {total(arm, OFF_LIST, 'misleads')} |"
        )
    marks = tomllib.loads(
        (Path(research_loop.__file__).parent / "thresholds.toml").read_text()
    )["missing_law"]  # fmt: skip
    today, reach, confirm = (total(arm, OFF_LIST, "misleads") for arm in ARMS)
    left = {t: total("today", OFF_LIST, "misleads", f"{t}_p") / today for t in ("fit", "shape")}
    kept = total("confirm", ON_LIST, "right") / total("today", ON_LIST, "right")
    found = [
        ("misleading names with confirm, as a share of today's", confirm / today, "<=",
         marks["max_misleading_share"]),
        ("right names with confirm, as a share of today's", kept, ">=", marks["min_right_kept"]),
        ("wrong names on the list with confirm", wrong("confirm", ON_LIST) / asked[ON_LIST], "<=",
         marks["max_wrong_on_list"]),
        ("misleading names with reach, over those with confirm", reach / max(confirm, 1), ">=",
         marks["min_reach_over_confirm"]),
        ("misleading names the fit test leaves", left["fit"], ">=", marks["min_left_by_tests"]),
        ("misleading names the shape test leaves", left["shape"], ">=", marks["min_left_by_tests"]),
    ]  # fmt: skip
    print("\n| Mark | Measured | Required | |\n| --- | --- | --- | --- |")
    good = True
    for what, value, sense, mark in found:
        ok = value <= mark if sense == "<=" else value >= mark
        good &= ok
        print(f"| {what} | {value:.3f} | {sense} {mark:g} | {'passed' if ok else 'MISSED'} |")
    return 0 if good else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--salts", default="71,72")
    parser.add_argument("--per-salt", type=int, default=20)
    parser.add_argument("--regimes", default="normal,thin")
    parser.add_argument("--truths", default=",".join([*ON_LIST, *OFF_LIST]))
    parser.add_argument("--arm", default="today", choices=ARMS)
    parser.add_argument("--out", default=None)
    parser.add_argument("--judge", nargs=3, default=None, metavar="FILE")
    args = parser.parse_args()
    if args.judge:
        return judge(args.judge)
    started, rows, table = time.time(), [], {}
    for regime in args.regimes.split(","):
        for name in args.truths.split(","):
            mine = [
                one_question(name, regime, k, int(salt), args.arm)
                for salt in args.salts.split(",") for k in range(args.per_salt)
            ]  # fmt: skip
            rows += mine
            t = table[f"{regime}/{name}"] = tally(mine)
            after = "  ".join(
                f"{c} {t[c]['right']}/{t[c]['wrong']}/{t[c]['misleads']}" for c in CHECKS
            )
            fits_none = t["verdicts"].get("none fits", 0)
            print(
                f"{regime:6s} {name:16s} n {t['questions']:3d}  none fits {fits_none:3d}  "
                f"named {t['named']:3d} (right {t['right']}, wrong {t['wrong']}, "
                f"misleads {t['misleads']})  | right/wrong/misleads after: {after} | "
                f"{t['laws']} [{time.time() - started:.0f}s]",
                flush=True,
            )
    if args.out:
        Path(args.out + ".json").write_text(
            json.dumps(
                {
                    "arm": args.arm,
                    "salts": args.salts,
                    "per_salt": args.per_salt,
                    "table": table,
                    "rows": rows,
                },
                indent=1,
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
