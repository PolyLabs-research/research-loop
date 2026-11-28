"""Registered studies: a question answered once, with its predictions written down first.

The predictions are worked out beforehand, by whatever means (a first look at open data, a law
fitted earlier, a mechanism, an exact formula), written to the study's ledger, committed and
pushed, and only then is the experiment run and judged. This is lattice-lab's harness, with one
addition: a study names the sealed data it will read, and the data ledger keeps the account.

A study names four things:

    question()     the question entry's body: at least an id and a title
    predictions()  the bodies of the prediction entries, in order (see `claims.claim`)
    execute(path, workers)   run the experiment, appending JSONL records to `path`
    decide(rows, predictions)   the verdict's body, from the records written by this run and
                                the registered prediction bodies (see `claims.judge`)

and may name two more:

    uses           the held-out tranches the run reads, e.g. ["trades:heldout-1"]
    rerun(record)  one stored record computed again from the fields it carries, so that verify
                   can check records byte for byte

`register`, `run` and `resume` do the rest:

    register(study)   ledger: question, then one prediction entry per body; the data ledger: a
                      claim on every tranche in `uses`. Refuses if the ledger has entries.
    run(study)        refuses unless the ledger holds exactly that registration, committed, and
                      (when the branch tracks a remote) pushed, and the project's tracked files
                      are clean; then appends run_started (where the records file ends), marks
                      the tranches spent, runs `execute`, appends observations (every record
                      written since, by offset and hash) and the verdict, citing all of them.
    resume(study)     finishes a run that stopped before its observations (a killed process, a
                      time limit): appends run_resumed, runs `execute` again, which must skip
                      the work already recorded, then observations and the verdict.

A study script ends with `main(STUDY)`, giving `python study.py register|run|resume`.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from research_loop import data
from research_loop.ledger import Ledger, canonical, record_lines
from research_loop.project import Project, find, git
from research_loop.provenance import provenance


class StudyError(RuntimeError):
    """A study asked to do something out of order."""


@dataclass
class Study:
    directory: Path
    question: Callable[[], dict]
    predictions: Callable[[], list[dict]]
    execute: Callable[[Path, int], None]
    decide: Callable[[list[dict], list[dict]], dict]
    uses: list[str] = field(default_factory=list)
    records: str = "records.jsonl"
    ledger: str = "ledger.jsonl"
    rerun: Callable[[dict], dict] | None = None

    @property
    def ledger_path(self) -> Path:
        return Path(self.directory) / self.ledger

    @property
    def records_path(self) -> Path:
        return Path(self.directory) / self.records

    @property
    def project(self) -> Project | None:
        return find(self.directory)

    @property
    def name(self) -> str:
        """How the data ledger names this study: its directory, from the project's root."""
        project = self.project
        return project.relative(self.directory) if project else Path(self.directory).name


def load(directory: str | Path) -> Study | None:
    """The study a directory holds: `STUDY` in its study.py. None when there is no study.py or
    it defines no Study of that name. The module is imported, so whatever it does on import
    happens."""
    path = Path(directory).resolve() / "study.py"
    if not path.is_file():
        return None
    name = "research_loop_study_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            del sys.modules[name]
            raise
    study = getattr(module, "STUDY", None)
    return study if isinstance(study, Study) else None


def sibling(file: str | Path, name: str):
    """The module `name`.py beside `file`, under a name of its own: several studies may each
    hold a look.py. A study says `look = sibling(__file__, "look")`."""
    path = Path(file).resolve().parent / f"{name}.py"
    key = f"research_loop_{name}_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[key] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            del sys.modules[key]
            raise
    return sys.modules[key]


def committed(path: Path) -> bool:
    """True when `path` is tracked by git and has no uncommitted changes."""
    path = Path(path)
    tracked = git(path.parent, "ls-files", "--error-unmatch", str(path))
    status = git(path.parent, "status", "--porcelain", "--", str(path))
    return tracked.returncode == 0 and status.returncode == 0 and not status.stdout.strip()


def unpushed(path: Path) -> bool:
    """True when the branch tracks a remote and has commits that are not on it. A branch with no
    upstream cannot be checked, and is not refused for it."""
    ahead = git(Path(path).parent, "rev-list", "--count", "@{u}..HEAD")
    return ahead.returncode == 0 and ahead.stdout.strip() not in ("", "0")


def uncommitted(directory: Path) -> list[str]:
    """Tracked files of the checkout holding `directory` that have uncommitted changes."""
    status = git(Path(directory), "status", "--porcelain", "--untracked-files=no")
    return [line[3:] for line in status.stdout.splitlines()] if status.returncode == 0 else []


def state(study: Study) -> str:
    """ "drafted", "registered", "running" (started, no verdict yet) or "judged"."""
    kinds = [e["kind"] for e in Ledger(study.ledger_path).entries]
    if not kinds:
        return "drafted"
    if "verdict" in kinds:
        return "judged"
    return "running" if "run_started" in kinds else "registered"


def register(study: Study) -> list[dict]:
    """Write the question and its predictions, and claim the study's tranches. Nothing may
    have been run yet."""
    ledger = Ledger(study.ledger_path)
    if len(ledger):
        raise StudyError(f"{study.ledger_path} already has entries: already registered")
    bodies = study.predictions()
    if not bodies:
        raise StudyError("a study registers at least one prediction")
    project = study.project
    if study.uses and project is None:
        raise StudyError("a study that uses held-out data must sit inside a project")
    if project is not None:  # refuse before anything is written
        for use in study.uses:
            name, part = data._use(use)
            found = data.Source(project, name).state(part)
            if found["state"] != "sealed":
                raise StudyError(f"{use} is already {found['state']} by {found['study']}")
    question = ledger.append(
        "question",
        {
            **study.question(),
            "records_file": study.records,
            "uses": list(study.uses),
            "data_ledger_head": data.ledger(project).head if project else None,
            "provenance": provenance(project.root if project else study.directory),
        },
    )
    entries = [question]
    for body in bodies:
        entries.append(ledger.append("prediction", {"question": question["hash"], **body}))
    if study.uses:
        data.claim(project, study.uses, study.name, question["hash"])
    return entries


def run(
    study: Study, workers: int = 1, require_pushed: bool = True, allow_dirty: bool = False
) -> dict:
    """Run the registered experiment and judge it (see the module docstring)."""
    ledger = Ledger(study.ledger_path)
    kinds = [e["kind"] for e in ledger.entries]
    if len(kinds) < 2 or kinds != ["question"] + ["prediction"] * (len(kinds) - 1):
        raise StudyError(
            f"expected exactly a registration (a question, then predictions), found {kinds}"
        )
    project = study.project
    if not committed(study.ledger_path):
        raise StudyError("commit the registered predictions before running")
    if study.uses and not committed(project.data_ledger):
        raise StudyError("commit the data ledger (it holds this study's claims) before running")
    dirty = uncommitted(study.directory)
    if dirty and not allow_dirty:
        raise StudyError(
            "a registered run is made from a clean tree; uncommitted: " + ", ".join(dirty[:8])
        )
    if require_pushed and unpushed(study.ledger_path):
        raise StudyError("push the registered predictions before running")
    question = ledger.entries[0]
    if list(study.uses) != question["body"].get("uses", []):
        raise StudyError("the study's `uses` are not the ones it registered")
    predictions = ledger.entries[1:]
    path = study.records_path
    started = ledger.append(
        "run_started",
        {
            "question": question["hash"],
            "records_file": study.records,
            "records_offset": path.stat().st_size if path.exists() else 0,
            "provenance": provenance(project.root if project else study.directory),
        },
    )
    if study.uses:
        data.spend(project, study.uses, study.name, started["hash"])
    study.execute(path, workers)
    return _finish(study, ledger, question, predictions, started)


def resume(study: Study, workers: int = 1) -> dict:
    """Finish a run that stopped before its observations: a killed process, a time limit.

    The registration and run_started stay as they are. A run_resumed entry records where the
    records file ends now and the provenance of the resumed process. study.execute runs again and
    must skip the work already recorded; then observations (every record since run_started) and
    the verdict follow, as in run, citing the original run_started."""
    ledger = Ledger(study.ledger_path)
    kinds = [e["kind"] for e in ledger.entries]
    starts = [i for i, k in enumerate(kinds) if k == "run_started"]
    if (
        len(starts) != 1
        or kinds[: starts[0]] != ["question"] + ["prediction"] * (starts[0] - 1)
        or any(k != "run_resumed" for k in kinds[starts[0] + 1 :])
    ):
        raise StudyError(f"expected a registration and a run with no observations, found {kinds}")
    question, started = ledger.entries[0], ledger.entries[starts[0]]
    predictions = ledger.entries[1 : starts[0]]
    path = study.records_path
    project = study.project
    ledger.append(
        "run_resumed",
        {
            "question": question["hash"],
            "run_started": started["hash"],
            "records_offset": path.stat().st_size if path.exists() else 0,
            "provenance": provenance(project.root if project else study.directory),
        },
    )
    study.execute(path, workers)
    return _finish(study, ledger, question, predictions, started)


def _finish(study: Study, ledger: Ledger, question: dict, predictions: list, started: dict) -> dict:
    path = study.records_path
    refs, rows = [], []
    for offset, digest, line in record_lines(path):
        if offset >= started["body"]["records_offset"]:
            refs.append({"offset": offset, "sha256": digest})
            rows.append(json.loads(line))
    observed = ledger.append(
        "observations", {"question": question["hash"], "records": refs, "rows": rows}
    )
    body = study.decide(rows, [p["body"] for p in predictions])
    verdict = ledger.append(
        "verdict",
        {
            "question": question["hash"],
            "cites": {
                "predictions": [p["hash"] for p in predictions],
                "run_started": started["hash"],
                "heldout_observations": observed["hash"],
            },
            **body,
        },
    )
    return verdict["body"]


def append_records(path: Path, records) -> None:
    """Append records (dicts) to a JSONL file, one canonical line each, flushed as they come."""
    with Path(path).open("a") as out:
        for record in records:
            out.write(canonical(record) + "\n")
            out.flush()


def main(study: Study, argv: list[str] | None = None) -> None:
    """`python study.py register|run|resume [--workers N]` for a study script."""
    parser = argparse.ArgumentParser(description=(study.question().get("title") or "a study"))
    parser.add_argument("step", choices=("register", "run", "resume"))
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        if args.step == "register":
            entries = register(study)
            print(json.dumps({"registered": len(entries), "ledger": str(study.ledger_path)}))
        else:
            step = run if args.step == "run" else resume
            verdict = step(study, args.workers)
            brief = {k: v for k, v in verdict.items() if k not in ("outcomes", "numbers", "cites")}
            print(json.dumps(brief, indent=1)[:4000])
    except (StudyError, data.DataError) as exc:
        sys.exit(f"study: {exc}")
