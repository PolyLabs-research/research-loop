"""A question asked of several groups, pooled (the default): one law found from all the groups
at once, then which of its constants they share."""

import csv
import json
import math
import random

from research_loop import cli
from research_loop.ledger import Ledger, check_order

EXPERIMENT = '''
import math, random

SCALE = {"square": 1.0, "hexagon": 0.8, "triangle": 1.25}
AMPLITUDE = {"square": 20.0, "hexagon": 14.0, "triangle": 29.0}

def slow(x, seed, group):
    """A logarithm, 25 ln x - 20, scaled by group, with scatter of 35%: one group alone leaves
    the law open."""
    noise = random.Random(f"t2:{group}:{x}:{seed}").gauss(0, 1)
    return SCALE[group] * (25.0 * math.log(x) - 20.0) * math.exp(0.35 * noise)

def shared_rate(x, seed, group):
    """An exponential with one rate for every group and an amplitude each."""
    noise = random.Random(f"{group}:{x}:{seed}").gauss(0, 1)
    return AMPLITUDE[group] * math.exp(0.05 * x) * math.exp(0.03 * noise)

def mixed(x, seed, group):
    """One group follows a straight line, the others the exponential."""
    if group == "square":
        return (3.0 * x + 40.0) * math.exp(0.03 * random.Random(f"line:{x}:{seed}").gauss(0, 1))
    return shared_rate(x, seed, group)
'''

HEAD = (
    'id = "{id}"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\nheldout_pool = [40, 48, 64, 96, 128]\n'
    'groups = ["square", "hexagon", "triangle"]\n'
)


def _question(tmp_path, name: str, experiment: str, extra: str = "repeats = 5\n"):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / f"{name}.toml"
    path.write_text(HEAD.format(id=name) + extra + "[experiment]\n" + experiment)
    return path


def _ask(path, capsys, *more):
    capsys.readouterr()
    assert cli.main(["ask", str(path), *more]) == 0
    return json.loads(capsys.readouterr().out)


def test_pooled_groups_find_a_law_that_no_group_finds_alone(tmp_path, capsys):
    function = 'kind = "function"\nfunction = "experiment.py:slow"\n'
    pooled = _ask(_question(tmp_path, "pooled", function, "repeats = 20\n"), capsys)
    assert pooled["pooled"] and (pooled["verdict"], pooled["law"]) == ("found", "logarithmic")
    each = _ask(
        _question(tmp_path, "each", function, "repeats = 20\npool_groups = false\n"), capsys
    )
    assert not each["pooled"] and each["verdict"] == "inconclusive"
    assert {g: v["verdict"] for g, v in each["groups"].items()} == {
        g: "inconclusive" for g in ("square", "hexagon", "triangle")
    }
    assert pooled["rounds"] == 1 and pooled["runs"] < each["runs"]  # and with fewer runs


def test_the_pooled_loop_predicts_first_and_can_be_checked(tmp_path, capsys):
    path = _question(
        tmp_path, "rate", 'kind = "function"\nfunction = "experiment.py:shared_rate"\n'
    )
    summary = _ask(path, capsys)
    assert summary["pooled"] and (summary["verdict"], summary["law"]) == ("found", "exponential")
    assert summary["sharing"]["shared"] == ["b"] and summary["sharing"]["differ"] == ["a"]
    lab = tmp_path / "lab"
    ledger = Ledger(lab / "ledger.jsonl")
    (question,) = ledger.questions()
    assert question["body"]["pooled"] and set(question["body"]["records_files"]) == {
        "square", "hexagon", "triangle",
    }  # fmt: skip
    # one run and one set of observations a group, for the fit settings and for those held out
    started = ledger.of("run_started")
    assert [(e["body"]["role"], e["body"]["group"]) for e in started] == [
        (role, g) for role in ("fit", "heldout") for g in ("square", "hexagon", "triangle")
    ]
    first_heldout = min(e["seq"] for e in started if e["body"]["role"] == "heldout")
    predictions = ledger.of("prediction")
    assert predictions and all(p["seq"] < first_heldout for p in predictions)
    exponential = next(p["body"] for p in predictions if p["body"]["law"] == "exponential")
    assert exponential["groups"] == ["square", "hexagon", "triangle"]
    chosen = ledger.of("plan")[0]["body"]["chosen"]  # the same three settings in every group
    assert len(chosen) == 3 and exponential["order"] == [
        [g, x] for g in ("square", "hexagon", "triangle") for x in chosen
    ]
    assert len(exponential["centre"]) == 9 and len(exponential["parts"]) == 21
    verdict = ledger.of("verdict")[-1]["body"]
    test = next(t for t in verdict["tests"] if t["law"] == "exponential")
    assert test["status"] == "consistent" and test["m"] == 9 and set(test["by_group"]) == {
        "square", "hexagon", "triangle",
    }  # fmt: skip
    assert all(t["status"] == "rejected" for t in verdict["tests"] if t["law"] != "exponential")
    assert verdict["robustness"] and all(v["agrees"] for v in verdict["robustness"])
    assert verdict["cites"]["sharing"] == ledger.of("sharing")[0]["hash"]
    assert ledger.verify() == [] and check_order(ledger, lab) == []
    checked = cli.verify_lab(lab, rerun=3)  # three records of each group, made again
    assert checked["problems"] == [] and checked["reruns"] == {"checked": 9, "identical": 9}
    report = (lab / "reports" / "rate-0.md").read_text()
    assert "**Verdict: found**: exponential" in report and "pooled to find the law" in report
    assert "### Each law fitted to every group at once (log space)" in report
    assert "| exponential | consistent |" in report and "p, each group alone" in report
    assert "## Which constants the groups share" in report and "| b | every group |" in report
    # asked again it is already answered, and adds nothing
    before = len(ledger.entries)
    assert _ask(path, capsys)["verdict"] == "found"
    assert len(Ledger(lab / "ledger.jsonl").entries) == before
    # a held-out record changed after the fact is caught, and the group named
    records = lab / question["body"]["records_files"]["hexagon"]
    lines = records.read_text().splitlines()
    last = json.loads(lines[-1])
    lines[-1] = json.dumps({**last, "y": last["y"] * 1.5}, sort_keys=True, separators=(",", ":"))
    records.write_text("\n".join(lines) + "\n")
    problems = check_order(Ledger(lab / "ledger.jsonl"), lab)
    assert problems and all("group hexagon" in p for p in problems)


def test_groups_that_follow_different_laws_fail_together_and_show_which(tmp_path, capsys):
    path = _question(tmp_path, "mixed", 'kind = "function"\nfunction = "experiment.py:mixed"\n')
    summary = _ask(path, capsys)
    assert summary["verdict"] == "none fits" and summary["sharing"] is None
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    verdict = ledger.of("verdict")[-1]["body"]
    assert all(t["status"] == "rejected" for t in verdict["tests"])
    exponential = next(t for t in verdict["tests"] if t["law"] == "exponential")["by_group"]
    assert (
        exponential["square"]["p"]
        < 0.01
        < min(exponential[g]["p"] for g in ("hexagon", "triangle"))
    )
    assert ledger.of("sharing") == []
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []
    assert (
        "**Verdict: none fits**"
        in next((tmp_path / "lab" / "reports").glob("mixed-*.md")).read_text()
    )


def test_a_pooled_question_done_by_hand_waits_for_every_group_and_carries_on(tmp_path, capsys):
    path = _question(tmp_path, "byhand", 'kind = "manual"\n', "repeats = 3\nmax_rounds = 1\n")
    amplitude = {"square": 20.0, "hexagon": 14.0, "triangle": 29.0}
    results = tmp_path / "lab" / "results"

    def measure(settings) -> None:
        for group, a in amplitude.items():
            with (results / f"byhand.{group}.csv").open("a", newline="") as f:
                for x in settings:
                    for seed in range(3):
                        noise = random.Random(f"hand:{group}:{x}:{seed}").gauss(0, 1)
                        csv.writer(f).writerow([x, a * math.exp(0.05 * x) * math.exp(0.03 * noise)])

    waiting = _ask(path, capsys)
    assert waiting["verdict"] == "awaiting" and waiting["pooled"]
    assert all(f"for group {g}" in waiting["note"] for g in amplitude)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    assert len(ledger.of("run_started")) == 3 and ledger.of("observations") == []
    measure([8, 10, 12, 16, 20, 24, 32])
    waiting = _ask(path, capsys)  # the fit settings are read, the predictions written
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    assert len(ledger.of("observations")) == 3 and ledger.of("prediction")
    chosen = ledger.of("plan")[0]["body"]["chosen"]
    assert waiting["verdict"] == "awaiting" and f"x = {chosen[0]:g}: 3 more" in waiting["note"]
    measure([int(x) for x in chosen])
    done = _ask(path, capsys)
    assert (done["verdict"], done["law"]) == ("found", "exponential")
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    assert len(ledger.questions()) == 1 and len(ledger.of("plan")) == 1
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []


def test_what_cannot_be_pooled_is_asked_group_by_group_or_says_so(tmp_path, capsys):
    function = 'kind = "function"\nfunction = "experiment.py:shared_rate"\n'
    robust = _ask(_question(tmp_path, "robust", function, "repeats = 5\nrobust = true\n"), capsys)
    assert not robust["pooled"] and set(robust["groups"]) == {"square", "hexagon", "triangle"}
    single = _ask(_question(tmp_path, "single", function, "repeats = 1\n"), capsys)
    assert not single["pooled"] and single["verdict"] in ("found", "inconclusive")
    # a table with one row a setting: the groups cannot be pooled, and it says what to do
    rows = ["x,y,lattice"]
    for group, a in {"square": 20.0, "hexagon": 14.0, "triangle": 29.0}.items():
        rows += [
            f"{x},{a * math.exp(0.05 * x)},{group}"
            for x in (8, 10, 12, 16, 20, 24, 32, 40, 48, 64, 96, 128)
        ]
    (tmp_path / "one.csv").write_text("\n".join(rows) + "\n")
    table = _ask(
        _question(
            tmp_path, "table", 'kind = "table"\ntable = "one.csv"\ngroup_column = "lattice"\n', ""
        ),
        capsys,
    )
    assert table["pooled"] and table["verdict"] == "inconclusive"
    assert "pool_groups = false" in table["note"]
