"""Two kinds of run at one setting: the table of docs/kinds-of-run.md, from the stored runs.

    python scripts/kinds_look.py [RECORDS.jsonl]

Each run of examples/asking-claude says how many tokens Claude wrote (y) and how many of them were
thinking. A run is of one kind when it has no thinking at all, and of the other when it has some.
No call is made.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parent.parent / "examples/asking-claude/lab/records"


def between(y: np.ndarray, kind: np.ndarray) -> float:
    """The share of the scatter of y (its squares about the mean) that lies between the kinds."""
    whole = float(np.sum((y - y.mean()) ** 2))
    parts = (y[kind == k] for k in (True, False))
    return sum(len(p) * (p.mean() - y.mean()) ** 2 for p in parts if len(p)) / whole


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else LAB / "claude-multiplies.go-68.jsonl"
    runs = [json.loads(line) for line in path.read_text().splitlines()]
    print("| Digits | Runs | Without thinking | Tokens then, mean | Tokens with thinking, mean |"
          " Spread of log y: all, with thinking | Of the scatter, between the kinds |")  # fmt: skip
    print("|" + " --- |" * 7)
    for x in sorted({r["x"] for r in runs}):
        some = [r for r in runs if r["x"] == x]
        y, none = np.array([r["y"] for r in some]), np.array([r["thought"] == 0 for r in some])
        mixed = 0 < none.sum() < len(none)
        print(
            f"| {x:g} | {len(y)} | {none.sum()} | {f'{y[none].mean():.0f}' if none.any() else ''} |"
            f" {y[~none].mean():,.0f} | {np.log(y).std():.2f}, {np.log(y[~none]).std():.2f} |"
            f" {f'{100 * between(np.log(y), none):.0f}%' if mixed else ''} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
