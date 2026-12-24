"""Put every system to `lab go`, with nothing but a range and a number of runs, and score what it
says against what README.md says is right.

    python examples/small-systems/ask_all.py [name ...]

Writes lab/ (the ledger, every record and report) and scores.json."""

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent  # as it was called, so that no report names somebody's folders
sys.path.insert(0, str(HERE))
import systems  # noqa: E402

from research_loop.chain import Chain  # noqa: E402
from research_loop.go import Limits  # noqa: E402
from research_loop.question import Question  # noqa: E402

ASKED = {  # name: (what x is, what y is, the range, runs that may be spent)
    "birthday": ("days in the year", "people asked", [20, 2000], 2000),
    "coupons": ("kinds of card", "packets opened", [5, 300], 2000),
    "queue": ("load", "mean wait", [0.1, 0.9], 1500),
    "insertion": ("items", "swaps", [5, 200], 1000),
    "pendulum": ("length (m)", "period (s)", [0.1, 10.0], 300),
    "fall": ("height (m)", "seconds", [1, 1000], 300),
    "trickle": ("share open", "water gets through", [0.4, 0.8], 3000),
    "cache": ("items", "cost", [8, 512], 1500),
    "visitors": ("day", "visitors", [1, 360], 2000),
    "ring7": ("cells", "cycle", [3, 130], 200),
    "digits12": ("x", "length of the block", [3, 200], 400),
    "totient": ("x", "numbers below", [3, 200], 400),
}
SMOOTH = ("birthday", "coupons", "queue", "insertion", "pendulum", "fall")  # truth: many runs
RUNS = {"queue": 1000, "pendulum": 1, "fall": 1}
CLOSE = 0.10


def truth(name: str, x: float, space: str) -> float:
    """The mean of many runs that the loop has not made (their geometric mean in log space)."""
    x = int(x) if float(x).is_integer() else x
    run, first = getattr(systems, name), 10**6
    y = np.array([run(x, first + k) for k in range(RUNS.get(name, 3000))], dtype=float)
    return math.exp(float(np.mean(np.log(y)))) if space == "log" else float(np.mean(y))


def off(name: str, body: dict) -> float | None:
    """How far what is said of y is from the truth, at its worst over a dozen settings of the
    range that the answer speaks of."""
    said = [(b["x"], b["y"]) for b in body.get("over_the_range") or []] or body.get("nearest")
    if not said:
        return None
    at = [said[i] for i in sorted({round(v) for v in np.linspace(0, len(said) - 1, 12)})]
    return max(abs(y / truth(name, x, body["space"]) - 1) for x, y in at)


def judge(name: str, first: dict, others: list[dict], body: dict) -> tuple[bool, str]:
    """(whether it is as README.md says it should be, in a few words)."""
    settled = first["verdict"] in ("found", "known")
    ties = [r for o in others for r in o.get("relations") or []]
    if name == "pendulum":
        b = (first.get("constants") or {}).get("params", {}).get("b")
        good = first.get("law") == "power" and abs(b - 0.5) < 1e-3
        return good, f"power, exponent {b:.4f}" if first.get("law") == "power" else "not a power"
    if name in SMOOTH:
        far = off(name, body) if settled else None
        if far is None:
            return name == "queue", "not settled"
        return far <= CLOSE, f"within {far:.1%} of the truth"
    if name == "trickle":
        return not settled, "claims nothing" if not settled else "settled on yes and no"
    if name == "cache":
        part = [o for o in others if o.get("law") and o["to"] <= 64]
        slope = [o["constants"]["params"].get("b", 1.0) if o["law"] == "power" else 1.0
                 for o in part]  # fmt: skip
        good = not settled and any(abs(s - 1) < 0.05 for s in slope)
        return good, f"a law of its own up to {part[0]['to']:g}" if part else "no part found"
    if name == "visitors":
        kind = (body.get("misses") or {}).get("modulus")
        return not settled and kind == 7, f"misses go with x modulo {kind}"
    want = {"ring7": {7}, "digits12": {2, 3}, "totient": set()}[name]
    got = {int(r.split("(")[1].split("x")[0]) for r in ties}
    return not settled and got == want, f"ties at {sorted(got) or 'no multiplier'}"


def main() -> int:
    wanted, scores = sys.argv[1:] or list(ASKED), {}
    chain = Chain(HERE / "lab", log=lambda message: print("  ", message[:160], flush=True))
    for name in wanted:
        x, y, span, runs = ASKED[name]
        question = Question.from_dict({
            "id": name, "x": x, "y": y, "range": span,
            "experiment": {"kind": "function", "function": f"systems.py:{name}"},
        }, base=HERE)  # fmt: skip
        print(name, flush=True)
        began = time.time()
        asked = chain.run(question, Limits(runs=runs))
        first, *others = [a.summary() for a in asked]
        good, why = judge(name, first, others, asked[0].body)
        scores[name] = {
            "right": bool(good), "why": why, "verdict": first["verdict"], "law": first.get("law"),
            "runs": sum(a.runs for a in asked), "allowed": runs, "note": first["note"],
            "seconds": round(time.time() - began, 1),
            "then": [{k: o.get(k) for k in ("question", "verdict", "law", "relations", "runs")}
                     for o in others],
        }  # fmt: skip
        (HERE / "scores.json").write_text(json.dumps(scores, indent=1) + "\n")
    print("\n| System | Answer | Runs, of | Asked next | Right | |\n" + "| --- " * 6 + "|")
    for name, s in scores.items():
        then = "; ".join(
            f"{o['question'].split('.go.')[-1]}: {o['law'] or ', '.join(o['relations'] or [])}"
            f"{'' if o['law'] or o['relations'] else o['verdict']}" for o in s["then"]
        )  # fmt: skip
        answer = s["verdict"] + (f": {s['law']}" if s["law"] else "")
        print(f"| {name} | {answer} | {s['runs']} of {s['allowed']} | {then or '-'} | "
              f"{'yes' if s['right'] else 'NO'} | {s['why']} |")  # fmt: skip
    print(f"\n{sum(s['right'] for s in scores.values())} of {len(scores)} right")
    return 0


if __name__ == "__main__":
    sys.exit(main())
