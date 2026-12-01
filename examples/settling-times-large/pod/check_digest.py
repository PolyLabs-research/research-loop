"""Does complete.py's loop, with its digest detector, give LatticeLife's own answer?

    python check_digest.py OUT.json

Runs soups of the three untested rules (and the other five) at small sizes both ways:
LatticeLife's sweep_point (exact CycleDetector) and complete.run (DigestDetector), cap 8,000,
and compares period, transient, extinction step and the generation each stopped at.
Then soups with long periods at L = 512, against the periods and transients LatticeLife's exact
detector recorded for them in lattice-lab (examples/settling-universality/records.jsonl).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from complete import run  # noqa: E402
from settle_lib import _config, groups  # noqa: E402

CAP = 8000
PLAN = [(g, size, seed) for g in groups() for size in (32, 64, 128) for seed in range(1, 5)]
PLAN += [(g, 256, seed) for g in ("hexagon.B1-S126", "hexagon.B134-S01345", "triangle-edge.B23-S013")
         for seed in range(1, 7)]

# lattice-lab's records at L = 512: (rule key, seed, period, transient)
LONG = [("hexagon.B1-S126", 29, 1260, 37), ("triangle-edge.B23-S013", 28, 1560, 54),
        ("hexagon.B134-S01345", 67, 3960, 37), ("triangle-edge.B23-S013", 12, 4620, 64),
        ("triangle-edge.B23-S013", 30, 4680, 49), ("hexagon.B134-S01345", 9, 27720, 36)]


def main() -> None:
    from latticelife.experiments.sweeps import SweepTask, sweep_point

    rows, began = [], time.time()
    for group, size, seed in PLAN:
        g = groups()[group]
        exact = sweep_point(SweepTask(_config(g["triangle_mode"]), g["rule"], g["lattice"], size, 0.5, seed, CAP))
        mine = run({"group": group, "rule": g["rule"], "lattice": g["lattice"], "triangle_mode": g["triangle_mode"],
                    "size": size, "seed": seed}, CAP)
        keys = ("period", "transient", "extinction_step", "stopped_at", "no_repeat_before")
        same = all(getattr(exact, k) == mine[k] for k in keys)
        rows.append({"group": group, "size": size, "seed": seed, "same": same,
                     **{k: getattr(exact, k) for k in keys}, "mine": {k: mine[k] for k in keys}})
        print(group, size, seed, "same" if same else "DIFFERENT", exact.period, exact.transient, flush=True)
    for group, seed, period, transient in LONG:
        g = groups()[group]
        mine = run({"group": group, "rule": g["rule"], "lattice": g["lattice"], "triangle_mode": g["triangle_mode"],
                    "size": 512, "seed": seed}, 64_000)
        same = (mine["period"], mine["transient"]) == (period, transient)
        rows.append({"group": group, "size": 512, "seed": seed, "same": same, "period": period, "transient": transient,
                     "no_repeat_before": None, "mine": {k: mine[k] for k in ("period", "transient", "seconds")}})
        print(group, 512, seed, "same" if same else "DIFFERENT", period, transient, mine["seconds"], flush=True)
    summary = {"soups": len(rows), "same": sum(r["same"] for r in rows),
               "periods_over_100": sum(1 for r in rows if (r["period"] or 0) > 100),
               "longest_period": max((r["period"] or 0) for r in rows),
               "unsettled": sum(1 for r in rows if r["no_repeat_before"] is not None),
               "seconds": round(time.time() - began)}
    Path(sys.argv[1]).write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
