"""Is complete.Lean's soup LatticeLife's soup, generation by generation?

    python check_lean.py OUT.json

For every rule of the question, soups at sizes 64 and 256 (2,000 generations), and the three
rules completed at L = 1024 on two of their unsettled seeds each (600 generations): LatticeLife's
own session and Lean are started from the same seeded session and stepped side by side, and the
grids compared cell for cell after every generation.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from complete import Lean, _config  # noqa: E402
from settle_lib import groups  # noqa: E402


def compare(group: str, size: int, seed: int, generations: int) -> dict:
    from latticelife.core.rules import Rule
    from latticelife.experiments.sweeps import single_species_session

    g = groups()[group]
    session = single_species_session(_config(g["triangle_mode"]), Rule.from_bs_string(g["rule"]), g["lattice"],
                                     size, 0.5, seed)
    lean = Lean(session)
    first_difference = None
    t_ref = t_lean = 0.0
    for generation in range(1, generations + 1):
        t = time.perf_counter()
        session.step()
        t_ref += time.perf_counter() - t
        t = time.perf_counter()
        lean.step()
        t_lean += time.perf_counter() - t
        if not np.array_equal(session.grid.occupancy != 0, lean.occupancy != 0):
            first_difference = generation
            break
    return {"group": group, "size": size, "seed": seed, "generations": generations, "same": first_difference is None,
            "first_difference": first_difference, "alive_at_end": int(np.count_nonzero(lean.occupancy)),
            "ms_latticelife": round(1000 * t_ref / generation, 2), "ms_lean": round(1000 * t_lean / generation, 2)}


def main() -> None:
    jobs = json.loads((HERE / "jobs.json").read_text())
    plan = [(group, size, seed, 2000) for group in groups() for size, seed in ((64, 7), (256, 8))]
    for group in ("hexagon.B1-S126", "hexagon.B134-S01345", "triangle-edge.B23-S013"):
        seeds = [j["seed"] for j in jobs if j["group"] == group][:2]
        plan += [(group, 1024, seed, 600) for seed in seeds]
    rows = []
    for item in plan:
        rows.append(compare(*item))
        r = rows[-1]
        print(r["group"], r["size"], r["seed"], "same" if r["same"] else f"DIFFERENT at {r['first_difference']}",
              r["ms_latticelife"], r["ms_lean"], flush=True)
    summary = {"soups": len(rows), "same": sum(r["same"] for r in rows),
               "generations_compared": sum(r["generations"] for r in rows)}
    Path(sys.argv[1]).write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
