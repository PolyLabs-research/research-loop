"""The registered-study harness: predictions first, a committed registration before any run,
a ledger the order check accepts, and sealed data read by the registered run alone."""

import json
from pathlib import Path

import pytest
from helpers import commit, git, project, table

from research_loop import cli, data
from research_loop.claims import claim, judge
from research_loop.ledger import Ledger, check_order
from research_loop.study import Study, StudyError, append_records, register, resume, run, state


def _toy(directory: Path) -> Study:
    def execute(path: Path, workers: int) -> None:
        append_records(path, [{"x": x, "y": 2 * x} for x in (3, 4)])

    def decide(rows, predictions):
        predicted = predictions[0]["predictions"]
        return {
            "outcomes": {
                str(r["x"]): "held" if predicted[str(r["x"])] == r["y"] else "failed" for r in rows
            }
        }

    return Study(
        directory=directory,
        question=lambda: {"id": "toy", "title": "Is y twice x?"},
        predictions=lambda: [{"law": "y = 2x", "predictions": {"3": 6, "4": 9}}],
        execute=execute,
        decide=decide,
    )


def test_a_study_runs_only_after_its_registration_is_committed(tmp_path):
    git(tmp_path, "init", "-q")
    study = _toy(tmp_path)
    assert state(study) == "drafted"
    register(study)
    with pytest.raises(StudyError, match="already"):
        register(study)
    with pytest.raises(StudyError, match="commit"):
        run(study)
    commit(tmp_path, "register")
    assert state(study) == "registered"
    verdict = run(study)
    assert verdict["outcomes"] == {"3": "held", "4": "failed"}
    ledger = Ledger(tmp_path / "ledger.jsonl")
    assert [e["kind"] for e in ledger.entries] == [
        "question",
        "prediction",
        "run_started",
        "observations",
        "verdict",
    ]
    assert ledger.verify() == [] and check_order(ledger, tmp_path) == []
    assert state(study) == "judged"
    with pytest.raises(StudyError, match="registration"):
        run(study)


def test_a_registered_run_is_made_from_a_clean_tree(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "method.py").write_text("A = 1\n")
    study = _toy(tmp_path)
    register(study)
    commit(tmp_path, "register")
    (tmp_path / "method.py").write_text("A = 2\n")
    with pytest.raises(StudyError, match="clean tree"):
        run(study)
    assert run(study, allow_dirty=True)["outcomes"]
    started = Ledger(tmp_path / "ledger.jsonl").of("run_started")[0]
    assert started["body"]["provenance"]["project"]["dirty"] is True


def test_the_order_check_catches_a_changed_record(tmp_path):
    git(tmp_path, "init", "-q")
    study = _toy(tmp_path)
    register(study)
    commit(tmp_path, "register")
    run(study)
    records = tmp_path / "records.jsonl"
    lines = records.read_text().splitlines()
    lines[0] = json.dumps({"x": 3, "y": 7})
    records.write_text("\n".join(lines) + "\n")
    problems = check_order(Ledger(tmp_path / "ledger.jsonl"), tmp_path)
    assert any("missing or changed" in p for p in problems)


def test_a_stopped_run_is_resumed_not_started_again(tmp_path):
    git(tmp_path, "init", "-q")
    calls = []

    def execute(path: Path, workers: int) -> None:
        calls.append(1)
        done = path.read_text().count("\n") if path.exists() else 0
        if done == 0:
            append_records(path, [{"x": 3, "y": 6}])
            if len(calls) == 1:
                raise KeyboardInterrupt
        append_records(path, [{"x": 4, "y": 8}])

    study = _toy(tmp_path)
    study.execute = execute
    register(study)
    commit(tmp_path, "register")
    with pytest.raises(KeyboardInterrupt):
        run(study)
    assert state(study) == "running"
    with pytest.raises(StudyError):
        run(study)
    verdict = resume(study)
    assert set(verdict["outcomes"]) == {"3", "4"}
    ledger = Ledger(tmp_path / "ledger.jsonl")
    assert "run_resumed" in [e["kind"] for e in ledger.entries]
    assert check_order(ledger, tmp_path) == []


def _data_study(p, name: str, tranche: str) -> Study:
    directory = p.studies / name
    directory.mkdir(parents=True, exist_ok=True)

    def execute(path: Path, workers: int) -> None:
        rows = list(data.Source(p, "t").rows(tranche))
        twice = sum(int(r["y"]) == 2 * int(r["x"]) for r in rows)
        append_records(path, [{"rows": len(rows), "twice": twice / len(rows)}])

    return Study(
        directory=directory,
        question=lambda: {"id": name, "title": "Is y twice x in rows nobody has seen?"},
        predictions=lambda: [
            claim("A", "y is twice x in every row", "twice", equals=1.0, drawn_from="the open rows")
        ],
        execute=execute,
        decide=lambda rows, predictions: judge(predictions, rows[-1]),
        uses=[f"t:{tranche}"],
    )


def test_a_study_claims_its_tranche_at_registration_and_spends_it_at_the_run(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "data" / "t.csv", 300))
    data.split(p, "t", "row", 0.4, tranches=2)
    commit(p.root, "intake")
    study = _data_study(p, "first", "heldout-1")
    register(study)
    assert data.Source(p, "t").state("heldout-1") == {"state": "claimed", "study": "studies/first"}
    with pytest.raises(StudyError, match="already claimed"):
        register(_data_study(p, "second", "heldout-1"))
    assert not (p.studies / "second" / "ledger.jsonl").exists()  # refused before writing
    with pytest.raises(StudyError, match="commit"):
        run(study)
    commit(p.root, "register")
    verdict = run(study)
    assert (verdict["held"], verdict["failed"]) == (1, 0)
    assert data.Source(p, "t").state("heldout-1")["state"] == "spent"
    commit(p.root, "run")
    result = cli.verify_study(study.directory, rerun=0)
    assert result["problems"] == []
    # a second study cannot have the spent tranche, and can have the other
    with pytest.raises(StudyError, match="already spent"):
        register(_data_study(p, "second", "heldout-1"))
    register(_data_study(p, "third", "heldout-2"))


def test_verify_notices_a_tranche_spent_by_something_else(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "data" / "t.csv", 300))
    data.split(p, "t", "row", 0.4)
    study = _data_study(p, "first", "heldout-1")
    register(study)
    commit(p.root, "register")
    data.spend(p, ["t:heldout-1"], "studies/first", "not-this-run")  # a peek, recorded
    assert any("has not run" in x for x in cli.verify_study(study.directory, 0)["problems"])
