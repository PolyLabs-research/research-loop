"""Build settling.csv from lattice-lab's registered study of settling times on every lattice.

    python examples/settling-times/build_table.py ~/Documents/dev/lattice-lab

The source is lattice-lab's `examples/settling-universality` (registered and pushed there in
48176fd, 2026-10-17, before any run at its test sizes): eight rules, two drawn at random on each
of four lattices, each run from random soups on L x L tori; 40 seeds at L = 8 to 64
(`fit-records.jsonl`) and 100 seeds at L = 128, 256 and 512 (`records.jsonl`). A run's settling
time is the generation at which its final cycle begins, or at which the grid empties
(latticelife's `settling_time`). A seed that did not settle within its cap was run again there
with a longer one; its settled record is the one kept. Nothing is left out.

One row per run: L, the settling time, and the rule as a group name the loop accepts
(`<lattice>.<rule>`, with "/" and "," replaced). sources.json records each source file's
sha256 and the group names.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("fit-records.jsonl", "records.jsonl")


def settling_time(record: dict) -> int | None:
    """latticelife.experiments.observables.settling_time, for rules that do not birth on 0."""
    if record.get("transient") is not None:
        return int(record["transient"])
    if record.get("extinction_step") is not None:
        return int(record["extinction_step"])
    return None


def group_name(record: dict) -> str:
    lattice = record["shape"]
    if record.get("triangle_mode"):
        lattice += "-" + str(record["triangle_mode"]).replace("+", "-")
    return lattice + "." + record["rule"].replace("/", "-").replace(",", ".")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    source = Path(argv[0]).expanduser() / "examples" / "settling-universality"
    runs: dict[tuple[str, int, int], int | None] = {}
    rules: dict[str, dict] = {}
    digests = {}
    for name in FILES:
        text = (source / name).read_bytes()
        digests[name] = hashlib.sha256(text).hexdigest()
        for line in text.decode().splitlines():
            record = json.loads(line)
            group = group_name(record)
            rules[group] = {
                "rule": record["rule"],
                "lattice": record["shape"],
                "triangle_mode": record.get("triangle_mode"),
            }
            key = (group, int(record["grid"]), int(record["seed"]))
            time = settling_time(record)
            if time is not None and runs.get(key) not in (None, time):
                raise SystemExit(f"{key} settled at two different times")
            runs[key] = time if time is not None else runs.get(key)
    with (HERE / "settling.csv").open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["L", "settling_time", "rule", "seed"])
        for (group, grid, seed), time in sorted(runs.items()):
            out.writerow([grid, "" if time is None else time, group, seed])
    (HERE / "sources.json").write_text(
        json.dumps(
            {
                "source": "lattice-lab examples/settling-universality",
                "sha256": digests,
                "runs": len(runs),
                "unsettled": sum(t is None for t in runs.values()),
                "groups": rules,
            },
            indent=1,
        )
        + "\n"
    )
    print(
        f"{len(runs)} runs of {len(rules)} rules; {sum(t is None for t in runs.values())} unsettled"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
