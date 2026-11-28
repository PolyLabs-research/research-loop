"""A project: one piece of research, in a git repository of its own.

lab.toml             marks the root; names the project
CLAUDE.md            how the work is done here (the protocol the LLM follows)
README.md            the findings table
docs/                plan.md, decisions.md, STATUS.md and the write-ups
data/ledger.jsonl    the data ledger: sources, splits, what has been claimed and spent
studies/<name>/      one question each: look.py, study.py, ledger.jsonl, records.jsonl
"""

from __future__ import annotations

import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

MARKER = "lab.toml"


class ProjectError(RuntimeError):
    """Not in a project, or the project is not as expected."""


@dataclass(frozen=True)
class Project:
    root: Path

    @property
    def config(self) -> dict:
        return tomllib.loads((self.root / MARKER).read_text())

    @property
    def data_ledger(self) -> Path:
        return self.root / "data" / "ledger.jsonl"

    @property
    def studies(self) -> Path:
        return self.root / "studies"

    def study_dirs(self) -> list[Path]:
        if not self.studies.is_dir():
            return []
        return sorted(p.parent for p in self.studies.glob("*/study.py"))

    def relative(self, path: str | Path) -> str:
        """`path` as the ledgers name it: relative to the root when inside it."""
        path = Path(path).resolve()
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return str(path)


def find(start: str | Path | None = None) -> Project | None:
    """The project holding `start` (default: the working directory), or None."""
    here = Path(start or Path.cwd()).resolve()
    for directory in (here, *here.parents):
        if (directory / MARKER).is_file():
            return Project(directory)
    return None


def need(start: str | Path | None = None) -> Project:
    project = find(start)
    if project is None:
        raise ProjectError(f"no {MARKER} here or above: not in a project (see `lab init`)")
    return project


def git(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
