"""What is true, to hold the answers of `lab go` against: fresh soups at fifteen sizes, run after
both questions were closed. Writes key.json.

    python key.py [seconds of computing allowed for each rule, 600 by default]
"""

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "settling-times-large"))
from settle_lib import simulate  # noqa: E402

SIZES = (8, 10, 13, 18, 24, 32, 45, 64, 90, 128, 180, 256, 320, 400, 512)
RULES = {"triangle": "triangle-edge.B123-S012", "square": "square.B3567-S248"}
FIRST = 1_000_000  # its seeds: no run of lab go's reaches them
WANTED = 0.015  # the standard error to stop at, as a share of the mean


def main() -> None:
    allowed = float(sys.argv[1]) if len(sys.argv) > 1 else 600.0
    key = {}
    for name, rule in RULES.items():
        began, rows = time.process_time(), {}
        for size in SIZES:
            seen, made = [], 0
            while made < 4000:
                told = [simulate(rule, size, FIRST + made + i) for i in range(20)]
                made += len(told)
                seen += [t for t in told if t is not None]
                mean, error = np.mean(seen), np.std(seen, ddof=1) / math.sqrt(len(seen))
                spent = time.process_time() - began
                if error <= WANTED * mean or (error <= 0.03 * mean and spent > allowed):
                    break
            rows[size] = {
                "mean": float(mean), "error": float(error), "soups": made,
                "unsettled": made - len(seen),
            }  # fmt: skip
            print(
                f"{name} {size}: {mean:.1f} +- {error:.1f}, {made} soups, {spent:.0f} s", flush=True
            )
        key[name] = rows
    (HERE / "key.json").write_text(json.dumps(key, indent=1) + "\n")


if __name__ == "__main__":
    main()
