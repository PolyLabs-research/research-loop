"""A y that jumps between two settings. A law fitted to it is at its limit: it passes the settings
on either side whichever way y goes from the one to the other (kepler's `Fit.gaps`). The loop has to
go and look there, and until it has, to say that this is not known."""

import json
import math
import re
from pathlib import Path

import numpy as np
import pytest
from kepler import fit_tally, heldout_test, tally
from test_go import Drawn, go

from research_loop import cli, expect
from research_loop.analysis import (
    _judge_tallies,
    decide,
    fit_laws,
    fragility,
    limit_of,
    only_bounded,
    open_by,
    prediction_body,
    predictions_for,
    runs_of,
    tallies_of,
    with_bounds,
    with_variants,
)
from research_loop.experiment import observe
from research_loop.menu import menu_for
from research_loop.picture import Picture
from research_loop.question import Question
from research_loop.report_go import render_go
from research_loop.scatter import Scatter, judge, predicted

STEP = {"formula": "c + a/(1 + exp(-k*(x - m)))", "start": {"c": 1.0, "a": 1.0, "k": 1.0, "m": 5.0}}
LAWS = ["constant", "linear", "power", "logistic", "relaxation"]
OWN = {"laws": [*LAWS, "step"], "own_laws": {"step": STEP}}
ANY = {"range": (1, 10, 0), "repeats": 5}  # any number from 1 to 10


def rise(x):
    """From 0 to 1 at 4.4, nearly all of it between 4.33 and 4.47."""
    return 1 / (1 + math.exp(min(max(-60.0 * (x - 4.4), -700.0), 700.0)))


def up(x):
    return 2 + 3 * rise(x)


def told_of(out, law):
    return [t for v in out.ledger.of("verdict") for t in v["body"].get("tests") or []
            if t["law"] == law]  # fmt: skip


# ---- what `lab go` does --------------------------------------------------------------------------


def test_the_next_runs_go_into_the_jump_and_what_is_left_of_it_is_told():
    out = go(Drawn(up, 0.03), runs=600, **OWN, **ANY)
    assert (out.verdict, out.law) == ("found", "step")
    # the first look found y at 2 up to 3.98 and at 5 from 5.75; four settings later it is known
    # to a fortieth where y jumps
    ((low, high),) = out.body["jumps"]
    assert 3.98 < low < 4.4 < high < 5.01 and high / low < 1.04
    assert f", but not between {low:g} and {high:g}" in out.note
    assert out.body["known_to"] < 0.06 and out.body["width"] > 0.5
    # a run inside a jump says nothing against the law that had left it open
    tests = told_of(out, "step")
    assert not any(t["status"] == "rejected" for t in tests)
    assert sum("not tested there" in (t.get("note") or "") for t in tests) >= 3
    assert any(low < t["x"] < high for t in out.body["over_the_range"])
    text = render_go(out.ledger, out.ledger.questions()[0]["hash"])
    assert (
        "(only bounded), m = 4.4" in text and "The data only bound k: the curve is at its" in text
    )
    assert "step passes both, whichever way y takes in between" in text
    assert f"**To see how y goes between {low:g} and {high:g}**: about " in text
    assert "| 4.37 | - | - | - | none | - | not known |" in text


def test_a_y_about_zero_is_looked_at_where_it_jumps():
    """Where y is mostly about zero the loop spreads its runs evenly, for a bound; but not before
    it has looked at what y does in between."""
    out = go(
        Drawn(lambda x: 5 * rise(x), 0.1, added=True), runs=400, space="linear", laws=LAWS, **ANY
    )
    looked = [
        p for p in out.plans if "in between two of the settings it does something" in p["why"]
    ]
    # half-way again and again, down to an eighth of a check's step
    assert [list(p["runs"]) for p in looked] == [
        ["5.01"], ["4.37"], ["4.17", "4.679"], ["4.269", "4.522"]]  # fmt: skip
    assert out.plans.index(looked[0]) == 1  # right after the first look
    assert out.body["jumps"] == [[4.269, 4.37], [4.37, 4.522]]
    assert "but not between 4.269 and 4.37 and between 4.37 and 4.522" in out.note
    assert out.verdict == "inconclusive"
    assert "is known to about 0." in out.note  # and not to 5, which it is inside the jump


def sharp(at, low=2.0, high=5.0):
    return lambda x: high if x > at else low


@pytest.mark.parametrize("truth, at, span", [
    (up, 4.4, (1, 10, 0)), (up, 4.4, (1, 10)), (sharp(7.0), 7.0, (1, 10, 0)),
    (sharp(8.4197), 8.4197, (1, 10, 0)),
], ids=["steep", "steep, whole numbers", "7", "8.4197"])  # fmt: skip
def test_an_exact_jump_is_found_exactly(truth, at, span):
    """The tails of the step differ from its levels in the last digits only, and more than one step
    has them: a prediction from there is as good as its own error and no better. And where y jumps
    is told as it is of any other outcome."""
    out = go(Drawn(truth, 0.0), runs=200, **OWN, **{**ANY, "range": span})
    assert (out.verdict, out.law) == ("found", "step") and "exactly" in out.note
    assert not any(t["status"] == "rejected" for t in told_of(out, "step"))
    assert not any("no law or curve fits" in p["why"] for p in out.plans)
    if truth is not up:  # (that one is steep, and a run half way up says how steep)
        ((low, high),) = out.body["jumps"]
        assert low <= at < high and high / low < 1.05


def from_there(name, place):
    """The same step, looked for from another place on."""
    start = {**STEP["start"], "m": place}
    return {"laws": [*LAWS, name], "own_laws": {name: {**STEP, "start": start}}}


def holds(out, truth):
    """Whether y is as well known as the answer says, wherever it says anything of it."""
    over = out.body.get("jumps") or []
    rows = [r for r in out.body["over_the_range"] if not any(a < r["x"] < b for a, b in over)]
    return max(abs(r["y"] / truth(r["x"]) - 1) for r in rows) <= out.body["known_to"]


def test_a_jump_in_a_range_that_is_narrow_beside_where_it_lies():
    """From 1,550 to 1,560: four figures do not tell the settings there apart."""
    truth = sharp(1554.4)
    out = go(Drawn(truth, 0.03, key=17), runs=600, range=(1550, 1560, 0), repeats=5,
             **from_there("step_1555", 1555.0))  # fmt: skip
    ((low, high),) = out.body["jumps"]
    assert low < 1554.4 < high and high - low < 0.25
    assert (out.verdict, out.law) == ("found", "step_1555") and holds(out, truth)


def test_a_jump_from_one_whole_number_to_the_next():
    """There is no setting in between to measure: y goes from the one to the other at once."""
    truth = sharp(64)
    out = go(Drawn(truth, 0.03, key=14), runs=600, range=(8, 256), repeats=5,
             **from_there("step_60", 60.0))  # fmt: skip
    assert (out.verdict, out.law) == ("found", "step_60") and holds(out, truth)
    assert {64.0, 65.0} <= {m["x"] for m in out.body["measured"]}
    assert not out.body.get("jumps") and out.body["at_once"] == [[64.0, 65.0]]
    (told,) = [c for c in out.body["caveats"] if c.startswith("From 64 to 65")]
    assert re.search(r"the next setting there is, y goes at once from (1\.9|2\.0)\d to \d", told)
    assert "but not between" not in out.note


def test_a_question_without_a_range_leaves_a_jump_open_between_its_settings():
    out = go(Drawn(sharp(4.4), 0.03, key=16), runs=600, range=None, repeats=5,
             fit_at=[1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 5.5, 6], heldout_pool=[7, 8, 9, 10],
             **OWN)  # fmt: skip
    assert out.body["jumps"] == [[4.0, 5.0]] and "but not between 4 and 5" in out.note
    (step,) = [s for s in out.body["next"] if s["what"] == "see how y goes between 4 and 5"]
    assert list(step["at"]) == ["4.5"]


def test_a_jump_smaller_than_the_tolerance_is_counted_in_how_well_y_is_known():
    """Up by 5% where 10% is asked for: nothing to look into, and not known to 1% either."""
    truth = sharp(4.5, 2.0, 2.1)
    out = go(Drawn(truth, 0.004, key=22), runs=300, **OWN, **ANY)
    assert out.verdict in ("found", "known") and not out.body.get("jumps")
    assert 0.05 <= out.body["known_to"] <= 0.1 and holds(out, truth)


@pytest.mark.parametrize("spread", [0.03, 0.0])
def test_a_last_test_inside_the_jump_is_none(spread):
    """`confirm_at` names a setting where, as it turns out, y jumps: the law has said nothing of it,
    and another is taken."""
    out = go(Drawn(sharp(4.4), spread, key=20), runs=600, confirm_at=[4.42], **OWN, **ANY)
    assert (out.verdict, out.law) == ("found", "step")
    # that other laws, which no longer stood, were tested there and failed does not make it one
    (test,) = [v["body"]["tests"] for v in out.ledger.of("verdict")
               if any(t.get("unasked") for t in v["body"].get("tests") or [])]  # fmt: skip
    step, *others = sorted(test, key=lambda t: t["law"] != "step")
    assert step["unasked"] == [4.42] and step["status"] != "rejected"
    assert others and all(t["status"] == "rejected" for t in others)
    (last,) = out.body["last_tests"]
    assert last["at"] != [4.42] and last["passed"] == ["step"]
    assert f"passed the last test at {last['at'][0]:g}" in out.note
    (told,) = [c for c in out.body["caveats"] if c.startswith("4.42 was kept aside")]
    assert told.endswith(f"the last test was made at {last['at'][0]:g} instead.")
    assert "nothing had been said of y there that could be tested" in told


def test_a_gap_that_makes_no_difference_is_not_told():
    """A decay that is over before the second setting may go in more than one way in between, and
    all of them within the tolerance once 1.04 and 1.08 were measured."""
    out = go(Drawn(lambda x: 2 + 3 * math.exp(-(x - 1) / 0.05), 0.03), runs=600, laws=LAWS, **ANY)
    assert out.verdict in ("known", "found") and not out.body.get("jumps")
    assert "but not between" not in out.note
    at = [m["x"] for m in out.body["measured"]]
    assert len([x for x in at if 1 < x < 1.17]) >= 2


# ---- the text ------------------------------------------------------------------------------------

EXPERIMENT = """
import math, random

def up(x, seed):
    rise = 1.0 / (1.0 + math.exp(-min(max(60.0 * (x - 4.4), -700.0), 700.0)))
    return (2.0 + 3.0 * rise) * math.exp(0.03 * random.Random(f"{x}:{seed}").gauss(0, 1))
"""


def lab(tmp_path, capsys, *args) -> dict:
    capsys.readouterr()
    assert cli.main([str(a) for a in args]) == 0
    return json.loads(capsys.readouterr().out)


THE_STEP = ("[own_laws.step]", f'formula = "{STEP["formula"]}"',
            "start = { c = 1.0, a = 1.0, k = 1.0, m = 5.0 }")  # fmt: skip


def asked(tmp_path, *lines, own=THE_STEP, body=EXPERIMENT) -> Path:
    (tmp_path / "experiment.py").write_text(body)
    path = tmp_path / "q.toml"
    path.write_text("\n".join([
        'id = "q"', *lines, *own, "[experiment]", 'kind = "function"',
        'function = "experiment.py:up"', "",
    ]))  # fmt: skip
    return path


def test_a_jump_is_written_up_with_what_is_not_known(tmp_path, capsys):
    path = asked(tmp_path, "range = [1, 10, 0]", f"laws = {json.dumps(OWN['laws'])}")
    out = lab(tmp_path, capsys, "go", path, "--runs", 1000)
    assert (out["verdict"], out["law"]) == ("found", "step")
    told = out["finding"]
    assert (told["number"], told["state"], told["fresh_runs"]) == ("F1", "stands", "held")
    text = Path(told["file"]).read_text()
    ledger = [json.loads(line) for line in (tmp_path / "lab" / "ledger.jsonl").open()]
    ((low, high),) = [e for e in ledger if e["body"].get("jumps")][-1]["body"]["jumps"]
    first = text.split("\n\n")[1]
    goes = (
        rf"but between {low:g} and {high:g} \*y\* goes from (1\.9|2\.0)\d to (4\.[89]|5\.[01])\d,"
    )
    assert re.search(goes + " and how is not known", first)
    assert (
        re.search(r"\(only bounded\), m = 4\.[34]", text) and "e+0" not in text
    )  # no interval of 1e8 either way
    assert f"(except between {low:g} and {high:g}), *y* is known to" in text
    assert f"To see how y goes between {low:g} and {high:g}: about " in text
    # and the fresh runs were made where the answer says something
    tried = [e for e in ledger if e["kind"] == "observations"][-1]["body"]["rows"]
    assert not any(low < r["x"] < high for r in tried)
    checked = lab(tmp_path, capsys, "verify", tmp_path / "lab", "--rerun", 2)["questions"][0]
    assert checked["problems"] == [] and checked["warnings"] == []


SLOPE = """
def up(x, seed):  # the same every time
    return 2.0 + x + (0.8 if x >= 4.4 else 0.0)
"""


def test_an_exact_slope_with_a_jump_is_written_up(tmp_path, capsys):
    """Of the many slopes with a step that give every run to the last digit the fit ends at one.
    What that one gives in between was told as known to eight digits, and the fresh runs beside the
    jump then failed an answer that was right."""
    ramp = ("[own_laws.ramp]", 'formula = "c + b*x + a/(1 + exp(-k*(x - m)))"',
            "start = { c = 1.0, b = 1.0, a = 1.0, k = 5.0, m = 5.0 }")  # fmt: skip
    path = asked(tmp_path, "range = [1, 10, 0]", 'laws = ["constant", "linear", "ramp"]',
                 own=ramp, body=SLOPE)  # fmt: skip
    out = lab(tmp_path, capsys, "go", path, "--runs", 300)
    assert (out["verdict"], out["law"]) == ("found", "ramp")
    assert (out["finding"]["state"], out["finding"]["fresh_runs"]) == ("stands", "held")
    ledger = [json.loads(line) for line in (tmp_path / "lab" / "ledger.jsonl").open()]
    verdicts = [e["body"] for e in ledger if e["kind"] == "verdict"]
    final = [v for v in verdicts if v.get("jumps")][-1]
    ((low, high),) = final["jumps"]
    assert low < 4.4 <= high and high / low < 1.05 and 1e-7 < final["known_to"] < 1e-4
    assert final["constants"]["bounded"] == ["k", "m"]
    text = Path(out["finding"]["file"]).read_text()
    assert f"but between {low:g} and {high:g} *y* goes from" in text.split("\n\n")[1]


def test_what_somebody_expects_inside_the_jump_is_not_tried(tmp_path, capsys):
    """Nothing was said of y there, so nothing that comes out there speaks against the answer; and
    a constant that the data only bound has no value to go by."""
    expects = [line for told in ("at = 4.4\nat_least = 3.0", 'constant = "k"\nat_most = 100.0',
                                 "at = 8.0\nat_least = 4.0")
               for line in ("[[expect]]", 'says = "so it is"', *told.split("\n"))]  # fmt: skip
    laws = json.dumps(OWN["laws"])
    path = asked(tmp_path, "range = [1, 10, 0]", f"laws = {laws}", *expects)
    out = lab(tmp_path, capsys, "go", path, "--runs", 600)
    told = out["finding"]
    assert (out["law"], told["state"], told["fresh_runs"]) == ("step", "stands", "held")
    ledger = [json.loads(line) for line in (tmp_path / "lab" / "ledger.jsonl").open()]
    (final,) = [e["body"] for e in ledger if e["body"].get("expected")]
    ((low, high),) = final["jumps"]
    assert low < 4.4 < high
    tried = [e for e in ledger if e["kind"] == "observations"][-1]["body"]["rows"]
    assert 8.0 in [r["x"] for r in tried] and not any(low < r["x"] < high for r in tried)
    came = [(e["outcome"], e.get("came")) for e in final["expected"]]
    assert came[0] == (expect.NOT_TESTED, "it is not known well enough")
    assert came[1] == (expect.NOT_TESTED, "the data only bound it")
    assert came[2][0] == expect.HELD


ASIDE = ("fit_at = [1, 1.5, 2, 3, 4, 5, 6, 7, 8, 9]", "repeats = 8",
         'laws = ["constant", "linear", "step"]')  # fmt: skip


def test_it_does_not_give_up_before_it_has_looked_at_the_end_of_the_range():
    """Of the settings that were measured one lay beyond the step. A relaxation and a power that go
    up there without end were left, nothing within reach told what y is at 10, and the loop stopped
    with 425 of 500 runs in hand."""
    out = go(Drawn(sharp(8.777, 3.33, 6.96), 0.03, key=4), runs=500, **OWN, **ANY)
    (first, *_) = [p["why"] for p in out.plans if p["step"] == "last test"]
    assert first.endswith("what comes at 10, kept aside until now?")
    assert (out.verdict, out.body["standing"]) == ("known", ["step"])
    assert out.body["jumps"] == [[8.56, 8.91]]


def test_a_setting_kept_aside_inside_the_jump_is_not_a_test(tmp_path, capsys):
    """The step is the only law left and says nothing of y at 4.6: that is the reason given."""
    out = lab(tmp_path, capsys, "ask", asked(tmp_path, *ASIDE, "heldout_pool = [4.6]"))
    assert (out["verdict"], out["runs"]) == ("inconclusive", 80)
    assert out["note"] == (
        "step says nothing of y at the held-out settings left in the pool (4.6), so nothing was "
        "tested"
    )


@pytest.mark.parametrize("pool, verdict, says", [
    ("[4.6]", "inconclusive", "every law that could be tested was rejected, but step said nothing "
     "at these settings and is not ruled out"),
    ("[4.6, 9.5]", "found", "step passed its held-out test"),  # the other was predicted, and holds
])  # fmt: skip
def test_a_run_inside_the_jump_says_nothing_against_the_step(tmp_path, capsys, pool, verdict, says):
    """With `contender_window` this wide the line is still in play, and it does say what y is there:
    so the runs are made."""
    path = asked(tmp_path, *ASIDE, f"heldout_pool = {pool}", "contender_window = 1e9",
                 "max_rounds = 1")  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == verdict and says in out["note"]
    text = (tmp_path / "lab" / "reports" / "q-0.md").read_text()
    assert "step: the data do not say how the curve goes at x = 4.6: not tested there." in text
    assert "| step | 4.6 |" in text and "| no bound |" in text
    # what a law that was not tested had inside its band is no 0
    row = "| step | untested | - | - |" if verdict == "inconclusive" else "| 1 of 1 |"
    assert row in text


def test_a_setting_that_the_law_in_play_says_nothing_of_is_told_as_left_out(tmp_path, capsys):
    out = lab(tmp_path, capsys, "ask", asked(tmp_path, *ASIDE, "heldout_pool = [4.6, 9.5]"))
    assert (out["verdict"], out["law"]) == ("found", "step")
    assert out["note"].endswith("it leaves open how y goes between 4 and 5")
    text = next((tmp_path / "lab" / "reports").glob("q-*.md")).read_text()
    assert (
        "step says nothing of y at the held-out settings left in the pool (4.6), whichever way y "
        "goes there: left out." in text
    )
    # without 4, or without 5, it says nothing of more; but at 9.5 it can be asked all the same
    assert "lead with the same law." in text


HUMP = EXPERIMENT.replace(
    "    return (2.0", "    if x == 4.6:\n        rise = 6.0\n    return (2.0"
)


def test_what_no_step_can_give_inside_the_jump_refutes_them_all(tmp_path, capsys):
    """20 between a level of 2 and one of 5. Nothing had been said of y there; but nor is there a
    step that goes through all of it."""
    path = asked(tmp_path, *ASIDE, "heldout_pool = [4.6, 9.5]", "contender_window = 1e9",
                 "max_rounds = 1", body=HUMP)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == "none fits" and out["law"] is None
    assert "those of step by what came out at 4.6, of which nothing had been said" in out["note"]


LATER = ("heldout_pool = [3.5, 6.5, 8.5]", "confirm_at = [4.6, 9.5]")


@pytest.mark.parametrize("body, verdict, says", [
    (EXPERIMENT, "found", "; confirmed at x = 9.5, kept aside for it"),
    (HUMP, "none fits", "step was found, and then failed at x = 4.6, kept aside for it"),
], ids=["a step", "a hump in the jump"])  # fmt: skip
def test_a_last_test_names_the_settings_where_something_was_said(
    tmp_path, capsys, body, verdict, says
):
    out = lab(tmp_path, capsys, "ask", asked(tmp_path, *ASIDE, *LATER, body=body))
    assert out["verdict"] == verdict and says in out["note"]
    ledger = [json.loads(line) for line in (tmp_path / "lab" / "ledger.jsonl").open()]
    (last,) = [e["body"] for e in ledger if e["kind"] == "plan" and e["body"].get("confirms")]
    assert last["chosen"] == [4.6, 9.5] and last["left_out"] == []  # (4.6 is measured as well)


def test_an_exact_step_asked_inside_its_jump_is_not_refuted(tmp_path, capsys):
    """Wherever the fit put the edge, an exact run in between came out otherwise than it said."""
    path = asked(tmp_path, *ASIDE, "heldout_pool = [4.05, 4.6, 4.95, 9.5]",
                 "contender_window = 1e9", "max_rounds = 1",
                 body=EXPERIMENT.replace("0.03 *", "0.0 *"))  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert (out["verdict"], out["law"]) == ("found", "step")
    text = (tmp_path / "lab" / "reports" / "q-0.md").read_text()
    assert "step: the data do not say how the curve goes at x = 4.6, x = 4.95: not tested" in text
    assert "no errors of their own (every run of a setting gave the same)" in text


def test_a_power_that_may_be_as_steep_as_can_be_is_not_asked_beyond_the_last_setting(
    tmp_path, capsys
):
    """y goes as the 40th power of x, and 9 is the only setting that sees any of it. The settings
    say no more than that it is steep: at 9.7 y may be 5 or have no end."""
    path = asked(tmp_path, "fit_at = [1, 2, 3, 4, 5, 6, 7, 8, 9]", "repeats = 8",
                 'laws = ["constant", "linear", "power", "shifted_power"]', "max_rounds = 1",
                 "heldout_pool = [9.7]", own=(),
                 body=EXPERIMENT.replace("3.0 * rise", "3.0 * (x / 9.0) ** 40"))  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == "inconclusive"
    assert (
        "shifted_power says nothing of y at the held-out settings left in the pool (9.7)"
        in (out["note"])
    )


def test_a_pool_that_is_used_up_does_not_hide_what_the_last_round_came_to(tmp_path, capsys):
    path = asked(tmp_path, 'data = "successes"', "fit_at = [1, 2, 3, 4, 5, 6, 7, 8]",
                 "repeats = 40", "heldout_pool = [3.5, 5.5]", 'laws = ["constant", "logistic_p"]',
                 own=(), body="def up(x, seed):\n    return int(x > 4.4)\n")  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == "inconclusive"
    assert out["note"].startswith(
        "no held-out setting is left in the pool. Round 1 had come to this: every law that could "
        "be tested was rejected, but logistic_p could not be tested and is not ruled out"
    )


GROUPS = """
import math, random
PLACE, LEVEL = {"a": 4.4, "b": %s}, {"a": 1.0, "b": 1.7}

def up(x, seed, group):
    rise = 1.0 / (1.0 + math.exp(-min(max(60.0 * (x - PLACE[group]), -700.0), 700.0)))
    noise = random.Random(f"j2:{group}:{x}:{seed}").gauss(0, 1)
    return LEVEL[group] * (2.0 + 3.0 * rise) * math.exp(0.03 * noise)
"""


@pytest.mark.parametrize("place, pool, verdict, where", [
    (4.4, "[4.6]", "inconclusive", "a: 4.6, b: 4.6"),
    (4.4, "[4.6, 9.5]", "found", "a: 4.6, b: 4.6"),
    (6.4, "[4.6, 6.6]", "found", "a: 4.6, b: 6.6"),  # and speaks at each of the other group's y
])  # fmt: skip
def test_groups_that_jump(tmp_path, capsys, place, pool, verdict, where):
    path = asked(tmp_path, *ASIDE, f"heldout_pool = {pool}", "contender_window = 1e9",
                 "max_rounds = 1", 'groups = ["a", "b"]', body=GROUPS % place)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["pooled"] and out["verdict"] == verdict
    text = (tmp_path / "lab" / "reports" / "q-0.md").read_text()
    said = f"step: the data do not say how the curve goes at {where}: not tested there."
    assert said in text
    if verdict == "found":
        assert out["law"] == "step" and "every other law was rejected" in out["note"]
        # the constant `a` is how high the step is: 3 in one group and 5.1 in the other
        assert "a" in out["sharing"]["differ"] and "k" in out["sharing"]["shared"]
        assert f"but for {where}, of which it said nothing |" in text
    else:
        assert "step said nothing at these settings and is not ruled out" in out["note"]


# ---- the parts -----------------------------------------------------------------------------------


def rows(truth, xs, key=0, spread=0.03, n=5):
    rng = np.random.default_rng([31, key])
    return [observe(float(x), [{"y": truth(x) * math.exp(spread * z)} for z in rng.normal(size=n)])
            for x in xs]  # fmt: skip


XS = (1, 1.36, 1.84, 2.51, 3.3, 3.98, 5.01, 5.75, 7.59, 8.91)


def question() -> Question:  # (and `step` is known from here on)
    run = {"kind": "function", "function": "a.py:run"}
    return Question.from_dict({"id": "t", "range": (1, 10, 0), **OWN, "experiment": run})


def fitted(key=0, truth=up):
    some = rows(truth, XS, key)
    question()
    return some, Scatter.of(runs_of(some, "log")).fit("step")


def test_a_picture_tells_the_jump_apart_from_the_rest():
    some, _ = fitted()
    q = question()
    p = Picture(q, ["constant", "linear", "step"], some, "log", menu_for(q), 0.1)
    assert p.names() == ["step"] and p.jumps() == [(3.98, 5.01)]
    assert p.width > 0.5 > 0.1 > p.known_to()  # what drives the runs, and what is said
    small = rows(lambda x: 2 + 0.1 * rise(x), XS, n=20)  # up by 5%, and how is as little known
    told = [Picture(q, ["constant", "linear", "step"], small, "log", menu_for(q), tolerance).jumps()
            for tolerance in (0.02, 0.2)]  # fmt: skip
    assert told == [[(3.98, 5.01)], []]  # but where y is wanted to 20% that is nothing to tell


def test_a_prediction_inside_a_jump_is_as_wide_as_the_jump_and_not_endless():
    _, f = fitted()
    _, cov = predicted(f, [2.0, 4.4, 4.6, 8.0])
    error = np.sqrt(np.diag(cov))
    assert error[0] < 0.02 and error[3] < 0.02
    # y goes up by a factor of 2.5 (0.92), and that is how far it can be off: about two errors
    assert np.all((1.96 * error[1:3] > 0.9) & (1.96 * error[1:3] < 2.5))


@pytest.mark.parametrize("key", [13, 19])
def test_a_power_that_may_be_as_steep_as_can_be_has_an_error_beside_its_rise(key):
    """One of the curves that pass the settings as well had no number at the last of them, and what
    was asked for the error there was asked again, without end."""
    xs = [1, 1.17, 1.36, 1.58, 1.84, 2.16, 2.51, 3.16, 3.98, 5.75, 6.31, 8.91]
    some = rows(lambda x: 5.0 if x > 7 else 2.0, xs, key)
    f = Scatter.of(runs_of(some, "log")).fit("shifted_power")
    assert f.gaps == ((6.31, 8.91),)
    _, cov = predicted(f, [6.31, 7.08, 8.91, 10.0])
    error = np.sqrt(np.diag(cov))
    assert error[0] < 0.03 and 0.2 < error[1] < 1.5 and error[2] < 0.03
    assert 100 < error[3] < math.inf  # beyond the last setting it says next to nothing


def test_a_trace_of_the_jump_at_one_setting_is_not_a_jump_of_its_own():
    """At 4.339 y is 2.09, a little above 2: that it goes from the one to the other between 4.216
    and 4.339 is no more than the 10% that y is wanted to."""
    y = {1.0: 2.0, 1.84: 2.0, 2.51: 2.0, 3.16: 2.0, 3.98: 2.0, 4.216: 2.0, 4.339: 2.094,
         4.465: 5.04, 5.01: 5.0, 5.75: 5.0, 7.08: 5.0, 8.91: 5.0}  # fmt: skip
    q, some = question(), rows(y.__getitem__, y)
    p = Picture(q, ["constant", "linear", "step"], some, "log", menu_for(q), 0.1)
    assert (4.339, 4.465) in p.leader.fit.gaps and (4.216, 4.339) in p.leader.fit.gaps
    assert p.jumps() == [(4.339, 4.465)] and p.known_to() < 0.1


def one_round(q, some, pool, truth, key):
    """`lab ask`'s decision on some rows and new ones, and on what is left without some of them."""
    new = rows(truth, pool, key, n=8)
    fits = fit_laws(q, q.laws, some, "log")
    out = decide(q, some, new, predictions_for(fits, [float(x) for x in pool], some, "log"), "log")
    return out, fragility(q, some, new, out, "log") if out["law"] else []


def test_a_law_that_could_not_be_asked_without_one_setting_is_not_fragile():
    """Without the setting beside the jump the step says nothing at 5.5, the only one held out:
    that is no other verdict."""
    at = [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0]
    q = Question.from_dict({
        "id": "t", "fit_at": at, "heldout_pool": [5.5], "laws": ["constant", "linear", "step"],
        "own_laws": {"step": STEP}, "experiment": {"kind": "function", "function": "a.py:run"},
    })  # fmt: skip
    out, variants = one_round(q, rows(up, at, 10, n=8), [5.5], up, 20)
    assert (out["verdict"], out["law"]) == ("found", "step") and len(variants) == 12
    assert [v["left_out"] for v in variants if v.get("unasked")] == [[5.0]]
    verdict, note = with_variants(out, variants, "passed its held-out test")
    assert verdict == "found"
    assert note.endswith("without 5 it says nothing at the held-out settings and is not asked")
    wrong = [{**variants[0], "agrees": False, "leading": None, "verdict": "none fits"}]
    verdict, note = with_variants(out, wrong, "passed its held-out test")
    assert verdict == "fragile" and note.endswith("(none fits)")


def test_a_chance_that_goes_from_never_to_always_was_not_tested():
    """There is no best curve then, only sharper and sharper ones, and Kepler gives none: that
    refutes nothing."""
    at, pool = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0], [3.5, 5.5]
    q = Question.from_dict({
        "id": "t", "data": "successes", "fit_at": at, "heldout_pool": pool,
        "laws": ["constant", "logistic_p"], "repeats": 40,
        "experiment": {"kind": "function", "function": "a.py:run"},
    })  # fmt: skip
    seen = lambda xs, ok: [observe(x, [{"y": float(ok(x))}] * 40, "successes") for x in xs]  # noqa: E731
    some = seen(at, lambda x: x > 4.4)
    said = predictions_for(fit_laws(q, q.laws, some, "linear"), pool, some, "linear")
    assert list(said) == ["constant"]
    out = decide(q, some, seen(pool, lambda x: x > 4.4), said, "linear")
    assert (out["verdict"], out["law"]) == ("inconclusive", None)
    assert "logistic_p could not be tested and is not ruled out" in out["note"]
    # but always at 3.5 and never at 5.5 does rule it out
    out = decide(q, some, seen(pool, lambda x: x < 4.4), said, "linear")
    assert out["verdict"] == "none fits"


def test_a_law_at_its_limit_is_judged_where_it_says_something():
    """And a right one passes: 60 fits, two new settings each."""
    ps, at = [], [2.2, 4.4, 8.2]
    for key in range(60):
        some, f = fitted(key)
        said = prediction_body(f, at, some, "log")
        if [3.98, 5.01] not in said.get("gaps", []):
            continue
        told = judge(said, at, runs_of(rows(up, at, key + 1000), "log"))
        assert told["m"] == 2 and "at 4.4: not tested there" in told["note"]
        ps.append(told["p"])
        inside = judge(said, [4.4], runs_of(rows(up, (4.4,), key + 2000), "log"))
        assert (inside["m"], inside["p"]) == (0, None) and "not tested" in inside["note"]
    assert len(ps) >= 57  # now and then the scatter of one setting hints at how y goes
    assert np.mean(np.array(ps) < 0.05) <= 0.12 and 0.3 < np.mean(ps) < 0.75


def test_what_a_wrong_level_past_the_jump_gives_is_still_seen():
    some, f = fitted()
    said = prediction_body(f, [4.4, 8.2], some, "log")
    new = runs_of(rows(lambda x: 1.15 * up(x), (4.4, 8.2), 5), "log")
    assert judge(said, [4.4, 8.2], new)["p"] < 0.01


def test_one_count_beside_a_jump_is_no_refutation_and_five_a_run_are():
    """From nothing to eight a run between 4 and 5: at 3.5 the fitted step expects next to none, and
    others that are as good one now and then. A step from e^-45 to 5 is far, and also what a log of
    -45 +- 1e17 allows: the ledger has to say on which scale the error stands."""
    at = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    seen = [observe(x, [{"y": float(c)} for c in ([0] * 5 if x < 4.5 else [2, 14, 8, 13, 3])],
                    "counts") for x in at]  # fmt: skip
    f = fit_tally("logistic", tallies_of(seen, "counts"))
    said = json.loads(
        json.dumps(prediction_body(f, [3.5], seen, "linear"), default=np.ndarray.tolist)
    )
    assert said["own_scale"] == [True] and said["gaps"] == [[4.0, 5.0]]
    q = Question.from_dict(
        {"id": "q", "data": "counts", "fit_at": at, "heldout_pool": [3.5],
         "experiment": {"kind": "function", "function": "e.py:f"}}
    )  # fmt: skip
    for counts, status in (((0, 1, 0, 0, 0), "consistent"), ((4, 5, 6, 4, 5), "rejected")):
        new = [observe(3.5, [{"y": float(c)} for c in counts], "counts")]
        told = _judge_tallies(q, said, new)
        assert told["status"] == status
        assert told["p"] == pytest.approx(heldout_test(f, tally([3.5] * 5, counts, "counts")).p)
    assert _judge_tallies(q, {**said, "own_scale": None}, new)["status"] == "consistent"


def test_an_expectation_inside_a_jump_is_not_settled():
    """However sure the law is that was named."""
    ask = {
        "named": "step",
        "settled": True,
        "standing": ["step"],
        "tried": ["step"],
        "constants": {},
    }
    (told,) = expect.score(
        [{"at": 4.4, "at_least": 3.0}], **ask, y_at=lambda x: (3.4, -math.inf, math.inf, False)
    )
    assert told["outcome"] == expect.NOT_TESTED and "not known well enough" in told["came"]
    (told,) = expect.score(
        [{"at": 4.4, "at_least": 3.0}], **ask, y_at=lambda x: (3.4, 2.9, 3.9, False)
    )
    assert told["outcome"] == expect.HELD and told["close"]


def test_the_constants_that_the_data_only_bound():
    """How steep a step between two settings is, and where it lies. When every run gives the same as
    well: by the slopes at either setting it could lie anywhere, and it lies between them. And
    nothing of one that the settings follow."""
    _, f = fitted()
    assert only_bounded(f) == ["k", "m"] and with_bounds(f) == {"bounded": ["k", "m"]}
    assert limit_of(f) == "the data only bound k, m: the curve is at its limit there"
    said = prediction_body(f, [2.2], rows(up, XS), "log")
    assert said["bounded"] == ["k", "m"] and said["gaps"] == [[3.98, 5.01]]
    whole = rows(lambda x: 2.0 if x < 7.5 else 5.0, range(1, 11), spread=0.0)
    (exact,) = fit_laws(question(), ["step"], whole, "log")
    assert exact.gaps == ((7.0, 8.0),) and only_bounded(exact) == ["k", "m"]
    slow = rows(lambda x: 2 + 3 / (1 + math.exp(-2 * (x - 4.4))), XS)
    followed = Scatter.of(runs_of(slow, "log")).fit("step")
    assert only_bounded(followed) == [] and with_bounds(followed) == {}
    assert limit_of(followed) == ""


def test_only_an_exact_law_is_let_off_by_its_own_error():
    said = {"space": "log", "labels": [4.8, 6.0], "y": [4.27, 5.0], "noise_variance": 1e-30,
            "cov": [[0.0155, 0.0], [0.0, 1e-30]]}  # fmt: skip
    assert open_by(said, 4.8, 5.0) == pytest.approx(0.1245, rel=1e-3)
    assert open_by(said, 6.0, 5.0) < 1e-14 and open_by(said, 7.0, 5.0) == 0
    assert open_by({**said, "noise_variance": 1e-4}, 4.8, 5.0) == 0  # it missed by 1% before
