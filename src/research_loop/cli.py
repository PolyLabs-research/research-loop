"""The `lab` command.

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
import random
import sys
from datetime import date
from importlib import resources
from pathlib import Path

from research_loop import data
from research_loop import study as studies
from research_loop.ledger import Ledger, LedgerError, canonical, check_order, record_lines
from research_loop.project import MARKER, Project, ProjectError, find, git, need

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
    if args.directory is not None:
        results = [verify_study(args.directory.resolve(), args.rerun)]
        project_problems: list[str] = []
    else:
        project = need()
        book = data.ledger(project)
        project_problems = [f"data ledger: {p}" for p in book.verify()]
        for entry in book.of("source"):
            src = data.Source(project, entry["body"]["name"])
            project_problems += src.changed(hash_contents=not args.sizes_only)
        results = [verify_study(d, args.rerun) for d in project.study_dirs()]
    failed = bool(project_problems) or any(r["problems"] for r in results)
    print(json.dumps({"ok": not failed, "project": project_problems, "studies": results}, indent=1))
    return 1 if failed else 0


def cmd_status(args) -> int:
    project = need()
    print(f"{project.config.get('title', project.root.name)}  ({project.root})\n")
    print("Data")
    print("  " + _data_table(project).replace("\n", "\n  "))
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


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lab", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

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
    except (ProjectError, data.DataError, studies.StudyError, LedgerError) as exc:
        print(f"lab: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
