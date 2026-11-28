"""
The loop on real data with known answers: Kepler's benchmark tables, asked as table questions.

    python scripts/realdata.py --out docs/realdata
    python scripts/realdata.py --data ../kepler-experimentation/benchmark/data --out docs/realdata

Kepler's benchmark (benchmark/datasets.py there) says where each table comes from and what is
known about it independently of the data. Kepler scores a single fit of each candidate; this
asks the whole loop: each table becomes a question whose experiment is the table (x and y as
Kepler's benchmark wrote them), with the default split (the largest quarter of the settings and
every fourth of the rest held out) and the laws of Kepler's library a known answer could be (the
growth laws, relaxation, logistic and shifted power). Rows at the same x are runs at one setting.

The scoring, written down before the first run: **right** when the loop finds the known law,
**wrong** when it finds another, **no answer** when it says inconclusive, fragile or none fits.
For the capacitor exponential decay and relaxation both count as right (Kepler's benchmark found
that the voltage levels off above zero). Michaelis and Menten's law is not in the library, so for
Puromycin any law found is wrong, and no answer is the honest outcome.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

from research_loop import cli
from research_loop.ledger import Ledger

KNOWN = {
    "planets": ("power",),
    "jupiter_regular": ("power",),
    "jupiter_irregular": ("power",),
    "capacitor": ("exponential", "relaxation"),
    "cooling": ("relaxation",),
    "puromycin_treated": (),
    "puromycin_untreated": (),
}
LAWS = [
    "constant",
    "logarithmic",
    "linear",
    "power",
    "exponential",
    "exponential_area",
    "relaxation",
    "logistic",
    "shifted_power",
]
QUESTION = """id = "{name}"
x = "x"
y = "y"
laws = {laws}

[experiment]
kind = "table"
table = "{table}"
"""


def ask(name: str, table: Path, lab: Path) -> dict:
    path = lab / "questions" / f"{name}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(QUESTION.format(name=name, laws=json.dumps(LAWS), table=table.resolve()))
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        status = cli.main(["ask", str(path), "--lab", str(lab / "lab")])
    summary = (
        json.loads(out.getvalue())
        if status == 0
        else {"verdict": "error", "law": None, "note": f"exit {status}"}
    )
    known = KNOWN[name]
    if summary["verdict"] == "found":
        score = "right" if summary["law"] in known else "wrong"
    else:
        score = "no answer"
    ledger = Ledger(lab / "lab" / "ledger.jsonl")
    question = [q for q in ledger.questions() if q["body"]["id"] == name][-1]
    spec = question["body"]["spec"]
    return {
        "name": name,
        "known": list(known) or ["michaelis_menten (not in the library)"],
        "verdict": summary["verdict"],
        "law": summary.get("law"),
        "note": summary.get("note"),
        "rounds": summary.get("rounds"),
        "score": score,
        "fit_at": spec["fit_at"],
        "heldout_pool": spec["heldout_pool"],
    }


def render(results: list[dict]) -> str:
    counts = {s: sum(r["score"] == s for r in results) for s in ("right", "wrong", "no answer")}
    lines = [
        "# The loop on Kepler's real tables",
        "",
        f"Right {counts['right']}, wrong {counts['wrong']}, no answer {counts['no answer']} "
        f"of {len(results)}. The scoring and the questions are in scripts/realdata.py, "
        "written before the first run.",
        "",
        "| Table | Known law | Verdict | Law found | Score | Note |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        note = (r["note"] or "").replace("|", "/")
        lines.append(
            f"| {r['name']} | {', '.join(r['known'])} | {r['verdict']} | {r['law'] or '-'} | "
            f"{r['score']} | {note} |"
        )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    here = Path(__file__).resolve().parents[1]
    parser.add_argument(
        "--data", type=Path, default=here.parent / "kepler-experimentation" / "benchmark" / "data"
    )
    parser.add_argument("--lab", type=Path, default=None, help="where the questions and ledger go")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    lab = args.lab or args.out.parent / "realdata-lab"
    results = [ask(name, args.data / f"{name}.csv", lab) for name in KNOWN]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(results, indent=1))
    args.out.with_suffix(".md").write_text(render(results))
    print(render(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
