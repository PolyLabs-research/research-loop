"""
A look at the loop on several groups, before its self-check has marks.

    python scripts/group_selfcheck_look.py --out docs/group-selfcheck-look

The self-check's six laws, each followed by three groups with an `a` of their own and every
other constant shared (research_loop.selfcheck.run_law_groups), on development streams (salts
7 and 8, 20 questions a law each: 40 a law), never the self-check's own stream. Three ways:
the groups pooled on normal data (20 runs per setting, spread 0.35), each group on its own on
the same data, and the groups pooled on thin data (4 runs, spread 0.6).

A look: nothing is judged. The marks in thresholds.toml [selfcheck.groups] are written after
it and before `lab selfcheck --groups` is run on the self-check's own stream.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from research_loop.selfcheck import SHARING, TRUE_LAWS, run_law_groups

WAYS = {
    "pooled": {"repeats": 20, "spread": 0.35, "pool": True},
    "each": {"repeats": 20, "spread": 0.35, "pool": False},
    "thin": {"repeats": 4, "spread": 0.6, "pool": True},
}
TITLES = {
    "pooled": "Normal data, the groups pooled",
    "each": "Normal data, each group on its own",
    "thin": "Thin data, the groups pooled",
}
KEYS = ("correct", "wrong", "fragile", "inconclusive", "none_fits")


def render(result: dict) -> str:
    lines = [
        "# The loop on several groups: a look on development streams",
        "",
        f"Salts {result['salts']}, {result['per_salt']} questions a law each. Nothing here is "
        "judged.",
    ]
    for way, title in TITLES.items():
        lines += [
            "",
            f"## {title}",
            "",
            "| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws | "
            "Constants: right / undecided / hidden / false |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        total = dict.fromkeys(KEYS, 0)
        told_all = dict.fromkeys(SHARING, 0)
        for law, row in result["ways"][way].items():
            wrong = ", ".join(f"{k} x{v}" for k, v in row["wrong_laws"].items())
            told = " / ".join(str(row["sharing"][k]) for k in SHARING)
            lines.append(
                f"| {law} | " + " | ".join(str(row[k]) for k in KEYS) + f" | {wrong} | {told} |"
            )
            for k in KEYS:
                total[k] += row[k]
            for k in SHARING:
                told_all[k] += row["sharing"][k]
        told = " / ".join(str(told_all[k]) for k in SHARING)
        lines.append("| all six | " + " | ".join(str(total[k]) for k in KEYS) + f" | | {told} |")
    lines += ["", f"{result['seconds']:.0f} s.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--salts", default="7,8")
    parser.add_argument("--per-salt", type=int, default=20)
    args = parser.parse_args(argv)
    salts = [int(v) for v in args.salts.split(",")]
    began = time.time()
    ways: dict = {way: {} for way in WAYS}
    for law in TRUE_LAWS:
        for way, setting in WAYS.items():
            total = None
            for salt in salts:
                part = run_law_groups(
                    law, args.per_salt, setting["repeats"], setting["spread"], salt, setting["pool"]
                )
                if total is None:
                    total = part
                    continue
                for k in KEYS:
                    total[k] += part[k]
                for k in SHARING:
                    total["sharing"][k] += part["sharing"][k]
                for k, v in part["wrong_laws"].items():
                    total["wrong_laws"][k] = total["wrong_laws"].get(k, 0) + v
            ways[way][law] = total
            print(
                f"{law} {way}: correct {total['correct']} wrong {total['wrong']} of "
                f"{args.per_salt * len(salts)}",
                file=sys.stderr,
                flush=True,
            )
    result = {
        "salts": salts,
        "per_salt": args.per_salt,
        "ways": ways,
        "seconds": time.time() - began,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    args.out.with_suffix(".md").write_text(render(result))
    print(render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
