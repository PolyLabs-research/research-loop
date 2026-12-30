"""Reports: a question's story in Markdown, rebuilt from the ledger alone.

Every number in a report is read from ledger entries, and every prediction is shown with the
entry that recorded it, so a reader can check that it was written before the run that tested it
(`lab verify` does that mechanically).
"""

from __future__ import annotations

import math

import numpy as np
from kepler import LAWS

from research_loop import own_laws
from research_loop.ledger import Ledger
from research_loop.planner import say_nothing


def _fmt(value, digits: int = 3) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        if not math.isfinite(value):
            return "-"
        if value == 0:
            return "0"
        if abs(value) >= 1e6 or abs(value) < 1e-3:
            return f"{value:.{digits}g}"
        return np.format_float_positional(
            value, precision=digits, unique=False, fractional=False, trim="-"
        )
    return str(value)


def _at(x: float) -> str:
    """A setting as it was used, and not in three figures: 1024 is not 1020."""
    return f"{float(x):.12g}"


def _r2(entry: dict) -> str:
    """R squared as the table of the laws has it: 0, and not what the arithmetic leaves of that."""
    value = entry["r2"]
    return _fmt(0.0 if isinstance(value, float) and abs(value) < 1e-9 else value, 4)


def _short(digest: str | None) -> str:
    return f"`{digest[:12]}`" if digest else "-"


def formula(law: str) -> str:
    return "y = " + (LAWS[law].formula if law in LAWS else law)


def _own_laws_row(spec: dict) -> list[str]:
    """The header row that spells out a question's own laws, so that a reader can see what
    each name stands for whatever the verdict."""
    own = spec.get("own_laws") or {}
    if not own:
        return []
    shown = "; ".join(f"{name}: `y = {law['formula']}`" for name, law in own.items())
    return [f"| Own laws | {shown} |"]


def _band(low: float | None, high: float | None) -> str:
    """A 95% band; or that y is not bounded, as between the settings on either side of a jump."""
    known = all(v is not None and math.isfinite(v) for v in (low, high))
    return f"{_fmt(low)} to {_fmt(high)}" if known else "no bound"


def _notes(tests: list[dict]) -> list[str]:
    """What the held-out tests left out, and why."""
    told = [f"{t['law']}: {t['note']}" for t in tests if t.get("note")]
    return [f"\n{'; '.join(told)}."] if told else []


def _inside(test: dict) -> str:
    """How many of the held-out settings lie inside a law's band; "-" when it was not tested."""
    return f"{test['inside']} of {test['m']}" if test["m"] and test["status"] != "untested" else "-"


def _left_out(plan: dict | None, spec: dict) -> list[str]:
    """The held-out settings that a plan passed over because no law in play says anything there."""
    if not plan or not plan["body"].get("left_out"):
        return []
    told = say_nothing(spec["y"], plan["body"]["contenders"], plan["body"]["left_out"])
    return [f"{told}, whichever way {spec['y']} goes there: left out.", ""]


def _robustness(robust: list[dict], what: str) -> str:
    """How many of the reduced fits lead with the law that was named."""
    asked = [v for v in robust if not v.get("unasked")]
    told = (f"- Robustness: {sum(v['agrees'] for v in asked)} of {len(asked)} reduced fits "
            f"({what}) lead with the same law")  # fmt: skip
    if more := len(robust) - len(asked):
        told += (f"; in {more} more it says nothing at the held-out settings, and could not be "
                 "asked")  # fmt: skip
    return f"{told}."


def _variants(robust: list[dict]) -> list[str]:
    """The rows of the table of reduced fits."""
    same = lambda v: "not asked" if v.get("unasked") else "yes" if v["agrees"] else "NO"  # noqa: E731
    return [f"| {v['variant']} | {v['leading'] or '-'} | {v['verdict']} | {same(v)} |"
            for v in robust]  # fmt: skip


def _constants(fit: dict | None) -> str:
    if not fit or not fit.get("params"):
        return "-"
    parts = []
    for name, value in fit["params"].items():
        error, bounded = (fit.get("stderr") or {}).get(name), name in (fit.get("bounded") or [])
        told = " (only bounded)" if bounded else f" ± {_fmt(error, 2)}"
        parts.append(f"{name} = {_as_known(value, error, bounded)}{told}")
    return ", ".join(parts)


def _as_known(value, error, bounded: bool = False) -> str:
    """A constant to four figures, or to as many more (ten at most) as leave it where its error
    puts it: a step at 2,460,004.37 give or take 0.03 is not one at 2,460,000. (One that the data
    only bound has to be nearer: where a steep step has to be between two settings, a small part of
    what lies between those can take it to the other side of one. And its error may say nothing of
    it: how steep it is may have one of a thousand times its value, and is not 0; and a threshold at
    1973.5 is at neither 1973 nor 1974.)"""
    if not isinstance(value, float) or not isinstance(error, float) or not math.isfinite(error):
        return _fmt(value, 4)
    if abs(value) <= 1e-6 * error and not bounded:
        return "0"
    most = min(error / 200, 1e-4 * abs(value)) if bounded else error / 2
    enough = (n for n in range(4, 10) if abs(float(f"{value:.{n}g}") - value) <= most)
    return _fmt(value, next(enough, 10))


def _experiment(spec: dict) -> str:
    experiment = spec["experiment"]
    kind = experiment["kind"]
    what = {
        "function": f"`{experiment.get('function')}`",
        "command": f"`{experiment.get('command')}`",
        "table": f"the table `{experiment.get('table')}`",
        "manual": "measured by hand",
    }[kind]
    runs = "every row at each setting" if kind == "table" else f"{spec['repeats']} runs per setting"
    data = spec.get("data", "values")
    kind_of = "" if data == "values" else f"; each run a tally of {data}"
    return f"{what}; {runs}{kind_of}"


def entries_for(ledger: Ledger, question_hash: str) -> list[dict]:
    return [
        e
        for e in ledger.entries
        if e["hash"] == question_hash or e["body"].get("question") == question_hash
    ]


CHECKING = [
    "## Checking this report",
    "",
    "`lab verify <lab>` checks that no ledger entry was edited, that every prediction was "
    "written before the run that tested it and that every held-out record was appended "
    "after it, and, for an experiment that gives the same result for the same x and seed, "
    "makes sample records again to confirm they come out the same.",
    "",
]


def _code(prov: dict) -> str:
    packages = prov.get("packages") or {}
    code = ", ".join(
        f"{name} {packages[name]}" for name in ("kepler", "numpy", "scipy") if name in packages
    )
    project = prov.get("project") or {}
    commit = (
        f"commit `{project['commit'][:10]}`" if project.get("commit") else "not in a git checkout"
    )
    if project.get("dirty"):
        commit += " (with uncommitted changes)"
    return f"{commit}; Python {prov.get('python', '?')}{'; ' + code if code else ''}"


def _without_errors(several) -> str:
    """Why measurements have no error of their own; `several`: whether settings had more runs than
    one."""
    return "every run of a setting gave the same" if any(several) else "one run per setting"


def _sharing(body: dict) -> list[str]:
    """The `sharing` entry: every pattern with its test, what the tests support, the constants."""
    scale = "the log scale" if body["space"] == "log" else "the linear scale"
    data = "; ".join(
        f"{g}: {body['settings'][g]} settings, {body['runs'][g]} runs" for g in body["groups"]
    )
    why = _without_errors(body["runs"][g] > body["settings"][g] for g in body["groups"])
    errors = {
        "varying": "from the runs, a level of variance for each group and a power of each "
        "setting's mean",
        "pooled": "from the runs, one variance pooled over every setting of every group",
        None: f"none of their own ({why}): the scatter about the law stands in, and the tests "
        "below are approximate",
    }[body.get("scatter")]
    anchor = body.get("anchor")
    written = f"`{body['law']}`, `{formula(body['law'])}`"
    if anchor:
        written += (
            f", written as `y = {body['formula']}` so that `{anchor['constant']}` is its value "
            f"at x = {_fmt(anchor['x'])}, inside the data,"
        )
    labels = body.get("labels") or {}
    lines = [
        "## Which constants the groups share",
        "",
        f"{written} fitted across the groups on {scale} to every complete setting of every "
        f"group ({data}). Errors: {errors}.",
        "",
        "| Shared | Constants fitted | ΔBIC | Its ties against sharing nothing | p |",
        "| --- | --- | --- | --- | --- |",
    ]
    for entry in body["patterns"]:
        shared = ", ".join(entry["shared"]) or "nothing"
        if not entry["eligible"]:
            lines.append(f"| {shared} | {entry['n_constants']} | - | {entry['reason']} | - |")
            continue
        tied = f"{_fmt(entry['lr_stat'])} on {entry['lr_dof']}" if entry["lr_dof"] else "(the base)"
        lines.append(
            f"| {shared} | {entry['n_constants']} | {_fmt(entry['delta_bic'], 2)} | {tied} | "
            f"{_fmt(entry['p_value'], 2) if entry['lr_dof'] else '-'} |"
        )
    verdict = body["verdict"]
    lines += [
        "",
        f"**{verdict['note'][0].upper()}{verdict['note'][1:]}.** Each tie is tested at the "
        f"{_fmt(body['alpha'])} level. A tie that is rejected shows a difference; one that is "
        'not shows nothing, so constants are called "not distinguished", never "the same".',
        "",
    ]
    for title, key in (
        ("The constants, as the tests leave them", "named"),
        ("Each group on its own (nothing shared)", "free"),
    ):
        table = body.get(key)
        if not table:
            continue
        lines += [
            f"### {title}",
            "",
            "| Constant | Group | Value | 95% interval |",
            "| --- | --- | --- | --- |",
        ]
        for name in body["constants"]:
            first = table[body["groups"][0]][name]
            rows = [("every group", first)] if first["shared"] else [
                (g, table[g][name]) for g in body["groups"]
            ]  # fmt: skip
            for who, c in rows:
                reach = f"{_fmt(c['low'], 4)} to {_fmt(c['high'], 4)}"
                lines.append(
                    f"| {labels.get(name, name)} | {who} | {_fmt(c['value'], 4)} | "
                    f"{'only bounded' if c.get('bounded') else reach} |"
                )
        lines.append("")
    lines += [
        "This step is a test, not a prediction: the ties were fixed by the question before any "
        "data, every pattern is tested, and the test uses every complete setting of every "
        "group, the held-out settings included.",
        "",
    ]
    return lines


def render_groups(ledger: Ledger, question_hash: str) -> str:
    """The report of a question asked of several groups (research_loop.groups)."""
    entries = entries_for(ledger, question_hash)
    question = entries[0]
    spec = question["body"]["spec"]
    own_laws.register(spec.get("own_laws"))  # so their formulas can be shown
    prov = question["body"].get("provenance") or {}
    verdicts = [e for e in entries if e["kind"] == "verdict"]
    final = verdicts[-1] if verdicts else None
    parts = {
        q["body"].get("group"): q
        for q in ledger.questions()
        if q["body"].get("parent") == question_hash
    }
    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += ["**No verdict yet**: not every group has been answered.", ""]
    else:
        body = final["body"]
        headline = f"**Verdict: {body['verdict']}**"
        if body.get("law"):
            headline += f": {body['law']}, `{formula(body['law'])}`, in every group"
        lines += [headline, "", body["note"] + ".", ""]
    lines += [
        "| | |",
        "| --- | --- |",
        f"| Question | `{spec['id']}`, ledger entry {question['seq']} {_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        f"| Groups | {', '.join(spec['groups'])} |",
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} |",
        f"| Laws considered | {', '.join(spec['laws'])} |",
        *_own_laws_row(spec),
        f"| Code | {_code(prov)} |",
    ]
    if final is not None:
        lines.append(f"| Runs of the experiment | {_fmt(final['body'].get('runs'))} |")
    lines += ["", "## Each group", ""]
    lines += [
        "| Group | Verdict | Law | Rounds | Runs | Its question |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for group in spec["groups"]:
        part = parts.get(group)
        if part is None:
            lines.append(f"| {group} | not asked yet | | | | |")
            continue
        own = [
            e for e in ledger.of("verdict") if e["body"].get("question") == part["hash"]
        ]  # fmt: skip
        last = own[-1]["body"] if own else {}
        lines.append(
            f"| {group} | {last.get('verdict', 'no verdict yet')} | {last.get('law') or '-'} | "
            f"{_fmt(last.get('round'))} | {_fmt(last.get('runs'))} | `{part['body']['id']}`, "
            f"entry {part['seq']} {_short(part['hash'])} |"
        )
    lines.append("")
    for entry in entries:
        if entry["kind"] == "sharing":
            lines += _sharing(entry["body"])
    if final is not None and final["body"].get("sharing_not_compared"):
        why = final["body"]["sharing_not_compared"]
        lines += ["## Which constants the groups share", "", f"Not compared: {why}.", ""]
    for group in spec["groups"]:
        if group not in parts:
            continue
        own = render(ledger, parts[group]["hash"]).split("\n")
        cut = own.index(CHECKING[0]) if CHECKING[0] in own else len(own)
        lines += [f"## Group {group}", ""]
        lines += [f"#{line}" if line.startswith("#") else line for line in own[2:cut]]
    lines += CHECKING
    return "\n".join(lines)


def _pooled_round(ledger: Ledger, verdict: dict, spec: dict) -> list[str]:
    """One round of a question whose groups were pooled (research_loop.joint)."""
    body = verdict["body"]
    cites = body.get("cites") or {}
    groups = spec["groups"]
    lines = [f"## Round {body['round']}: {body['verdict']}", ""]
    plan = ledger.get(cites["plan"]) if cites.get("plan") else None
    ranking = (plan["body"]["ranking"] if plan else body.get("ranking")) or {}
    fits = (plan["body"]["fits"] if plan else body.get("fits")) or {}
    if ranking:
        space = plan["body"]["space"] if plan else body.get("space", "?")
        lines += [
            f"### Each law fitted to every group at once ({space} space)",
            "",
            f"{ranking.get('note', '')}. Every group has constants of its own; the errors are "
            "made from all the groups' runs.",
            "",
            "| Law | ΔBIC | Constants fitted | R² | Eligible |",
            "| --- | --- | --- | --- | --- |",
        ]
        for entry in ranking.get("entries", []):
            eligible = "yes" if entry["eligible"] else f"no: {entry['reason']}"
            lines.append(
                f"| {entry['name']} | {_fmt(entry['delta_bic'], 2)} | {entry['n_constants']} | "
                f"{_r2(entry)} | {eligible} |"
            )
        lines.append("")
        best = fits.get(ranking.get("best") or "") or {}
        terms, beta = best.get("scatter_terms"), best.get("scatter_beta")
        if terms and beta and terms[-1] == "power":
            lines += [
                "Scatter of the runs: a level of variance for each group, and a variance that "
                f"goes as the setting's mean to the power {_fmt(beta[-1], 2)}.",
                "",
                *_log_scale_caution(space, beta[-1]),
            ]
    if plan and plan["body"].get("chosen"):
        chosen = _list(plan["body"]["chosen"])
        names = plan["body"]["contenders"]
        why = (
            f"where {', '.join(names)} disagree most over the groups"
            if len(names) > 1
            else f"the furthest from anything fitted ({names[0]} is the only law in play)"
        )
        lines += [
            f"Held-out settings chosen, the same in every group: {spec['x']} = {chosen}, {why}.",
            "",
            *_left_out(plan, spec),
        ]
    design = plan["body"].get("design") if plan else None
    if design:
        a, b = design["pair"]
        expected = _fmt(design["expected_delta_bic"], 2)
        can = "Yes, in expectation" if design["sufficient"] else "Not in expectation"
        lines += [
            f"Can these settings decide between {a} and {b}? {can}: a BIC difference of "
            f"{expected} over every group's settings, against a margin of "
            f"{_fmt(design['margin'])}.",
            "",
        ]
    predictions = [ledger.get(h) for h in cites.get("predictions", [])]
    runs = {g: ledger.get(h) for g, h in (cites.get("runs") or {}).items()}
    if predictions and runs:
        first = min(run["seq"] for run in runs.values())
        lines += [
            f"### Predictions, recorded before any group's run (entries from {first}) started",
            "",
            f"| Law | Group | {spec['x']} | Predicted | 95% band | Entry |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for p in predictions:
            pb = p["body"]
            for i, (group, x) in enumerate(pb["order"]):
                lines.append(
                    f"| {pb['law']} | {group} | {_at(x)} | {_fmt(pb['y'][i])} | "
                    f"{_band(pb['low'][i], pb['high'][i])} | {p['seq']} "
                    f"{_short(p['hash'])} |"
                )
        lines.append("")
    held = {g: ledger.get(h) for g, h in (cites.get("heldout") or {}).items()}
    if held:
        lines += ["### Held-out measurements", ""]
        for group in groups:
            if group in held:
                lines += [f"Group {group}:", "", *_data_table(held[group]["body"], spec)]
    tests = body.get("tests") or []
    if tests:
        lines += [
            "### Held-out tests",
            "",
            "| Law | Result | p (every group at once) | Inside 95% band | p, each group alone |",
            "| --- | --- | --- | --- | --- |",
        ]
        for t in tests:
            inside = _inside(t)
            alone = ", ".join(
                f"{g} {_fmt(t['by_group'][g]['p'], 2)}"
                for g in groups
                if g in t.get("by_group", {})
            )
            lines.append(
                f"| {t['law']} | {t['status']} | {_fmt(t['p'], 2)} | {inside} | {alone or '-'} |"
            )
        reference = sorted({t.get("reference") for t in tests if t.get("reference")})
        lines += [
            "",
            "Each law is judged by one test over every group's held-out settings at once "
            f"({', '.join(reference)}), with errors made from the runs of every group. The last "
            "column is the same test on each group alone: it is not what decides, and shows "
            "where a law fails.",
        ]
        skipped = sorted({s for t in tests for s in t.get("skipped", [])})
        if skipped:
            lines.append(f"\nNot tested (a run failed there): {', '.join(skipped)}.")
        lines += [*_notes(tests), ""]
    lines += _closeness(body.get("closeness"))
    for title, key, more in (
        ("Laws that passed, refitted to every setting of every group", "combined_ranking", ""),
        (
            "Context: every law refitted to every setting of every group",
            "all_data_ranking",
            "Not part of the verdict, which rests on the pre-registered predictions.",
        ),
    ):
        table = body.get(key)
        if not table:
            continue
        lines += [f"### {title}", ""] + ([more, ""] if more else [])
        lines += ["| Law | ΔBIC | R² | Eligible |", "| --- | --- | --- | --- |"]
        for entry in table.get("entries", []):
            eligible = "yes" if entry["eligible"] else f"no: {entry['reason']}"
            lines.append(
                f"| {entry['name']} | {_fmt(entry['delta_bic'], 2)} | {_r2(entry)} | {eligible} |"
            )
        lines.append("")
    robust = body.get("robustness") or []
    if robust:
        lines += [
            "### Robustness",
            "",
            "The same settings left out of every group's fit.",
            "",
            "| Variant | Leading law | Verdict | Same law |",
            "| --- | --- | --- | --- |",
            *_variants(robust),
            "",
        ]
    lines += [f"Verdict entry {verdict['seq']} {_short(verdict['hash'])}.", ""]
    return lines


def render_pooled(ledger: Ledger, question_hash: str) -> str:
    """The report of a question whose groups were pooled to find the law (research_loop.joint)."""
    entries = entries_for(ledger, question_hash)
    question = entries[0]
    spec = question["body"]["spec"]
    own_laws.register(spec.get("own_laws"))  # so their formulas can be shown
    prov = question["body"].get("provenance") or {}
    verdicts = [e for e in entries if e["kind"] == "verdict"]
    final = verdicts[-1] if verdicts else None
    number = question["body"].get("questions_asked_before", 0) + 1
    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += ["**No verdict yet**: the question has not reached its first verdict.", ""]
    else:
        body = final["body"]
        law = body.get("law")
        headline = f"**Verdict: {body['verdict']}**"
        if law:
            headline += f": {law}, `{formula(law)}`, in every group"
        elif body.get("leading"):
            headline += f" (leading: {body['leading']})"
        lines += [headline, "", body["note"] + ".", ""]
        test = next((t for t in body.get("tests", []) if t["law"] == law), None) if law else None
        if test and test.get("m"):
            lines.append(
                f"- Held out: {test['inside']} of {test['m']} settings, over the groups, inside "
                f"the 95% band; joint test p = {_fmt(test['p'], 2)}."
            )
        robust = body.get("robustness") or []
        if law and robust:
            what = "smallest settings dropped, each setting left out, in every group"
            lines.append(_robustness(robust, what))
        if law:
            lines.append("")
    files = question["body"].get("records_files") or {}
    records = ", ".join(f"`{files[g]}`" for g in spec["groups"] if files.get(g)) or "-"
    lines += [
        "| | |",
        "| --- | --- |",
        f"| Question | `{spec['id']}`, ledger entry {question['seq']} {_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        f"| Groups | {', '.join(spec['groups'])}, pooled to find the law |",
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} |",
        f"| Laws considered | {', '.join(spec['laws'])} |",
        *_own_laws_row(spec),
        f"| Code | {_code(prov)} |",
        f"| Records | {records} |",
        f"| Questions in this ledger | {len(ledger.questions())} (this was number {number}); "
        "every one asked is counted, since asking many questions turns up chance fits |",
    ]
    if final is not None:
        lines.append(f"| Runs of the experiment | {_fmt(final['body'].get('runs'))} |")
    lines.append("")
    first = [
        e
        for e in entries
        if e["kind"] == "observations" and e["body"]["role"] == "fit" and e["body"]["round"] == 0
    ]
    if first:
        lines += ["## The fit settings", ""]
        for entry in first:
            lines += [f"Group {entry['body']['group']}:", "", *_data_table(entry["body"], spec)]
    for verdict in verdicts:
        lines += _pooled_round(ledger, verdict, spec)
    for entry in entries:
        if entry["kind"] == "sharing":
            lines += _sharing(entry["body"])
    if final is not None and final["body"].get("sharing_not_compared"):
        why = final["body"]["sharing_not_compared"]
        lines += ["## Which constants the groups share", "", f"Not compared: {why}.", ""]
    lines += CHECKING
    return "\n".join(lines)


def _list(xs) -> str:
    return ", ".join(_at(x) for x in xs)


def _advice(a: dict, x: str) -> str:
    """One target's advice, in words (research_loop.relations.settle)."""
    if a["status"] == "settled":
        return f"settled by {_at(a['by'])}, already measured"
    if a["status"] == "exception":
        return f"no advice: the relation failed in its class, at {_list(a['failed_at'])}"
    if a["status"] == "measure":
        others = [o for o in a.get("options", []) if o != a["by"]]
        told = f"measure {_at(a['by'])}" + (f" (or {_list(others)})" if others else "")
        return told + ("" if a.get("predicted") is not None else "; it gave no number")
    return "nothing in the pool settles it"


def render_relations(ledger: Ledger, question_hash: str) -> str:
    """The report of `lab relate`: which multipliers were scanned, how the candidates' recorded
    predictions did, and what settles each target."""
    entries = entries_for(ledger, question_hash)
    question, spec = entries[0], entries[0]["body"]["spec"]
    asked = question["body"]["relations"]
    of = lambda kind: [e for e in entries if e["kind"] == kind]  # noqa: E731
    verdicts, plans = of("verdict"), of("plan")
    final = verdicts[-1]["body"] if verdicts else None
    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += ["**No verdict yet**: the question has not reached its first verdict.", ""]
    else:
        lines += [f"**Verdict: {final['verdict']}**", "", final["note"] + ".", ""]
    lines += [
        "| | |",
        "| --- | --- |",
        f"| Question | `{question['body']['id']}`, ledger entry {question['seq']} "
        f"{_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} |",
        f"| Multipliers considered | 2 to {asked['max_multiplier']} |",
        f"| A prediction agrees | within {asked['agree']:.0%}, or 2.6 standard errors when the "
        "runs scatter |",
        f"| Code | {_code(question['body'].get('provenance') or {})} |",
        f"| Records | `{question['body'].get('records_file') or '-'}` |",
    ]
    if final is not None:
        lines.append(f"| Runs of the experiment | {_fmt(final.get('runs'))} |")
    lines.append("")
    if final is not None and final.get("targets"):
        checked = any("measured" in a for a in final["targets"])
        lines += [
            f"## What settles each {spec['x']} asked about", "",
            "| Target | What settles it | Predicted |" + (" Measured |" if checked else ""),
            "| --- | --- | --- |" + (" --- |" if checked else ""),
        ]  # fmt: skip
        for a in final["targets"]:
            told = _fmt(a.get("predicted"), 7)
            if a.get("low") is not None:
                told += f" ({_fmt(a['low'])} to {_fmt(a['high'])})"
            row = f"| {_at(a['target'])} | {_advice(a, spec['x'])} | {told} |"
            if checked:
                seen = _fmt(a.get("measured"), 7)
                if "right" in a:
                    seen += ", as predicted" if a["right"] else ", NOT as predicted"
                elif a.get("predicted") is not None:
                    seen = "gave no number"
                row += f" {seen} |"
            lines.append(row)
        lines += [
            "",
            "A setting settles a target when the relations lead from one to the other. Every "
            "other setting, however near, says nothing about it by these relations.",
            "",
        ]
    tested = next((v["body"]["tests"] for v in verdicts if v["body"].get("tests")), [])
    if plans:
        body, seen = plans[0]["body"], of("observations")
        first = f"Measured first: {len(seen[0]['body']['rows'])} settings. " if seen else (
            "Every setting that it reads had been measured before. ")  # fmt: skip
        lines += [
            "## The multipliers", "",
            f"{first}For each "
            "multiplier, the map the most measured pairs agree with; those that at least half "
            f"agree with were tested at {_list(body['chosen']) or 'no setting'}, their "
            "predictions written first.", "",
            "| Relation | Measured pairs that agree | Held-out predictions that agreed | "
            "Agreeing by luck | p | May still fail at | |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]  # fmt: skip
        by_k = {t["multiplier"]: t for t in tested}
        for r in body["scanned"]:
            t = by_k.get(r["multiplier"])
            fails = f" (not {_list(r['exceptions'])})" if t and r["exceptions"] else ""
            row = f"| `{r['formula']}` | {r['agreed']} of {r['pairs']}{fails} | "
            if t is None:
                row += "not tested | | | | |"
            else:
                misses = f" (not {_list(t['missed'])})" if t["missed"] else ""
                luck, rest = ("" if t[k] is None else f"{t[k]:.0%}" for k in ("luck", "may_fail"))
                row += (
                    f"{t['agreed']} of {t['tested']}{misses} | {luck} | {_fmt(t['p'], 2)} | "
                    f"{rest if t['status'] == 'holds' else ''} | "
                    f"{t['status']}{': ' + t['note'] if t['note'] else ''} |"
                )
            lines.append(row)
        lines += [
            "",
            '"Agreeing by luck": how many would have agreed, on average, had the same '
            "predictions been dealt out to the settings at random; p is how often that does at "
            'least as well. "May still fail at": the largest share of settings like these at which '
            "the relation could be failing, given that it failed at none (95%). Settings in a "
            "class where it was already known to fail are not counted. A multiplier that is a "
            "product of others that hold adds nothing.",
            "",
        ]
    for entry in of("observations"):
        body = entry["body"]
        name = {"fit": "Measured first", "advised": "Measured for the targets"}.get(
            body["role"], "Held out" if body["round"] == 1 else "The targets, measured last"
        )
        lines += [f"## {name}", "", *_data_table(body, spec)]
    lines += CHECKING
    return "\n".join(lines)


def render(ledger: Ledger, question_hash: str) -> str:
    entries = entries_for(ledger, question_hash)
    question = entries[0]
    if question["body"].get("going"):
        from research_loop.report_go import render_go

        return render_go(ledger, question_hash)
    if question["body"].get("relations"):
        return render_relations(ledger, question_hash)
    if question["body"].get("pooled"):
        return render_pooled(ledger, question_hash)
    if question["body"].get("groups"):
        return render_groups(ledger, question_hash)
    spec = question["body"]["spec"]
    own_laws.register(spec.get("own_laws"))  # so their formulas can be shown
    prov = question["body"].get("provenance") or {}
    verdicts = [e for e in entries if e["kind"] == "verdict"]
    final = verdicts[-1] if verdicts else None
    number = question["body"].get("questions_asked_before", 0) + 1

    lines = [f"# {question['body']['title']}", ""]
    if final is None:
        lines += ["**No verdict yet**: the question has not reached its first verdict.", ""]
    else:
        body = final["body"]
        law = body.get("law")
        headline = f"**Verdict: {body['verdict']}**"
        if law:
            headline += f": {law}, `{formula(law)}`"
        elif body.get("leading"):
            headline += f" (leading: {body['leading']})"
        lines += [headline, "", body["note"] + ".", ""]
        if law:
            lines += [*_answer(body, law)[:-1], _reach(entries, law, body, spec["x"]), ""]
        if body["verdict"] == "none fits" and spec.get("data", "values") == "values":
            lines += [
                "Settings can be tied together without following a law: `lab relate` on the same "
                "question looks for that, and for the setting that would settle one you name.",
                "",
            ]

    lines += [
        "| | |",
        "| --- | --- |",
        f"| Question | `{spec['id']}`, ledger entry {question['seq']} {_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} |",
        f"| Laws considered | {', '.join(spec['laws'])} |",
        *_own_laws_row(spec),
        f"| Code | {_code(prov)} |",
        f"| Records | `{question['body'].get('records_file') or '-'}` |",
        f"| Questions in this ledger | {len(ledger.questions())} (this was number {number}); "
        "every one asked is counted, since asking many questions turns up chance fits |",
    ]
    if final is not None:
        lines.append(f"| Runs of the experiment | {_fmt(final['body'].get('runs'))} |")
    lines.append("")

    for observation in (e for e in entries if e["kind"] == "observations"):
        if observation["body"]["role"] == "fit" and observation["body"]["round"] == 0:
            lines += ["## The fit settings", ""]
            lines += _data_table(observation["body"], spec)
    for verdict in verdicts:
        lines += _round(ledger, verdict, spec)

    lines += CHECKING
    return "\n".join(lines)


def _reach(entries: list[dict], law: str, body: dict, x: str) -> str:
    """How far out a named law has been tested, and what that does not say."""
    seen = [
        row["x"] for e in entries if e["kind"] == "observations" for row in e["body"]["rows"]
        if row.get("complete")
    ]  # fmt: skip
    text = f"- Tested between {x} = {_at(min(seen))} and {_at(max(seen))}. "
    if body.get("confirms"):
        return text + f"The furthest was kept aside until {law} had been named."
    return text + (
        "Nothing here says it goes on beyond that: when the true law is not among those "
        "considered, a wrong one often holds over the range tested and fails soon after. "
        "`confirm_at` in the question keeps a further setting aside for a last test."
    )


def _answer(body: dict, law: str) -> list[str]:
    fit = (body.get("fits") or {}).get(law)
    combined = (body.get("combined_fits") or {}).get(law)
    test = next((t for t in body.get("tests", []) if t["law"] == law), None)
    lines = []
    if fit:
        lines.append(f"- Fitted to the fit settings (what was pre-registered): {_constants(fit)}.")
    if combined:
        lines.append(f"- Refitted to every measured setting: {_constants(combined)}.")
    if test and test.get("m"):
        lines.append(
            f"- Held out: {test['inside']} of {test['m']} settings inside the 95% band; joint "
            f"test p = {_fmt(test['p'], 2)}."
        )
    robust = body.get("robustness") or []
    if robust:
        lines.append(_robustness(robust, "smallest settings dropped, each setting left out"))
    return [*lines, ""]


def _data_table(body: dict, spec: dict) -> list[str]:
    if spec.get("data", "values") != "values":
        what, size = (
            ("successes", "trials") if spec["data"] == "successes" else ("counts", "exposure")
        )
        lines = [
            f"| {spec['x']} | Runs | {what.capitalize()} | {size.capitalize()} | Proportion "
            "| Failed | Note |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in body["rows"]:
            lines.append(
                f"| {_at(row['x'])} | {row['n']} | {_fmt(row.get('total'))} | "
                f"{_fmt(row.get('size'))} | {_fmt(row['y'])} | {row['failed']} | "
                f"{row['note'] or ''} |"
            )
        return [*lines, ""]
    lines = [
        f"| {spec['x']} | Runs | {spec['y']} (mean) | Scatter of the runs (sd) | Failed | Note |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in body["rows"]:
        within, n = row.get("within"), row.get("n") or 0
        scatter = _fmt(math.sqrt(within / (n - 1))) if within is not None and n >= 2 else "-"
        if row.get("se") is not None:
            scatter = f"± {_fmt(row['se'])} (given)"
        lines.append(
            f"| {_at(row['x'])} | {n} | {_fmt(row['y'])} | {scatter} | "
            f"{row['failed']} | {row['note'] or ''} |"
        )
    return [*lines, ""]


LOG_SCALE_CAUTION = (
    "The runs' scatter does not keep pace with the value (as a share of it, it falls where the "
    "value is large; a power of -2 on this scale is scatter of one fixed size). On the log "
    "scale a setting's value is the mean of its runs' logs, which then lies below the log of "
    "their mean by more where the values are small than where they are large, and can bend a "
    'law. `space = "linear"` in the question fits the plain means instead.'
)


def _log_scale_caution(space: str | None, power, p=None) -> list[str]:
    """A warning when the log scale was used for runs whose scatter is not a share of the
    value: the fitted power of the mean their variance follows is -1.5 or below (and, where it
    was tested, differs from 0 at the 1% level)."""
    if space != "log" or power is None or power > -1.5 or (p is not None and p >= 0.01):
        return []
    return [f"**The log scale may not suit these runs.** {LOG_SCALE_CAUTION}", ""]


def _scatter_note(scatter: dict, space: str | None = None) -> list[str]:
    """Whether the runs' scatter follows the setting's mean, and what was done about it."""
    p, power = scatter.get("trend_p"), scatter.get("power")
    if p is None or power is None:
        return []
    return [*_scatter_lines(scatter, p, power), *_log_scale_caution(space, power, p)]


def _scatter_lines(scatter: dict, p, power) -> list[str]:
    ratio = scatter.get("sd_ratio")
    spread = f"; largest standard deviation {_fmt(ratio, 2)} times the smallest" if ratio else ""
    seen = (
        f"over {scatter.get('settings', '?')} settings a run's variance goes as its setting's "
        f"mean to the power {_fmt(power, 2)} ± {_fmt(scatter.get('power_se'), 2)} (0: the "
        f"settings scatter alike on the fit scale; p = {_fmt(p, 2)} for that){spread}"
    )
    if scatter.get("mode") == "varying":
        return [f"Scatter of the runs: {seen}. The errors let the variance follow the mean.", ""]
    if p < 0.01:
        return [
            f"**The runs do not scatter alike at every setting**: {seen}. The question asked "
            'for pooled errors (`scatter = "pooled"`), one variance over every setting, which is '
            "then too long where the runs agree closely and too short where they do not, and a "
            "true law can fail its held-out test at the noisy end. Leaving `scatter` out lets "
            "the variance follow the mean.",
            "",
        ]
    return [f"Scatter of the runs: {seen}.", ""]


def _closeness(close: dict | None) -> list[str]:
    """How close each law's recorded predictions came to the held-out settings' true values."""
    if not close:
        return []
    lines = [
        "### How close each law came",
        "",
        "Each held-out setting's own runs say where its true value lies; with every setting "
        f"at once ({close['level']:.0%}: Student's t, the level shared out over the "
        f"{close['settings']} settings), a law's bound is how far its recorded predictions can "
        "be from the truth: its miss, plus that. The bounds of every law hold together.",
        "",
        "| Law | Largest miss (predicted against measured) | Bound, at every held-out setting |",
        "| --- | --- | --- |",
    ]
    for entry in close["laws"]:
        still = ", ".join(
            (f"{w['group']}: " if "group" in w else "") + f"{w['label']:g}"
            for w in entry.get("silent") or []
        )
        but = f", but for {still}, of which it said nothing" if still else ""
        lines.append(
            f"| {entry['law']} | {_share(entry['worst_miss'], signed=True)} | "
            f"{_share(entry['bound'])}{but} |"
        )
    return [*lines, ""]


def _share(value: float | None, signed: bool = False) -> str:
    """A share of the value as a percentage, or as so many times the value when it is large. The
    ledger holds None for a share without end: where y itself may be 0."""
    if value is None or not math.isfinite(value):
        return "no finite bound (a setting's value too uncertain)"
    if abs(value) >= 10:
        return f"{1 + value:,.0f} times the value" if value > 0 else "below zero"
    return f"{value:+.1%}" if signed else f"{value:.1%}"


def _round(ledger: Ledger, verdict: dict, spec: dict) -> list[str]:
    body = verdict["body"]
    round_no = body["round"]
    cites = body.get("cites") or {}
    last = f", the confirmation of {body['confirms']}" if body.get("confirms") else ""
    lines = [f"## Round {round_no}{last}: {body['verdict']}", ""]
    plan = ledger.get(cites["plan"]) if cites.get("plan") else None
    ranking = (plan["body"]["ranking"] if plan else body.get("ranking")) or {}
    fits = (plan["body"]["fits"] if plan else body.get("fits")) or {}
    if ranking:
        space = plan["body"]["space"] if plan else body.get("space", "?")
        fit_labels = plan["body"]["fit_labels"] if plan else []
        lines += [
            f"### Fits to {len(fit_labels) or '?'} settings ({space} space)",
            "",
            f"{ranking.get('note', '')}.",
            "",
            "| Law | ΔBIC | Constants | R² | Eligible |",
            "| --- | --- | --- | --- | --- |",
        ]
        for entry in ranking.get("entries", []):
            fit = fits.get(entry["name"])
            eligible = "yes" if entry["eligible"] else f"no: {entry['reason']}"
            lines.append(
                f"| {entry['name']} | {_fmt(entry['delta_bic'], 2)} | {_constants(fit)} | "
                f"{_r2(entry)} | {eligible} |"
            )
        lines.append("")
        lines += _scatter_note((plan["body"].get("scatter") if plan else None) or {}, space)
    if plan and plan["body"].get("chosen"):
        chosen = _list(plan["body"]["chosen"])
        names = plan["body"]["contenders"]
        why = (
            f"where {', '.join(names)} disagree most"
            if len(names) > 1
            else f"the furthest from anything fitted ({names[0]} is the only law in play)"
        )
        if plan["body"].get("confirms"):
            why = f"kept aside by the question to confirm {plan['body']['confirms']}"
        lines += [f"Held-out settings chosen: {spec['x']} = {chosen}, {why}.", ""]
        lines += _left_out(plan, spec)
    design = plan["body"].get("design") if plan else None
    if design:
        a, b = design["pair"]
        expected = _fmt(design["expected_delta_bic"], 2)
        if design["sufficient"]:
            lines += [
                f"Can these settings decide between {a} and {b}? Yes, in expectation: a BIC "
                f"difference of {expected} over all {design['n_settings']} settings, against a "
                f"margin of {_fmt(design['margin'])}.",
                "",
            ]
        else:
            more = (
                f"about {_fmt(design['repeat_factor'], 2)}x the repeats would reach it"
                if design.get("repeat_factor")
                else "no number of repeats at these settings would"
            )
            lines += [
                f"Can these settings decide between {a} and {b}? Not in expectation: a BIC "
                f"difference of {expected} over all {design['n_settings']} settings, against a "
                f"margin of {_fmt(design['margin'])}; {more}. The round can still reject "
                "laws, but is unlikely to name one.",
                "",
            ]
    predictions = [ledger.get(h) for h in cites.get("predictions", [])]
    run = ledger.get(cites["run_started"]) if cites.get("run_started") else None
    if predictions and run:
        lines += [
            f"### Predictions, recorded before the run (entry {run['seq']}) started",
            "",
            f"| Law | {spec['x']} | Predicted | 95% band | Entry |",
            "| --- | --- | --- | --- | --- |",
        ]
        for p in predictions:
            pb = p["body"]
            for i, label in enumerate(pb["labels"]):
                lines.append(
                    f"| {pb['law']} | {_at(label)} | {_fmt(pb['y'][i])} | "
                    f"{_band(pb['low'][i], pb['high'][i])} | {p['seq']} "
                    f"{_short(p['hash'])} |"
                )
        lines.append("")
    held = ledger.get(cites["heldout_observations"]) if cites.get("heldout_observations") else None
    if held:
        lines += ["### Held-out measurements", ""]
        lines += _data_table(held["body"], spec)
    tests = body.get("tests") or []
    if tests:
        lines += [
            "### Held-out tests",
            "",
            "| Law | Result | p (joint test) | Inside 95% band |",
            "| --- | --- | --- | --- |",
        ]
        for t in tests:
            lines.append(f"| {t['law']} | {t['status']} | {_fmt(t['p'], 2)} | {_inside(t)} |")
        source = {t.get("errors") for t in tests if t.get("errors")}
        reference = sorted({t.get("reference") for t in tests if t.get("reference")})
        if "runs" in source:
            lines.append(
                "\nThe errors come from the scatter of the runs about their own setting's mean, "
                "pooled over the fit settings, and each test allows for how few runs that is "
                f"({', '.join(reference)})."
            )
        if "varying" in source:
            lines.append(
                "\nThe errors come from the scatter of the runs about their own setting's mean, "
                "with a variance that follows the setting's mean (fitted to the fit settings' "
                "runs and the held-out settings' runs together), and each test's p was found by "
                "simulating the whole procedure under the law."
            )
        if "scatter" in source:
            why = _without_errors((row.get("n") or 0) > 1 for row in held["body"]["rows"])
            lines.append(
                f"\nThe measurements carry no errors of their own ({why}), so each law was tested "
                "against the scatter of the fitted points about it."
            )
        if "tallies" in source:
            lines.append(
                "\nEach run is a tally: the laws were fitted by binomial or Poisson likelihood, "
                "with the extra variation between runs estimated from the runs, and each test's p "
                "found by simulating the held-out tallies under the law."
            )
        if "given" in source:
            lines.append("\nThe errors are the ones each measurement reported, taken as exact.")
        after = _scatter_note(body.get("scatter") or {}, body.get("space"))  # with held-out runs
        if after:
            lines += ["", *after[:-1]]
        skipped = [_at(s) for s in sorted({float(s) for t in tests for s in t.get("skipped", [])})]
        if skipped:
            lines.append(f"\nNot tested (a run failed there): {spec['x']} = {', '.join(skipped)}.")
        lines += [*_notes(tests), ""]
    lines += _closeness(body.get("closeness"))
    combined = body.get("combined_ranking")
    if combined:
        lines += [
            "### Laws that passed, refitted to every setting",
            "",
            "| Law | ΔBIC | Constants |",
            "| --- | --- | --- |",
        ]
        for entry in combined.get("entries", []):
            fit = (body.get("combined_fits") or {}).get(entry["name"])
            lines.append(f"| {entry['name']} | {_fmt(entry['delta_bic'], 2)} | {_constants(fit)} |")
        lines.append("")
    context = body.get("all_data_ranking")
    if context:
        lines += [
            "### Context: every law refitted to every setting",
            "",
            "Not part of the verdict, which rests on the pre-registered predictions. It shows "
            "whether a rejected law fails in shape or only in its reach beyond the fit "
            "settings.",
            "",
            "| Law | ΔBIC | Constants | Eligible |",
            "| --- | --- | --- | --- |",
        ]
        for entry in context.get("entries", []):
            fit = (body.get("all_data_fits") or {}).get(entry["name"])
            eligible = "yes" if entry["eligible"] else f"no: {entry['reason']}"
            lines.append(
                f"| {entry['name']} | {_fmt(entry['delta_bic'], 2)} | {_constants(fit)} | "
                f"{eligible} |"
            )
        lines.append("")
    robust = body.get("robustness") or []
    if robust:
        lines += [
            "### Robustness",
            "",
            "| Variant | Leading law | Verdict | Same law |",
            "| --- | --- | --- | --- |",
            *_variants(robust),
            "",
        ]
    lines += [f"Verdict entry {verdict['seq']} {_short(verdict['hash'])}.", ""]
    return lines
