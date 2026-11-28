import subprocess
from pathlib import Path

from research_loop import cli
from research_loop.project import Project


def git(path: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        check=True,
        capture_output=True,
    )


def commit(path: Path, message: str = "step") -> None:
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", message)


def project(tmp_path: Path) -> Project:
    """A fresh project in tmp_path/p, with its first commit."""
    root = tmp_path / "p"
    assert cli.main(["init", str(root), "--title", "A test"]) == 0
    commit(root, "init")
    return Project(root)


def table(path: Path, rows: int = 200) -> Path:
    """A CSV whose y is twice x, with a group column of ten values."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["x,y,group"] + [f"{i},{2 * i},g{i % 10}" for i in range(rows)]
    path.write_text("\n".join(lines) + "\n")
    return path
