"""A question whose settings are summarised by the medians of their runs."""

import json
import math

import pytest

from research_loop import cli
from research_loop.ledger import Ledger, check_order
from research_loop.question import Question, QuestionError

EXPERIMENT = '''
import math, random

def skewed(x, seed):
    """25 ln x - 20 plus 6 times a Gumbel variable, in whole steps: like a settling time."""
    u = random.Random(f"skewed:{x}:{seed}").random()
    return round(25.0 * math.log(x) - 20.0 - 6.0 * math.log(-math.log(u)))

def skewed_groups(x, seed, group):
    scale = {"one": 1.0, "two": 1.4}[group]
    u = random.Random(f"skewed:{group}:{x}:{seed}").random()
    return round(scale * (25.0 * math.log(x) - 20.0) - 6.0 * math.log(-math.log(u)))
'''


def _question(tmp_path, name, extra="", function="skewed"):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / f"{name}.toml"
    path.write_text(
        f'id = "{name}"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\nheldout_pool = [40, 64, 128]\n'
        f'repeats = 40\nsummary = "median"\nspace = "linear"\n{extra}[experiment]\n'
        f'kind = "function"\nfunction = "experiment.py:{function}"\n'
    )
    return path


def _ask(path, capsys):
    capsys.readouterr()
    assert cli.main(["ask", str(path)]) == 0
    return json.loads(capsys.readouterr().out)


def test_a_question_on_medians_finds_the_law_and_judges_medians(tmp_path, capsys):
    summary = _ask(_question(tmp_path, "medians"), capsys)
    assert (summary["verdict"], summary["law"]) == ("found", "logarithmic")
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    prediction = next(
        p["body"] for p in ledger.of("prediction") if p["body"]["law"] == "logarithmic"
    )
    assert prediction["errors"] == "median" and prediction["noise_unit"] == "median"
    verdict = ledger.of("verdict")[-1]["body"]
    test = next(t for t in verdict["tests"] if t["law"] == "logarithmic")
    assert test["errors"] == "median" and test["reference"].startswith("simulated")
    # the fitted constant b is the median's: the Gumbel's median sits 6 (-ln ln 2) above -20
    fit = verdict["combined_fits"]["logarithmic"]["params"]
    assert fit["b"] == pytest.approx(-20.0 - 6.0 * math.log(math.log(2.0)), abs=2.5)
    close = verdict["closeness"]
    assert close["closest"] == "logarithmic" and close["laws"][0]["bound"] < 0.15
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []


def test_groups_on_medians_are_asked_one_by_one(tmp_path, capsys):
    extra = 'groups = ["one", "two"]\n'
    summary = _ask(_question(tmp_path, "pairs", extra, "skewed_groups"), capsys)
    assert not summary["pooled"] and set(summary["groups"]) == {"one", "two"}
    if summary["verdict"] == "found":
        verdict = Ledger(tmp_path / "lab" / "ledger.jsonl").of("verdict")[-1]["body"]
        assert (
            verdict["sharing_not_compared"]
            == "which constants the groups share is not compared for medians"
        )


def test_a_median_question_is_checked_before_anything_runs():
    base = {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5], "repeats": 20,
            "experiment": {"kind": "function", "function": "e.py:f"}}  # fmt: skip
    assert Question.from_dict({**base, "summary": "median"}).summary == "median"
    for extra, message in (
        ({"summary": "mode"}, "summary must be one of"),
        ({"summary": "median", "robust": True}, "robust already"),
        ({"summary": "median", "data": "counts"}, "for values"),
        ({"summary": "median", "repeats": 5}, "at least 10 runs"),
    ):
        with pytest.raises(QuestionError, match=message):
            Question.from_dict({**base, **extra})
