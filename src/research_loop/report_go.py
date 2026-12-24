"""The report of `lab go`, rebuilt from the ledger alone: the answer, what the loop did and why, how
well y is known over the range, and what further testing would be worth. Beside it, the chart
(`chart_of`) and every run as a table (`table_of`) for whatever is to be tested next."""

from __future__ import annotations

import csv
import io
import math

from kepler import LAWS

from research_loop.go import AWAITING, FOUND, KNOWN, LAST, NONE, OPEN
from research_loop.ledger import Ledger
from research_loop.plot import chart
from research_loop.report import (
    CHECKING,
    _code,
    _constants,
    _experiment,
    _fmt,
    _own_laws_row,
    _short,
    entries_for,
)

MEANS = {
    FOUND: "One law is named, and it has passed every test below.",
    KNOWN: "Which law it is stays open, and makes no practical difference in this range.",
    OPEN: "The question is not settled; what it would take is under *What to test next*.",
    NONE: "What that pattern of misses suggests is under *What to test next*.",
}


def _rounds(entries: list[dict]) -> list[dict]:
    """Each round's plan, predictions, observations and verdict."""
    out = []
    for plan in (e for e in entries if e["kind"] == "plan"):
        n = plan["body"]["round"]
        mine = [e for e in entries if e["body"].get("round") == n and e is not plan]
        out.append({
            "plan": plan,
            "predictions": [e for e in mine if e["kind"] == "prediction"],
            "seen": next((e for e in mine if e["kind"] == "observations"), None),
            "verdict": next((e for e in mine if e["kind"] == "verdict"), None),
        })  # fmt: skip
    return out


def _batch(runs: dict) -> str:
    return ", ".join(f"{_fmt(float(x))} × {n}" for x, n in runs.items())


def _formula(name: str, entries: list[dict]) -> str:
    """A law's formula as the ledger has it (a stand-in curve is not in Kepler's library)."""
    for e in reversed(entries):
        if e["kind"] == "prediction" and e["body"]["law"] == name:
            return e["body"]["formula"]
    return LAWS[name].formula if name in LAWS else name


def _spend(going: dict) -> str:
    parts = [f"{going['runs']:,.0f} runs"] if going["runs"] is not None else []
    parts += [f"{going['minutes']:g} minutes"] if going["minutes"] is not None else []
    return " and ".join(parts)


def _settings(entries: list[dict]) -> list[dict]:
    """Every measured setting with its runs from every round of this question."""
    by_x: dict[float, dict] = {}
    for e in entries:
        if e["kind"] != "observations":
            continue
        for x, _, y in e["body"]["taken"]:
            one = by_x.setdefault(float(x), {"x": float(x), "values": [], "failed": 0})
            if y is None:
                one["failed"] += 1
            else:
                one["values"].append(float(y))
    return [by_x[x] for x in sorted(by_x)]


def _mean_and_error(values: list[float]) -> tuple[float, float]:
    mean = math.fsum(values) / len(values)
    if len(values) < 2:
        return mean, 0.0
    squares = math.fsum((v - mean) ** 2 for v in values)
    return mean, math.sqrt(squares / (len(values) - 1) / len(values))


def chart_of(ledger: Ledger, question_hash: str) -> str:
    """The report's chart as SVG, or "" when there is nothing to draw yet."""
    entries = entries_for(ledger, question_hash)
    question = entries[0]["body"]
    final = next((e["body"] for e in reversed(entries) if e["kind"] == "verdict"
                  and e["body"].get("final")), None)  # fmt: skip
    if final is None:
        return ""
    band = [{k: math.nan if b[k] is None else b[k] for k in ("x", "y", "low", "high")}
            for b in final.get("over_the_range") or []]  # fmt: skip
    law, misses = final.get("law"), final.get("misses")
    said = f"{law}, with its band" if law else "what the laws that stand allow"
    if misses:
        band = [{"x": x, "y": math.nan if y is None else y} for x, y in final["nearest"]]
        said = f"{misses['best']}, the nearest"
    last = {
        float(x) for e in entries if e["kind"] == "plan" and e["body"]["step"] == LAST
        for x in e["body"]["runs"]
    }  # fmt: skip
    log = final.get("space") == "log"
    points = []
    for one in _settings(entries):
        if one["failed"] or not one["values"]:
            continue
        if log:  # the value the fits use: the mean of the logs
            mean, se = _mean_and_error([math.log(v) for v in one["values"]])
            told = [math.exp(v) for v in (mean, mean - 2 * se, mean + 2 * se)]
        else:
            mean, se = _mean_and_error(one["values"])
            told = [mean, mean - 2 * se, mean + 2 * se]
        points.append({"x": one["x"], "y": told[0], "low": told[1], "high": told[2],
                       "last": one["x"] in last})  # fmt: skip
    spec = question["spec"]
    return chart(
        band, points, x=spec["x"], y=spec["y"], title=question["title"], said=said,
        log_x=min((p["x"] for p in points), default=0) > 0, log_y=log,
    )  # fmt: skip


def table_of(ledger: Ledger, question_hash: str) -> str:
    """Every run of the question as CSV, one row a run in the order they were made: the round and
    the step that asked for it, and what the leading law of that moment had predicted."""
    entries = entries_for(ledger, question_hash)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        ["x", "seed", "y", "round", "step", "leading_law", "predicted", "low", "high"]
    )  # fmt: skip
    plans = {e["body"]["round"]: e["body"] for e in entries if e["kind"] == "plan"}
    told = {}
    for e in entries:
        if e["kind"] == "prediction":
            b = e["body"]
            for x, *values in zip(b["x"], b["y"], b["low"], b["high"], strict=True):
                told[b["round"], b["law"], float(x)] = values
    for e in entries:
        if e["kind"] != "observations":
            continue
        n = e["body"]["round"]
        plan = plans.get(n, {})
        leader = plan.get("leader")
        for x, seed, y in e["body"]["taken"]:
            row = told.get((n, leader, float(x)), ["", "", ""])
            writer.writerow([
                f"{x:g}" if float(f"{x:g}") == x else repr(x), seed, "" if y is None else repr(y),
                n, plan.get("step", "first settings"), leader or "", *row,
            ])  # fmt: skip
    return out.getvalue()


def _answer(final: dict, entries: list[dict], spec: dict, going: dict) -> list[str]:
    law, lines = final.get("law"), []
    menu = going["menu"]
    where = f"{spec['x']} = {_fmt(menu[0])} to {_fmt(menu[-1])}"
    if law:
        fit = final["constants"]
        lines.append(f"- `y = {fit['formula']}` with {_constants(fit)}.")
    if final.get("width") is not None and not law:
        lines.append(
            f"- Over {where}, y is known to {final['width']:.1%} whichever of the laws and curves "
            f"that still stand is right ({len(final['standing'])} of them; the bands hold over "
            "the whole range at once, 95%)."
        )
    apart = final.get("set_apart")
    if apart:
        lines.append(
            f"- **{spec['x']} = {_fmt(apart['x'])} is left out of all of this.** Measured "
            f"{apart['runs']} times it gave {_fmt(apart['y'])}, where the rest says "
            f"{_fmt(apart['law_says'])} ({apart['off']:+.0%}). It is worth asking why."
        )
    beyond = final.get("beyond_the_range") or []
    if law and beyond:
        first = beyond[0]
        lines.append(
            f"- Nothing was measured beyond {_fmt(menu[-1])}. If {law} goes on, y at "
            f"{_fmt(first['x'])} is {_fmt(first['y'])} ({_fmt(first['low'])} to "
            f"{_fmt(first['high'])})."
        )
    return [*lines, ""] if lines else []


def _next(final: dict, spec: dict) -> list[str]:
    """What further testing would be worth, with its price."""
    told = []
    for n in final.get("next") or []:
        if n.get("beyond"):
            far = "; ".join(
                f"at {spec['x']} = {_fmt(b['x'])} they say {_fmt(b['low'])} to {_fmt(b['high'])}"
                for b in n["beyond"]
            )
            told.append(f"- **Further out**, where the laws that stand part company: {far}.")
        elif n["arrives"]:
            told.append(
                f"- **To {n['what']}**: about {n['runs']:,} more runs, at {spec['x']} = "
                f"{_batch(n['at'])}."
            )
        else:
            told.append(
                f"- To {n['what']}: more than can be planned for in this range (over "
                f"{n['runs']:,} runs)."
            )
    misses = final.get("misses")
    if misses:
        worst = ", ".join(_fmt(x) for x in misses["worst"]) or "no one setting in particular"
        told.append(f"- **Where {misses['best']} misses most**: {spec['x']} = {worst}.")
    unchecked = final.get("unchecked") or {}
    if unchecked and final["verdict"] != NONE:
        told.append(
            f"- **To check the range**, which any answer needs: {spec['x']} = {_batch(unchecked)}."
        )
    if not told:
        return []
    return [
        "## What to test next", "", *told, "",
        "`lab go` on the same question goes on from here: it takes over every run already made, "
        "and `--runs` or `--minutes` says how much more it may spend. The numbers are "
        "expectations, for the case that the leading law is right.", "",
    ]  # fmt: skip


def _asked_next(ledger: Ledger, question_hash: str) -> list[str]:
    """The questions this one's answer raised, and how they came out."""
    rows = []
    for q in ledger.questions():
        follows = q["body"].get("follows") or {}
        if follows.get("question") != question_hash:
            continue
        last = [v["body"] for v in ledger.of("verdict") if v["body"].get("question") == q["hash"]]
        came = "no verdict yet"
        if last:
            came = last[-1]["verdict"] + (f": {last[-1]['law']}" if last[-1].get("law") else "")
            came += f". {last[-1]['note'][0].upper()}{last[-1]['note'][1:]}"
        name = q["body"]["id"]
        rows.append(f"| [{name}]({name}-{q['seq']}.md) | {follows['why']} | {came} |")
    if not rows:
        return []
    return ["## What it asked next", "", "| Question | Because | It came out |",
            "| --- | --- | --- |", *rows, ""]  # fmt: skip


def _what_it_did(rounds: list[dict], entries: list[dict], spec: dict, going: dict) -> list[str]:
    lines = ["## What it did", ""]
    carried = going.get("carried") or {}
    if carried:
        lines += [
            f"Taken over from earlier questions about the same experiment: "
            f"{sum(carried.values()):,} runs at {len(carried)} settings.",
            "",
        ]
    lines += [
        f"| Round | Step | Why | {spec['x']} × runs | Afterwards |",
        "| --- | --- | --- | --- | --- |",
    ]
    first = next((e for e in entries if e["kind"] == "observations"
                  and e["body"]["round"] == 0), None)  # fmt: skip
    if first:
        runs = {repr(r["x"]): r["n"] + r["failed"] for r in first["body"]["rows"]}
        lines.append(f"| 0 | first settings | to have something to fit | {_batch(runs)} | |")
    for r in rounds:
        plan, verdict = r["plan"]["body"], (r["verdict"] or {}).get("body")
        after = "waiting for the measurements"
        if verdict is not None:
            after = _afterwards(verdict)
        elif r["seen"] is not None:
            after = "not judged yet"
        lines.append(
            f"| {plan['round']} | {plan['step']} | {plan['why']} | {_batch(plan['runs'])} | "
            f"{after} |"
        )
    return [*lines, ""]


def _afterwards(verdict: dict) -> str:
    if not verdict.get("standing"):
        return "nothing stands"
    names = verdict["standing"]
    many = f"{len(names)} laws and curves stand" if len(names) > 1 else "one law stands"
    return f"{many}, {verdict['leader']} leads; y known to {verdict['width']:.1%}"


def _over_the_range(final: dict, spec: dict) -> list[str]:
    rows = final.get("over_the_range") or []
    if not rows:
        return []
    lines = [
        "## y over the range", "",
        f"| {spec['x']} | {spec['y']} | 95% band | Runs there |", "| --- | --- | --- | --- |",
    ]  # fmt: skip
    for b in rows:
        lines.append(
            f"| {_fmt(b['x'])} | {_fmt(b['y'], 4)} | {_fmt(b['low'], 4)} to {_fmt(b['high'], 4)} | "
            f"{b['runs'] or 'none'} |"
        )
    whose = (
        f"The band is {final['law']}'s own" if final.get("law") else
        "The band takes in the band of every law and curve that still stands"
    )  # fmt: skip
    return [*lines, "", f"{whose}, and holds at every {spec['x']} at once.", ""]


def _laws(final: dict, entries: list[dict], spec: dict) -> list[str]:
    ranking = final.get("ranking") or []
    if not ranking:
        return []
    standing = set(final.get("standing") or [])
    shown = [r for r in ranking if r["law"] in standing or r["law"] in spec["laws"]]
    shown += [r for r in ranking[:3] if r not in shown]
    shown.sort(key=lambda r: r["behind"])
    tests = {t["law"]: t for t in final.get("tests") or []}
    lines = [
        "## The laws and curves", "",
        "| Law | y = | Behind the best (BIC) | Fits everything measured (p) | Its last predictions "
        "(p) | |", "| --- | --- | --- | --- | --- | --- |",
    ]  # fmt: skip
    for r in shown:
        test = tests.get(r["law"])
        mark = "**leads**" if r["law"] == final.get("leader") else (
            "stands" if r["law"] in standing else "")  # fmt: skip
        own = " (on the question's list)" if r["law"] in spec["laws"] else ""
        lines.append(
            f"| {r['law']}{own} | `{_formula(r['law'], entries)}` | {_fmt(float(r['behind']))} | "
            f"{_fmt(r['fits_all'], 2)} | {_fmt(test['p'], 2) if test else '-'} | {mark} |"
        )
    others = len(ranking) - len(shown)
    if others:
        lines.append(f"\n{others} more curves were fitted and are further behind.")
    return [
        *lines, "",
        "A law stands when it fits everything measured (p of 0.01 or more, against the runs' own "
        "scatter) and is within 10 BIC points of the best that does.", "",
    ]  # fmt: skip


def _round(r: dict, spec: dict, entries: list[dict]) -> list[str]:
    plan, seen, verdict = r["plan"]["body"], r["seen"], r["verdict"]
    lines = [f"### Round {plan['round']}: {plan['step']}", ""]
    leader = plan.get("leader")
    told = next((p["body"] for p in r["predictions"] if p["body"]["law"] == leader), None)
    rows = {row["x"]: row for row in seen["body"]["rows"]} if seen else {}
    if told:
        lines += [
            f"What {leader}, the leading law, predicted (entries "
            f"{r['predictions'][0]['seq']} to {r['predictions'][-1]['seq']} hold every law's "
            "predictions):", "",
            f"| {spec['x']} | Predicted | 95% band | Measured, these runs alone | Runs |",
            "| --- | --- | --- | --- | --- |",
        ]  # fmt: skip
        for i, x in enumerate(told["x"]):
            row = rows.get(x, {})
            log = plan.get("space") == "log" and row.get("log_mean") is not None
            y = math.exp(row["log_mean"]) if log else row.get("y")
            lines.append(
                f"| {_fmt(x)} | {_fmt(told['y'][i])} | {_fmt(told['low'][i])} to "
                f"{_fmt(told['high'][i])} | {_fmt(y)} | {row.get('n', '-')} |"
            )
        lines.append("")
    tests = (verdict or {"body": {}})["body"].get("tests") or []
    if tests:
        out = [t["law"] for t in tests if t["status"] == "rejected"]
        kept = [f"{t['law']} ({_fmt(t['p'], 2)})" for t in tests if t["status"] == "consistent"]
        lines += [
            f"Predictions that agreed with the new runs (p): {', '.join(kept) or 'none'}. "
            f"Rejected: {', '.join(out) or 'none'}.", "",
        ]  # fmt: skip
    if seen and seen["body"].get("notes"):
        lines += [f"Runs that failed: {'; '.join(seen['body']['notes'])}.", ""]
    return lines


def _follows_row(ledger: Ledger, question: dict) -> list[str]:
    follows = question["body"].get("follows")
    if not follows:
        return []
    before = ledger.get(follows["question"])
    name = f"{before['body']['id']}-{before['seq']}"
    return [f"| Follows | [{before['body']['id']}]({name}.md): {follows['why']} |"]


def render_go(ledger: Ledger, question_hash: str, chart_file: str | None = None) -> str:
    entries = entries_for(ledger, question_hash)
    question, spec = entries[0], entries[0]["body"]["spec"]
    going, rounds = question["body"]["going"], _rounds(entries)
    final = next((e["body"] for e in reversed(entries) if e["kind"] == "verdict"
                  and e["body"].get("final")), None)  # fmt: skip
    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += [f"**No verdict yet** ({AWAITING} measurements, or stopped part-way).", ""]
    else:
        lines += [
            f"**Verdict: {final['verdict']}**" + (f": {final['law']}" if final.get("law") else ""),
            "", f"{final['note'][0].upper()}{final['note'][1:]}. {MEANS[final['verdict']]}", "",
        ]  # fmt: skip
        lines += _answer(final, entries, spec, going)
        if chart_file:
            lines += [f"![What was measured, and what is said of y over the range]({chart_file})",
                      ""]  # fmt: skip
        lines += _asked_next(ledger, question_hash) + _next(final, spec)
    menu = going["menu"]
    lines += [
        "| | |", "| --- | --- |",
        f"| Question | `{question['body']['id']}`, ledger entry {question['seq']} "
        f"{_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        *_follows_row(ledger, question),
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} at first |",
        f"| Could choose from | {len(menu)} settings, {_fmt(menu[0])} to {_fmt(menu[-1])} |",
        f"| Could spend | {_spend(going)} |",
        f"| Wanted | a law, or y to {going['tolerance']:.0%} everywhere in the range |",
        f"| Laws on the question's list | {', '.join(spec['laws'])} |",
        *_own_laws_row(spec),
        f"| Code | {_code(question['body'].get('provenance') or {})} |",
        f"| Records | `{question['body'].get('records_file') or '-'}` |",
    ]  # fmt: skip
    if final is not None:
        took = f", {final['seconds']:.3g} s of the experiment" if final.get("seconds") else ""
        lines.append(f"| Spent | {_fmt(final['runs'])} runs{took} in {len(rounds)} rounds |")
    lines += ["", *_what_it_did(rounds, entries, spec, going)]
    if final is not None:
        lines += _over_the_range(final, spec) + _laws(final, entries, spec)
    if rounds:
        lines += ["## The rounds", ""]
        for r in rounds:
            lines += _round(r, spec, entries)
    lines += CHECKING
    return "\n".join(lines)
