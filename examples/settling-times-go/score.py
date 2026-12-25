"""How far each answer of `lab go` in lab/ledger.jsonl is from the soups of key.json, size by size.
Writes scores.json.

    python examples/settling-times-go/score.py
"""

import json
from pathlib import Path

import sympy

HERE = Path(__file__).resolve().parent


def main() -> None:
    key = json.loads((HERE / "key.json").read_text())
    entries = [json.loads(line) for line in (HERE / "lab" / "ledger.jsonl").open()]
    asked = {e["hash"]: e["body"]["id"] for e in entries if e["kind"] == "question"}
    out = []
    for e in entries:
        body = e["body"]
        if e["kind"] != "verdict" or not body.get("final"):
            continue
        rule = asked[body["question"]].removeprefix("settle-").removesuffix(".go")
        told = next(c for c in body["laws"] if c["law"] == body["leader"])
        law = sympy.sympify(
            told["formula"], locals={k: sympy.Symbol(k) for k in ("x", *told["params"])}
        )
        says = sympy.lambdify("x", law.subs(told["params"]), "math")
        rows = []
        for size, truth in key[rule].items():
            y = float(says(float(size)))
            rows.append({
                "L": int(size), "says": y, "mean": truth["mean"], "error": truth["error"],
                "off": y / truth["mean"] - 1, "in_errors": (y - truth["mean"]) / truth["error"],
            })  # fmt: skip
        out.append({
            "rule": rule, "entry": e["seq"], "verdict": body["verdict"], "leader": told["law"],
            "soups": body["runs"], "minutes": round(body["seconds"] / 60, 2),
            "most_off": max(rows, key=lambda r: abs(r["off"])), "at": rows,
        })  # fmt: skip
    (HERE / "scores.json").write_text(json.dumps(out, indent=1) + "\n")
    for a in out:
        print(
            f"\n{a['rule']}, entry {a['entry']}: {a['verdict']}, {a['leader']}, {a['soups']} soups"
        )
        print("| L | it says | truth (standard error) | off by |\n| --- | --- | --- | --- |")
        for r in a["at"]:
            truth = f"{r['mean']:.1f} ({r['error']:.1f})"
            print(f"| {r['L']} | {r['says']:.1f} | {truth} | {r['off']:+.1%} |")


if __name__ == "__main__":
    main()
