"""The `lab` command, end to end: a project from nothing to a verified, judged study, driven
the way an LLM working in the project would drive it."""

import json
import subprocess
import sys

from helpers import commit, project, table

from research_loop import cli
from research_loop.ledger import Ledger


def _lab(root, *args, capsys=None, monkeypatch=None):
    monkeypatch.chdir(root)
    capsys.readouterr()  # drop what came before
    status = cli.main([str(a) for a in args])
    return status, capsys.readouterr()


def test_init_writes_the_protocol_and_never_overwrites(tmp_path, capsys):
    p = project(tmp_path)
    for name in (
        "CLAUDE.md",
        "README.md",
        "lab.toml",
        "docs/plan.md",
        "docs/decisions.md",
        "docs/STATUS.md",
        "docs/data.md",
        "pyproject.toml",
        ".gitignore",
    ):
        assert (p.root / name).is_file(), name
    text = (p.root / "CLAUDE.md").read_text()
    assert "A test" in text and "{{" not in text
    assert "{{" not in (p.root / "pyproject.toml").read_text()
    assert p.config["title"] == "A test"
    assert cli.main(["init", str(p.root)]) == 2  # already a project


def test_the_whole_loop_from_the_templates(tmp_path, capsys, monkeypatch):
    p = project(tmp_path)
    table(p.root / "data" / "t.csv", 500)
    assert (
        _lab(
            p.root,
            "data",
            "add",
            "t",
            "data/t.csv",
            "--note",
            "a test table",
            "--seen",
            "nothing",
            capsys=capsys,
            monkeypatch=monkeypatch,
        )[0]
        == 0
    )
    assert (
        _lab(
            p.root,
            "data",
            "split",
            "t",
            "--by",
            "row",
            "--heldout",
            "0.3",
            "--tranches",
            "2",
            capsys=capsys,
            monkeypatch=monkeypatch,
        )[0]
        == 0
    )
    assert _lab(p.root, "new", "first", capsys=capsys, monkeypatch=monkeypatch)[0] == 0
    look = p.studies / "first" / "look.py"
    look.write_text(look.read_text().replace("NAME-OF-A-SOURCE", "t"))
    commit(p.root, "a study")

    # the look runs on open data, as a script
    seen = subprocess.run([sys.executable, str(look)], capture_output=True, text=True, check=True)
    open_rows = json.loads(seen.stdout)["rows"]
    assert 300 < open_rows < 400

    status, out = _lab(p.root, "status", capsys=capsys, monkeypatch=monkeypatch)
    assert "drafted, nothing registered" in out.out and "sealed" in out.out

    # run before the registration is committed: refused
    assert _lab(p.root, "register", "studies/first", capsys=capsys, monkeypatch=monkeypatch)[0] == 0
    try:
        cli.main(["run", "studies/first"])
        raise AssertionError("ran without a committed registration")
    except SystemExit as stop:
        assert "commit" in str(stop)
    commit(p.root, "register")
    assert _lab(p.root, "run", "studies/first", capsys=capsys, monkeypatch=monkeypatch)[0] == 0
    commit(p.root, "run")

    ledger = Ledger(p.studies / "first" / "ledger.jsonl")
    verdict = ledger.of("verdict")[0]["body"]
    assert (verdict["held"], verdict["predictions"]) == (1, 1)
    assert verdict["numbers"]["rows"] + open_rows < 500  # the second tranche is still sealed
    assert ledger.entries[0]["body"]["uses"] == ["t:heldout-1"]

    status, out = _lab(p.root, "verify", capsys=capsys, monkeypatch=monkeypatch)
    report = json.loads(out.out)
    assert status == 0 and report["ok"] and report["studies"][0]["entries"] == 5
    status, out = _lab(p.root, "status", capsys=capsys, monkeypatch=monkeypatch)
    assert "judged: 1 of 1 held" in out.out and "spent by studies/first" in out.out

    # a source that changes after intake is caught
    csv = p.root / "data" / "t.csv"
    csv.write_text(csv.read_text().replace("7,14,g7", "7,15,g7"))
    status, out = _lab(p.root, "verify", capsys=capsys, monkeypatch=monkeypatch)
    assert status == 1 and "t.csv has changed" in out.out


def test_seeds_and_data_show(tmp_path, capsys, monkeypatch):
    p = project(tmp_path)
    status, out = _lab(
        p.root, "seeds", "claim", 16, "--for", "study a", capsys=capsys, monkeypatch=monkeypatch
    )
    assert json.loads(out.out)["first"] == 10001
    status, out = _lab(p.root, "data", "show", capsys=capsys, monkeypatch=monkeypatch)
    assert "seeds 10,001 to 10,016: study a" in out.out
    monkeypatch.chdir(tmp_path)
    assert cli.main(["status"]) == 2  # not in a project
