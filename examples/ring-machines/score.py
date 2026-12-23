"""Score the registered run (README.md, "Predictions") from the ledger, running every system at
every target for P5 and P6.

    python score.py        prints the tables and writes scores.json
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from ask_all import FRESH  # noqa: E402
from machines import measure  # noqa: E402

from research_loop.ledger import Ledger  # noqa: E402

EXPECTED = {
    "ring7": [7], "trio2": [2], "trio3": [3], "digits12": [2, 3], "digits15": [3, 5],
    "collatz": [2], "rule106": [2, 3, 5, 7],
    "fibonacci": [], "totient": [], "rule45": [], "rule54": [],
}  # fmt: skip
TIED = [s for s in FRESH if EXPECTED[s]]


def near(a, b):
    return a is not None and b is not None and abs(a / b - 1) <= 0.01


def one(ledger, system):
    """What `lab relate` said of a system, with the truth at every target beside it."""
    question = next(
        e for e in reversed(ledger.questions()) if e["body"]["id"] == f"{system}.relations"
    )
    bodies = [e["body"] for e in ledger.entries if e["body"].get("question") == question["hash"]]
    final = next(b for b in bodies if "verdict" in b and b["final"])
    seen = {
        r["x"]: r["y"]
        for b in bodies if "rows" in b and b["round"] < 3  # not the targets themselves
        for r in b["rows"] if r["y"] is not None
    }  # fmt: skip
    rows = []
    for t in final["targets"]:
        truth, told = measure(system, int(t["target"])), t.get("predicted")
        nearest = min(seen, key=lambda x, t=t: (abs(x - t["target"]), x))
        rows.append({
            "target": t["target"], "status": t["status"], "by": t["by"], "predicted": told,
            "truth": truth, "right": None if told is None or truth is None else near(told, truth),
            "nearest": nearest, "nearest right": truth and near(seen[nearest], truth),
        })  # fmt: skip
    return {
        "verdict": final["verdict"], "runs": final["runs"], "note": final["note"],
        "relations": [r["formula"] for r in final["relations"]],
        "multipliers": [r["multiplier"] for r in final["relations"]],
        "known to fail": sorted({x for r in final["relations"] for x in r["exceptions"]}),
        "targets": rows,
    }  # fmt: skip


def main():
    ledger = Ledger(HERE / "lab" / "ledger.jsonl")
    out = {system: one(ledger, system) for system in FRESH}
    for system, r in out.items():
        ran = [t for t in r["targets"] if t["right"] is not None]
        told = sum(t["predicted"] is not None for t in r["targets"])
        print(
            f"{system:10s} {r['verdict']:15s} {r['multipliers']!s:13s} expected "
            f"{EXPECTED[system]!s:13s} predicted {told:2d}, right {sum(t['right'] for t in ran)} "
            f"of the {len(ran)} that ran; out of reach "
            f"{sum(t['status'] == 'out of reach' for t in r['targets'])}"
        )
    tied = [t for s in TIED for t in out[s]["targets"]]
    told = [t for t in tied if t["predicted"] is not None]
    ran = [t for t in told if t["right"] is not None]
    no_way = [t for t in tied if t["status"] == "out of reach" and t["truth"] is not None]
    everywhere = [t for r in out.values() for t in r["targets"] if t["right"] is not None]
    lucky = lambda rows: sum(bool(t["nearest right"]) for t in rows)  # noqa: E731
    held = {
        "P1": all(out[s]["multipliers"] == EXPECTED[s] for s in TIED),
        "P2": all(not out[s]["multipliers"] for s in FRESH if s not in TIED),
        "P3": all(t["right"] for t in everywhere),
        "P4": len(told) >= 0.4 * len(tied),
        "P5": lucky(ran) < 0.2 * len(ran),
        "P6": lucky(no_way) < 0.2 * len(no_way),
    }
    counts = {
        "targets": len(tied), "predicted": len(told), "predicted and ran": len(ran),
        "right": sum(t["right"] for t in ran), "nearest size right there": lucky(ran),
        "out of reach and ran": len(no_way), "nearest size right at those": lucky(no_way),
    }  # fmt: skip
    print(json.dumps(counts))
    print(json.dumps({k: "held" if v else "FAILED" for k, v in held.items()}))
    text = json.dumps({"counts": counts, "held": held, "systems": out}, indent=1)
    (HERE / "scores.json").write_text(text)


if __name__ == "__main__":
    main()
