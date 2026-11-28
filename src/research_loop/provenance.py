"""Which code produced a result: the project's git commit (and whether its tree had uncommitted
changes), research-loop's own version and commit, Python, the platform, and the version of
every installed package that was imported when the entry was written. Recorded in every
question and every run_started entry, so a record can be made again on the same code."""

from __future__ import annotations

import importlib.metadata
import json
import platform
import subprocess
import sys
from pathlib import Path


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
