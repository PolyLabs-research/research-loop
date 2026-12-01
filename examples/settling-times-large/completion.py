"""The completion: the L = 1024 settings judged again with the unsettled soups run out.

    python completion.py [COMPLETED.jsonl]

The registered question (lab/) left three rules untested at L = 1024, because some of their
soups had not repeated within the cap of 8,000 generations. pod/complete.py ran those soups
again with a longer cap; their results are in completed.jsonl (one line a soup). This reads the
ledger as it stands, puts each completed soup's settling time in place of its missing value,
and runs the loop's own judging (research_loop.joint.decide_joint) on the recorded predictions,
over all eight rules. Nothing is written to the ledger: its verdict stands, and this is a
completion done after it, reported beside it (completion.json, completion.md).

With no completed soups it gives the ledger's own verdict back, which is how it is checked.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from research_loop.experiment import Observation, observe
from research_loop.joint import decide_joint
from research_loop.question import Question

HERE = Path(__file__).resolve().parent
LAB = HERE / "lab"
SIZE = 1024.0


def settling(soup: dict):
    """A soup's settling time as settle_lib counts it: the generation its final cycle begins,
    or the one it emptied at; None if it did neither within the cap."""
    if soup["transient"] is not None:
        return int(soup["transient"])
    if soup["extinction_step"] is not None:
        return int(soup["extinction_step"])
    return None


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    completed_path = Path(argv[0]) if argv else HERE / "completed.jsonl"
    completed = {}
    if completed_path.exists():
        for line in completed_path.read_text().splitlines():
            soup = json.loads(line)
            completed[(soup["group"], int(soup["seed"]))] = soup
    entries = [json.loads(line) for line in (LAB / "ledger.jsonl").read_text().splitlines()]
    question_entry = next(e for e in entries if e["kind"] == "question")
    question = Question.from_dict(question_entry["body"]["spec"])
    files = question_entry["body"]["records_files"]
    plan = next(e for e in entries if e["kind"] == "plan" and e["body"]["round"] == 1)
    space = plan["body"]["space"]
    predictions = {
        e["body"]["law"]: e["body"]
        for e in entries
        if e["kind"] == "prediction" and e["body"]["round"] == 1
    }
    observations = [e["body"] for e in entries if e["kind"] == "observations"]
    fit_obs = {
        o["group"]: [x for x in map(Observation.from_json, o["rows"]) if x.complete]
        for o in observations
        if o["role"] == "fit"
    }
    heldout, filled = {}, {}
    for o in observations:
        if o["role"] != "heldout":
            continue
        group, rows = o["group"], [Observation.from_json(r) for r in o["rows"]]
        if any(not r.complete for r in rows):
            records = [json.loads(line) for line in (LAB / files[group]).read_text().splitlines()]
            records = [r for r in records if r["x"] == SIZE]
            assert len(records) == o["runs"], (group, len(records), o["runs"])
            for r in records:
                soup = completed.get((group, int(r["seed"])))
                if r["y"] is None and soup is not None and settling(soup) is not None:
                    r["y"] = float(settling(soup))
                    filled.setdefault(group, []).append(int(r["seed"]))
            rows = [observe(SIZE, records)]
        heldout[group] = rows
    decision = decide_joint(question, fit_obs, heldout, predictions, space)
    still = {g: [r.label for r in rows if not r.complete] for g, rows in heldout.items()}
    out = {
        "completed_soups": len(completed),
        "filled": {g: sorted(s) for g, s in filled.items()},
        "still_incomplete": {g: v for g, v in still.items() if v},
        "verdict": decision["verdict"],
        "note": decision["note"],
        "tests": [
            {k: t.get(k) for k in ("law", "status", "p", "m", "inside", "by_group", "points")}
            for t in decision["tests"]
        ],
        "closeness": decision["closeness"],
        "means": {
            g: {"n": rows[0].n, "failed": rows[0].failed, "mean": rows[0].y}
            for g, rows in heldout.items()
        },
    }
    (HERE / "completion.json").write_text(json.dumps(out, indent=1, default=float))
    print(
        json.dumps(
            {
                k: out[k]
                for k in ("completed_soups", "filled", "still_incomplete", "verdict", "note")
            },
            indent=1,
        )
    )
    for t in out["tests"]:
        print(
            t["law"],
            t["status"],
            t["p"],
            {
                g: round(v["p"], 5) if v["p"] is not None else None
                for g, v in (t["by_group"] or {}).items()
            },
        )


if __name__ == "__main__":
    main()
