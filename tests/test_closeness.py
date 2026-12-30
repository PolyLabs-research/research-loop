"""How close each law came when none fits exactly, and the approximate verdict."""

import json
import math

import pytest
from scipy import stats

from research_loop import cli
from research_loop.analysis import (
    closeness_note,
    closeness_of,
    nearness,
    own_interval,
    within_tolerance,
)
from research_loop.experiment import observe
from research_loop.ledger import Ledger, check_order
from research_loop.question import Question, QuestionError

EXPERIMENT = '''
import math, random

SCALE = {"square": 1.0, "hexagon": 0.8, "triangle": 1.25}

def law(x, k):
    """A logarithm whose slope eases at large x: 25 ln x - 20 - k (ln x / ln 8)^2."""
    return 25.0 * math.log(x) - 20.0 - k * (math.log(x) / math.log(8)) ** 2

def bent(x, seed):
    noise = random.Random(f"bent:{x}:{seed}").gauss(0, 1)
    return law(x, 2.0) * math.exp(0.05 * noise)

def bent_groups(x, seed, group):
    noise = random.Random(f"bent:{group}:{x}:{seed}").gauss(0, 1)
    return SCALE[group] * law(x, 2.0) * math.exp(0.05 * noise)
'''


def truth(x: float) -> float:
    return 25.0 * math.log(x) - 20.0 - 2.0 * (math.log(x) / math.log(8)) ** 2


def _question(tmp_path, name: str, extra: str = "", function: str = "bent"):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / f"{name}.toml"
    path.write_text(
        f'id = "{name}"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\nheldout_pool = [64, 96, 128]\n'
        f'repeats = 40\n{extra}[experiment]\nkind = "function"\n'
        f'function = "experiment.py:{function}"\n'
    )
    return path


def _ask(path, capsys):
    capsys.readouterr()
    assert cli.main(["ask", str(path)]) == 0
    return json.loads(capsys.readouterr().out)


def test_a_setting_s_own_runs_say_where_its_true_value_lies():
    o = observe(10.0, [{"y": v} for v in (9.0, 10.0, 11.0, 10.0)])
    value, se, dof = own_interval(o, "linear")
    assert (value, dof) == (10.0, 3.0) and se == pytest.approx(math.sqrt(2.0 / 3.0 / 4.0))
    value, se, dof = own_interval(o, "log")
    assert value == pytest.approx(o.log_mean) and dof == 3.0
    one = observe(10.0, [{"y": 10.0, "y_err": 0.5}])
    assert own_interval(one, "linear") == (10.0, 0.5, math.inf)
    assert own_interval(one, "log")[1] == pytest.approx(0.05)
    assert own_interval(observe(10.0, [{"y": 10.0}]), "linear") is None  # one run, no error


def test_the_bound_is_the_miss_plus_the_reach_of_every_setting_at_once():
    rows = [("a", {"label": 1}, 10.0, 0.5, 4.0), ("b", {"label": 2}, 20.0, 1.0, 9.0)]
    centres = {"near": {"a": 10.4, "b": 19.0}, "far": {"a": 13.0, "b": 26.0}, "short": {"a": 1.0}}
    close = closeness_of(rows, centres, "linear")
    q_a, q_b = stats.t.isf(0.05 / 4, 4.0), stats.t.isf(0.05 / 4, 9.0)
    near = close["laws"][0]
    assert close["closest"] == "near" and [e["law"] for e in close["laws"]] == ["near", "far"]
    assert near["bound"] == pytest.approx(
        max((0.4 + 0.5 * q_a) / (10.0 - 0.5 * q_a), (1.0 + 1.0 * q_b) / (20.0 - 1.0 * q_b))
    )
    assert near["worst_miss"] == pytest.approx(-0.05)  # 19 against 20
    assert close["settings"] == 2 and close["level"] == 0.95
    log = closeness_of([("a", {}, 0.0, 0.1, math.inf)], {"law": {"a": 0.2}}, "log")
    assert log["bound"] == pytest.approx(math.expm1(0.2 + 0.1 * stats.norm.isf(0.025)))
    assert closeness_of([], centres, "linear") is None


def test_a_law_whose_prediction_was_not_finite_gets_no_bound():
    """A prediction that was not finite (a law below zero in log space) is kept in the ledger as
    null; that law is left out of the bounds, and the others are bounded as before."""
    from research_loop.analysis import closeness

    question = Question.from_dict(
        {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5, 6],
         "experiment": {"kind": "function", "function": "e.py:f"}}
    )  # fmt: skip
    held = [observe(x, [{"y": v} for v in (9.5, 10.0, 10.5)]) for x in (5.0, 6.0)]
    predictions = {
        "good": {"labels": [5.0, 6.0], "centre": [10.1, 9.9]},
        "gone": {"labels": [5.0, 6.0], "centre": [10.0, None]},
    }
    close = closeness(question, predictions, held, "linear")
    assert [e["law"] for e in close["laws"]] == ["good"] and close["closest"] == "good"


def test_where_a_law_said_nothing_it_has_no_miss():
    """Inside a jump what a law at its limit gives is one of many curves (analysis.unsaid)."""
    rows = [("a", {"label": 1}, 10.0, 0.5, 4.0), ("b", {"label": 2}, 20.0, 1.0, 9.0)]
    centres = {"step": {"a": 3.0, "b": 19.9}, "line": {"a": 12.0, "b": 26.0}, "mute": {"a": 9.0}}
    close = closeness_of(rows, centres, "linear", {"step": {"a"}, "mute": {"a", "b"}})
    assert [e["law"] for e in close["laws"]] == ["line", "step"] and close["closest"] == "line"
    step = close["laws"][1]
    assert step["silent"] == [{"label": 1}] and step["worst_miss"] == pytest.approx(-0.005)
    assert step["bound"] < close["bound"]  # but of one setting only: it is never named for that
    alone = closeness_of(rows, {"step": centres["step"]}, "linear", {"step": {"a"}})
    question = Question.from_dict(
        {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5, 6], "tolerance": 0.9,
         "experiment": {"kind": "function", "function": "e.py:f"}}
    )  # fmt: skip
    assert closeness_note(alone) == "" and within_tolerance(question, alone) is None


def test_a_setting_where_y_may_be_nothing_has_no_bound_and_a_report_all_the_same(tmp_path, capsys):
    """The ledger holds a bound without end as null, and the report used to end in an error."""
    (tmp_path / "experiment.py").write_text(
        "import random\n\ndef f(x, seed):\n"
        '    return x - 6.0 + 0.5 * random.Random(f"{x}:{seed}").gauss(0, 1)\n'
    )
    path = tmp_path / "zero.toml"
    path.write_text(
        'id = "zero"\nfit_at = [1, 2, 3, 4, 5, 7, 8]\nheldout_pool = [6, 9]\nrepeats = 6\n'
        'laws = ["constant", "linear"]\n[experiment]\nkind = "function"\n'
        'function = "experiment.py:f"\n'
    )
    out = _ask(path, capsys)
    assert (out["verdict"], out["law"]) == ("found", "linear")
    text = (tmp_path / "lab" / "reports" / "zero-0.md").read_text()
    assert "| no finite bound (a setting's value too uncertain) |" in text


def test_a_last_test_asks_how_near_a_law_is_only_where_it_was_made():
    """In a last test two settings are come back to with a few runs. By those alone y could be 20%
    off there however right a law is, and no law could ever pass. They count by what they show."""
    question = Question.from_dict({
        "id": "q", "range": [8, 256], "experiment": {"kind": "function", "function": "e.py:f"},
    })  # fmt: skip
    around = lambda y, n, spread: [  # noqa: E731
        {"y": y * math.exp(spread * (2 * i / (n - 1) - 1))} for i in range(n)
    ]
    few, many = observe(8.0, around(9.0, 10, 0.4)), observe(100.0, around(51.0, 200, 0.4))
    said = [{"law": "near", "labels": [8.0, 100.0], "centre": [math.log(9.3), math.log(50.0)]},
            {"law": "gone", "labels": [8.0, 100.0], "centre": [None, math.log(50.0)]}]  # fmt: skip
    near = nearness(question, said, [few, many], "log", [100.0], 0.0)
    assert list(near) == ["near"] and 0.02 < near["near"] < 0.06
    assert nearness(question, said, [few, many], "log", None, 0.0)["near"] > 0.15  # of all alike
    off = observe(8.0, around(14.0, 10, 0.05))  # but what they do show counts: 50% above it
    assert 0.4 < nearness(question, said, [off, many], "log", [100.0], 0.0)["near"] < 0.5
    assert nearness(question, said, [few], "log", [100.0], 0.0) == {}  # it was not made at all
    # where y is about zero a share of it means nothing, and one of `least` does
    zero = observe(100.0, [{"y": v} for v in (-0.1, 0.1, -0.05, 0.05, 0.0)])
    said = [{"law": "line", "labels": [100.0], "centre": [0.2]}]
    told = nearness(question, said, [zero], "linear", [100.0], 5.0)["line"]
    assert told == pytest.approx((0.2 + stats.t.isf(0.025, 4) * 0.0790569 / math.sqrt(5)) / 5)


def test_none_fits_says_which_law_came_closest_and_a_tolerance_names_it(tmp_path, capsys):
    exact = _ask(_question(tmp_path, "exact"), capsys)
    assert exact["verdict"] == "none fits" and exact["law"] is None
    assert "the closest, logarithmic, came within" in exact["note"]
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    verdict = ledger.of("verdict")[-1]["body"]
    close = verdict["closeness"]
    assert close["closest"] == "logarithmic" and close["settings"] == 3
    bound = close["bound"]
    assert 0.02 < bound < 0.08
    # the logarithm's recorded predictions are within the bound of the truth at every setting
    prediction = next(
        p["body"] for p in ledger.of("prediction") if p["body"]["law"] == "logarithmic"
    )
    true_miss = max(
        abs(math.exp(c) / truth(x) - 1)
        for x, c in zip(prediction["labels"], prediction["centre"], strict=True)
    )
    assert true_miss <= bound
    # with a tolerance the bound fits inside, the same data name the logarithm, approximately
    loose = _ask(_question(tmp_path, "loose", f"tolerance = {bound + 0.01:.3f}\n"), capsys)
    assert (loose["verdict"], loose["law"]) == ("approximate", "logarithmic")
    tight = _ask(_question(tmp_path, "tight", f"tolerance = {bound - 0.01:.3f}\n"), capsys)
    assert tight["verdict"] == "none fits" and "outside the question's tolerance" in tight["note"]
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    approximate = [e for e in ledger.of("verdict") if e["body"]["verdict"] == "approximate"][-1]
    assert approximate["body"]["final"] and approximate["body"]["law"] == "logarithmic"
    assert approximate["body"]["robustness"]  # an approximate law is checked for fragility too
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []
    report = next((tmp_path / "lab" / "reports").glob("loose-*.md")).read_text()
    assert (
        "**Verdict: approximate**: logarithmic" in report
        and "### How close each law came" in report
    )


def test_pooled_groups_get_the_same_answer(tmp_path, capsys):
    extra = 'groups = ["square", "hexagon", "triangle"]\ntolerance = 0.08\n'
    summary = _ask(_question(tmp_path, "groups", extra, function="bent_groups"), capsys)
    assert summary["pooled"] and (summary["verdict"], summary["law"]) == (
        "approximate",
        "logarithmic",
    )
    assert summary["sharing"] is None  # constants are compared for a law found exactly
    verdict = Ledger(tmp_path / "lab" / "ledger.jsonl").of("verdict")[-1]["body"]
    assert verdict["closeness"]["settings"] == 9
    assert {p["group"] for p in verdict["closeness"]["laws"][0]["points"]} == {
        "square",
        "hexagon",
        "triangle",
    }


def test_a_tolerance_is_checked_before_anything_runs():
    base = {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5],
            "experiment": {"kind": "function", "function": "e.py:f"}}  # fmt: skip
    assert Question.from_dict({**base, "tolerance": "0.05"}).tolerance == 0.05
    for value in (0, 1.5, -0.1):
        with pytest.raises(QuestionError, match="share of the value"):
            Question.from_dict({**base, "tolerance": value})
    with pytest.raises(QuestionError, match="values with plain means"):
        Question.from_dict({**base, "tolerance": 0.05, "data": "counts"})
