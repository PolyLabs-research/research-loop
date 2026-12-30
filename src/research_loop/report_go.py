"""The report of `lab go`, rebuilt from the ledger alone: the answer and what goes with it, what
further testing would be worth, what the loop did and why, and what was measured. Beside it, the
chart (`chart_of`) and every run as a table (`table_of`) for whatever is to be tested next."""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Sequence
from pathlib import Path

from kepler import LAWS

from research_loop import course
from research_loop.analysis import unsaid
from research_loop.answer import (
    HARDLY,
    count,
    how_well,
    listed,
    money,
    not_judged,
    number,
    only_just,
    share,
    to,
    took,
)
from research_loop.curves import JOINED, in_words
from research_loop.expect import figures_apart
from research_loop.go import AWAITING, FOUND, KNOWN, NONE, OPEN
from research_loop.ledger import Ledger, LedgerError
from research_loop.plot import chart
from research_loop.question import tidy
from research_loop.report import (
    CHECKING,
    _band,
    _code,
    _constants,
    _experiment,
    _fmt,
    _notes,
    _own_laws_row,
    _short,
    entries_for,
)
from research_loop.taken import runs_in
from research_loop.writeup import expectations

MEANS = {
    FOUND: "One law is named. It has earned that on the runs below; it is not proved.",
    KNOWN: "No law is named, and none is needed to say what y is in this range.",
    OPEN: "The question is not settled.",
    NONE: "What the misses suggest asking is below.",
}


def _means(final: dict) -> str:
    if final["verdict"] == KNOWN and final.get("jumps"):
        return "No law is named, and none is needed to say what y is in the rest of this range."
    if not final.get("lines"):
        return MEANS[final["verdict"]]
    return course.means(final) + (f" {MEANS[NONE]}" if final["verdict"] == NONE else "")


def _called(law: str) -> str:
    """A law by its name; what is no law by what it is."""
    return "the straight lines" if law == JOINED else law


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _final(entries: list[dict]) -> dict | None:
    return next((e["body"] for e in reversed(entries) if e["kind"] == "verdict"
                 and e["body"].get("final")), None)  # fmt: skip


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


def _batch(runs: dict, most: int | None = None) -> str:
    """Runs at each setting, in the order of the settings: "8 × 20, 12 × 10". `most`: how many of
    them are told."""
    told = sorted((float(x), n) for x, n in runs.items())
    more = len(told) - (most or len(told))
    return ", ".join(f"{number(x)} × {n:,}" for x, n in told[:most]) + (
        f" and {more:,} more (the ledger has them all)" * (more > 0))  # fmt: skip


def _money(spec: dict) -> str | None:
    """What the runs of a question are paid in, if they are."""
    return spec["experiment"].get("cost")


def _spend(given: dict, unit: str | None = None) -> str:
    if given["runs"] == 0:
        return "nothing: a finished table has the rows it has"
    parts = [count(int(given["runs"]))] if given["runs"] is not None else []
    parts += [f"{given['minutes']:g} minutes"] if given["minutes"] is not None else []
    parts += [money(given["spend"], unit)] if given.get("spend") is not None else []
    return " and ".join(parts)


def _given(ledger: Ledger, question: dict) -> dict:
    """What the question may spend and wants, as last written down."""
    out = dict(question["body"]["going"])
    for e in ledger.of("run_resumed"):
        if e["body"].get("question") == question["hash"] and e["body"].get("going"):
            now = e["body"]["going"]
            out |= {k: now[k] for k in ("runs", "minutes", "spend", "tolerance") if k in now}
    return out


# ---- the chart and the table ---------------------------------------------------------------------


def chart_of(
    ledger: Ledger, question_hash: str, lab: Path | None = None, fresh: Sequence[dict] = ()
) -> str:  # fmt: skip
    """The report's chart as SVG, or "" when there is nothing to draw yet. `fresh`: points of runs
    that were made afterwards, to try the answer."""
    entries = entries_for(ledger, question_hash)
    question, final = entries[0]["body"], _final(entries)
    if final is None or not final.get("measured"):
        return ""
    log, lines = final.get("space") == "log", final.get("lines") or {}
    if lines:
        band = [{k: b[k] for k in ("x", "y", "low", "high")} for b in final["over_the_range"]]
        said = f"straight lines ({course.no_law_fits(final)}), and what the runs leave open"
    elif final.get("nearest"):
        name = (final.get("constants") or {}).get("law") or "the nearest law"
        band = [{"x": x, "y": math.nan if y is None else y} for x, y in final["nearest"]]
        said = f"{name}, the nearest"
    else:
        band = [{k: math.nan if b[k] is None else b[k] for k in ("x", "y", "low", "high")}
                for b in final.get("over_the_range") or []]  # fmt: skip
        own = final.get("law") in question["spec"]["laws"]
        said = f"{final['law']}, with its band" if own else (
            f"{final['leader']}, with the band of all that stand")  # fmt: skip
        if final.get("exact"):
            band = [{"x": b["x"], "y": b["y"]} for b in band]
            said = f"{final['leader']}"
    last = {x for t in final.get("last_tests") or [] for x in t["at"]}
    points = []
    for m in final["measured"]:
        by = math.exp(2 * m["se"] / m["y"]) if log and m["y"] else None
        low, high = (
            (m["y"] / by, m["y"] * by) if by else (m["y"] - 2 * m["se"], m["y"] + 2 * m["se"])
        )
        points.append({"x": m["x"], "y": m["y"], "low": low, "high": high, "last": m["x"] in last})
    spec = question["spec"]
    failed = (final.get("failures") or {}).get("left_out") or []
    apart = final.get("set_apart")
    try:
        return chart(
            band, [*points, *fresh], x=spec["x"], y=spec["y"],
            more=", typical value" if log else "", title=question["title"], said=said,
            log_x=lines.get("powers", min(p["x"] for p in points) > 0), log_y=log,
            failed=failed, apart=apart and {k: apart[k] for k in ("x", "y")},
            open=[*((b["from"], b["to"]) for b in lines.get("breaks") or [] if b["open"]),
                  *map(tuple, final.get("jumps") or [])],
        )  # fmt: skip
    except (OverflowError, ValueError, ZeroDivisionError):
        return ""  # values that no axis can hold do not cost the report


def table_of(ledger: Ledger, question_hash: str, lab: Path | None = None) -> str:
    """Every run that the answer rests on as CSV, in the order they were made: which question made
    it, the round and the step that asked for it, and what the leading law of that moment had
    predicted. The runs that were taken over come first."""
    entries = entries_for(ledger, question_hash)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["x", "seed", "y", "question", "round", "step", "leading_law", "predicted",
                     "low", "high"])  # fmt: skip
    question, written = entries[0]["body"], set()
    used = {tidy(x) for x in question["going"].get("carried") or {}}
    now = {(tidy(x), seed): y for x, seed, y in question["going"].get("corrected") or []}
    gone = {(tidy(x), seed) for x, seed in question["going"].get("gone") or []}
    for digest in question["going"]["takes_over"]:
        entry = ledger.get(digest)
        name = ledger.get(entry["body"]["question"])["body"]["id"]
        try:
            for x, seed, y in runs_in(ledger, entry, lab):
                if x in used and (x, seed) not in gone and (x, seed) not in written:
                    written.add((x, seed))  # two questions may have made the same run
                    y = now.get((x, seed), y)
                    told = "" if y is None else repr(y)
                    writer.writerow([number(x), seed, told, name, entry["body"]["round"],
                                     "taken over", "", "", "", ""])  # fmt: skip
        except (LedgerError, OSError):
            continue  # its records are gone: the report says how many runs there were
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
        leader = JOINED if plan.get("law") == JOINED else plan.get("leader")
        for x, seed, y in e["body"]["taken"]:
            row = told.get((n, leader, float(x)), ["", "", ""])
            writer.writerow([
                number(x), seed, "" if y is None else repr(y), question["id"], n,
                plan.get("step", "first settings"), leader or "", *row,
            ])  # fmt: skip
    return out.getvalue()


def runs_table(ledger: Ledger, entry: dict, lab: Path) -> str:
    """Every run that a question of another command made, as CSV."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["x", "seed", "y", "question", "round"])
    for e in entries_for(ledger, entry["hash"]):
        if e["kind"] == "observations":
            for x, seed, y in runs_in(ledger, e, lab):
                told = "" if y is None else repr(y)
                writer.writerow(
                    [number(x), seed, told, entry["body"]["id"], e["body"].get("round")]
                )
    return out.getvalue()


# ---- the parts of the report ---------------------------------------------------------------------


def _answer(final: dict) -> list[str]:
    lines = []
    fit = final.get("constants")
    if fit and (final.get("law") or final["verdict"] == KNOWN and final.get("nearest")):
        more = f" {_capital(fit['limit'])}." if fit.get("limit") else ""
        lines.append(f"- `y = {fit['formula']}` ({fit['words']}), with {_constants(fit)}.{more}")
    if final["verdict"] in (FOUND, KNOWN) and (told := only_just(final)):
        lines.append(f"- {how_well(told)}")
    lines += [f"- {c}" for c in final.get("caveats") or []]
    ahead = final.get("beyond_the_range") or []
    if final.get("law") and ahead and not final.get("exact"):
        first = ahead[0]
        lines.append(
            f"- Nothing was measured beyond {number(final['to'])}. If {final['law']} goes on, y at "
            f"{number(first['x'])} is {_fmt(first['y'])} ({_fmt(first['low'])} to "
            f"{_fmt(first['high'])})."
        )
    return [*lines, ""] if lines else []


def _next(final: dict, spec: dict, takes_over: bool, fresh: dict[float, dict]) -> list[str]:
    """What further testing would be worth, with its price. `fresh`: what runs that were made to try
    the answer gave, by setting."""
    told = []
    for n in course.next_ones(final, fresh):
        if n.get("beyond"):
            some = [(number(b["x"]), b["low"], b["high"]) for b in n["beyond"]
                    if None not in (b["low"], b["high"])
                    and not (b["low"] > 0 and b["high"] / b["low"] > 100)]  # fmt: skip
            some = [(x, a, b, figures_apart(a, b, 3, 0.1)) for x, a, b in some]
            far = "; ".join(f"at {x} they allow anything from {_fmt(a, many)} to {_fmt(b, many)}"
                            for x, a, b, many in some)  # fmt: skip
            if far:
                told.append(f"- **Further out**, where the laws that stand part company: {far}.")
        elif n["arrives"]:
            at = f", at {spec['x']} = {_batch(n['at'], 12)}" if n["at"] else ""
            told.append(f"- **To {n['what']}**: {n['price']}{at}.")
        else:
            told.append(f"- To {n['what']}: {n['price']} for in this range.")
    misses = final.get("misses")
    if misses and misses["worst"] and not (final.get("lines") and final["verdict"] == KNOWN):
        told.append(f"- **Where {misses['best']} misses most**: {spec['x']} = "
                    f"{', '.join(number(x) for x in misses['worst'])}.")  # fmt: skip
    if not told:
        return []
    more = (
        "Asked again with `--again` or another limit, `lab go` goes on from here and uses every "
        "run already made." if takes_over else
        "This experiment is said not to repeat (`reproducible = false`). Asked again, `lab go` "
        "uses the runs already made only while the experiment's files stay as they are."
    )  # fmt: skip
    by = "going by how much the runs scattered so far" if final.get("lines") else (
        "for the case that the leading law is right")  # fmt: skip
    return ["## What to test next", "", *told, "", f"The numbers are expectations, {by}. {more}",
            ""]  # fmt: skip


def _became(ledger: Ledger, question_hash: str) -> list[str]:
    """What became of the answer: written up, or not, since fresh runs spoke against it."""
    from research_loop import findings
    from research_loop.trial import past

    entry, (trial, told, _) = findings.of_question(ledger, question_hash), past(
        ledger, question_hash)  # fmt: skip
    if told is not None and told["verdict"] == findings.FAILED:
        return [f"**It did not hold.** Tried afterwards, {told['note']} (from ledger entry "
                f"{trial['seq']}). So it is no finding.", ""]  # fmt: skip
    if entry is None:
        return []
    b = entry["body"]
    what = "Written up as" if b["question"] == question_hash else "The same answer as"
    by = f" by F{b['by']}" if b.get("by") else ""
    state = "" if b["state"] == findings.STANDS else f" That finding is {b['state']}{by}."
    fresh = told["note"] if told else f"It was not tried on fresh runs: {b['trial']['why']}"
    return [f"**{what} [F{b['number']}](../{b['file']})**. {_capital(fresh)}.{state}", ""]


def _tried_at(ledger: Ledger, question_hash: str) -> dict[float, dict]:
    """What the fresh runs gave that tried an answer, by setting."""
    from research_loop.trial import past

    told = past(ledger, question_hash)[1] or {}
    return {r["x"]: r for r in told.get("settings") or [] if r["n"]}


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
            came += f". {_capital(last[-1]['note'])}"
        name = q["body"]["id"]
        rows.append(f"| [{name}]({name}-{q['seq']}.md) | {_cell(follows['why'])} | {_cell(came)} |")
    if not rows:
        return []
    return ["## What it asked next", "", "| Question | Because | It came out |",
            "| --- | --- | --- |", *rows, ""]  # fmt: skip


def _capital(text: str) -> str:
    """A sentence begins with a capital, but the name of a law stays as it is."""
    first = text.partition(" ")[0]
    return text if first in LAWS or "_" in first else text[:1].upper() + text[1:]


def _what_it_did(rounds: list[dict], entries: list[dict], spec: dict, given: dict) -> list[str]:
    lines = ["## What it did", ""]
    carried = given.get("carried") or {}
    if carried:
        lines += [
            f"Taken over from earlier questions about the same experiment: "
            f"{count(sum(carried.values()))} at {count(len(carried), 'setting')}.", "",
        ]  # fmt: skip
    fixed = given.get("corrected") or []
    if fixed or given.get("gone"):
        said = [f"{number(x)}: now {'empty' if y is None else _fmt(y)}" for x, _, y in fixed]
        lines += [
            f"Of those, {count(len(fixed), 'row')} had been corrected since they were first read "
            f"({listed(said) or 'none'}), and {count(len(given.get('gone') or []), 'row')} had "
            "been taken out of the file.", "",
        ]  # fmt: skip
    again = given.get("made_again")
    if again:
        lines += [
            f"To see that it is still the same experiment, {count(again['runs'])} were made again: "
            + ("all came out as before." if not again["differ"] else
               f"{again['differ']} came out otherwise, and the old runs they stood for were not "
               "used."), "",
        ]  # fmt: skip
    lines += [
        f"| Round | Step | Why | {_cell(spec['x'])} × runs | Afterwards |",
        "| --- | --- | --- | --- | --- |",
    ]
    first: dict[float, int] = {}
    for e in entries:
        if e["kind"] == "observations" and e["body"]["role"] == "fit":
            for x, _, _ in e["body"]["taken"]:
                first[x] = first.get(x, 0) + 1
    if first:
        lines.append(f"| 0 | first settings | to have something to fit | {_batch(first)} | |")
    for r in rounds:
        plan, verdict = r["plan"]["body"], (r["verdict"] or {}).get("body")
        after = "waiting for the measurements"
        if verdict is not None:
            after = _afterwards(verdict)
        elif r["seen"] is not None:
            after = "not judged yet"
        lines.append(
            f"| {plan['round']} | {plan['step']} | {_cell(plan['why'])} | {_batch(plan['runs'])} | "
            f"{after} |"
        )
    return [*lines, ""]


def _afterwards(verdict: dict) -> str:
    if verdict.get("joined") or verdict.get("lines"):
        return course.afterwards(verdict)
    if not verdict.get("standing"):
        return "nothing stands"
    names = verdict["standing"]
    many = f"{len(names)} laws and curves stand" if len(names) > 1 else "one law stands"
    width = verdict.get("but_for_jumps", verdict["width"])
    width = math.inf if width is None else width
    known = to(width, verdict["space"])
    over = [f"between {number(a)} and {number(b)}" for a, b in verdict.get("jumps") or []]
    but = f", but not {listed(over)}" if over and known != HARDLY else ""
    return f"{many}, {verdict['leader']} leads; y known {known}{but}"


def _measured(final: dict, spec: dict) -> list[str]:
    """What was measured at each setting, and what is said of y there and between."""
    seen = {m["x"]: m for m in final.get("measured") or []}
    if not seen:
        return []
    log, exact = final.get("space") == "log", final.get("exact")
    law = {b["x"]: b for b in final.get("over_the_range") or []}
    joined, near = final.get("lines"), dict(final.get("nearest") or [])
    typical = "Measured" if exact or not log else "Measured (geometric mean)"
    lines = ["## What was measured, and y over the range", ""]
    head = [f"{_cell(spec['x'])}", typical]
    if not exact:
        head += ["Standard error"] + (["Plain mean"] if log else [])
    head += ["Runs"]
    if joined:
        head += ["The lines say", "What is left open"]
    elif law:
        head += [f"{final['leader']} says"] + ([] if exact else ["95% band"])
    elif near:
        head += [f"{(final.get('constants') or {}).get('law', 'the nearest law')} says"]
    lines += ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    for x in sorted({*seen, *law, *near}):
        m = seen.get(x)
        row = [number(x), _fmt(m["y"], 4) if m else "-"]
        if not exact:
            row += [_fmt(m["se"], 2) if m else "-"] + ([_fmt(m["mean"], 4) if m else "-"] if log
                                                       else [])  # fmt: skip
        row += [f"{m['runs']:,}" if m else "none"]
        if law:
            b = law.get(x)
            if b and unsaid(final.get("jumps"), x):
                row += ["-"] if exact else ["-", "not known"]
                lines.append("| " + " | ".join(row) + " |")
                continue
            row += [_fmt(b["y"], 4) if b else "-"]
            row += [] if exact and not joined else [
                f"{_fmt(b['low'], 4)} to {_fmt(b['high'], 4)}" if b else "-"]  # fmt: skip
        elif near:
            row += [_fmt(near.get(x), 4)]
        lines.append("| " + " | ".join(row) + " |")
    if joined:
        sure = "" if exact else "with 95% confidence "
        lines += ["", f"What is left open holds {sure}at every setting at once, if nothing sudden "
                  "happens between two that were measured."]  # fmt: skip
    elif law and not exact:
        own = final.get("law") in spec["laws"]
        whose = f"is {final['law']}'s own, and holds at every setting at once if it is right" if (
            own) else ("takes in the band of every law and curve that still stands, and holds at "
                       "every setting at once if one of them is right")  # fmt: skip
        lines += ["", f"The band {whose}."]
    apart = final.get("set_apart")
    if apart:
        lines += ["", f"{number(apart['x'])}, which is left out, gave {_fmt(apart['y'], 4)} over "
                  f"{count(apart['runs'])}."]  # fmt: skip
    return [*lines, ""]


def _laws(final: dict, spec: dict, margin: float) -> list[str]:
    ranking = final.get("ranking") or []
    if not ranking:
        return []
    standing, exact = set(final.get("standing") or []), final.get("exact")
    shown = [r for r in ranking if r["law"] in standing or r["law"] in spec["laws"]]
    shown += [r for r in ranking[:3] if r not in shown]
    leader = final.get("leader")
    shown.sort(key=lambda r: (r["law"] != leader, r["law"] not in standing, r["behind"]))
    tests = {t["law"]: t for t in final.get("tests") or []}
    constants = {c["law"]: c for c in final.get("laws") or []}
    how = "Largest miss" if exact else "Fits everything measured (p)"
    lines = [
        "## The laws and curves", "",
        f"| | Law | In words | Constants | Behind the best (BIC) | {how} | Last predictions |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]  # fmt: skip
    for r in shown:
        test = tests.get(r["law"])
        mark = "**leads**" if r["law"] == leader else "stands" if r["law"] in standing else ""
        own = " (listed)" if r["law"] in spec["laws"] else ""
        fits = share(r["miss"]) if exact and r["miss"] is not None else _fmt(r["p"], 2)
        came = "-"
        if test:
            came = test["status"] + (
                "" if test.get("p") is None else f" (p = {_fmt(test['p'], 2)})"
            )
        fit = constants.get(r["law"])
        lines.append(
            f"| {mark} | {r['law']}{own} | {_cell(in_words(r['law']))} | "
            f"{_cell(_constants(fit)) if fit else '-'} | {_fmt(float(r['behind']))} | {fits} | "
            f"{came} |"
        )
    others = len(ranking) - len(shown)
    if others:
        lines.append(f"\n{count(others, 'more curve')} {'was' if others == 1 else 'were'} fitted "
                     "and are further behind.")  # fmt: skip
    rule = (
        "The outcome repeats exactly, so a law stands when it misses no setting by more than the "
        f"{final['tolerance']:.0%} asked for" if exact else
        "A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 "
        "or more, from its lack of fit and from the largest sum of misses over neighbouring "
        "settings)"
    )  # fmt: skip
    if final.get("lines"):
        lines += ["", "None of these fits. The straight lines are not among them: they go through "
                  "what was measured, so they are no rival to a law."]  # fmt: skip
    if left := final.get("refused") or final.get("unjudged"):
        lines += ["", f"{_capital(not_judged(left, within=final.get('comes_within')))}."]
    return [*lines, "", f"{rule}, and is within {margin:g} BIC points of the best that does. The "
            "leader is the simplest of those that do equally well. A curve with more constants "
            "than the leader does not keep it from being named when, over the settings measured, "
            "the two can no longer differ in practice.", ""]  # fmt: skip


def _round(r: dict) -> list[str]:
    plan, seen, verdict = r["plan"]["body"], r["seen"], r["verdict"]
    lines = [f"### Round {plan['round']}: {plan['step']}", ""]
    leader = plan.get("leader") or plan.get("law")
    told = next((p["body"] for p in r["predictions"] if p["body"]["law"] == leader), None)
    if told is None and r["predictions"]:
        told, leader = r["predictions"][0]["body"], r["predictions"][0]["body"]["law"]
    rows = {row["x"]: row for row in seen["body"]["rows"]} if seen else {}
    if told:
        band = [] if plan.get("exact") else ["95% band"]
        lines += [
            f"What {_called(leader)} predicted (entries {r['predictions'][0]['seq']} to "
            f"{r['predictions'][-1]['seq']} hold every law's predictions):", "",
            "| " + " | ".join(["Setting", "Predicted", *band, "Measured, these runs alone", "Runs"])
            + " |", "| " + " | ".join(["---"] * (4 + len(band))) + " |",
        ]  # fmt: skip
        for i, x in enumerate(told["x"]):
            row = rows.get(x, {})
            log = plan.get("space") == "log" and row.get("log_mean") is not None
            y = math.exp(row["log_mean"]) if log else row.get("y")
            between = [_band(told["low"][i], told["high"][i])] if band else []
            cells = [number(x), _fmt(told["y"][i]), *between, _fmt(y), str(row.get("n", "-"))]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    tests = (verdict or {"body": {}})["body"].get("tests") or []
    if tests:
        out = [_called(t["law"]) for t in tests if t["status"] == "rejected"]
        kept = [_called(t["law"]) + _how_near(t, plan) for t in tests
                if t["status"] == "consistent"]  # fmt: skip
        lines += [
            f"Predictions that agreed with the new runs{'' if plan.get('exact') else ' (p)'}: "
            f"{listed(kept, 12) or 'none'}. Rejected: {listed(out, 12) or 'none'}.",
            *_notes([{**t, "law": _called(t["law"])} for t in tests]), "",
        ]  # fmt: skip
    if seen and seen["body"].get("notes"):
        why = seen["body"].get("reasons") or []
        lines += [f"Runs that failed: {'; '.join(seen['body']['notes'])}"
                  + (f" ({why[0]})" if why else "") + ".", ""]  # fmt: skip
    return lines


def _how_near(test: dict, plan: dict) -> str:
    """In brackets, how well a prediction agreed with the runs: p for a law. For the lines, which
    claim no more than to be near, how far y lay from them."""
    if test["law"] == JOINED:
        off, space = test.get("off"), plan.get("space") or "log"
        return "" if off is None else f" (at most {share(off, space)} off)"
    return "" if test.get("p") is None else f" ({_fmt(test['p'], 2)})"


def _wanted(entries: list[dict], spec: dict) -> list[str]:
    """What a question that waits is waiting for."""
    runs = [e for e in entries if e["kind"] == "run_started"]
    done = {e["body"].get("run") for e in entries if e["kind"] == "observations"}
    if not runs or runs[-1]["hash"] in done:
        return []
    asked = {x: n for x, (_, n) in runs[-1]["body"]["runs"].items()}
    return [f"It asked for {spec['x']} = {_batch(asked)}, counting what may be there already.", ""]


def _follows_row(ledger: Ledger, question: dict) -> list[str]:
    follows = question["body"].get("follows")
    if not follows:
        return []
    before = ledger.get(follows["question"])
    name = f"{before['body']['id']}-{before['seq']}"
    return [f"| Follows | [{before['body']['id']}]({name}.md): {_cell(follows['why'])} |"]


def _watched_row(question: dict) -> list[str]:
    """The files that tell whether the experiment is still the same."""
    files = (question["body"].get("provenance") or {}).get("experiment_files") or []
    if not files:
        return []
    names = ", ".join(f"`{Path(f).name}`" for f in files)
    return [f"| Files watched | {names}: a change in one of them makes `lab go` check that the "
            "experiment still gives the same |"]  # fmt: skip


def _cost_table(final: dict, given: dict, unit: str | None = None) -> list[str]:
    """What the answer took, and what would have been wanted and was not done."""
    amount, rest = final.get("cost" if unit else "seconds"), _unused(final, given)
    told = count(int(final["runs"]))
    if amount:
        told += f", {took(amount, unit)}{'' if unit else ' of the experiment'}"
    return [f"| Spent | {told}{f'; {rest}' if rest else ''} |"]


def _course(final: dict, spec: dict) -> list[str]:
    """How y goes, when no law fits and straight lines say it."""
    if not final.get("lines"):
        return []
    odd = [f"- {t}" for t in course.breaks(final)]
    return ["## How y goes", "", *course.stretches(final, _cell(spec["x"]), "y"), "",
            *([*odd, ""] if odd else [])]  # fmt: skip


def _unused(final: dict, given: dict) -> str:
    if given["runs"] is None:
        return ""
    rest = int(given["runs"] - final["runs"])
    if given["runs"] == 0:
        return ""
    if rest <= 0:
        return "all that was allowed"
    many = f"{rest:,} {'was' if rest == 1 else 'were'} not"
    if final["verdict"] in (FOUND, KNOWN):
        return f"{many} needed"
    why = "because no way to settle it fits in that" if final["verdict"] == OPEN else (
        "since more runs of the same kind would not make a law fit")  # fmt: skip
    if lines := final.get("lines"):
        why = "since they do not pay for knowing y any better"
        if lines.get("own") and lines["widest"]:
            why = "since they would tell y only at the settings that they are made at"
    if (final.get("drift") or {}).get("matters"):
        why = "since what they give would depend on when they are made"
    return f"{many} used, {why}"


def render_go(
    ledger: Ledger, question_hash: str, chart_file: str | None = None, lab: Path | None = None
) -> str:  # fmt: skip
    entries = entries_for(ledger, question_hash)
    question, spec = entries[0], entries[0]["body"]["spec"]
    given, rounds, final = _given(ledger, question), _rounds(entries), _final(entries)
    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += [f"**No verdict yet** ({AWAITING} measurements, or stopped part-way).", ""]
        lines += _wanted(entries, spec)
    else:
        lines += [
            f"**Verdict: {final['verdict']}**" + (f": {final['law']}" if final.get("law") else ""),
            "", f"{_capital(final['note'])}. {_means(final)}", "",
        ]  # fmt: skip
        lines += _became(ledger, question_hash)
        lines += _answer(final)
        fresh = _tried_at(ledger, question_hash)
        if told := final.get("expected"):
            lines += ["What was expected, and how it came out:", "", *expectations(told, fresh),
                      ""]  # fmt: skip
        if chart_file:
            lines += [f"![What was measured, and what is said of y over the range]({chart_file})",
                      ""]  # fmt: skip
        lines += _asked_next(ledger, question_hash)
        lines += _next(final, spec, spec.get("reproducible", True), fresh)
    menu = given["menu"]
    aside = given.get("aside") or []
    lines += [
        "| | |", "| --- | --- |",
        f"| Question | `{question['body']['id']}`, ledger entry {question['seq']} "
        f"{_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        *_follows_row(ledger, question),
        f"| x, y | {_cell(spec['x'])}; {_cell(spec['y'])} |",
        f"| Experiment | {_experiment(spec)} at first |",
        f"| Could choose from | {count(len(menu), 'setting')}: "
        f"{', '.join(number(x) for x in menu)} |",
        *([f"| Kept aside for the last test | {', '.join(number(x) for x in aside)} |"]
          if aside else []),
        f"| Could spend | {_spend(given, _money(spec))} |",
        f"| Wanted | a law, or y to {given['tolerance']:.0%} everywhere in the range |",
        f"| Laws on the question's list | {', '.join(spec['laws'])} |",
        *_own_laws_row(spec),
        *_watched_row(question),
        f"| Code | {_code(question['body'].get('provenance') or {})} |",
        f"| Records | `{question['body'].get('records_file') or '-'}` |",
    ]  # fmt: skip
    if final is not None:
        lines += _cost_table(final, given, _money(spec))
    lines += ["", *_what_it_did(rounds, entries, spec, given)]
    if final is not None:
        lines += _course(final, spec) + _measured(final, spec)
        lines += _laws(final, spec, spec.get("decisive_bic", 10.0))
        failed = final.get("failures")
        if failed:
            lines += ["## Runs that failed", "", "| Setting | Failed | Of |", "| --- | --- | --- |"]
            lines += [f"| {number(x)} | {n} | {of} |" for x, n, of in failed["at"]] + [""]
    if rounds:
        lines += ["## The rounds", ""]
        for r in rounds:
            lines += _round(r)
    lines += CHECKING
    return "\n".join(lines)
