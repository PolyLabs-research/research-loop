"""Reports: a question's story in Markdown, rebuilt from the ledger alone.

Every number in a report is read from ledger entries, and every prediction is shown with the
entry that recorded it, so a reader can check that it was written before the run that tested it
(`lab verify` does that mechanically).
"""

from __future__ import annotations

import math

import numpy as np
from kepler import LAWS

from research_loop.ledger import Ledger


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
        if abs(value) < 1e-12:
            return "0"
        if abs(value) >= 1e6 or abs(value) < 1e-3:
            return f"{value:.{digits}g}"
        return np.format_float_positional(
            value, precision=digits, unique=False, fractional=False, trim="-"
        )
    return str(value)


def _short(digest: str | None) -> str:
    return f"`{digest[:12]}`" if digest else "-"


def formula(law: str) -> str:
    return "y = " + (LAWS[law].formula if law in LAWS else law)


def _constants(fit: dict | None) -> str:
    if not fit or not fit.get("params"):
        return "-"
    parts = []
    for name, value in fit["params"].items():
        error = (fit.get("stderr") or {}).get(name)
        parts.append(f"{name} = {_fmt(value, 4)} ± {_fmt(error, 2)}")
    return ", ".join(parts)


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


def render(ledger: Ledger, question_hash: str) -> str:
    entries = entries_for(ledger, question_hash)
    question = entries[0]
    spec = question["body"]["spec"]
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
            lines += _answer(body, law)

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
    lines += [
        "| | |",
        "| --- | --- |",
        f"| Question | `{spec['id']}`, ledger entry {question['seq']} {_short(question_hash)} |",
        f"| Asked | {question['time']} |",
        f"| x, y | {spec['x']}; {spec['y']} |",
        f"| Experiment | {_experiment(spec)} |",
        f"| Laws considered | {', '.join(spec['laws'])} |",
        f"| Code | {commit}; Python {prov.get('python', '?')}{'; ' + code if code else ''} |",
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

    lines += [
        "## Checking this report",
        "",
        "`lab verify <lab>` checks that no ledger entry was edited, that every prediction was "
        "written before the run that tested it and that every held-out record was appended "
        "after it, and, for an experiment that gives the same result for the same x and seed, "
        "makes sample records again to confirm they come out the same.",
        "",
    ]
    return "\n".join(lines)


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
        agree = sum(v["agrees"] for v in robust)
        lines.append(
            f"- Robustness: {agree} of {len(robust)} reduced fits (smallest settings dropped, "
            "each setting left out) lead with the same law."
        )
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
                f"| {_fmt(row['x'])} | {row['n']} | {_fmt(row.get('total'))} | "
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
            f"| {_fmt(row['x'])} | {n} | {_fmt(row['y'])} | {scatter} | "
            f"{row['failed']} | {row['note'] or ''} |"
        )
    return [*lines, ""]


def _scatter_note(scatter: dict) -> list[str]:
    """Whether the runs' scatter follows the setting's mean, and what was done about it."""
    p, power = scatter.get("trend_p"), scatter.get("power")
    if p is None or power is None:
        return []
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


def _round(ledger: Ledger, verdict: dict, spec: dict) -> list[str]:
    body = verdict["body"]
    round_no = body["round"]
    cites = body.get("cites") or {}
    lines = [f"## Round {round_no}: {body['verdict']}", ""]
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
                f"{_fmt(entry['r2'], 4)} | {eligible} |"
            )
        lines.append("")
        lines += _scatter_note((plan["body"].get("scatter") if plan else None) or {})
    if plan and plan["body"].get("chosen"):
        chosen = ", ".join(_fmt(float(c)) for c in plan["body"]["chosen"])
        names = plan["body"]["contenders"]
        why = (
            f"where {', '.join(names)} disagree most"
            if len(names) > 1
            else f"the furthest from anything fitted ({names[0]} is the only law in play)"
        )
        lines += [f"Held-out settings chosen: {spec['x']} = {chosen}, {why}.", ""]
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
                    f"| {pb['law']} | {_fmt(float(label))} | {_fmt(pb['y'][i])} | "
                    f"{_fmt(pb['low'][i])} to {_fmt(pb['high'][i])} | {p['seq']} "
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
            inside = f"{t['inside']} of {t['m']}" if t["m"] else "-"
            lines.append(f"| {t['law']} | {t['status']} | {_fmt(t['p'], 2)} | {inside} |")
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
            lines.append(
                "\nThe measurements carry no errors of their own (one run per setting), so each "
                "law was tested against the scatter of the fitted points about it."
            )
        if "tallies" in source:
            lines.append(
                "\nEach run is a tally: the laws were fitted by binomial or Poisson likelihood, "
                "with the extra variation between runs estimated from the runs, and each test's p "
                "found by simulating the held-out tallies under the law."
            )
        if "given" in source:
            lines.append("\nThe errors are the ones each measurement reported, taken as exact.")
        after = _scatter_note(body.get("scatter") or {})  # with the held-out settings' runs
        if after:
            lines += ["", *after[:-1]]
        skipped = sorted({_fmt(float(s)) for t in tests for s in t.get("skipped", [])})
        if skipped:
            lines.append(f"\nNot tested (a run failed there): {spec['x']} = {', '.join(skipped)}.")
        lines.append("")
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
        ]
        for v in robust:
            lines.append(
                f"| {v['variant']} | {v['leading'] or '-'} | {v['verdict']} | "
                f"{'yes' if v['agrees'] else 'NO'} |"
            )
        lines.append("")
    lines += [f"Verdict entry {verdict['seq']} {_short(verdict['hash'])}.", ""]
    return lines
