"""
What the new default costs on thin data: pooled against varying scatter, on the same draws.

    python scripts/scatter_default.py --out docs/scatter-default

Why. Self-check run 4, the first with a variance that follows the mean as the default, passed,
but on thin data (4 runs per setting, spread 0.6) it named a wrong law once in 20 for a straight
line where run 3 had named none (docs/selfcheck-history.md). Twenty questions cannot say whether
that is the default or the draw. This puts the self-check's six laws through the loop on the
development streams of the decision-rule study (salts 7 to 12, 240 questions a law, never the
self-check's own stream), each question once with `scatter = "pooled"` and once with
`scatter = "varying"` on the same draws.

A measurement, with no marks: the default was decided before it was made. The self-check's data
scatter alike at every setting on the log scale, so this is the case where pooling is right and
varying has only something to lose.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decision_rule import REGIMES, run  # noqa: E402

from research_loop.selfcheck import TRUE_LAWS  # noqa: E402

MODES = ("pooled", "varying")
KEYS = ("correct", "wrong", "fragile", "inconclusive", "none_fits")


def render(result: dict) -> str:
    lines = ["# Pooled against varying scatter, on development streams", ""]
    for regime, laws in result["regimes"].items():
        repeats, spread = REGIMES[regime]
        lines += [
            f"## {regime.capitalize()} data: {repeats} runs per setting, spread {spread}",
            "",
            "Each cell: pooled / varying, of 240 questions.",
            "",
            "| True law | Right | Wrong | Fragile | Inconclusive | None fits | Wrong laws named |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        totals = {mode: dict.fromkeys(KEYS, 0) for mode in MODES}
        for law, by_mode in laws.items():
            cells = [f"{by_mode['pooled'][k]} / {by_mode['varying'][k]}" for k in KEYS]
            named = "; ".join(
                f"{mode}: " + ", ".join(f"{k} x{v}" for k, v in by_mode[mode]["wrong_laws"].items())
                for mode in MODES
                if by_mode[mode]["wrong_laws"]
            )
            lines.append(f"| {law} | " + " | ".join(cells) + f" | {named} |")
            for mode in MODES:
                for k in KEYS:
                    totals[mode][k] += by_mode[mode][k]
        cells = [f"{totals['pooled'][k]} / {totals['varying'][k]}" for k in KEYS]
        lines += ["| all six | " + " | ".join(cells) + " | |", ""]
    lines += [f"{result['seconds']:.0f} s.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--regimes", default="thin", help="comma-separated: normal, thin, single")
    args = parser.parse_args(argv)
    began = time.time()
    regimes = {}
    for regime in args.regimes.split(","):
        repeats, spread = REGIMES[regime]
        regimes[regime] = {}
        for law in TRUE_LAWS:
            regimes[regime][law] = {
                mode: run({"scatter": mode}, law, repeats, spread) for mode in MODES
            }
            row = regimes[regime][law]
            print(
                f"{regime} {law}: wrong pooled {row['pooled']['wrong']} varying "
                f"{row['varying']['wrong']}; right {row['pooled']['correct']} "
                f"{row['varying']['correct']}",
                file=sys.stderr,
                flush=True,
            )
    result = {"regimes": regimes, "seconds": time.time() - began}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    args.out.with_suffix(".md").write_text(render(result))
    print(render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
