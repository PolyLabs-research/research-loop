"""Which code produced a result: the project's git commit (and whether its tree had uncommitted
changes), research-loop's own version and commit, Python, the platform, and the version of
every installed package that was imported when the entry was written. Recorded in every
question and every run_started entry, so a record can be made again on the same code.

`experiment_sha256` is one hash over the files that make an experiment's runs. While it stays the
same, runs made earlier may be used together with new ones; when it changes, `lab go` makes one run
again at every setting before it uses any of them."""

from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import importlib.util
import json
import platform
import shlex
import subprocess
import sys
import sysconfig
from pathlib import Path

MOST_FILES = 400  # of a package that an experiment imports from a checkout


def _not_ours() -> tuple[Path, ...]:
    """Where Python's own modules and the installed packages are."""
    keys = ("stdlib", "platstdlib", "purelib", "platlib")
    return tuple(Path(sysconfig.get_path(k)).resolve() for k in keys)


def _imports(path: Path) -> set[str]:
    """The top-level modules that a Python file imports, by reading it."""
    try:
        tree = ast.parse(path.read_text())
    except (OSError, SyntaxError, ValueError):
        return set()
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.partition(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            out.add(node.module.partition(".")[0])
    return out


def _local_code(name: str, beside: Path) -> list[Path]:
    """The files of a module that is neither Python's own nor an installed package: one beside the
    experiment, or a package in a checkout (every Python file of it)."""
    found = [beside / f"{name}.py", beside / name / "__init__.py"]
    file = next((p for p in found if p.is_file()), None)
    if file is None:
        try:
            spec = importlib.util.find_spec(name)
        except (ImportError, ValueError, AttributeError):
            return []
        if spec is None or not spec.origin or not Path(spec.origin).is_file():
            return []
        file = Path(spec.origin).resolve()
        if any(file.is_relative_to(p) for p in _not_ours()) or name == "research_loop":
            return []
    if file.name != "__init__.py":
        return [file]
    return sorted(file.parent.rglob("*.py"))[:MOST_FILES]


def experiment_files(experiment: dict) -> list[Path]:
    """The files that decide what an experiment gives, as far as they can be told: a function's
    file or those named in a command, the local modules that the Python files among them import,
    and those of them in turn; and what the question names in `files`. Empty for a table or a
    person, whose rows are compared themselves."""
    first: list[Path] = []
    if experiment.get("kind") == "function":
        first = [Path(str(experiment["function"]).rpartition(":")[0])]
    elif experiment.get("kind") == "command":
        base = Path(experiment.get("cwd") or ".")
        try:
            words = shlex.split(str(experiment["command"]))
        except ValueError:
            words = []
        words = [w for word in words for w in word.split()]  # also inside sh -c '...'
        first = [base / w for w in words if (base / w).is_file()]
    if not first:
        return []
    found, todo = {}, [p.resolve() for p in (*first, *map(Path, experiment.get("files") or []))]
    while todo and len(found) < 2 * MOST_FILES:
        path = todo.pop()
        if path in found or not path.is_file():
            continue
        found[path] = True
        if path.suffix == ".py":
            for name in sorted(_imports(path)):
                todo += [p.resolve() for p in _local_code(name, path.parent)]
    return sorted(found)


class Watch:
    """The hash of an experiment's files, worked out again only when one of them was touched: cheap
    enough to ask after every run."""

    def __init__(self, experiment: dict) -> None:
        self.experiment = experiment
        self.signature: tuple | None = None
        self.sha256: str | None = None
        self.files: list[Path] = []

    def _look(self) -> tuple:
        out = []
        for path in self.files:
            try:
                s = path.stat()
                out.append((str(path), s.st_mtime_ns, s.st_size))
            except OSError:
                out.append((str(path), None, None))
        return tuple(out)

    def __call__(self) -> str | None:
        if self.signature is None or self._look() != self.signature:
            self.files = experiment_files(self.experiment)
            self.sha256 = experiment_sha256(self.experiment)
            self.signature = self._look()
        return self.sha256


def experiment_sha256(experiment: dict) -> str | None:
    """One hash over `experiment_files`, by their names and contents (not by where they are, so
    that a folder may be moved); None when there is no such file."""
    whole = hashlib.sha256()
    files = experiment_files(experiment)
    for path in sorted(files, key=lambda p: (p.name, str(p))):
        whole.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return whole.hexdigest() if files else None


def relocated(entry: dict, lab: Path) -> dict:
    """A question's spec, from its entry, with the experiment where it lies now. When its folder was
    moved, with the lab in it, nothing is where the ledger says: then the same place is looked at
    from where the lab is."""
    spec, body = entry["body"]["spec"], entry["body"]
    told = (body.get("provenance") or {}).get("question_file")
    if not told:
        return spec
    was, now, moved = str(Path(told).parent), lab.resolve().parent, dict(spec["experiment"])

    def here(place: str) -> str:
        path, sep, name = place.rpartition(":") if ".py:" in place else (place, "", "")
        if Path(path).exists() or not path.startswith(was):
            return place
        found = now / path[len(was) :].lstrip("/")
        return f"{found}{sep}{name}" if found.exists() else place

    for key in ("function", "table", "cwd"):
        if isinstance(moved.get(key), str):
            moved[key] = here(moved[key])
    if moved.get("files"):
        moved["files"] = [here(f) for f in moved["files"]]
    return {**spec, "experiment": moved}


def git_state(path: Path) -> dict | None:
    """{"commit", "dirty"} of the git checkout holding `path`, or None outside one."""
    try:
        head = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if head.returncode != 0:
            return None
        status = subprocess.run(
            ["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {"commit": head.stdout.strip(), "dirty": bool(status.stdout.strip())}


def package_state(distribution: str) -> dict:
    """Version and, where it can be known, commit and dirty flag of an installed package. A git
    install reports the commit it was built from; an editable install its checkout's state."""
    state: dict = {"version": None, "commit": None, "dirty": None}
    try:
        dist = importlib.metadata.distribution(distribution)
    except importlib.metadata.PackageNotFoundError:
        return state
    state["version"] = dist.version
    raw = dist.read_text("direct_url.json")
    if raw:
        info = json.loads(raw)
        vcs = info.get("vcs_info")
        if vcs:
            state.update(commit=vcs.get("commit_id"), dirty=False)
        elif str(info.get("url", "")).startswith("file://"):
            found = git_state(Path(info["url"].removeprefix("file://")))
            if found:
                state.update(found)
    return state


def imported_packages() -> dict[str, str]:
    """{distribution: version} for every installed package with a module imported right now."""
    tops = {name.partition(".")[0] for name in list(sys.modules)}
    by_module = importlib.metadata.packages_distributions()
    names = sorted({d for top in tops for d in by_module.get(top, [])})
    out = {}
    for name in names:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return out


def provenance(root: Path | None = None) -> dict:
    """`root`: the project (or any directory in a git checkout) whose commit is recorded."""
    return {
        "project": git_state(Path(root)) if root is not None else None,
        "research_loop": package_state("research-loop"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or None,
        "packages": imported_packages(),
    }
