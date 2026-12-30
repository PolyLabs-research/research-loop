"""The `lab` command.

    lab ask QUESTION.toml [--lab DIR] [--workers N]   run the experiment, analyse it, report
    lab go QUESTION.toml --runs N [--minutes M]   go on by itself: choose what to measure next,
                                                  measure it, and stop when settled or spent
    lab relate QUESTION.toml [--targets 176,104] [--check]   which settings tell about which others,
                                                  and what to measure to know y at the targets
    lab report [--lab DIR] [--question ID]        rebuild a question's report from the ledger
    lab laws                                      the laws a question may name
    lab selfcheck [--replicates N] [--out FILE]   the loop against laws it was not told

    lab init DIR [--title T]                      a new project: protocol, plan, decisions, ledgers
    lab data add NAME PATH [--note ..] [--seen ..]   take a file or directory in (sizes, hashes)
    lab data split NAME --by row|key|file|order --heldout 0.3 [--tranches 3] [--key COL]
    lab data show                                 sources, their parts, and what has been spent
    lab seeds claim COUNT --for PURPOSE           fresh seed numbers for a registered run
    lab new NAME                                  studies/NAME with a look.py and a study.py
    lab register DIR | run DIR | resume DIR       a study's steps (as `python study.py ...`)
    lab verify [DIR] [--rerun N] [--sizes-only]   check one study, or the whole project
    lab status                                    every study's state and the data account

Exit status: 0 when the command did its job, 1 when `verify` found a problem, 2 for a request
that cannot be met.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from datetime import date
from importlib import resources
from pathlib import Path

from research_loop import data
from research_loop import study as studies
from research_loop.ledger import Ledger, LedgerError, canonical, check_order, clean, record_lines
from research_loop.project import MARKER, Project, ProjectError, find, git, need
from research_loop.provenance import experiment_sha256, provenance, relocated

TEMPLATES = {
    "CLAUDE.md.tmpl": "CLAUDE.md",
    "README.md.tmpl": "README.md",
    "lab.toml.tmpl": MARKER,
    "gitignore.tmpl": ".gitignore",
    "pyproject.toml.tmpl": "pyproject.toml",
    "docs/plan.md.tmpl": "docs/plan.md",
    "docs/decisions.md.tmpl": "docs/decisions.md",
    "docs/STATUS.md.tmpl": "docs/STATUS.md",
    "docs/data.md.tmpl": "docs/data.md",
    "questions/example.toml.tmpl": "questions/example.toml",
    "questions/experiment.py.tmpl": "questions/experiment.py",
}
STUDY_TEMPLATES = {"study/look.py.tmpl": "look.py", "study/study.py.tmpl": "study.py"}


def _fill(template: str, values: dict[str, str]) -> str:
    text = resources.files("research_loop").joinpath("templates", template).read_text()
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def _tool_checkout() -> Path | None:
    """The checkout this package runs from, when it is one (an editable install)."""
    root = Path(__file__).resolve().parents[2]
    return root if (root / "pyproject.toml").is_file() else None


def cmd_init(args) -> int:
    root = args.directory.resolve()
    if (root / MARKER).exists():
        raise ProjectError(f"{root} is already a project")
    root.mkdir(parents=True, exist_ok=True)
    slug = "".join(c if c.isalnum() else "-" for c in root.name.lower()).strip("-") or "project"
    checkout = _tool_checkout()
    values = {
        "title": args.title or root.name,
        "slug": slug,
        "date": date.today().isoformat(),
        "tool_source": (
            f'research-loop = {{ path = "{checkout}", editable = true }}'
            if checkout
            else "# research-loop: name where it is installed from"
        ),
    }
    written = []
    for template, target in TEMPLATES.items():
        path = root / target
        if path.exists():
            continue  # never overwrite what is already there
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_fill(template, values))
        written.append(target)
    (root / "studies").mkdir(exist_ok=True)
    (root / "data").mkdir(exist_ok=True)
    (root / "lab").mkdir(exist_ok=True)
    if git(root, "rev-parse", "--git-dir").returncode != 0:
        git(root, "init", "-q", "-b", "main")
    print(json.dumps({"project": str(root), "written": written}))
    return 0


def cmd_data(args) -> int:
    project = need()
    if args.action == "add":
        entry = data.add(project, args.name, args.path, note=args.note, seen=args.seen)
        body = entry["body"]
        print(
            json.dumps(
                {k: body[k] for k in ("name", "path", "format", "bytes")}
                | {"files": len(body["files"])}
            )
        )
    elif args.action == "split":
        entry = data.split(
            project, args.name, args.by, args.heldout, args.tranches, key=args.key, units=args.units
        )
        print(json.dumps(entry["body"]))
    else:
        print(_data_table(project))
    return 0


def _data_table(project: Project) -> str:
    book = data.ledger(project)
    lines = []
    for entry in book.of("source"):
        src = data.Source(project, entry["body"]["name"])
        body = src.body
        lines.append(
            f"{src.name}: {body['format']}, {len(body['files'])} file(s), {body['bytes']:,} bytes"
        )
        if src.split is None:
            lines.append("    not split: all of it is open")
            continue
        counts = src.split.get("rows_in") or {}
        for part in src.parts:
            state = src.state(part)
            who = f" by {state['study']}" if state["study"] else ""
            size = f"{counts[part]:,} units" if part in counts else "size not counted"
            lines.append(f"    {part:<11} {size:<18} {state['state']}{who}")
    for entry in book.of("seeds"):
        body = entry["body"]
        lines.append(f"seeds {body['first']:,} to {body['last']:,}: {body['purpose']}")
    return "\n".join(lines) or "no data taken in yet (lab data add NAME PATH)"


def cmd_seeds(args) -> int:
    entry = data.claim_seeds(need(), args.count, args.purpose)
    print(json.dumps(entry["body"]))
    return 0


def cmd_new(args) -> int:
    project = need()
    directory = project.studies / args.name
    if directory.exists():
        raise ProjectError(f"{directory} already exists")
    directory.mkdir(parents=True)
    values = {"name": args.name, "date": date.today().isoformat()}
    for template, target in STUDY_TEMPLATES.items():
        (directory / target).write_text(_fill(template, values))
    print(
        json.dumps(
            {"study": project.relative(directory), "written": list(STUDY_TEMPLATES.values())}
        )
    )
    return 0


def _load(directory: Path) -> studies.Study:
    study = studies.load(directory)
    if study is None:
        raise ProjectError(f"{directory} holds no study (a study.py that defines STUDY)")
    return study


def cmd_step(args) -> int:
    studies.main(_load(args.directory), [args.command, "--workers", str(args.workers)])
    return 0


def verify_study(directory: Path, rerun: int) -> dict:
    """Problems and warnings for one study's ledger, records and data."""
    path = directory / "ledger.jsonl"
    out = {
        "study": str(directory),
        "entries": 0,
        "problems": [],
        "warnings": [],
        "reruns": {"checked": 0, "identical": 0},
    }
    if not path.is_file():
        out["warnings"].append("not registered yet")
        return out
    ledger = Ledger(path)
    out["entries"] = len(ledger)
    out["problems"] += ledger.verify() + check_order(ledger, directory)
    if not ledger.questions():
        return out
    question = ledger.questions()[0]
    started = ledger.of("run_started")
    for entry in [question, *started]:
        state = (entry["body"].get("provenance") or {}).get("project") or {}
        if state.get("dirty"):
            out["warnings"].append(f"entry {entry['seq']} was written from an uncommitted tree")
    uses = question["body"].get("uses") or []
    project = find(directory)
    if uses and project is None:
        out["problems"].append("the study uses held-out data but is not inside a project")
    elif uses:
        out["problems"] += data.check_uses(
            project,
            project.relative(directory),
            question["hash"],
            started[0]["hash"] if started else None,
            uses,
        )
    lines = record_lines(directory / question["body"].get("records_file", "records.jsonl"))
    if rerun and lines:
        try:
            study = studies.load(directory)
        except Exception as exc:  # whatever the study's own module raises on import
            out["warnings"].append(f"study.py did not load ({type(exc).__name__}: {exc})")
            study = None
        if study is None or study.rerun is None:
            out["warnings"].append("the study names no `rerun`, so its records were not made again")
        else:
            sample = random.Random(question["hash"]).sample(lines, min(rerun, len(lines)))
            different = 0
            for _, _, line in sample:
                out["reruns"]["checked"] += 1
                same = canonical(study.rerun(json.loads(line))).encode() == line
                out["reruns"]["identical"] += same
                different += not same
            if different:
                out["problems"].append(
                    f"{different} record(s) made again differ from the stored ones"
                )
    return out


def cmd_verify(args) -> int:
    project_problems: list[str] = []
    labs: list[dict] = []
    results: list[dict] = []
    if args.directory is not None:
        directory = args.directory.resolve()
        if _is_lab(directory):
            labs = [verify_lab(directory, args.rerun)]
        else:
            results = [verify_study(directory, args.rerun)]
    else:
        project = need()
        book = data.ledger(project)
        project_problems = [f"data ledger: {p}" for p in book.verify()]
        for entry in book.of("source"):
            src = data.Source(project, entry["body"]["name"])
            project_problems += src.changed(hash_contents=not args.sizes_only)
        if _is_lab(project.root / "lab"):
            labs = [verify_lab(project.root / "lab", args.rerun)]
        results = [verify_study(d, args.rerun) for d in project.study_dirs()]
    failed = bool(project_problems) or any(r["problems"] for r in [*labs, *results])
    print(
        json.dumps(
            {"ok": not failed, "project": project_problems, "questions": labs, "studies": results},
            indent=1,
        )
    )
    return 1 if failed else 0


def cmd_status(args) -> int:
    project = need()
    print(f"{project.config.get('title', project.root.name)}  ({project.root})\n")
    print("Data")
    print("  " + _data_table(project).replace("\n", "\n  "))
    print("\nQuestions")
    lab = project.root / "lab" / "ledger.jsonl"
    asked = Ledger(lab).questions() if lab.is_file() else []
    ledger = Ledger(lab) if asked else None
    for q in asked:
        verdicts = [v for v in ledger.of("verdict") if v["body"].get("question") == q["hash"]]
        if not verdicts:
            state = "asked, no verdict yet (ask again to carry on)"
        else:
            body = verdicts[-1]["body"]
            state = body["verdict"] + (f": {body['law']}" if body.get("law") else "")
            state += "" if body.get("final") else " so far (ask again to carry on)"
        name = ("  " if q["body"].get("parent") else "") + q["body"].get("id", "?")
        print(f"  {name:<40} {state}")  # one group's part of a question sits under it
    if not asked:
        print("  none asked yet (lab ask questions/NAME.toml)")
    if asked and ledger.of("finding"):
        from research_loop import findings, writeup

        print("\nFindings")
        for n, e in sorted(findings.latest(ledger).items()):
            b = e["body"]
            by = f" by F{b['by']}" if b.get("by") else ""
            print(f"  F{n:<4} {writeup.headline(ledger, b):<50} {b['state']}{by}")
    print("\nStudies")
    dirs = project.study_dirs()
    for directory in dirs:
        ledger = Ledger(directory / "ledger.jsonl")
        kinds = [e["kind"] for e in ledger.entries]
        if "verdict" in kinds:
            body = ledger.of("verdict")[-1]["body"]
            if "held" in body:
                state = (
                    f"judged: {body['held']} of {body['predictions']} held, "
                    f"{body['failed']} failed, {body['not_tested']} not tested"
                )
            else:
                state = "judged"
        elif "run_started" in kinds:
            state = "running, or stopped before its verdict (resume)"
        elif kinds:
            state = f"registered: {kinds.count('prediction')} predictions, not yet run"
        else:
            state = "drafted, nothing registered"
        print(f"  {project.relative(directory):<40} {state}")
    if not dirs:
        print("  none yet (lab new NAME)")
    return 0


# -- the discovery loop


def _stderr(message: str) -> None:
    print(f"lab: {message}", file=sys.stderr, flush=True)


def _lab_dir(given: Path | None, near: Path) -> Path:
    """Where a question's ledger, records and reports go: the project's `lab/`, or a `lab/`
    beside the question file when it is not in a project."""
    if given is not None:
        return given.resolve()
    project = find(near)
    return (project.root if project else near.resolve().parent) / "lab"


def _final(ledger: Ledger, question_entry: dict) -> dict | None:
    for entry in ledger.of("verdict"):
        if entry["body"].get("question") == question_entry["hash"] and entry["body"].get("final"):
            return entry
    return None


def _asked(path: Path):
    """The question in a file; what stands there and changes nothing is said."""
    from research_loop.question import Question

    question = Question.from_toml(path)
    for said in question.astray():
        _stderr(f"{path.name}: {said}")
    return question


def cmd_ask(args) -> int:
    from research_loop.experiment import experimenter_for
    from research_loop.loop import AWAITING, ask
    from research_loop.question import as_asked
    from research_loop.report import render

    question = _asked(args.question)
    lab = _lab_dir(args.lab, args.question)
    ledger = Ledger(lab / "ledger.jsonl")
    earlier = [q for q in ledger.questions() if q["body"].get("id") == question.id]
    resume = None
    if earlier and not args.again:
        last = earlier[-1]
        same = as_asked(last["body"].get("spec") or {}) == as_asked(clean(question.to_dict()))
        done = _final(ledger, last)
        if same and done:
            _stderr(
                f"{question.id} is already answered (entry {done['seq']}); --again asks it anew"
            )
            resume = last
        elif same:
            _stderr(f"carrying on with {question.id} (entry {last['seq']})")
            resume = last
        elif not done:
            raise ProjectError(
                f"{question.id} has changed since it was asked and is not finished: give the "
                "changed question a new id, or ask with --again to start it afresh"
            )
    seq = resume["seq"] if resume else len(ledger)
    project = find(args.question)
    made_by = {**provenance(project.root if project else args.question.resolve().parent),
               "experiment_sha256": experiment_sha256(question.experiment)}  # fmt: skip

    def make(q, number: int):
        """The experimenter for a question (or one group's part of it) and its records file."""
        records = f"records/{q.id}-{number}.jsonl"
        made = experimenter_for(
            q,
            lab / records,
            args.workers,
            progress=_stderr,
            results=lab / "results" / f"{q.id}.csv",
        )
        return made, records

    extra = {}
    if question.groups:
        from research_loop.groups import ask_groups

        outcome = ask_groups(question, make, ledger, provenance=made_by, log=_stderr, resume=resume)
        extra = {
            "pooled": not outcome.groups,
            "groups": {g: {"verdict": o.verdict, "law": o.law} for g, o in outcome.groups.items()},
            "sharing": outcome.sharing,
        }
    else:
        experimenter, records_file = make(question, seq)
        outcome = ask(
            question,
            experimenter,
            ledger,
            provenance=made_by,
            records_file=records_file,
            log=_stderr,
            resume=resume,
        )
    report = lab / "reports" / f"{question.id}-{seq}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(render(ledger, outcome.question_hash))
    if outcome.verdict == AWAITING:
        print(outcome.note, file=sys.stderr)
    print(
        json.dumps(
            {
                "question": question.id,
                "verdict": outcome.verdict,
                "law": outcome.law,
                "note": outcome.note,
                "rounds": outcome.rounds,
                "runs": outcome.runs,
                **extra,
                "report": str(report),
                "ledger": str(ledger.path),
            },
            indent=1,
        )
    )
    return 0


GO_HELP = """\
Go on by itself: choose which data to make next, make them, judge them, and stop when the question
is settled or when nothing that can be paid for would settle it.

The question file needs an experiment and the settings the loop may use:

    id = "boil-time"
    x = "volume (ml)"
    y = "time to boil (s)"
    range = [100, 3000]              # or a third number, a step: [100, 3000, 50]

    [experiment]
    kind = "function"                # or command, table, manual
    function = "experiment.py:run"   # run(x, seed) -> a number

Useful besides: laws = ["power", "linear"] (what to ask about; the loop's own curves are always
compared), repeats = 10 (runs a setting gets at a time), tolerance = 0.05 (how well y is to be
known; 0.1 when left out), title, reproducible = false (the same x and seed do not give the same y),
space = "linear" (y is the plain average of the runs; left out, it is their geometric mean when
every value is above zero), every = true (for an outcome that repeats exactly: measure every setting
of the range). [experiment] files = ["params.json"] names files that the experiment reads. A table
with no range in the question is taken to be finished: it is answered from its own rows, needs no
--runs, and one reading a setting will do.

Four answers: "found" (a law is named), "known" (y is known to the tolerance everywhere in the
range: whichever law is right; or, when no law fits, by the settings themselves and straight lines
between them), "inconclusive" (what it would take is said) and "none fits" (how they miss is said,
and followed up, with y as well as it could be measured).
"""


def _in_brief(asked) -> str:
    """An answer for a person at a terminal."""
    from research_loop.course import next_ones

    name = f" for {asked.question.group}" if asked.question.group else ""
    lines = [f"{asked.verdict}{name}{f': {asked.law}' if asked.law else ''}",
             f"  {asked.note}"]  # fmt: skip
    lines += [f"  - {c}" for c in asked.body.get("caveats") or []]
    trial = asked.written and asked.written.trial
    steps = next_ones(asked.body, trial.at if trial else ())  # (without what those looked into)
    steps = [f"  next: to {n['what']}: {n['price']}" for n in steps if n.get("price")]
    lines += steps[:2]
    for e in asked.body.get("expected") or []:
        lines.append(f"  expected: {e['says']}: {e['outcome']}")
    if asked.written:
        w = asked.written
        told = f"{w.entry['body']['file'].split('/')[-1].split('-')[0]}: " if w.entry else ""
        lines.append(f"  {told}{w.note}" if w.entry else f"  not written up: {w.note}")
        lines += [f"  finding: {w.files['file']}"] if w.files else []
    lines += [f"  {kind}: {path}" for kind, path in asked.files.items()]
    return "\n".join(lines)


def cmd_go(args) -> int:
    """`lab go`: research_loop.chain on a question's experiment. Each question is kept in the
    ledger as `<id>.go`, and takes over the runs already made of the same experiment, so asked
    again it goes on from where it ended."""
    from research_loop.chain import NOT_ASKED, Chain
    from research_loop.go import AWAITING, Limits, misfit

    question = _asked(args.question)
    if args.tolerance is not None and not 0 < args.tolerance < 1:
        raise ProjectError("--tolerance is a share of y, between 0 and 1: 5% is 0.05")
    limits = Limits(*(
        math.inf if told is None else told for told in (
            question.max_runs if args.runs is None else args.runs, args.minutes, args.spend)
    ))  # fmt: skip
    finished = question.kind == "table" and question.range is None  # its rows are all there is
    if math.isinf(limits.runs) and not limits.metered and not finished:
        raise ProjectError(
            "say what may be spent: --runs N, --minutes M, --spend D (for an experiment that says "
            "what each run cost), or max_runs in the file"
        )
    if limits.runs <= 0 or limits.minutes <= 0 or limits.spend <= 0:
        raise ProjectError("what may be spent has to be above 0")
    if wrong := misfit(question, limits):
        raise ProjectError(wrong)
    if finished:
        limits = Limits(0.0)
    project = find(args.question)
    chain = Chain(
        _lab_dir(args.lab, args.question), workers=args.workers, log=_stderr,
        tolerance=args.tolerance, fresh=args.fresh, again=args.again, write=not args.no_writeup,
        provenance={**provenance(project.root if project else args.question.resolve().parent),
                    "question_file": str(args.question.resolve())},
    )  # fmt: skip
    asked = chain.run(question, limits)
    for a in asked:
        if a.verdict == AWAITING:
            _stderr(a.note)
    if sys.stdout.isatty() and not args.json:
        print("\n\n".join(_in_brief(a) for a in asked))
        return 0
    missed = [a for a in asked if a.verdict == NOT_ASKED]
    first, *others = [a.summary() for a in asked]
    if question.groups:
        groups = [a.summary() for a in asked if a.question.id.endswith(".go")]
        first = {"question": question.id, "groups": groups, "note": (
            "each group was asked on its own; `lab ask` compares their constants")}  # fmt: skip
        others = [a.summary() for a in asked if not a.question.id.endswith(".go")]
    if others:
        first["asked_next"] = others
    print(json.dumps({**first, "ledger": str(chain.ledger.path)}, indent=1))
    return 1 if missed else 0


def cmd_writeup(args) -> int:
    """`lab writeup`: the last step of `lab go` for answers that it has not been done for, or with
    fresh runs for one that had none; and files of findings that were lost are made again."""
    from research_loop import findings
    from research_loop.chain import Chain
    from research_loop.go import FOUND, KNOWN, Limits, misfit
    from research_loop.taken import root_of

    lab = _lab_dir(args.lab, Path.cwd() / "x")
    if not (lab / "ledger.jsonl").is_file():
        raise ProjectError(f"there is no ledger in {lab}")
    project = find(Path.cwd())
    chain = Chain(lab, workers=args.workers, log=_stderr,
                  provenance=provenance(project.root if project else Path.cwd()))  # fmt: skip
    ledger, key, out = chain.ledger, args.question or "", []
    findings.settle(chain)
    answered = lambda q: q["body"].get("going") and chain.final(q) is not None  # noqa: E731
    settled = lambda q: chain.final(q)["body"]["verdict"] in (FOUND, KNOWN)  # noqa: E731
    if re.fullmatch(r"F\d+", key):
        there = findings.latest(ledger).get(int(key[1:]))
        if there is None:
            raise ProjectError(f"there is no finding {key} in {lab}")
        entries = [ledger.get(there["body"]["question"])]
    elif key:
        ids = {q["body"].get("id") for q in ledger.questions()}
        entries = [_find_question(ledger, f"{key}.go" if f"{key}.go" in ids else key)]
        if not answered(entries[0]) or not settled(entries[0]):
            raise ProjectError(f"{key} has no answer of `lab go` to write up")
    else:  # the last answer to each question, where that has not become a finding
        last = {q["body"]["id"]: q for q in ledger.questions() if answered(q)}.values()
        entries = [q for q in last if settled(q) and not findings.of_question(ledger, q["hash"])]
        for e in findings.latest(ledger).values():
            findings.write_files(ledger, lab, e)
        if findings.to_list(ledger):
            findings.write_list(ledger, lab)
    metered = args.minutes is not None or args.spend is not None
    if not metered and args.runs is None:
        chain.nothing_to_spend = "no runs were allowed for it"
    runs = args.runs if args.runs is not None else math.inf if metered else 0.0
    left = Limits(runs, *(math.inf if v is None else v for v in (args.minutes, args.spend)))
    for i, q in enumerate(entries):
        name = q["body"]["id"]
        try:
            asked = chain.recall(q)
            if wrong := misfit(asked.question, left):
                raise ProjectError(wrong)
            with chain.alone(root_of(name)):
                share = left.less(0, 0.0, len(entries) - i)
                written = findings.write_up(chain, asked, share, anew=True)
        except Exception as exc:  # noqa: BLE001  (one answer does not cost the others theirs)
            if key:
                raise
            _stderr(f"{name} could not be written up: {exc}")
            out.append({"question": name, "number": None, "why_not": str(exc)})
            continue
        chain.show(asked)
        left = left.less(*written.now)
        out.append({"question": name, **written.summary()})
    print(json.dumps({"written": out, "ledger": str(ledger.path)}, indent=1))
    return 0


def cmd_relate(args) -> int:
    """`lab relate`: research_loop.relations on a question's experiment and settings. It is kept
    in the ledger as a question of its own, `<id>.relations`."""
    import dataclasses

    from research_loop import relations
    from research_loop.experiment import experimenter_for
    from research_loop.report import render

    question = _asked(args.question)
    if question.groups or question.data != "values":
        raise ProjectError("lab relate takes one group's values: no groups, counts or successes")
    question = dataclasses.replace(question, id=f"{question.id}.relations")
    try:
        targets = [float(t) for t in args.targets.split(",") if t.strip()] if args.targets else []
    except ValueError:
        raise ProjectError(f"--targets wants numbers, not {args.targets!r}") from None
    lab = _lab_dir(args.lab, args.question)
    ledger = Ledger(lab / "ledger.jsonl")
    asked = {"targets": targets, "check": args.check, "max_multiplier": args.max_multiplier,
             "agree": args.agree, "tests": args.tests}  # fmt: skip
    earlier = [q for q in ledger.questions() if q["body"].get("id") == question.id]
    resume = None
    if earlier and not args.again:
        last = earlier[-1]["body"]
        if last.get("spec") == clean(question.to_dict()) and last.get("relations") == clean(asked):
            resume = earlier[-1]
            _stderr(f"carrying on with {question.id} (entry {resume['seq']})")
        elif not _final(ledger, earlier[-1]):
            raise ProjectError(
                f"{question.id} has changed since it was asked and is not finished: ask with "
                "--again to start it afresh"
            )
    seq = resume["seq"] if resume else len(ledger)
    records = f"records/{question.id}-{seq}.jsonl"
    if resume:
        records = resume["body"]["records_file"]
    project = find(args.question)
    outcome = relations.ask_relations(
        question,
        experimenter_for(
            question, lab / records, args.workers, progress=_stderr,
            results=lab / "results" / f"{question.id}.csv",
        ),
        ledger, targets=targets, check=args.check, max_multiplier=args.max_multiplier,
        agree=args.agree, tests=args.tests, records_file=records, log=_stderr, resume=resume,
        provenance={**provenance(project.root if project else args.question.resolve().parent),
                    "experiment_sha256": experiment_sha256(question.experiment)},
    )  # fmt: skip
    report = lab / "reports" / f"{question.id}-{seq}.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(render(ledger, outcome.question_hash))
    if outcome.verdict == relations.AWAITING:
        print(outcome.note, file=sys.stderr)
    print(json.dumps(clean({
        "question": question.id, "verdict": outcome.verdict,
        "relations": [r.formula() for r in outcome.relations], "note": outcome.note,
        "targets": outcome.targets, "runs": outcome.runs, "report": str(report),
        "ledger": str(ledger.path),
    }), indent=1))  # fmt: skip
    return 0


def _find_question(ledger: Ledger, key: str | None) -> dict:
    questions = ledger.questions()
    if not questions:
        raise ProjectError("the ledger holds no question")
    if key is None:  # the last question asked, not one group's part of it
        whole = [q for q in questions if not q["body"].get("parent")]
        return (whole or questions)[-1]
    for q in reversed(questions):
        if key in (q["body"].get("id"), str(q["seq"])):
            return q
    for q in reversed(questions):  # the beginning of a hash, long enough not to be a number
        if len(key) >= 6 and q["hash"].startswith(key):
            return q
    raise ProjectError(f"no question {key!r} in the ledger")


def cmd_report(args) -> int:
    from research_loop.chain import write_files

    lab = _lab_dir(args.lab, Path.cwd() / "x")
    ledger = Ledger(lab / "ledger.jsonl")
    entry = _find_question(ledger, args.question)
    print(json.dumps({k: str(v) for k, v in write_files(ledger, lab, entry).items()}))
    return 0


def cmd_laws(args) -> int:
    from kepler import GROWTH_LAWS, LAWS

    for name, law in LAWS.items():
        if law.variables == ("x",):
            default = "  (asked by default)" if name in GROWTH_LAWS else ""
            print(f"{name:<24} y = {law.formula}{default}")
    from research_loop.curves import TAKEN, WORDS

    print("\nCurves that `lab go` compares beside these, and that no question names:")
    for name in WORDS:
        if name in TAKEN:
            print(f"{name:<24} {WORDS[name]}")
    print("\nA question may add laws of its own: see research_loop.own_laws.")
    return 0


def cmd_selfcheck(args) -> int:
    from research_loop import selfcheck

    marks = selfcheck.load_thresholds(args.thresholds)
    if args.groups:
        result = selfcheck.run_group_selfcheck(marks, args.replicates, progress=_stderr)
        text = selfcheck.render_group_selfcheck(result)
    else:
        result = selfcheck.run_selfcheck(marks, args.replicates, progress=_stderr)
        text = selfcheck.render_selfcheck(result)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text)
    return 0 if result["passed"] else 1


def verify_lab(directory: Path, rerun: int) -> dict:
    """Problems and warnings for a lab directory: the ledger the discovery loop wrote, the
    order it kept, and sample records made again."""
    ledger = Ledger(directory / "ledger.jsonl")
    out = {
        "lab": str(directory),
        "entries": len(ledger),
        "questions": len(ledger.questions()),
        "problems": ledger.verify() + check_order(ledger, directory),
        "warnings": [],
        "reruns": {"checked": 0, "identical": 0},
    }
    asked = []  # (question entry, group or None, its records file)
    for q in ledger.questions():
        asked.append((q, None, q["body"].get("records_file")))
        asked += [(q, g, f) for g, f in (q["body"].get("records_files") or {}).items()]
    for q, group, records_file in asked:
        if not q["body"].get("spec") or not records_file:
            continue
        where = f"question {q['seq']} ({q['body'].get('id')})"
        where += f", group {group}" if group else ""
        _uncited(ledger, q, directory / records_file, where, out)
        once = any(
            later["seq"] > q["seq"] and not (later["body"].get("spec") or {}).get(
                "reproducible", True) and later["body"]["spec"]["experiment"] == (
                q["body"]["spec"]["experiment"]) for later in ledger.questions())  # fmt: skip
        _verify_records(q, group, directory / records_file, where, rerun, out, once)
    if ledger.of("finding") or (directory / "findings").is_dir():
        from research_loop import findings

        problems, warnings = findings.check(ledger, directory)
        out["problems"] += problems
        out["warnings"] += warnings
    return out


def _uncited(ledger: Ledger, question: dict, records: Path, where: str, out: dict) -> None:
    """Records of a finished question that no entry mentions: what a stop left behind, or a ledger
    that lost its last entries."""
    mine = [e for e in ledger.entries if e["body"].get("question") == question["hash"]]
    cited = {r["offset"] for e in mine for r in e["body"].get("records") or []
             if isinstance(r, dict)}  # fmt: skip
    runs = [e for e in mine if e["kind"] == "run_started"]
    read = {e["body"].get("run") for e in mine if e["kind"] == "observations"}
    # a question that was stopped may still have a measurement under way
    under_way = min((e["body"]["records_offset"] for e in runs if e["hash"] not in read
                     and "records_offset" in e["body"]), default=math.inf)  # fmt: skip
    if any(e["body"].get("final") for e in mine):
        under_way = math.inf
    left = sum(at not in cited and at < under_way for at, _, _ in record_lines(records))
    if left:
        out["warnings"].append(
            f"{where}: {left} records in {records.name} are in no entry (were entries cut off the "
            "end of the ledger?)"
        )


def _verify_records(
    question: dict, group: str | None, records: Path, where: str, rerun: int, out: dict,
    once: bool = False,
) -> None:  # fmt: skip
    """Sample records of a question made again, or the rows of a file compared with its records.
    `once`: a later question says of the same experiment that it does not repeat."""
    from research_loop.experiment import RowsExperimenter, experimenter_for, same_outcome, sample
    from research_loop.question import Question, QuestionError

    spec = relocated(question, records.parent.parent)
    lines = record_lines(records)
    try:
        asked = Question.from_dict(spec)
        if group:  # one group's records of a question whose groups were pooled
            asked = asked.for_group(group)
        told = (question["body"].get("going") or {}).get("results")
        results = records.parent.parent / (told or f"results/{asked.id}.csv")
        experimenter = experimenter_for(asked, records, results=results)
        if isinstance(experimenter, RowsExperimenter):
            if experimenter.rows():
                told = [json.loads(line) for _, _, line in lines]
                moved = experimenter.moved((r["x"], r["seed"], r["y"]) for r in told)
                if moved:
                    out["warnings"].append(
                        f"{where}: {experimenter.file()} is not as it was when it was read "
                        f"({moved[0]}{f', and {len(moved) - 1} more' if len(moved) > 1 else ''})"
                    )
            return
        if not rerun:
            return
        if not spec.get("reproducible", True):
            out["warnings"].append(f"{where}: not reproducible by its own account, so not rerun")
            return
        different = 0
        for _, _, line in sample(lines, rerun, question["hash"] + (group or "")):
            record = json.loads(line)
            same = same_outcome(record, experimenter.rerun(record))
            out["reruns"]["checked"] += 1
            out["reruns"]["identical"] += same
            different += not same
    except (QuestionError, OSError) as exc:
        out["warnings"].append(f"{where}: its experiment could not be run again ({exc})")
        return
    if not different:
        return
    told = f"{where}: {different} record(s) made again differ from the stored ones. "
    files = (question["body"].get("provenance") or {}).get("experiment_sha256")
    if files and files != experiment_sha256(spec["experiment"]):
        out["warnings"].append(f"{told}The experiment's files have changed since it was asked")
    elif once:
        out["warnings"].append(f"{told}A later question says that this experiment does not repeat")
    else:
        out["problems"].append(f"{told}If the experiment is not meant to repeat exactly, say "
                               "`reproducible = false`")  # fmt: skip


def _is_lab(directory: Path) -> bool:
    path = directory / "ledger.jsonl"
    return path.is_file() and any("spec" in q["body"] for q in Ledger(path).questions())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lab", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ask", help="Run a question's experiment and analyse it.")
    p.add_argument("question", type=Path)
    p.add_argument("--lab", type=Path, default=None, help="where the ledger and reports go")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--again", action="store_true", help="ask an answered question anew")

    p = sub.add_parser(
        "go", help="Go on by itself: choose the next data, make them, judge.",
        description=GO_HELP, formatter_class=argparse.RawDescriptionHelpFormatter,
    )  # fmt: skip
    p.add_argument("question", type=Path)
    p.add_argument("--runs", type=float, default=None, help=(
        "runs it may make, beside those already there (or max_runs); for a question that was "
        "stopped, all of its runs together"))  # fmt: skip
    p.add_argument("--minutes", type=float, default=None, help=(
        "minutes of the experiment's own time, counted in the same way"))  # fmt: skip
    p.add_argument("--spend", type=float, default=None, help=(
        'what its runs may cost together, for an experiment that says what each did (cost = "$" '
        "in [experiment])"))  # fmt: skip
    p.add_argument("--tolerance", type=float, default=None, help="how well to know y (0.1 is 10%%)")
    p.add_argument("--fresh", action="store_true", help="ask anew, without the runs already made")
    p.add_argument("--json", action="store_true", help="print JSON, also to a terminal")
    p.add_argument("--lab", type=Path, default=None, help="where the ledger and reports go")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--again", action="store_true", help="ask anew, from the runs already made")

    p.add_argument("--no-writeup", action="store_true", help=(
        "stop at the answer: no fresh runs to try it on, and no finding (lab writeup does that "
        "later)"))  # fmt: skip

    p = sub.add_parser(
        "writeup", help="Write up what lab go found, or try a finding on fresh runs."
    )
    p.add_argument(
        "question", nargs="?", default=None,
        help="a finding (F1), or a question of the ledger; if left out, every answer not written "
        "up yet",
    )  # fmt: skip
    p.add_argument(
        "--runs", type=float, default=None, help="fresh runs it may make, to try them on"
    )
    p.add_argument("--minutes", type=float, default=None, help="and minutes of the experiment")
    p.add_argument("--spend", type=float, default=None, help="or what the fresh runs may cost")
    p.add_argument("--lab", type=Path, default=None, help="where the ledger is")
    p.add_argument("--workers", type=int, default=1)

    p = sub.add_parser("relate", help="Find which settings tell about which others.")
    p.add_argument("question", type=Path)
    p.add_argument("--targets", default="", help="settings to advise on, as 176,104")
    p.add_argument("--check", action="store_true", help="measure the predicted targets, last")
    p.add_argument("--max-multiplier", type=int, default=12)
    p.add_argument("--agree", type=float, default=0.01, help="how close a prediction must come")
    p.add_argument("--tests", type=int, default=16, help="held-out settings per multiplier")
    p.add_argument("--lab", type=Path, default=None, help="where the ledger and reports go")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--again", action="store_true", help="ask an answered question anew")

    p = sub.add_parser("report", help="Rebuild a question's report from the ledger.")
    p.add_argument("--lab", type=Path, default=None)
    p.add_argument("--question", default=None, help="question id, entry number or hash prefix")

    sub.add_parser("laws", help="The laws a question may name.")

    p = sub.add_parser("selfcheck", help="Recover known laws from synthetic data.")
    p.add_argument("--thresholds", type=Path, default=None)
    p.add_argument("--replicates", type=int, default=None, help="fewer, for a quick look")
    p.add_argument("--groups", action="store_true", help="the self-check for several groups")
    p.add_argument("--out", type=Path, default=None)

    p = sub.add_parser("init", help="Start a project.")
    p.add_argument("directory", type=Path)
    p.add_argument("--title", default=None)

    p = sub.add_parser("data", help="The data ledger.")
    actions = p.add_subparsers(dest="action", required=True)
    a = actions.add_parser("add", help="Take a file or directory in.")
    a.add_argument("name")
    a.add_argument("path", type=Path)
    a.add_argument("--note", default="", help="what it is and where it came from")
    a.add_argument("--seen", default="", help="what is already known of its contents, by whom")
    a = actions.add_parser("split", help="Divide a source into open and sealed parts, once.")
    a.add_argument("name")
    a.add_argument("--by", required=True, choices=data.BY)
    a.add_argument("--heldout", type=float, required=True, help="the share sealed, 0 to 1")
    a.add_argument("--tranches", type=int, default=1, help="how many registered tests it can serve")
    a.add_argument("--key", default=None, help="the column whose values stay together (--by key)")
    a.add_argument("--units", type=int, default=None, help="rows, for a file lab cannot read")
    actions.add_parser("show", help="Sources, parts and their states.")

    p = sub.add_parser("seeds", help="Seed numbers for generated data.")
    actions = p.add_subparsers(dest="action", required=True)
    a = actions.add_parser("claim", help="The next seeds nobody has been given.")
    a.add_argument("count", type=int)
    a.add_argument("--for", dest="purpose", required=True, help="the study and what they are for")

    p = sub.add_parser("new", help="A new study from the template.")
    p.add_argument("name")

    for step in ("register", "run", "resume"):
        p = sub.add_parser(step, help=f"{step.capitalize()} a study.")
        p.add_argument("directory", type=Path)
        p.add_argument("--workers", type=int, default=1)

    p = sub.add_parser("verify", help="Check a study, or everything.")
    p.add_argument("directory", type=Path, nargs="?", default=None)
    p.add_argument("--rerun", type=int, default=3, help="records to make again per study (0: none)")
    p.add_argument("--sizes-only", action="store_true", help="do not hash the sources' contents")

    sub.add_parser("status", help="Where everything stands.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    commands = {
        "ask": cmd_ask,
        "go": cmd_go,
        "relate": cmd_relate,
        "writeup": cmd_writeup,
        "report": cmd_report,
        "laws": cmd_laws,
        "selfcheck": cmd_selfcheck,
        "init": cmd_init,
        "data": cmd_data,
        "seeds": cmd_seeds,
        "new": cmd_new,
        "register": cmd_step,
        "run": cmd_step,
        "resume": cmd_step,
        "verify": cmd_verify,
        "status": cmd_status,
    }
    try:
        return commands[args.command](args)
    except (
        ProjectError,
        data.DataError,
        studies.StudyError,
        LedgerError,
        ValueError,
        OSError,
    ) as exc:
        print(f"lab: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("lab: stopped. The same command carries on from here", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
