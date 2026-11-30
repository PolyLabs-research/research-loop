"""A question asked of several groups, each group on its own (pool_groups = false): each group
through the loop, then which constants the groups share. tests/test_joint.py has the default,
the groups pooled."""

import json
import math
import random
import sys

import pytest

from research_loop import cli
from research_loop.ledger import Ledger, check_order
from research_loop.question import Question, QuestionError

EXPERIMENT = '''
import math, random

AMPLITUDE = {"square": 20.0, "hexagon": 14.0, "triangle": 29.0}
RATE = {"square": 0.05, "hexagon": 0.062, "triangle": 0.04}

def shared_rate(x, seed, group):
    """An exponential with one rate for every group and an amplitude each."""
    noise = random.Random(f"{group}:{x}:{seed}").gauss(0, 1)
    return AMPLITUDE[group] * math.exp(0.05 * x) * math.exp(0.03 * noise)

def own_rate(x, seed, group):
    """An exponential with a rate and an amplitude for each group."""
    noise = random.Random(f"own:{group}:{x}:{seed}").gauss(0, 1)
    return AMPLITUDE[group] * math.exp(RATE[group] * x) * math.exp(0.03 * noise)

def mixed(x, seed, group):
    """One group follows a straight line, the others the exponential."""
    if group == "square":
        return 3.0 * x + 40.0 + 2.0 * random.Random(f"line:{x}:{seed}").gauss(0, 1)
    return shared_rate(x, seed, group)

if __name__ == "__main__":
    import sys
    print(shared_rate(float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]))
'''

HEAD = (
    'id = "{id}"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\nheldout_pool = [40, 48, 64]\nrepeats = 5\n'
    'groups = ["square", "hexagon", "triangle"]\npool_groups = false\n'
)


def _question(tmp_path, name: str, experiment: str, extra: str = ""):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / f"{name}.toml"
    path.write_text(HEAD.format(id=name) + extra + "[experiment]\n" + experiment)
    return path


def _ask(path, capsys, *more):
    capsys.readouterr()
    assert cli.main(["ask", str(path), *more]) == 0
    return json.loads(capsys.readouterr().out)


def test_groups_are_asked_one_by_one_and_then_compared(tmp_path, capsys):
    path = _question(
        tmp_path, "rate", 'kind = "function"\nfunction = "experiment.py:shared_rate"\n'
    )
    summary = _ask(path, capsys)
    assert (summary["verdict"], summary["law"]) == ("found", "exponential")
    assert summary["groups"] == {
        g: {"verdict": "found", "law": "exponential"} for g in ("square", "hexagon", "triangle")
    }
    assert summary["sharing"]["shared"] == ["b"] and summary["sharing"]["differ"] == ["a"]
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    whole, *parts = ledger.questions()
    assert whole["body"]["groups"] == ["square", "hexagon", "triangle"]
    assert [p["body"]["id"] for p in parts] == ["rate.square", "rate.hexagon", "rate.triangle"]
    assert all(p["body"]["parent"] == whole["hash"] for p in parts)
    assert parts[1]["body"]["spec"]["experiment"]["group"] == "hexagon"
    # the comparison: every pattern tested, the exponent shared within its error
    sharing = ledger.of("sharing")[0]["body"]
    assert sharing["law"] == "exponential" and sharing["space"] == "log"
    assert sharing["scatter"] == "varying" and sharing["errors"] == "runs"
    assert {tuple(p["shared"]) for p in sharing["patterns"]} == {(), ("a",), ("b",), ("a", "b")}
    by_pattern = {tuple(p["shared"]): p for p in sharing["patterns"]}
    assert by_pattern[("b",)]["p_value"] > 0.01 > by_pattern[("a",)]["p_value"]
    rate = sharing["named"]["square"]["b"]
    assert (
        rate["shared"] and rate["low"] < 0.05 < rate["high"] and rate["high"] - rate["low"] < 0.004
    )
    # the level is compared at the middle of the settings, not at the law's own origin
    assert sharing["anchor"] == {"x": 24.0, "constant": "a", "kind": "scale"}
    level = sharing["named"]["hexagon"]["a"]
    assert level["value"] == pytest.approx(14.0 * math.exp(0.05 * 24.0), rel=0.02)
    assert (level["high"] - level["low"]) / level["value"] < 0.05
    assert sharing["settings"] == {g: 10 for g in ("square", "hexagon", "triangle")}
    verdict = ledger.of("verdict")[-1]
    assert verdict["body"]["question"] == whole["hash"] and verdict["body"]["final"]
    assert verdict["body"]["cites"]["sharing"] == ledger.of("sharing")[0]["hash"]
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []
    # the report: the whole question, the comparison, and each group's own report inside it
    report = (tmp_path / "lab" / "reports" / f"rate-{whole['seq']}.md").read_text()
    assert "**Verdict: found**: exponential" in report and "in every group" in report
    assert "## Which constants the groups share" in report and "| b | every group |" in report
    assert "differ in the level at x = 24 (a) and are not distinguished in b" in report
    assert "so that `a` is its value at x = 24, inside the data" in report
    assert "| the level at x = 24 (a) | hexagon |" in report
    assert "## Group hexagon" in report and "### Round 1: found" in report
    assert report.count("## Checking this report") == 1
    # asked again it is already answered, and adds nothing; verify and report see it whole
    before = len(ledger.entries)
    again = _ask(path, capsys)
    assert again["verdict"] == "found" and again["sharing"]["shared"] == ["b"]
    assert len(Ledger(tmp_path / "lab" / "ledger.jsonl").entries) == before
    checked = cli.verify_lab(tmp_path / "lab", rerun=6)  # six records of each group, made again
    assert checked["problems"] == [] and checked["warnings"] == []
    assert checked["reruns"] == {"checked": 18, "identical": 18}
    capsys.readouterr()
    assert cli.main(["report", "--lab", str(tmp_path / "lab")]) == 0
    assert json.loads(capsys.readouterr().out)["report"].endswith(f"rate-{whole['seq']}.md")


def test_groups_with_rates_of_their_own_are_told_apart(tmp_path, capsys):
    path = _question(tmp_path, "own", 'kind = "function"\nfunction = "experiment.py:own_rate"\n')
    summary = _ask(path, capsys)
    assert (summary["verdict"], summary["law"]) == ("found", "exponential")
    assert "b" in summary["sharing"]["differ"]
    sharing = Ledger(tmp_path / "lab" / "ledger.jsonl").of("sharing")[0]["body"]
    by_pattern = {tuple(p["shared"]): p for p in sharing["patterns"]}
    assert by_pattern[("b",)]["p_value"] < 0.01 and by_pattern[("a", "b")]["p_value"] < 0.01
    assert sharing["free"]["hexagon"]["b"]["value"] == pytest.approx(0.062, abs=0.004)


def test_groups_that_do_not_come_out_with_one_law_are_not_compared(tmp_path, capsys):
    path = _question(tmp_path, "mixed", 'kind = "function"\nfunction = "experiment.py:mixed"\n')
    summary = _ask(path, capsys)
    assert summary["verdict"] == "inconclusive" and summary["law"] is None
    assert summary["sharing"] is None and "did not all come out with one law" in summary["note"]
    assert summary["groups"]["hexagon"] == {"verdict": "found", "law": "exponential"}
    assert summary["groups"]["square"]["law"] != "exponential"
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    assert ledger.of("sharing") == []
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []
    report = next((tmp_path / "lab" / "reports").glob("mixed-*.md")).read_text()
    assert "**Verdict: inconclusive**" in report and "## Group square" in report


def test_a_command_a_table_and_a_person_are_each_told_the_group(tmp_path, capsys):
    command = f"{sys.executable} experiment.py {{x}} {{seed}} {{group}}"
    path = _question(tmp_path, "byhand", f'kind = "command"\ncommand = "{command}"\n')
    summary = _ask(path, capsys)
    assert summary["verdict"] == "found" and summary["sharing"]["shared"] == ["b"]

    # a table with a group column: the same numbers, read from a file
    rows = ["x,y,lattice"]
    amplitude = {"square": 20.0, "hexagon": 14.0, "triangle": 29.0}
    for group, a in amplitude.items():
        for x in (8, 10, 12, 16, 20, 24, 32, 40, 48, 64):
            for seed in range(5):
                noise = random.Random(f"{group}:{float(x)}:{seed}").gauss(0, 1)
                rows.append(f"{x},{a * math.exp(0.05 * x) * math.exp(0.03 * noise)},{group}")
            rows.append(f"{x},1.0,other")  # a group the question does not ask about
    (tmp_path / "measured.csv").write_text("\n".join(rows) + "\n")
    table = _question(
        tmp_path, "table",
        'kind = "table"\ntable = "measured.csv"\ngroup_column = "lattice"\n',
    )  # fmt: skip
    summary = _ask(table, capsys)
    assert summary["verdict"] == "found" and summary["sharing"]["shared"] == ["b"]
    assert summary["runs"] == 0  # a table's measurements were made before the question

    # a person: one results file a group, every group's request at once
    manual = _question(tmp_path, "manual", 'kind = "manual"\n', "max_rounds = 1\n")
    waiting = _ask(manual, capsys)
    assert waiting["verdict"] == "awaiting"
    for group in amplitude:
        assert f"for group {group}" in waiting["note"]
        assert (tmp_path / "lab" / "results" / f"manual.{group}.csv").is_file()
    assert Ledger(tmp_path / "lab" / "ledger.jsonl").of("sharing").__len__() == 2  # the two above


def test_a_question_about_groups_is_checked_before_anything_runs(tmp_path):
    base = {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5],
            "experiment": {"kind": "function", "function": "e.py:f"}}  # fmt: skip
    part = Question.from_dict({**base, "groups": ["a", "b"]}).for_group("b")
    assert (part.id, part.group, part.groups) == ("q.b", "b", ())
    assert Question.from_dict(part.to_dict()).group == "b"
    for groups, message in (
        (["only"], "at least two"),
        (["a", "a"], "at least two"),
        (["a b", "c"], "letters, digits"),
        ("ab", "list of names"),
    ):
        with pytest.raises(QuestionError, match=message):
            Question.from_dict({**base, "groups": groups})
    (tmp_path / "t.csv").write_text("x,y\n1,1\n2,2\n3,3\n4,4\n5,5\n")
    with pytest.raises(QuestionError, match="group_column"):
        Question.from_dict(
            {**base, "groups": ["a", "b"], "experiment": {"kind": "table", "table": "t.csv"}},
            base=tmp_path,
        )
    with pytest.raises(QuestionError, match="no group 'c'"):
        Question.from_dict({**base, "groups": ["a", "b"]}).for_group("c")
