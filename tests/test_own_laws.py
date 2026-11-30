"""A question's own laws: a constant held at a known value, and a form the library lacks."""

from __future__ import annotations

import json

import pytest
from kepler import LAWS

from research_loop import cli, own_laws
from research_loop.ledger import Ledger
from research_loop.question import Question, QuestionError

EXPERIMENT = '''
import math, random


def edge(x, seed):
    """A level of 2 approached as x**(-2/3), then 1/x, with scatter that shrinks the same
    way. One run is the mean of a hundred draws, reported with its own standard error, so
    that each setting is weighted by how well it is known."""
    rng = random.Random(f"edge:{x}:{seed}")
    centre = 2.0 - 4.4 * x ** (-2 / 3) + 1.0 / x
    draws = [centre + rng.gauss(0.0, 2.2 * x ** (-2 / 3)) for _ in range(100)]
    mean = sum(draws) / len(draws)
    spread = math.sqrt(sum((d - mean) ** 2 for d in draws) / (len(draws) - 1))
    return mean, spread / math.sqrt(len(draws))


def hump(x, seed):
    """The same for x and 1/x: highest at x = 1, falling away on both sides."""
    rng = random.Random(f"hump:{x}:{seed}")
    u = 2.0 * math.sqrt(x) / (1.0 + x)
    return 1.5 + 0.8 * u ** 1.3 + rng.gauss(0.0, 0.004)
'''

EDGE = """
id = "edge"
fit_at = [100, 150, 200, 300, 400, 600, 800, 1200]
heldout_pool = [1600, 2400, 3200, 4800]
repeats = 1
laws = ["constant", "power", "shifted_power", "edge"]

[own_laws.edge]
formula = "c + a*x**(-2/3) + d/x"
start = { c = 1.9, a = -3.0, d = 0.5 }

[experiment]
kind = "function"
function = "experiment.py:edge"
"""

HUMP = """
id = "hump"
fit_at = [0.0625, 0.125, 0.25, 0.5, 1, 2, 4, 8]
heldout_pool = [0.09, 0.35, 1.4, 5.7, 16]
repeats = 8
laws = ["constant", "linear", "power", "logarithmic", "turned"]

[own_laws.turned]
formula = "c + a*(2*sqrt(x)/(1 + x))**b"
start = { c = 1.0, a = 1.0, b = 1.0 }
description = "a level approached as a power of a quantity that is the same for x and 1/x"

[experiment]
kind = "function"
function = "experiment.py:hump"
"""


@pytest.fixture(autouse=True)
def _forget_own_laws():
    """Own laws are registered with Kepler by name; each test starts without the others'."""
    yield
    for name in set(LAWS) - own_laws.LIBRARY:
        del LAWS[name]


def _ask(tmp_path, capsys, text: str, name: str) -> dict:
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / f"{name}.toml"
    path.write_text(text)
    capsys.readouterr()
    assert cli.main(["ask", str(path)]) == 0
    return json.loads(capsys.readouterr().out)


def _last_fits(tmp_path, qid: str) -> dict:
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    question = [q for q in ledger.questions() if q["body"]["id"] == qid][-1]
    fits = {}
    for entry in ledger.of("verdict"):
        if entry["body"].get("question") == question["hash"]:
            fits = entry["body"].get("all_data_fits") or fits
    return fits


def test_a_constant_held_at_a_known_value_gives_a_sharper_limit(tmp_path, capsys):
    """The library's shifted_power fits the power; the question's own law holds it at -2/3,
    as the experiment has it, and reads the level more sharply (here 0.0016 against 0.0028)."""
    summary = _ask(tmp_path, capsys, EDGE, "edge")
    assert summary["verdict"] in {"found", "inconclusive", "fragile"}
    fits = _last_fits(tmp_path, "edge")
    held, free = fits["edge"], fits["shifted_power"]
    assert held["success"] and set(held["params"]) == {"c", "a", "d"}
    assert held["params"]["c"] == pytest.approx(2.0, abs=4 * held["stderr"]["c"])
    assert held["stderr"]["c"] < 0.75 * free["stderr"]["c"]
    report = (tmp_path / "lab" / "reports" / "edge-0.md").read_text()
    assert "edge" in report and "c + a*x**(-2/3) + d/x" in report


def test_a_form_the_library_lacks_is_found(tmp_path, capsys):
    summary = _ask(tmp_path, capsys, HUMP, "hump")
    assert (summary["verdict"], summary["law"]) == ("found", "turned")
    fit = _last_fits(tmp_path, "hump")["turned"]
    assert fit["params"]["c"] == pytest.approx(1.5, abs=0.02)
    assert fit["params"]["b"] == pytest.approx(1.3, abs=0.1)
    # the law is recorded with the question, so a report can be rebuilt without the file
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    spec = ledger.questions()[-1]["body"]["spec"]
    assert spec["own_laws"]["turned"]["formula"] == "c + a*(2*sqrt(x)/(1 + x))**b"
    del LAWS["turned"]
    capsys.readouterr()
    assert cli.main(["report", "--lab", str(tmp_path / "lab")]) == 0
    rebuilt = (tmp_path / "lab" / "reports" / "hump-0.md").read_text()
    assert "y = c + a*(2*sqrt(x)/(1 + x))**b" in rebuilt
    # asked again, an answered question is not run again
    again = _ask(tmp_path, capsys, HUMP, "hump")
    assert again["verdict"] == "found" and len(Ledger(tmp_path / "lab" / "ledger.jsonl")) == len(
        ledger
    )


def _question(own: dict, laws: list[str]) -> Question:
    return Question.from_dict(
        {
            "id": "q",
            "fit_at": [1, 2, 3, 4],
            "heldout_pool": [5, 6],
            "laws": laws,
            "own_laws": own,
            "experiment": {"kind": "manual"},
        }
    )


GOOD = {"formula": "c + a/x", "start": {"c": 1.0, "a": 2.0}}


@pytest.mark.parametrize(
    "own, laws, says",
    [
        ({"Mine": GOOD}, ["Mine"], "lower-case"),
        ({"power": GOOD}, ["power"], "already has a law of that name"),
        ({"mine": {"formula": "c + a/x"}}, ["mine"], "needs `start`"),
        ({"mine": {"start": {"c": 1.0}}}, ["mine"], "needs a formula"),
        ({"mine": {**GOOD, "start": {"c": 1.0, "a": 0}}}, ["mine"], "other than 0"),
        ({"mine": {**GOOD, "formula": "c + a/x + k"}}, ["mine"], "neither x nor constants"),
        ({"mine": {**GOOD, "start": {"c": 1.0, "a": 2.0, "b": 1.0}}}, ["mine"], "does not use"),
        ({"mine": {**GOOD, "guess": 1}}, ["mine"], "unknown keys"),
        ({"mine": {**GOOD, "formula": "c + a/("}}, ["mine"], "cannot be read"),
        ({"mine": GOOD}, ["power"], "not named in `laws`"),
        ({}, ["mine"], "unknown laws"),
    ],
)
def test_own_laws_are_checked_before_anything_runs(own, laws, says):
    with pytest.raises(QuestionError, match=says):
        _question(own, laws)


def test_an_own_law_knows_where_it_can_be_fitted():
    question = _question({"mine": GOOD, "plain": {"formula": "a*x + b*x**2",
                                                  "start": {"a": 1.0, "b": 1.0}}},
                         ["mine", "plain"])  # fmt: skip
    assert question.laws == ("mine", "plain")
    assert LAWS["mine"].positive_x and not LAWS["plain"].positive_x
    assert LAWS["mine"].domain_problem([0.0, 1.0]) and not LAWS["plain"].domain_problem([0.0, 1.0])
    assert LAWS["mine"].params == ("c", "a")  # in the formula's order, whatever `start`'s
    assert LAWS["mine"].initial([1.0, 2.0], [3.0, 2.0]) == [1.0, 2.0]
    backwards = {"formula": "c + a/x", "start": {"a": 2.0, "c": 1.0}}
    assert own_laws.constants_of(backwards) == ("c", "a")
    assert question.to_dict()["own_laws"]["mine"] == GOOD


def test_one_name_cannot_stand_for_two_forms():
    _question({"mine": GOOD}, ["mine"])
    _question({"mine": GOOD}, ["mine"])  # the same again is the same law
    with pytest.raises(QuestionError, match="already defined"):
        _question({"mine": {"formula": "c + a*x", "start": {"c": 1.0, "a": 2.0}}}, ["mine"])


def test_own_laws_are_for_values():
    with pytest.raises(QuestionError, match="for values"):
        Question.from_dict(
            {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5], "data": "counts",
             "laws": ["mine"], "own_laws": {"mine": GOOD},
             "experiment": {"kind": "manual"}}
        )  # fmt: skip


def test_an_own_law_is_compared_across_groups_where_the_data_are():
    """Groups are compared with each law written about a point inside the data (kepler's
    anchored_law). An own law goes through that the same way as the library's: its level is
    the constant compared, and the law it becomes is the same curve."""
    from kepler import anchored_law

    own_laws.register({"edge": {"formula": "c + a*x**(-2/3)", "start": {"c": 2.0, "a": -1.0}}})
    about, anchor = anchored_law("edge", 125.0)
    assert anchor == {"x": 125.0, "constant": "c", "kind": "offset"}
    assert about.params == ("c", "a")
    # with its level set to the curve's value at x = 125, the anchored law is the same curve
    c, a = 2.0, -4.0
    level = c + a * 125.0 ** (-2 / 3)
    for x in (100.0, 125.0, 800.0):
        assert value(about, x, level, a) == pytest.approx(value(LAWS["edge"], x, c, a), rel=1e-12)


def value(law, x, *constants):
    expr, symbols = law.parametrized()
    return float(expr.subs(dict(zip(symbols, constants, strict=True))).subs("x", x))
