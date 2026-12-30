"""A law at its limit (tests/test_jumps.py has what the loop does with one): what may be held
against it, how well y is known beside a jump, and what is told of the constants that the data only
bound. Most of these went wrong once."""

import json
import math
import random
import re
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from kepler import LAWS as KNOWN
from kepler import predict_covariance, rank
from kepler.fitting import at_its_limit
from scipy import stats
from test_go import Drawn, go
from test_jumps import (
    ANY,
    EXPERIMENT,
    GROUPS,
    LAWS,
    OWN,
    STEP,
    THE_STEP,
    XS,
    asked,
    fitted,
    lab,
    one_round,
    question,
    rise,
    rows,
    sharp,
    told_of,
)

from research_loop import (
    answer,
    cli,
    course,
    curves,
    expect,
    findings,
    own_laws,
    plot,
    report,
    report_go,
    writeup,
)
from research_loop.analysis import (
    _one_run,
    bounded_to,
    decide,
    fit_laws,
    misfit,
    only_bounded,
    open_by,
    outdone,
    prediction_body,
    predictions_for,
    runs_of,
    with_variants,
)
from research_loop.experiment import observe
from research_loop.formula import evaluate, exchanges
from research_loop.joint import _misfit, decide_joint, fit_joint, predictions_joint
from research_loop.menu import menu_for
from research_loop.picture import Picture
from research_loop.question import Question

RUN = {"kind": "function", "function": "a.py:run"}
NINE = [float(x) for x in range(1, 10)]


def held_out(pool, laws=("constant", "linear", "step"), own=STEP, name="step", **more) -> Question:
    """A question for `lab ask`: measured at 1 to 9."""
    return Question.from_dict({
        "id": "t", "fit_at": NINE, "heldout_pool": pool, "laws": list(laws), "repeats": 5,
        "own_laws": {name: own}, "experiment": RUN, **more,
    })  # fmt: skip


# ---- what is held against a law that had said nothing somewhere ----------------------------------


def at_two(x):
    """A step that does not fit: at 2 y is 4.5% higher than at the other settings below 4.4."""
    return (5.0 if x > 4.4 else 2.0) * (1.045 if x == 2 else 1.0)


def test_a_miss_elsewhere_is_not_charged_to_the_setting_of_which_nothing_was_said():
    """What came out at 4.6 is what a step can well give there, however badly it does at 2. And of
    twelve true steps that are asked at 4.6 none is refused; but 7 where the upper level is 5 is
    not to be had, wherever the step lies."""
    q, at = held_out([4.6]), [*NINE, 4.6]
    chance = lambda truth, key: misfit(q, "step", [4.6], rows(truth, at, key), "log")  # noqa: E731
    assert min(chance(at_two, key) for key in range(4)) > 0.01
    right = [chance(sharp(4.4), key) for key in range(12)]
    assert min(right) > 0.01 and np.mean(right) > 0.3
    high = lambda x: 7.0 if x == 4.6 else sharp(4.4)(x)  # noqa: E731
    assert max(chance(high, key) for key in range(4)) < 1e-6


def runs_about(x, middle, spread=0.02):
    """Six runs whose mean is just that."""
    apart = (-1.3, -0.8, -0.2, 0.2, 0.8, 1.3)
    return observe(x, [{"y": middle * math.exp(spread * z)} for z in apart])


@pytest.mark.parametrize("beyond, scatter", [((), "varying"), ((60.0,), "varying"), ((), "pooled")])
def test_chance_beside_the_jump_is_not_held_against_the_setting_in_it(beyond, scatter):
    """At 70 y is low, by as much as is seen once in some hundreds of settings. A step that is rid
    of 65 takes that up with its edge, and the squares grow by it once 65 is there: true steps were
    refused for that. But 65 is as it should be; or is not, when it is itself too high."""
    q = held_out([65.0], ["step"], {**STEP, "start": {**STEP["start"], "m": 50.0}}, repeats=6,
                 fit_at=[10.0 * k for k in range(1, 10)], scatter=scatter)  # fmt: skip
    error, at = 0.02 / math.sqrt(6), [10.0, 20.0, 30.0, 40.0, 50.0, *beyond, 65.0, 70.0, 80.0, 90.0]

    def asked_with(**off):
        some = {float(k[1:]): v for k, v in off.items()}
        level = lambda x: (3.0 if x < 55 else 4.5) * math.exp(error * some.get(x, 0.0))  # noqa: E731
        return misfit(q, "step", [65.0], [runs_about(x, level(x)) for x in at], "log")

    assert asked_with(x70=-3.5) > 0.3
    assert asked_with(x70=-3.5, x20=3.5) > 0.3
    assert asked_with(x65=5.0) < 0.01 and asked_with(x65=5.0, x70=-3.5) < 0.01


@pytest.mark.parametrize("quiet", [[12.0], [5.0], [5.0, 12.0]])
def test_of_a_law_that_is_sure_of_its_constants_it_is_by_how_much_the_squares_grow(quiet):
    at = [*NINE, 12.0]
    q = held_out([12.0], ["linear"], own_laws={}, space="linear", scatter="pooled")
    for key in range(3):
        some = rows(lambda x: 2 + 0.5 * x, at, key, 0.05)
        y = np.array([o.centre("linear") for o in some])
        kept = [i for i, x in enumerate(at) if x not in quiet]

        def left(where, y=y):
            x = np.array(at)[where]
            return float(np.sum((y[where] - np.polyval(np.polyfit(x, y[where], 1), x)) ** 2))

        one_run, m = sum(o.within for o in some) / (4 * len(at)), len(quiet)
        more = 5 * (left(list(range(len(at)))) - left(kept)) / one_run / m
        want = stats.f.sf(more, m, 4 * len(at))
        assert misfit(q, "linear", quiet, some, "linear") == pytest.approx(want, rel=1e-6)


def test_a_scatter_that_follows_y_is_known_less_well_at_the_ends():
    """With two runs at a setting it is worth some ten runs in the middle and three at an end: true
    laws that were asked at an end were refused at 1% in twice as many as that."""
    q = held_out([12.0], ["linear"], own_laws={}, space="linear", repeats=2)
    some = rows(lambda x: 2 + 0.5 * x, [*NINE, 12.0], 1, 0.05, n=2)
    _, known = _one_run(q, "linear", some, runs_of(some, "linear"), "linear")
    assert max(known) == pytest.approx(10, rel=0.1) and known[-1] < 5 and known[0] < 5
    q = held_out([12.0], ["linear"], own_laws={}, space="linear", repeats=2, scatter="pooled")
    _, known = _one_run(q, "linear", some, runs_of(some, "linear"), "linear")
    assert set(known) == {10.0}


def test_a_law_that_was_not_tested_and_fits_everything_better_is_not_ruled_out():
    """y is 5, and 5.4 at the last setting, 100. Of 99 a power of x says nothing; one of some
    hundreds goes through it all, of which no digits are left for the errors of its constants: and
    one value for all had been found."""
    tens = [10.0 * k for k in range(1, 11)]
    q = held_out([99.0], ["constant", "shifted_power"], own_laws={}, fit_at=tens, repeats=6)

    def measured(x, key):
        z = np.random.default_rng([key, round(1000 * x)]).normal(size=6)
        return observe(x, [{"y": (5.4 if x > 99.5 else 5.0) * math.exp(0.02 * v)} for v in z])

    for key in (1, 2):
        some, new = [measured(x, key) for x in tens], [measured(99.0, key)]
        said = predictions_for(fit_laws(q, q.laws, some, "log"), [99.0], some, "log")
        out = decide(q, some, new, said, "log")
        assert (out["verdict"], out["law"]) == ("inconclusive", None)
        assert "shifted_power said nothing" in out["note"]


def test_a_poor_law_is_not_found_because_it_expects_so_little(tmp_path, capsys):
    """An exact step whose edge one setting alone has seen: how steep it is and where it lies are
    not told apart, and nothing can be predicted from it. A straight line misses by a fifth of y and
    more, takes that for its error, and passes."""
    body = """import math

def up(x, seed):
    return 2.0 + 3.0 / (1.0 + math.exp(-min(max(60.0 * (x - 4.02), -700.0), 700.0)))
"""
    path = asked(tmp_path, "fit_at = [1, 2, 3, 4, 5, 6, 7, 8, 9]", "repeats = 5",
                 'laws = ["constant", "linear", "step"]', "heldout_pool = [4.3, 9.5]",
                 "max_rounds = 1", body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert (out["verdict"], out["law"]) == ("inconclusive", None)
    assert "but step, which could not be tested, fits all the data far better (by" in out["note"]


def test_a_law_of_many_constants_is_no_rival_for_what_chance_does():
    """Seven settings run once each, and one law with five constants on the list. By BIC it was "far
    better" than the true line in one draw of six, and the line was not found."""
    wave = {"formula": "a + b*x + c*sin(d*x + e)",
            "start": {"a": 2.0, "b": 0.5, "c": 0.3, "d": 2.0, "e": 0.5}}  # fmt: skip
    q = Question.from_dict({"id": "t", "range": (1, 10), "laws": ["constant", "linear", "wave"],
                            "own_laws": {"wave": wave}, "experiment": RUN})  # fmt: skip
    came = {}
    for size in (0.0, 3.0):
        for key in range(30):
            z = np.random.default_rng(key).normal(size=7)
            seen = [observe(x, [{"y": (2 + 0.5 * x + size * math.sin(1.7 * x + 0.8)) + 0.15 * v}])
                    for x, v in zip(NINE, z, strict=False)]  # fmt: skip
            everything = rank(fit_laws(q, q.laws, seen, "linear"))
            said = {"verdict": "found", "law": "linear", "survivors": ["linear"], "tests": []}
            came.setdefault(size, []).append(outdone(q, said, everything)["verdict"])
    assert came[0.0].count("found") >= 27 and came[3.0].count("inconclusive") >= 20


@pytest.mark.parametrize("repeats, space, first", [
    (1, "linear", 1), (3, "linear", 1), (3, "log", 0),
])  # fmt: skip
def test_an_exact_law_whose_constants_cannot_be_told_is_not_ruled_out(
    repeats, space, first, tmp_path, capsys
):  # fmt: skip
    """y = 2x, by a law with two constants that only show as their product. With one run a setting
    it was said that no law fits; and with a 0 on a log scale there was no answer, but an error."""
    own = ("[own_laws.both]", 'formula = "a*b*x"', "start = { a = 1.0, b = 1.0 }")
    path = asked(tmp_path, f"fit_at = {[first + i for i in range(7)]}", "heldout_pool = [8, 9, 10]",
                 f"repeats = {repeats}", f'space = "{space}"', 'laws = ["both"]', own=own,
                 body="def up(x, seed):\n    return 2.0 * x\n")  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == "inconclusive"
    assert "both could not be tested and is not ruled out" in out["note"]


@pytest.mark.parametrize("groups", [(), ('groups = ["a", "b"]',)])
def test_nor_is_one_of_which_one_run_a_setting_says_nothing(groups, tmp_path, capsys):
    """The same law, alone on the list, under a scatter of 3%: it was said that no law fits."""
    own = ("[own_laws.both]", 'formula = "a*b*x"', "start = { a = 1.0, b = 1.0 }")
    body = """import random

def up(x, seed, group=""):
    return 2.0 * x * (1 + 0.03 * random.Random(f"{x}{group}").gauss(0, 1))
"""
    path = asked(tmp_path, "fit_at = [1, 2, 3, 4, 5, 6, 7]", "heldout_pool = [8, 9, 10]",
                 "repeats = 1", 'laws = ["both"]', *groups, own=own, body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] == "inconclusive"
    why = f"both could not be tested and is not ruled out ({UNSAID})"
    assert out["note"].endswith("(a: inconclusive; b: inconclusive)") if groups else (
        out["note"] == why)  # fmt: skip


UNSAID = ("its constants could not be told, and with one run a setting nothing says whether it "
          "fits")  # fmt: skip


@pytest.mark.parametrize("start, verdict", [(0.0, "inconclusive"), (100.0, "none fits")])
def test_it_is_ruled_out_only_by_one_that_fits_far_better(start, verdict):
    """And be that one rejected itself: at 30 y is a little higher than a line goes."""
    both, far = {"formula": "a*b*x", "start": {"a": 1.0, "b": 1.0}}, [30.0, 40.0]
    q = held_out(far, ["linear", "both"], both, "both", repeats=1)
    some, new = (rows(lambda x: start + 3.5 * x + (x == 30), xs, key, 1e-4, 1)
                 for key, xs in enumerate((NINE, far)))  # fmt: skip
    said = predictions_for(fit_laws(q, q.laws, some, "linear"), far, some, "linear")
    out = decide(q, some, new, said, "linear")
    assert "both" not in said and (out["verdict"], out["law"]) == (verdict, None)
    assert out["note"].endswith(f"({UNSAID})") == ("refused" in out) == (start == 0)


def test_nor_is_one_that_misses_far_more_than_a_law_that_was_rejected(tmp_path, capsys):
    """Dates of what comes back every three and a half days, and a little later each time: not quite
    a straight line. One date for all of them was found."""
    body = """import random

def up(x, seed):
    late = 5e-8 * x * x + 0.0005 * random.Random(f"d:{x}").gauss(0, 1)
    return 2461000.0 + 3.5 * x + late
"""
    path = asked(tmp_path, "fit_at = [100, 200, 300, 400, 500, 600, 700, 800, 900]", "repeats = 1",
                 'laws = ["constant", "linear"]', "heldout_pool = [1100, 1300, 1500]",
                 "max_rounds = 1", own=(), body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert (out["verdict"], out["law"]) == ("inconclusive", None)
    assert "but linear, which was rejected, fits all the data far better (by" in out["note"]


def test_nor_while_one_whose_constants_cannot_be_told_gives_every_value():
    """The edge of an exact step, caught at 4 and by a last billionth at 4.3: its steepness is no
    constant that Kepler ranks a law with. The straight line that has nothing against it but this
    was found; and still is where y is one."""
    q, at = held_out([4.3, 9.5]), [*NINE, 4.3, 9.5]

    def answer(truth):
        some = rows(truth, at, 0, 0.0)
        said = predictions_for(fit_laws(q, q.laws, some[:9], "log"), at[9:], some[:9], "log")
        first = decide(q, some[:9], some[9:], said, "log")
        return first, outdone(q, first, rank(fit_laws(q, q.laws, some, "log")))

    first, last = answer(lambda x: 2 + 3 / (1 + math.exp(-60 * (x - 3.98))))
    assert (first["law"], last["verdict"], last["law"]) == ("linear", "inconclusive", None)
    assert "but step, whose constants cannot be told, fits all the data far better" in last["note"]
    first, last = answer(lambda x: 2 + 0.5 * x)
    assert first["law"] == "linear" and last is first


def test_the_same_is_asked_of_a_group_as_of_a_question_of_its_own():
    """Also where the scatter follows y, for which the errors of all settings are needed."""
    more = {"space": "linear", "laws": ["step"]}
    alone, groups = held_out([7.6], **more), held_out([7.6], groups=["a", "b"], **more)
    for key in range(3):
        some = {g: rows(sharp(7.4, 2.0, 20.0), [*NINE, 7.6, 9.5], 10 * key + i, 0.05)
                for i, g in enumerate("ab")}  # fmt: skip
        one = misfit(alone, "step", [7.6], some["a"], "linear")
        assert _misfit(groups, "step", [("a", 7.6)], some, "linear") == pytest.approx(one, abs=0.02)


def test_a_law_that_nothing_can_be_fitted_to_any_more_is_no_crash():
    """y is 2, and a little more at the last setting; then 2 at 8.95 too. A power of x that goes
    through all of that would need more than a number can hold."""
    power = {"formula": "c + a*x**p", "start": {"c": 1.0, "a": 1.0, "p": 2.0}}
    truth = sharp(8.9995, 2.0, 2.1)
    q = held_out([8.95], ["constant", "mypower"], power, "mypower", repeats=8)
    for key in range(3):
        some, new = rows(truth, NINE, key, n=8), rows(truth, [8.95], key + 100, n=8)
        said = predictions_for(fit_laws(q, q.laws, some, "log"), [8.95], some, "log")
        out = decide(q, some, new, said, "log")
        told = {t["law"]: t["status"] for t in out["tests"]}
        assert told["mypower"] != "rejected" and out["law"] in (None, "constant", "mypower")


def test_a_chance_with_one_setting_on_its_slope_is_found(tmp_path, capsys):
    """From never to always between 4 and 6, and half and half at 5: of 2.5 or 6.5 the law then
    says as good as nothing, and what it is refitted to there has to be the counts."""
    body = """import math, random

def up(x, seed):
    p = 1.0 / (1.0 + math.exp(-min(max(6.0 * (x - 5.05), -700.0), 700.0)))
    return int(random.Random(f"s:{x}:{seed}").random() < p)
"""
    path = asked(tmp_path, 'data = "successes"', "fit_at = [1, 2, 3, 4, 5, 6, 7, 8]",
                 "repeats = 40", "heldout_pool = [2.5, 6.5, 7.5]",
                 'laws = ["constant", "logistic_p"]', own=(), body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert (out["verdict"], out["law"]) == ("found", "logistic_p")


def test_an_exact_step_whose_edge_one_setting_has_just_caught_is_not_refuted(tmp_path, capsys):
    """At 4 y is 2.0004, where 2.3 lies 0.7 higher: the fit has that to its last digit, and a step
    as steep as this one is what a millionth of y there does not settle."""
    body = """import math

def up(x, seed):
    return 2.0 + 3.0 / (1.0 + math.exp(-min(max(60.0 * (x - 4.15), -700.0), 700.0)))
"""
    path = asked(tmp_path, "fit_at = [1, 2, 3, 4, 5, 6, 7, 8, 9]", "repeats = 5",
                 'laws = ["constant", "linear", "step"]', "heldout_pool = [4.3, 9.5]",
                 "max_rounds = 1", body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["verdict"] in ("found", "inconclusive")
    ledger = [json.loads(line) for line in (tmp_path / "lab" / "ledger.jsonl").open()]
    tests = [t for e in ledger for t in e["body"].get("tests") or [] if t["law"] == "step"]
    assert tests and all(t["status"] != "rejected" for t in tests)


def test_exact_groups_are_not_compared_and_say_so(tmp_path, capsys):
    """Their joint errors are made from how far runs differ, and here none does."""
    exact = (GROUPS % 6.4).replace("0.03 * noise", "0.0 * noise")
    lines = ("fit_at = [1, 2, 3, 4, 5, 6, 7, 8, 9]", "repeats = 5", 'groups = ["a", "b"]',
             'laws = ["constant", "linear", "step"]', "heldout_pool = [3.5, 9.5]")  # fmt: skip
    out = lab(tmp_path, capsys, "ask", asked(tmp_path, *lines, body=exact))
    assert out["verdict"] == "inconclusive" and out["law"] is None
    assert "every run of a setting gave the same" in out["note"]
    assert "pool_groups = false asks each group on its own" in out["note"]


def test_groups_whose_runs_differ_in_the_last_digit_only_are_pooled(tmp_path, capsys):
    """As sums do that are taken in another order each time."""
    body = """import random

def up(x, seed, group):
    last = 1 + 1e-12 * random.Random(f"n:{group}:{x}:{seed}").gauss(0, 1)
    return (1.5 * x**0.8 if group == "a" else 4.0 * x**1.3) * last
"""
    path = asked(tmp_path, "fit_at = [1, 2, 3, 4, 6, 8]", "repeats = 4", 'groups = ["a", "b"]',
                 'laws = ["constant", "linear", "power"]', "heldout_pool = [2.5, 5, 7, 10]",
                 own=(), body=body)  # fmt: skip
    out = lab(tmp_path, capsys, "ask", path)
    assert out["pooled"] and (out["verdict"], out["law"]) == ("found", "power")
    assert not out["sharing"]["shared"]


def test_settings_are_exact_all_together_or_not_at_all():
    """Runs that differ by some 6e-13 of y: at most settings they count as equal, at one or two
    they do not. The true law was refused in two of these."""
    at, later = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0], [2.5, 5.0, 10.0]
    q = held_out(later, ["constant", "linear", "power"], fit_at=at, own_laws={})
    for key in (0, 5, 10):

        def y(x, s, key=key):
            return 1.5 * x**0.8 * (1 + 6e-13 * random.Random(f"n{key}:a:{x}:{s}").gauss(0, 1))

        some = [observe(x, [{"y": y(x, s)} for s in range(1, 5)]) for x in at]
        new = [observe(x, [{"y": y(x, s)} for s in range(5, 9)]) for x in later]
        assert 0 < sum(o.log_within == 0 for o in some) < 6
        said = predictions_for(fit_laws(q, q.laws, some, "log"), later, some, "log")
        assert decide(q, some, new, said, "log")["law"] == "power"


@pytest.mark.parametrize("first", [1.0, 45120.0, 100000.0])
def test_an_exact_line_is_known_to_a_millionth_however_far_from_nought(first):
    """Days counted from 1900: in what the line says of the days that were measured the errors of
    its two constants all but cancel, and what is left is a millionth, not their last digits."""
    at = [first + k for k in range(11)]
    q = held_out([at[-1]], ["linear"], own_laws={}, fit_at=at[:-1], repeats=2)
    some = [observe(x, [{"y": round(250 + 0.8 * (x - first), 3)}] * 2) for x in at]
    (line,) = fit_laws(q, ["linear"], some, "log")
    said = prediction_body(line, at, some, "log")
    wide = [high / low - 1 for low, high in zip(said["low"], said["high"], strict=True)]
    assert 1e-7 < min(wide) and max(wide) < 1e-5


@pytest.mark.parametrize("space", ["log", "linear"])
def test_a_scatter_that_is_small_beside_y_is_a_scatter(space):
    """A clock of 10 MHz that drifts, and whose runs differ by 0.01 Hz: that is how well the drift
    is known, and not to a millionth of 10 MHz. And two rows for two constants are no exact outcome,
    though a line goes through both."""
    at = [5.0 + 10 * k for k in range(9)]
    q = held_out([95.0], ["linear"], fit_at=at, own_laws={}, space=space, scatter="pooled")
    noise = np.random.default_rng(1).normal(size=(9, 5))
    clock = [observe(x, [{"y": 1e7 + 0.07 * x + 0.01 * z} for z in some])
             for x, some in zip(at, noise, strict=True)]  # fmt: skip
    (one,) = fit_laws(q, ["linear"], clock, space)
    assert one.stderr[one.param_names.index("a")] == pytest.approx(0.01 / math.sqrt(5 * 6000), 0.3)
    (one,) = fit_laws(q, ["linear"], [observe(x, [{"y": 2 + x**1.1}]) for x in (1.0, 9.0)], space)
    assert not any(math.isfinite(error) for error in one.stderr)


def test_where_y_is_zero_everywhere_a_law_misses_nothing():
    zeros = [observe(x, [{"y": 0.0}] * 5) for x in NINE]
    assert misfit(held_out([9.5]), "linear", [5.0], zeros, "linear") == 1.0


@pytest.mark.parametrize("space", ["log", "linear"])
def test_an_exact_group_beside_one_whose_runs_differ(space):
    """By a share of 1e-9: the errors of the exact group were then those of rounding, and the true
    law was refused in 4 of 12."""
    at, later = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0], [2.5, 5.0, 10.0]
    q = held_out(later, ["constant", "linear", "power"], fit_at=at, own_laws={}, space=space,
                 groups=["a", "b"])  # fmt: skip

    def y(key, g, x, s):
        z = random.Random(f"n{key}:{g}:{x}:{s}").gauss(0, 1)
        return 1.5 * x**0.8 if g == "a" else 4.0 * x**1.3 * (1 + 1e-9 * z)

    def measured(key, xs, seeds):
        return {g: [observe(x, [{"y": y(key, g, x, s)} for s in seeds]) for x in xs] for g in "ab"}

    for key in (5, 7, 11):
        some, new = measured(key, at, range(1, 5)), measured(key, later, range(5, 9))
        said = predictions_joint(q, fit_joint(q, q.laws, some, space), later, space)
        assert decide_joint(q, some, new, said, space)["law"] == "power"


def test_the_last_digits_of_an_exact_line_that_goes_through_nought():
    """At 5 y is 0 but for some 4e-14, which is no share of y there, and one of 3e-15 of the
    largest: taken for scatter it had the line refused in 13 of 60."""
    held = [2.5, 5.5, 10.0]
    q = held_out(held, ["constant", "linear"], own_laws={}, space="linear")

    def measured(key, off):
        noise = np.random.default_rng(key).normal(size=(12, 5))
        see = lambda x, some: observe(x, [{"y": 3 * (x - 5) + off * z} for z in some])  # noqa: E731
        every = [see(x, some) for x, some in zip([*NINE, *held], noise, strict=True)]
        return every[:9], every[9:]

    for key in (16, 20, 21, 22, 28):
        some, new = measured(key, 4.5e-14)
        assert not runs_of(some, "linear").within.any()
        said = predictions_for(fit_laws(q, q.laws, some, "linear"), held, some, "linear")
        assert decide(q, some, new, said, "linear")["law"] == "linear"
    assert runs_of(measured(0, 1.5e-9)[0], "linear").within.all()


def once_above(edge, xs, key, n=5):
    """The very same number up to the edge, and runs that differ by 3% above it."""
    rng = np.random.default_rng([61, key])
    return [observe(x, [{"y": 5.0 * math.exp(0.03 * z) if x > edge else 2.0}
                        for z in rng.normal(size=n)]) for x in xs]  # fmt: skip


def test_that_no_law_fits_is_not_said_while_one_that_could_not_be_tested_may():
    """Of 8 and 9 alone a step cannot tell how high it goes: it predicted nothing, the others were
    rejected, and the answer was that "every candidate's" predictions had been."""
    held = [8.5, 9.5, 10.5]
    q = held_out(held)
    rowsets = [(once_above(7.4, NINE, k), once_above(7.4, held, 100 + k)) for k in range(12)]
    said = [(some, new, predictions_for(fit_laws(q, q.laws, some, "log"), held, some, "log"))
            for some, new in rowsets]  # fmt: skip
    left = [(some, new, p) for some, new, p in said if "step" not in p]
    assert left
    for some, new, p in left:
        out = decide(q, some, new, p, "log")
        assert (out["verdict"], out["refused"]) == ("inconclusive", ["step"])
        assert out["note"].startswith("every law that could be tested was rejected, but step could")
        # and of one that does not fit it all nothing is said
        level = [{"y": 3.0 * math.exp(0.03 * z)} for z in (-1, 0, 1)]
        flat = [observe(o.label, level) for o in new]
        assert decide(q, some, flat, p, "log")["verdict"] == "none fits"


@pytest.mark.parametrize("level", [0.0, 2.0])
def test_nor_when_it_is_one_group_where_nothing_happens_that_tells_nothing_of_it(level):
    """The step is in b. Of a, the same every time, every law with a level can be right, and of a
    step there is nothing to tell."""
    later = [4.3, 9.5]
    q = held_out(later, groups=["a", "b"], space="linear")

    def see(xs, key):
        z = np.random.default_rng([41, key]).normal(size=(len(xs), 5))
        b = [observe(x, [{"y": (5.0 if x > 4.4 else 2.0) + 0.1 * v} for v in some])
             for x, some in zip(xs, z, strict=True)]  # fmt: skip
        return {"a": [observe(x, [{"y": level}] * 5) for x in xs], "b": b}

    some, new = see(NINE, 0), see(later, 1)
    said = predictions_joint(q, fit_joint(q, q.laws, some, "linear"), later, "linear")
    assert "step" not in said
    out = decide_joint(q, some, new, said, "linear")
    assert (out["verdict"], out["refused"]) == ("inconclusive", ["step"])
    new["b"] = [observe(x, [{"y": 9.0 + 0.1 * v} for v in (-1, 0, 1)]) for x in later]
    assert decide_joint(q, some, new, said, "linear")["verdict"] == "none fits"


@pytest.mark.parametrize("key", [6, 11])
def test_a_law_that_hangs_on_two_settings_alone_is_fragile(key):
    """y falls from 6 to 2 within three settings, as 1/x^3 does, and a relaxation goes through that
    too. Without the two smallest its constants cannot be told: that was no longer taken for another
    verdict, and the relaxation was found."""
    truth, held = lambda x: 2 + 4 / x**3, [1.5, 2.5, 9.5]
    laws = ["constant", "linear", "power", "exponential", "relaxation"]
    out, variants = one_round(
        held_out(held, laws=laws, own_laws={}), rows(truth, NINE, key, 0.1), held, truth, 100 + key
    )
    assert (out["verdict"], out["law"]) == ("found", "relaxation")
    verdict, note = with_variants(out, variants, "passed")
    assert verdict == "fragile" and "flips without the 2 smallest (inconclusive)" in note


def test_only_an_exact_law_is_let_off_and_by_no_more_than_its_error():
    said = {"space": "linear", "labels": [4.8, 6.0], "y": [0.01, 5.0], "noise_variance": 1e-30,
            "cov": [[1e-4, 0.0], [0.0, 1e-4]]}  # fmt: skip
    # near zero a share is one of a tenth of the largest y
    assert open_by(said, 4.8, 5.0) == pytest.approx(0.02)
    assert open_by(said, 6.0, 5.0) == pytest.approx(0.002)
    # straight lines from one setting to the next have no scatter of their own to go by
    lines = {k: v for k, v in said.items() if k != "noise_variance"}
    assert open_by(lines, 4.8, 5.0) == 0


# ---- `lab go` ------------------------------------------------------------------------------------


def test_of_two_settings_kept_aside_the_one_in_the_jump_is_none():
    out = go(Drawn(sharp(4.4), 0.03, key=20), runs=600, confirm_at=[4.41, 10], **OWN, **ANY)
    assert (out.verdict, out.law) == ("found", "step")
    (last,) = out.body["last_tests"]
    assert (last["at"], last["passed"]) == ([10.0], ["step"])
    assert "passed the last test at 10." in out.note
    (told,) = [c for c in out.body["caveats"] if c.startswith("4.41 was kept aside")]
    assert told.endswith("the last test was made at 10 instead.")


def test_an_exact_step_up_from_nothing_is_found():
    """What it is off by near zero is a share of what is not near zero."""
    laws = {**OWN, "laws": ["constant", "linear", "step"]}
    out = go(Drawn(lambda x: 5.0 * rise(x), 0.0), runs=200, space="linear", **laws, **ANY)
    assert (out.verdict, out.law) == ("found", "step") and "exactly" in out.note
    assert not any(t["status"] == "rejected" for t in told_of(out, "step"))


def tilted(x):
    """A step whose two sides are not quite level: no law on the list."""
    return sharp(5.21, 3.0, 7.0)(x) * x**0.03


def test_a_step_that_only_comes_near_tells_where_it_leaves_y_open():
    """The misses of its two sides had seemed to settle how steep it is and where, to a thousandth;
    and what somebody expected inside the stretch had failed."""
    halfway = [{"says": "half-way at 5.2", "at": 5.2, "at_least": 4.0, "at_most": 6.0}]
    out = go(Drawn(tilted, 0.01), runs=300, expect=halfway, **OWN, **ANY)
    assert (out.verdict, out.law, out.body["closest"]["law"]) == ("known", None, "step")
    ((low, high),) = out.body["jumps"]
    assert low < 5.21 <= high and high / low < 1.04
    assert f"; how y goes between {low:g} and {high:g} it leaves open" in out.note
    (told,) = [c for c in out.body["caveats"] if c.startswith(f"From {low:g} to {high:g}")]
    assert "step comes as near to both, whichever way y takes in between" in told
    constants = out.body["constants"]
    assert "k" in constants["bounded"] and constants["stderr"]["m"] > 0.02
    assert 0.01 < constants["stderr"]["c"] < 0.1  # and the levels to a few hundredths
    (came,) = out.body["expected"]
    assert (came["outcome"], came["came"]) == (expect.NOT_TESTED, "it is not known well enough")
    assert out.body["next"][0]["what"] == f"see how y goes between {low:g} and {high:g}"


# ---- a picture -----------------------------------------------------------------------------------


def picture(truth, xs, key, spread, n, tolerance=0.1, **changes) -> Picture:
    q = Question.from_dict({"id": "t", "repeats": 5, **OWN, "experiment": RUN, **changes})
    menu = menu_for(q)
    names = tuple(dict.fromkeys((*q.laws, *curves.stand_ins(menu.low, menu.high, "log"))))
    return Picture(q, names, rows(truth, xs, key, spread, n), "log", menu, tolerance)


def test_a_smooth_law_that_only_comes_near_leaves_nothing_open():
    """A power with a ripple: what is far off in between are the laws, and not y."""
    at = [1.0, 1.36, 1.84, 2.51, 3.31, 4.37, 5.75, 7.59, 10.0]
    for truth in (lambda x: 3 * x**0.7 * (1 + 0.04 * math.sin(2.5 * x)),
                  lambda x: 8 * math.exp(-x / 2) * (1 + 0.05 * math.sin(4 * x))):  # fmt: skip
        p = picture(truth, at, 1, 0.012, 10, range=(1, 10, 0))
        assert not p.standing and p.closest() and p.gaps_of_the_closest() == []


def picture_of(p: Picture) -> dict:
    """What a verdict has of a picture."""
    going = SimpleNamespace(tolerance=p.tolerance, menu=p.menu, taken=SimpleNamespace(told=dict))
    return answer.reading(going, p)


def test_a_law_that_would_fit_and_cannot_be_judged_is_named():
    """Days counted from long ago, and a step looked for from day 5: it came out going through
    everything, and so steep that its constants could not be told. The answer said that no law on
    the list fits, and nothing of the step."""
    first, at = 2460000.0, [0, 0.7, 1.3, 2, 2.7, 3.3, 4, 6, 7.6, 9.5]
    p = picture(lambda x: 2 + 3 * rise(x - first), [first + x for x in at], 0, 0.03, 5,
                range=(first, first + 10, 0), laws=["constant", "linear", "step"])  # fmt: skip
    assert (p.standing, p.refused) == ([], ["step"])
    of_it = "whose constants cannot be told from what was measured, though it fits all of it"
    told = answer._none_fits(SimpleNamespace(looked=False), p)
    assert told.endswith(f"fits everything measured; not judged: step, {of_it}")
    final = {"ranking": [{"law": "linear", "behind": 0.0, "constants": 2, "p": 0.0005}],
             "refused": p.refused, "tolerance": 0.1}  # fmt: skip
    table = "\n".join(report_go._laws(final, {"laws": ["linear", "step"]}, 10.0))
    assert f"\n\nNot judged: step, {of_it}.\n\n" in table
    paper = course._no_law(final)
    assert paper.startswith("That none of the 1 laws and curves that could be judged fits.")
    assert paper.endswith(f" Not judged: `step`, {of_it}.")
    assert "were tried" in course._no_law({**final, "refused": None})
    # nor was it said to be ruled out, or that no law that was tried fits
    (told,) = expect.score(
        [{"says": "it is a step", "law": "step"}], named=None, settled=True, standing=[],
        tried=p.laws, constants={}, y_at=None, refused=p.refused,
    )  # fmt: skip
    assert told["outcome"] == expect.NOT_TESTED and told["came"].startswith("it fits, but its ")
    assert course.no_law_fits(final) == "no law that could be judged fits"
    assert course.means(final).startswith("No law that could be judged fits.")
    assert course.no_law_fits({}) == "no law fits" and "was tried" in course.means({})
    assert picture_of(p)["refused"] == ["step"] and "comes_within" not in picture_of(p)


def test_a_constant_has_as_many_figures_as_its_error_asks_for():
    """A step at 2,460,004.37 was one at "2.46e+06" in the table of the laws."""
    told = lambda value, error: report._constants({"params": {"m": value}, "stderr": {"m": error}})  # noqa: E731
    assert told(2460004.367656918, 0.0303) == "m = 2460004.37 ± 0.03"
    assert told(100004.4321, 1.2) == "m = 100004 ± 1.2"
    assert told(1.9985982, 0.00885) == "m = 1.999 ± 0.0089"
    assert told(1 / 3, 1e-16) == "m = 0.3333333333 ± 1e-16"
    assert told(166.44505, 1.6e8) == "m = 166.4 ± 1.6e+08"
    assert told(166.44505, None) == "m = 166.4 ± -"
    assert told(-4.043e-174, 1.6e-7) == "m = 0 ± 1.6e-07"
    fit = {"params": {"k": 1950.0, "m": 1973.96971}, "stderr": {"k": math.inf, "m": 0.6},
           "bounded": ["k", "m"]}  # fmt: skip
    assert report._constants(fit) == "k = 1950 (only bounded), m = 1973.97 (only bounded)"


def warm_up(more):
    """The first setting comes out higher than all the others."""
    return lambda x: 3 * ((1 + more) if x < 1.5 else 1.0)


def test_a_law_at_its_limit_does_not_lead_and_nor_does_one_that_is_far_worse():
    """Under 20% of scatter. One value for all lay eight points and more behind, and led because
    it was as good as the best to within what a law at its limit is given."""
    p = picture(warm_up(0.22), range(1, 13), 0, 0.2, 20, range=(1, 12))
    assert p.standing[0].fit.gaps and not p.leader.fit.gaps
    behind = p.bics["constant"] - p.bics[p.leader.name]
    assert p.leader.name != "constant" and behind > 2


def test_between_two_whole_numbers_there_is_nothing_that_is_not_known():
    small = {"key": 4, "spread": 0.01, "n": 10}
    whole = picture(warm_up(0.04), range(1, 13), range=(1, 12), **small)
    assert whole.known_to() < 0.02 and not whole.jumps()
    # but where any number may be asked for, y between 1 and 2 is known to those 4% at best
    any_number = picture(warm_up(0.04), range(1, 13), range=(1, 12, 0), **small)
    assert any_number.known_to() > 0.035


# ---- a range that is narrow beside where it lies -------------------------------------------------


def goes(*corners, powers=True) -> tuple[str, str]:
    """What is said of a y that goes along straight lines from one (setting, y) to the next."""
    paper, pieces = math.log if powers else float, []
    for (low, a), (high, b) in pairwise(corners):
        along = paper(high) - paper(low)
        pieces.append({"from": low, "to": high, "y_from": a, "y_to": b,
                       "slope": math.log(b / a) / along, "error": 0.005 / along,
                       "breaks": False, "step": False})  # fmt: skip
    final = {"from": corners[0][0], "to": corners[-1][0], "space": "log", "lines": {
        "powers": powers, "level": 0.1, "pieces": pieces, "breaks": [],
        "knots": [{"x": x, "y": y, "margin": 0.01} for x, y in corners]}}  # fmt: skip
    return course.direction(final), "\n".join(course.stretches(final, "x", "y"))


def test_how_fast_y_goes_is_told_for_as_much_of_x_as_the_range_has_room_for():
    """A tenth more than 1950 is 195 years: y went up by "2.1e+47%" with that. For days counted from
    long ago no number was large enough, and the report was lost."""
    for first in (1950.0, 2460000.0):
        way, told = goes((first, 2.0), (first + 6, 2.01), (first + 6.5, 40.0), (first + 10, 20.0))
        assert way.startswith("It stays level from") and "goes up" in way and "goes down" in way
        head, _, *rows = told.split("\n")[:5]
        assert head == "| x | y goes | Each further 1 of x |" and "tenth" not in told
        assert "| multiplies it by 1.00" in rows[0] and "| multiplies it by 0.82" in rows[2]
        assert "| 19.9 times as much in all (19.7 to 20.1) |" in rows[1]
        assert "Of a stretch that is shorter than that, it is what y does along all of it" in told
    way, told = goes((8.0, 10.0), (32.0, 20.0), (34.0, 30.0), (256.0, 30.0))
    assert "| With a tenth more x |" in told and "% more (" in told.split("\n")[2]
    assert "| 1.50 times as much in all (1.49 to 1.52) |" in told.split("\n")[3]
    each = lambda high: course._further({"from": 0.0, "to": high, "lines": {"powers": False}})  # noqa: E731
    assert [each(v) for v in (100.0, 3.0, 2.0, 1.0)] == [1.0, 1.0, 0.5, 0.2]
    # over a thousand million each further 1 "multiplies it by 1", whatever y did
    assert [each(v) for v in (999.0, 1000.0, 1e9)] == [1.0, 10.0, 1e7]
    assert each(0.01) == pytest.approx(0.002)
    assert each(0.3) == pytest.approx(0.1)  # (in a computer's numbers 0.3 / 3 falls short of 0.1)
    assert "Each further 0.2 of x" in goes((0.0, 1.0), (1.0, 5.0), powers=False)[1]


def test_a_steep_step_has_a_value_far_below_its_edge_as_well():
    """No number came of the formula there, and nothing saw that the step between 1954 and 1955 was
    printed with its edge at 1,950."""
    form = {"formula": "c + a/(1 + exp(-k*(x - m)))", "bounded": ["k", "m"],
            "params": {"c": 2.0, "a": 3.0, "k": 1000.0, "m": 1954.5},
            "stderr": {"c": 0.01, "a": 0.01, "k": 1e6, "m": 0.3}}  # fmt: skip
    ys = [evaluate(form["formula"], form["params"], x) for x in (1950.0, 1954.0, 1955.0, 1960.0)]
    assert ys == [2.0, 2.0, 5.0, 5.0]
    band = [{"x": x, "low": y - 0.02, "high": y + 0.02} for x in range(1950, 1961)
            for y in [2.0 if x < 1954.5 else 5.0]]  # fmt: skip
    story = SimpleNamespace(final={"over_the_range": band}, exact=False, seen=[], largest=5.0)
    say = lambda k, more: writeup.give(form["params"][k], form["stderr"][k], more)  # noqa: E731
    assert writeup._figures(story, form, say)[1] == 5


def test_a_power_in_the_hundreds_of_thousands_is_told_as_it_is():
    """What grows by a third a day, against the Julian day; 2 to that power is no number."""
    told = lambda b: writeup.in_plain_words("power", {"a": [1.0] * 3, "b": b}, "x", "y")  # noqa: E731
    many = told([738000.0, 737000.0, 739000.0])
    assert many.endswith("to the power 738,000 (737,000 to 739,000).")
    assert "doubling x multiplies y by 4.00 (3.73 to 4.29)" in told([2.0, 1.9, 2.1])


@pytest.mark.parametrize("span, apart", [
    ((100000, 100010, 0), 0.1), ((-1560, -1550, 0), 0.1), ((2460000, 2460365, 0), 1.0),
    ((1550, 1560, 0), 0.1), ((1950, 2000), 1.0),
])  # fmt: skip
def test_a_narrow_range_has_settings_of_its_own(span, apart):
    """With three figures every one of them was 100,000."""
    q = Question.from_dict({"id": "t", "range": span, "experiment": RUN})
    first, menu = sorted([*q.fit_at, *q.heldout_pool]), menu_for(q).settings
    for some in (first, menu):
        assert len(some) >= 8 and min(np.diff(some)) >= apart
        assert span[0] <= some[0] and some[-1] <= span[1]
        assert max(np.diff(some)) < 0.35 * (span[1] - span[0])


def test_the_settings_of_other_ranges_have_three_figures():
    q = Question.from_dict({"id": "t", "range": (1, 10, 0), "experiment": RUN})
    assert sorted([*q.fit_at, *q.heldout_pool]) == [
        1.0, 1.17, 1.36, 1.58, 1.84, 2.16, 2.51, 3.31, 4.37, 5.75, 7.59, 10.0]  # fmt: skip


@pytest.mark.parametrize("first, days", [
    (1951, (0, 1, 2, 3, 4, 10, 15, 16, 17, 18, 19)), (2461402, (0, 1, 2, 3, 4, 12, 18, 19, 20)),
], ids=["years", "days"])  # fmt: skip
def test_new_rows_for_a_gap_lie_in_it(tmp_path, capsys, first, days):
    """To three figures 2,461,410 is 1,402 before the first row there is."""
    draw = np.random.default_rng(5)
    rows = [f"{first + d},{3 + 0.1 * d + 0.05 * draw.normal():.4f}" for d in days for _ in "abcdef"]
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows, ""]))
    (tmp_path / "q.toml").write_text("""id = "t"
laws = ["constant", "linear"]
[experiment]
kind = "table"
table = "data.csv"
""")
    out = lab(tmp_path, capsys, "go", tmp_path / "q.toml")
    (gaps,) = [n for n in out["next"] if n["what"] == "see whether anything happens in the gaps"]
    at = [int(x) - first for x in gaps["at"]]
    assert all(0 < d < days[-1] and d not in days for d in at)
    assert any(4 < d < 12 for d in at)


def test_a_price_that_doubles_from_one_year_to_the_next(tmp_path, capsys):
    """What is said of a law past the range is said of the next fifty years and not of the year
    4000; and the constants are printed with as many figures as it takes for the step to stay
    between 1973 and 1974."""
    body = """import math, random

def up(x, seed):
    noise = random.Random(f"p:{x}:{seed}").gauss(0, 1)
    return (12.0 if x <= 1973 else 25.0) * math.exp(0.03 * noise)
"""
    lines = ("range = [1950, 2000]", 'laws = ["constant", "linear", "step"]', "repeats = 4",
             "[[expect]]", 'says = "1973 or 1974"', 'constant = "m"', "at_least = 1973",
             "at_most = 1974")  # fmt: skip
    own = (*THE_STEP[:2], "start = { c = 10.0, a = 10.0, k = 1.0, m = 1970.0 }")
    out = lab(tmp_path, capsys, "go", asked(tmp_path, *lines, own=own, body=body), "--runs", 250)
    assert (out["verdict"], out["law"], out["at_once"]) == ("found", "step", [[1973.0, 1974.0]])
    assert [e["outcome"] for e in out["expected"]] == [expect.HELD]
    text = Path(out["finding"]["file"]).read_text()
    assert "at 2050 and" in text and "at 2100. A reading that clearly differs" in text
    assert re.search(r"the furthest neighbours \d apart \(19\d\d and 19\d\d\)", text)
    assert re.search(r"From 1973 to 1974, the next setting there is, \*?y\*? goes at once", text)
    k, m = (
        float(re.search(rf"\b{name} = ([\d,.e+]+) \(only bounded\)", text)[1].replace(",", ""))
        for name in "km"
    )
    c, a = (float(re.search(rf"\b{name} = ([\d.]+) \(", text)[1]) for name in "ca")
    for x, y in ((1973, 12.0), (1974, 25.0)):
        assert c + a / (1 + math.exp(-k * (x - m))) == pytest.approx(y, rel=0.05)


# ---- constants that the data only bound ----------------------------------------------------------


def test_where_the_constants_may_be_that_the_data_only_bound():
    """The step lies between 3.98 and 5.01; how steep it is has no end that anybody could name."""
    _, f = fitted()
    ends = bounded_to(f)
    assert set(ends) == {"k", "m"} and ends["m"] == (3.98, 5.01)
    assert ends["k"] == (-math.inf, math.inf)
    slow = rows(lambda x: 2 + 3 / (1 + math.exp(-2 * (x - 4.4))), (1, 2, 3, 3.5, 4, 5, 6, 7, 8, 9))
    (followed,) = fit_laws(question(), ["step"], slow, "log")
    assert bounded_to(followed) == {}


@pytest.mark.parametrize("first", [0.0, 1950.0, 300000.0, 2460000.0])
def test_the_place_of_a_step_is_only_bounded_however_far_from_nought(first):
    """At 300,000 the two sides of a jump differ by less than a millionth of where it is, and that
    was taken for known: a true expectation of it was judged by the fitted value, and "failed"."""
    own = {"step": {**STEP, "start": {**STEP["start"], "m": first + 5}}}
    for key in range(3):
        p = picture(lambda x: 2 + 3 * rise(x - first), [first + x for x in XS], key, 0.03, 5,
                    range=(first + 1, first + 10, 0), laws=["constant", "linear", "step"],
                    own_laws=own)  # fmt: skip
        ends = bounded_to(p.leader.fit)
        assert p.leader.name == "step" and set(ends) == {"k", "m"}
        assert ends["m"] == (first + 3.98, first + 5.01)


def test_and_of_groups_each_has_a_place_of_its_own():
    """The step of c is followed by the settings on its slope, and is known."""
    slow = [observe(x, [{"y": 2 + 3 / (1 + math.exp(-2 * (x - 4.4)))}] * 5) for x in NINE]
    some = {"a": rows(sharp(4.4), NINE, 0), "b": rows(sharp(2457.4), [2450 + x for x in NINE], 1),
            "c": slow}  # fmt: skip
    q = held_out([9.5], ["step"], groups=["a", "b", "c"])
    fit = fit_joint(q, ["step"], some, "log")[0].group_fit
    ends = bounded_to(fit)
    assert set(only_bounded(fit)) == set(ends) == {"k[a]", "m[a]", "k[b]", "m[b]"}
    assert (ends["m[a]"], ends["m[b]"]) == ((4.0, 5.0), (2457.0, 2458.0))


@pytest.mark.parametrize("bounds, outcome, came", [
    ({"at_least": 3.5}, expect.HELD, None), ({"at_most": 3.5}, expect.FAILED, None),
    ({"at_least": 6.0}, expect.FAILED, None),
    ({"at_least": 3.0, "at_most": 6.0}, expect.HELD, None),
    ({"at_least": 4.5}, expect.NOT_TESTED, "the data only bound it, between 3.98 and 5.01"),
])  # fmt: skip
def test_an_expectation_of_a_constant_that_the_data_only_bound(bounds, outcome, came):
    """It goes by where the constant may be, wherever the fit has put it."""
    (told,) = expect.score(
        [{"constant": "m", **bounds}], named="step", settled=True, standing=["step"],
        tried=["step"], constants={"m": (4.4, -1e6, 1e6)}, y_at=lambda x: None,
        bounded={"m": (3.98, 5.01)},
    )  # fmt: skip
    assert (told["outcome"], told.get("came")) == (outcome, came)


TWO_STEPS = "c + a/(1 + exp(-k*(x - m))) + b/(1 + exp(-k*(x - n)))"


@pytest.mark.parametrize("formula, constants, ways", [
    ("c + a*exp(-e/(8.617e-5*x))", "cae", 0), ("c + a/(1 + exp(-(x - m)/0.01))", "cam", 0),
    ("a*exp(-b*(x - 2000))", "ab", 0), ("2461000 + p*x + t", "pt", 0),
    ("m + p*q*sin(0.8*x)", "mpq", 1), ("a*exp(-b*x) + c*exp(-d*x)", "abcd", 1),
    ("c + a/(1 + exp(-(x - m)/0.01)) + b/(1 + exp(-(x - n)/0.01))", "cambn", 1),
])  # fmt: skip
def test_constants_change_places_only_where_each_of_them_counts(formula, constants, ways):
    """An energy in electronvolts and Boltzmann's constant: with constants near 1 that law is c,
    whatever a and e are, and what was expected of the energy was "not tested", as a and e could
    change places. So it was with a step of a given steepness, beside which y is c + a."""
    assert len(exchanges(formula, tuple(constants))) == ways


def test_which_of_two_like_parts_a_fit_calls_the_first_is_an_accident():
    """With its two steps exchanged a law was the right curve, a true expectation of where the first
    is had "failed", and an answer that came out the other way about put the one before in doubt."""
    ones = {"c": 2.0, "a": 1.0, "k": 60.0, "m": 5.1, "b": 0.5, "n": 3.9}
    (way,) = exchanges(TWO_STEPS, tuple(ones))
    assert way == {"c": "c", "a": "b", "k": "k", "m": "n", "b": "a", "n": "m"}
    assert not any(exchanges(law.formula, tuple(law.params)) for law in KNOWN.values()
                   if law.name in own_laws.LIBRARY)  # fmt: skip
    known = {name: (v, 0.99 * v, 1.01 * v) for name, v in ones.items()}
    asked = [{"constant": "m", "at_least": 3.8, "at_most": 4.0}, {"constant": "k", "at_most": 9.0},
             {"constant": "n", "at_most": 4.0}, {"constant": "m", "at_least": 3.0}]  # fmt: skip
    told = expect.score(asked, named="two", settled=True, standing=["two"], tried=["two"],
                        constants=known, y_at=None, ways=[way])  # fmt: skip
    outcomes = [expect.NOT_TESTED, expect.FAILED, expect.NOT_TESTED, expect.HELD]
    assert [t["outcome"] for t in told] == outcomes
    assert told[0]["came"].startswith("m and n can change places in this law")

    def said(constants):
        curve = [(x, y, 0.99 * y, 1.01 * y) for x in np.geomspace(1, 10, 12)
                 for y in [evaluate(TWO_STEPS, ones, x)]]  # fmt: skip
        return findings.Said("two", constants, 1.0, 10.0, 0.01, "log", False, ["two"], curve,
                             form=(TWO_STEPS, {c: v[0] for c, v in constants.items()}))  # fmt: skip

    other = {c: known[way[c]] for c in known}
    assert findings.beside(said(other), said(known)).effect == "again"
    other["m"] = (4.5, 4.4, 4.6)
    assert findings.beside(said(other), said(known)).effect == "replaced"


@pytest.mark.parametrize("bounds, outcome, close", [
    ((3.141592, 3.141593), expect.HELD, True), ((3.1415, 3.1416), expect.HELD, None),
    ((3.1416, 3.15), expect.FAILED, None), ((3.14159, 3.14159), expect.HELD, True),
])  # fmt: skip
def test_a_constant_of_an_exact_outcome_is_judged_to_a_millionth(bounds, outcome, close):
    """Pi was taken for 3.14159, "known" to six figures, and lay outside 3.141592 to 3.141593."""
    at_least, at_most = bounds
    found = answer._in_six(math.pi, math.pi - 4e-6, math.pi + 4e-6, 10.0)
    assert found[0] == math.pi
    (told,) = expect.score(
        [{"constant": "a", "at_least": at_least, "at_most": at_most}], named="power", settled=True,
        standing=["power"], tried=["power"], constants={"a": found}, y_at=None, exact=True,
    )  # fmt: skip
    assert (told["outcome"], told.get("close")) == (outcome, close)


def test_a_value_that_was_measured_exactly_is_judged_as_it_would_be_written():
    """0.1 + 0.2 is 0.30000000000000004 to a computer, and so "y at 1 is at most 0.3" had failed.
    A count is another matter: 12,345,679 is not 12,345,678."""
    assert [answer.as_written(v, 5.0) for v in (0.1 + 0.2, 1.2e-16, math.pi, -0.1 * 3)] == [
        0.3, 0.0, 3.14159265359, -0.3]  # fmt: skip
    assert answer.as_written(12345679.0, 2e7) == 12345679.0
    out = go(Drawn(lambda x: 0.1 + 0.2 * x, 0.0), runs=30, range=(1, 10), laws=["linear"],
             expect=[{"says": "no more than 0.3 at 1", "at": 1, "at_most": 0.3},
                     {"says": "0.7 at 3", "at": 3, "at_least": 0.7, "at_most": 0.7},
                     {"says": "more than 0.71 at 3", "at": 3, "at_least": 0.71}])  # fmt: skip
    assert [e["outcome"] for e in out.body["expected"]] == [expect.HELD, expect.HELD, expect.FAILED]


@pytest.mark.parametrize("told, known", [
    ((2.0000000003, 1.99999, 2.00001), (2.0, 2.0, 2.0)),
    ((2.0, 1.0, 3.0), (2.0, 1.0, 3.0)),  # (two laws stand, and say another thing there)
    ((1.1e-16, -7e-7, 7e-7), (0.0, 0.0, 0.0)), ((0.0, -2000.0, 2000.0), (0.0, -2000.0, 2000.0)),
    ((1e-3, -0.1, 0.1), (1e-3, -0.1, 0.1)),
])  # fmt: skip
def test_what_an_exact_law_gives_without_the_last_digits(told, known):
    """Of y = x/3 the paper said that "at 0 the line is at 1.1e-16 (-7.2e-07 to 7.2e-07)"."""
    assert answer._in_six(*told, 6.7) == known
    assert tuple(writeup._alone(told, True, 6.7)) == known
    assert writeup.between(writeup._alone(told, True, 6.7)) == {
        2.0: "2" if known[1] == 2 else "2.0 (1.0 to 3.0)", 1e-3: "0.0010 (-0.10 to 0.10)",
        0.0: "0" if known[1] == 0 else "0 (-2,000 to 2,000)",
    }[known[0]]  # fmt: skip


def test_the_same_from_the_runs_to_the_answer():
    about = [{"says": "pi", "constant": "a", "at_least": 3.141592, "at_most": 3.141593},
             {"says": "two", "constant": "b", "at_least": 2, "at_most": 2}]  # fmt: skip
    out = go(Drawn(lambda x: math.pi * x**2, 0.0), runs=200, laws=["linear", "power"], expect=about)
    assert (out.verdict, out.law) == ("found", "power")
    assert [e["outcome"] for e in out.body["expected"]] == [expect.HELD] * 2


def test_the_ends_of_a_constant_have_the_figures_that_keep_them_apart():
    assert expect._ends(3.98, 5.01) == "between 3.98 and 5.01"
    assert expect._ends(0.18374657, 0.29384759) == "between 0.183747 and 0.293848"
    assert expect._ends(2460004.35, 2460004.39) == "between 2,460,004.35 and 2,460,004.39"


def test_a_constant_that_an_exact_outcome_hardly_hangs_on_has_its_interval():
    """y goes up by a hundred-thousandth of itself with each x: that is told to 1%, not exactly."""
    assert writeup._alone([2.0, 1.999999, 2.000001], True, 5.0) == [2.0] * 3
    small = [5e-5, 4.95e-5, 5.05e-5]
    assert writeup._alone(small, True, 5.0) == small and writeup._alone(small, False, 5.0) == small


def test_the_constants_of_successes_that_go_from_never_to_always():
    """Kepler gives a curve then, and errors of a billion."""
    q = Question.from_dict({"id": "t", "data": "successes", "fit_at": NINE, "heldout_pool": [3.5],
                            "laws": ["logistic_p"], "experiment": RUN})  # fmt: skip
    some = [observe(x, [{"y": float(x > 4.4)}] * 40, "successes") for x in NINE]
    (f,) = fit_laws(q, ["logistic_p"], some, "linear")
    assert only_bounded(f) == list(f.param_names)


def test_an_own_law_may_begin_elsewhere_and_not_be_another():
    """Two questions of one ledger may look for the same form from different places."""
    begin = lambda m: {"a_step": {**STEP, "start": {**STEP["start"], "m": m}}}  # noqa: E731
    own_laws.register(begin(5.0))
    own_laws.register(begin(1555.0))
    assert KNOWN["a_step"].guess(np.array([1.0, 2.0]), np.array([1.0, 2.0]))[-1] == 1555.0
    with pytest.raises(ValueError, match="already defined as y = c"):
        own_laws.register({"a_step": {**STEP, "formula": "c + a/(1 + exp(-k*(x + m)))"}})
    # (at 2 this power is a number for x below 0 too, and at 0.5 it is not)
    power = lambda p: {"a_power": {"formula": "a*x**p", "start": {"a": 1.0, "p": p}}}  # noqa: E731
    for p in (2.0, 0.5, 2.0):
        own_laws.register(power(p))
        assert KNOWN["a_power"].positive_x == (p == 0.5)


def test_a_question_is_fitted_from_its_own_start():
    """Also when another question of the ledger was read since."""
    start = lambda: KNOWN["b_step"].guess(np.array([1.0, 2.0]), np.array([1.0, 2.0]))[-1]  # noqa: E731
    near, far = (held_out([4.6], ["b_step"], {**STEP, "start": {**STEP["start"], "m": m}}, "b_step")
                 for m in (5.0, 1555.0))  # fmt: skip
    assert start() == 1555.0
    some = rows(sharp(4.4), NINE)
    fit_laws(near, ["b_step"], some, "log")
    assert start() == 5.0
    fit_laws(far, ["b_step"], some, "log")
    assert start() == 1555.0
    Picture(near, ["b_step"], some, "log", menu_for(near), 0.1)
    assert start() == 5.0


# ---- what is printed -----------------------------------------------------------------------------


def test_an_answer_with_a_jump_as_it_is_printed(tmp_path, capsys, monkeypatch):
    expects = [line for told in ('constant = "m"\nat_least = 3.0', 'constant = "m"\nat_most = 3.5',
                                 'constant = "k"\nat_least = 2.0')
               for line in ("[[expect]]", 'says = "so it is"', *told.split("\n"))]  # fmt: skip
    path = asked(tmp_path, "range = [1, 10, 0]", 'laws = ["constant", "linear", "step"]', *expects,
                 body=EXPERIMENT)  # fmt: skip
    out = lab(tmp_path, capsys, "go", path, "--runs", 600)
    ((low, high),) = out["jumps"]
    assert out["law"] == "step" and low < 4.4 < high and "at_once" not in out
    assert [e["outcome"] for e in out["expected"]] == [
        expect.HELD, expect.FAILED, expect.NOT_TESTED]  # fmt: skip
    # at a terminal: what is left to do has the stretch as well, once fresh runs were made elsewhere
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    capsys.readouterr()
    assert cli.main(["go", str(path), "--runs", "600"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("found: step\n") and f"but not between {low:g} and {high:g}" in text
    assert f"  next: to see how y goes between {low:g} and {high:g}: about " in text


# ---- an exact outcome in a narrow range, and what is hidden between two settings -----------------


def in_hundreds(x):
    """A straight line, as a program writes it down."""
    return round(250 + 0.8 * (x - 1950), 3)


def test_a_curve_that_gives_an_exact_line_is_known_where_it_gives_it():
    """A shifted power passes eleven settings from 1950 to 1960 to the last digit, by constants that
    they do not tell; and was said to lie anywhere from 0.008 to 7,000,000 there, where y is 250."""
    curves.stand_ins(1950.0, 1960.0, "log")
    q = Question.from_dict({"id": "t", "range": (1950, 1960, 0), "experiment": RUN})
    xs = [1950.0 + i for i in range(11)]
    some = [observe(x, [{"y": in_hundreds(x)}] * 2) for x in xs]
    (one,) = fit_laws(q, ["shifted_power"], some, "log")
    assert at_its_limit(one) and only_bounded(one)
    assert np.max(np.sqrt(np.diag(predict_covariance(one, xs)[1]))) < 1e-5


def test_a_step_hidden_in_a_flat_outcome_is_not_judged():
    """Kepler names no gap of a law that is not worth its constants beside one value. A step of the
    question's own, steep and anywhere between two settings, stood, and a flat outcome measured 112
    times was told as "whichever law is right y stays within nothing useful of it"."""
    at = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    q = {"range": (1, 10, 0), "laws": ["constant", "linear", "step"]}
    for key in (0, 5, 6, 7, 11):
        p = picture(lambda x: 21.0, at, key, 0.01, 5, own_laws={"step": STEP}, **q)
        assert p.leader.name == "constant" and "step" in p.refused and p.known_to() < 0.02
        (step,) = [e for e in p.ranking.entries if e.name == "step"]
        assert step.eligible and not at_its_limit(step.fit)
    p = picture(lambda x: 21.0 + 9 * rise(x), at, 0, 0.01, 5, own_laws={"step": STEP}, **q)
    assert p.leader.name == "step" and p.jumps() == [(4.0, 5.0)]
    assert p.unjudged == []


LEVEL = """
import random

def up(x, seed):
    return 21 + random.Random(f"{x}:{seed}").gauss(0, 0.2)
"""


def test_a_law_on_the_list_that_was_not_judged_is_named_beside_the_one_that_was(tmp_path, capsys):
    """It was asked for, and it fits. The table of the laws had nothing of it, and nor had the
    finding."""
    path = asked(tmp_path, "range = [1, 10]", 'laws = ["constant", "linear", "step"]', body=LEVEL)
    out = lab(tmp_path, capsys, "go", path, "--runs", 120)
    assert (out["verdict"], out["law"]) == ("found", "constant")
    of_it = "whose constants cannot be told from what was measured, though it fits all of it."
    assert f"\n\nNot judged: step, {of_it}\n\n" in Path(out["report"]).read_text()
    assert f"\n- Not judged: `step`, {of_it}\n" in Path(out["finding"]["file"]).read_text()


def test_of_an_exact_outcome_a_law_that_was_not_judged_is_told_as_near_as_it_comes():
    """A wave of which only the product of two constants shows, for a wave with a little more: it
    "fits all of it", and was 1% off."""
    swing = {"formula": "m + p*q*sin(0.8*x)", "start": {"m": 10.0, "p": 1.0, "q": 1.0}}
    for more, near in ((0.2, 0.01), (0.0, None)):
        truth = lambda x, more=more: 20 + 8 * math.sin(0.8 * x) + more * math.sin(9 * x)  # noqa: E731
        p = picture(truth, [1 + 0.45 * i for i in range(21)], 0, 0.0, 2, own_laws={"swing": swing},
                    laws=["constant", "swing"], range=(1, 10, 0))  # fmt: skip
        assert p.exact and p.refused == ["swing"] and not p.standing
        said = answer._none_fits(SimpleNamespace(looked=False), p)
        if near is None:
            assert said.endswith("though it fits all of it")
        else:
            assert near / 2 < picture_of(p)["comes_within"] < 2 * near
            assert re.search(r"though it comes within [\d.]+% of all of it$", said)


def test_an_exact_outcome_that_is_not_the_same_everywhere_goes_with_x():
    """One that went from 9 to 9.6 and back was told as "no sign that y depends on x: one value, 9,
    at every one of the 33 settings measured": one value came within the 7.5% that it was checked
    to."""
    wave = lambda x: 9.3 + 0.3 * math.sin(3 * x)  # noqa: E731
    q = {"range": (1, 10, 0), "laws": ["constant", "linear"]}
    for truth, same in ((wave, False), (lambda x: 9.0, True)):
        p = picture(truth, [1, 1.5, 2, 3, 3.6, 5, 6, 7, 8, 10], 1, 0.0, 2, own_laws={}, **q)
        assert p.exact and p.leader.name == "constant" and answer.flat(p) == same
    out = go(Drawn(wave, 0.0), runs=60, tolerance=0.05, **q)
    assert "no sign" not in out.note and "comes within" in out.note


def test_an_exact_line_in_a_narrow_range_is_named():
    """It was "inconclusive" for that, with as many runs as one liked. (And its settings were
    1.20000000001 apart.)"""
    q = {"range": (100000, 100010, 0), "laws": ["constant", "linear"]}
    out = go(Drawn(lambda x: in_hundreds(x - 98050), 0.0), runs=60, **q)
    assert (out.verdict, out.law) == ("found", "linear")
    apart = [re.search(r"furthest neighbours ([\d.]+) apart", c) for c in out.body["caveats"]]
    assert [len(m[1]) <= 4 for m in apart if m] == [True]


GIVEN = {"formula": "c + a/(1 + exp(-300*(x - m)))", "start": {"c": 1.0, "a": 1.0, "m": 5.0}}


def test_a_step_as_steep_as_it_is_said_to_be_is_open_where_it_lies():
    """Kepler names no gap, for only one constant is not known, and that one to within the two
    settings on either side. Of y between them the law says anything from 2 to 5."""
    laws = {"laws": [*LAWS, "given"], "own_laws": {"given": GIVEN}}
    out = go(Drawn(sharp(4.4), 0.0), runs=200, **laws, **ANY)
    assert (out.verdict, out.law) == ("found", "given")
    ((low, high),) = out.body["jumps"]
    assert low < 4.4 < high < low * 1.05 and out.body["known_to"] < 1e-4
    assert f", but not between {low:g} and {high:g}" in out.note


def test_what_is_hidden_between_two_settings_is_looked_for_only_where_they_are_close():
    """Between two that are further apart the loop looks, and sees then whether a step is there."""
    q = Question.from_dict({"id": "t", "range": (1, 10, 0), "laws": ["given"], "experiment": RUN,
                            "own_laws": {"given": GIVEN}})  # fmt: skip

    def seen(xs, truth):
        some = rows(truth, xs, spread=0.01)
        return Picture(q, ["given"], some, "log", menu_for(q), 0.1)._hidden(False)

    assert seen([1, 2, 3, 4, 4.364, 4.465, 5, 7, 10], sharp(4.4)) == [(4.364, 4.465)]
    assert seen([1, 2, 3, 4, 5, 7, 10], sharp(4.4)) == []
    slow = lambda x: 2 + 3 / (1 + math.exp(min(-300 * (x - 4.4), 700)))  # noqa: E731
    assert seen([1, 2, 3, 4, 4.364, 4.39, 4.4, 4.41, 4.465, 5, 7, 10], slow) == []


# ---- numbers as they are printed -----------------------------------------------------------------


def printed(formula, exact=False, **told):
    """y as a reader has it who puts the constants, as a paper prints them, into the formula."""
    text = writeup._with(SimpleNamespace(exact=exact, seen=[], **told), formula)
    told = re.findall(r"(\w+) = (-?[\d.,e+-]+)", text)
    constants = {k: float(v.replace(",", "")) for k, v in told}
    return lambda x: evaluate(formula["formula"], constants, x)


def test_the_closest_law_as_it_is_printed_gives_the_curve_beside_it():
    """Its constants go together, each known hardly at all: "c = -54, a = 0.22, tau = -340" gave
    14.1 where the table beside it had 10.1."""
    form = {
        "formula": "c + a*exp(-x/tau)",
        "params": {"c": -53.98123, "a": 0.223812, "tau": -344.7123},
        "stderr": {"c": 3800.0, "a": 2900.0, "tau": 19000.0},
    }
    near = [[x, evaluate(form["formula"], form["params"], x)] for x in range(1950, 2001, 5)]
    final = {"closest": {"law": "relaxation", "within": 0.049}, "nearest": near}
    y = printed(form, final=final, largest=max(v for _, v in near))
    assert all(abs(y(x) - v) < 0.0051 * v for x, v in near)


def test_an_exact_law_as_it_is_printed_gives_y_where_x_is_large():
    """To six figures the line through 12 at the Julian day 2,460,000 was 0.05 off there."""
    form = {"formula": "a*x + b", "params": {"a": 0.0123456789, "b": 12 - 0.0123456789 * 2460000}}
    form |= {"stderr": {"a": 1e-8, "b": 1e-2}}
    truth = [(x, evaluate(form["formula"], form["params"], x)) for x in range(2460000, 2460366, 5)]
    band = [{"x": x, "low": v * (1 - 1e-6), "high": v * (1 + 1e-6)} for x, v in truth]
    y = printed(form, exact=True, final={"over_the_range": band}, largest=16.5)
    assert y(2460000) == pytest.approx(12.0, abs=0.0017)


def test_a_law_that_is_off_by_no_more_than_rounding_may_be_the_law(tmp_path, capsys):
    """Of a line that a program gives to 3 decimals it was said that it is no line."""
    at = lambda x: 274.1 + 0.18 * (x - 1950)  # noqa: E731
    xs = [1950 + i / 7 for i in range(71)]
    near = lambda how, off=0.0: answer.by_the_digit(  # noqa: E731
        xs, [how(at(x)) for x in xs], [at(x) + off for x in xs], "linear")  # fmt: skip
    told = "it has {}, and linear is nowhere off by as much as one in the last"
    assert near(lambda y: round(y, 3)) == told.format("3 decimals")
    assert near(lambda y: round(y, 3), 0.001) == near(lambda y: y, 1e-9) == ""
    assert near(round).startswith("it is always a whole number")
    assert near(lambda y: 1000.0 * round(y)) == ""
    ys = [10 ** ((x - 1953) / 3) for x in xs]
    some = answer.by_the_digit(xs, [float(f"{y:.4g}") for y in ys], ys, "linear")
    assert some == told.format("4 figures")
    body = "def up(x, seed):\n    return round(274.1 + 0.18 * (x - 1950), 3)\n"
    ask = ("range = [1950, 1960, 0]", 'laws = ["constant", "linear"]')
    out = lab(tmp_path, capsys, "go", asked(tmp_path, *ask, own=(), body=body), "--runs", 40)
    unless = f", unless y is rounded ({told.format('3 decimals')})"
    assert out["verdict"] == "known" and f"is not the law itself{unless}" in out["note"]
    paper = Path(out["finding"]["file"]).read_text()
    assert "`linear` is nowhere off by as much as one in the last: that may be the law" in paper


def test_what_is_rounded_goes_the_way_of_its_law():
    """One value, rounded, is one value: a constant was said to be the law of 100 and 101 in turns,
    "and y rounded"."""
    turns, xs = [100.0, 101.0, 100.0, 101.0], [1.0, 2.0, 3.0, 4.0]
    assert answer.by_the_digit(xs, turns, [100.5] * 4, "constant") == ""
    assert answer.by_the_digit(xs, turns, [100.2, 100.4, 100.6, 100.8], "linear") == ""
    assert answer.by_the_digit(xs, turns[::-1], [100.8, 100.6, 100.4, 100.2], "linear") == ""
    up = [100.0, 100.0, 101.0, 101.0]
    for order in ([0, 1, 2, 3], [2, 0, 3, 1]):  # (the rows of a table stand in any)
        told = answer.by_the_digit(*([v[i] for i in order] for v in (
            xs, up, [100.1, 100.4, 100.7, 101.0])), "linear")  # fmt: skip
        assert told == "it is always a whole number, and linear is nowhere off by as much as 1"


def test_a_rounded_line_may_be_the_law_wherever_it_was_measured():
    """The ends of its band were asked as well, and those lie further off; and where every setting
    was measured nothing was said of it."""
    q = {"laws": ["constant", "linear"], "own_laws": {}}
    whole = "it is always a whole number, and linear is nowhere off by as much as 1"
    out = go(Drawn(lambda x: float(round(14.8 + 0.785 * x)), 0.0), runs=200, range=(1, 100, 0), **q)
    assert f"so linear is not the law itself, unless y is rounded ({whole})" in out.note
    out = go(Drawn(lambda x: float(round(3 + 0.7 * x)), 0.0), runs=100, range=(1, 20), **q)
    assert "at every one of the 20 settings there are" in out.note
    assert out.note.endswith(f". But {whole}: that may be the law, and y rounded")


def test_what_the_data_only_bound_is_told_as_it_was_fitted():
    """How steep a step is has an error a million times its size: "k = 0 (only bounded)"."""
    form = {"params": {"c": 2.019, "k": 66.6912, "m": 4.43612}, "bounded": ["k", "m"],
            "stderr": {"c": 0.0082, "k": 4e9, "m": 0.21}}  # fmt: skip
    told = "c = 2.019 ± 0.0082, k = 66.69 (only bounded), m = 4.436 (only bounded)"
    assert report._constants(form) == told
    assert report._constants({**form, "bounded": []}).split(", ")[1].startswith("k = 0 ±")
    assert report._as_known(1973.5, 4e6, True) == "1973.5"


def test_a_setting_is_written_as_it_was_used(tmp_path, capsys):
    """The size 1024 stood in the report of `lab ask` as 1020, and 1970 to 1974 as one year."""
    body = "def up(x, seed):\n    return 3 + 0.01 * (x - 1950) + 0.002 * (seed % 5)\n"
    ask = ("fit_at = [1970, 1971, 1972, 1973, 1974, 1980]", "heldout_pool = [1976, 1985.5, 1999]",
           'laws = ["constant", "linear"]', "repeats = 5")  # fmt: skip
    out = lab(tmp_path, capsys, "ask", asked(tmp_path, *ask, own=(), body=body))
    text = Path(out["report"]).read_text()
    assert out["law"] == "linear" and "Tested between x = 1970 and 1999." in text
    assert all(f"\n| {x} | 5 | " in text for x in (1970, 1971, 1972, 1973, 1974, 1985.5))
    assert "| linear | 1985.5 | " in text and "\n| 2" not in text
    assert [report._r2({"r2": v}) for v in (-2.2e-16, 0.98765, None)] == ["0", "0.9877", "-"]


def test_an_outcome_that_is_nothing_everywhere_has_a_law_that_gives_nothing():
    """ "a = 0 (-1.6e-151 to 1.6e-151)", and -2.52698e-175 in every row of the tables."""
    assert answer.without_last_digits(-2.5e-175, -1.6e-151, 1.6e-151, 0.0) == (0.0, True)
    assert writeup._alone((-2.5e-175, -1.6e-151, 1.6e-151), True, 0.0) == [0.0] * 3
    for y, law, up in (
        (0.0, -2.5e-175, ["-0.05", "0", "0.05"]),
        (-3.0, -3.0000000000000004, ["-3.2", "-3.1", "-3", "-2.9", "-2.8"]),
    ):
        points = [{"x": x, "y": y, "low": y, "high": y} for x in (1.0, 2.0, 3.0)]
        band = [{**p, "y": law, "low": law, "high": law} for p in points]
        drawn = plot.chart(band, points, x="x", y="y", title="t", said="constant", log_x=False,
                           log_y=False)  # fmt: skip
        assert re.findall(r'text-anchor="end">([^<]*)<', drawn) == up


@pytest.mark.parametrize("value, told", [
    (math.exp(math.log(4498507)), "4,498,507"), (1234566.9999999998, "1,234,567"),
    (4498507.3, "4,498,510"), (0.30000000000000004, "0.3"), (0.0, "0"), (2e-12, "2e-12"),
])  # fmt: skip
def test_a_whole_number_is_printed_whole(value, told):
    """A program had counted 4,498,507, and the paper's table said that 4,498,510 was measured."""
    assert writeup.plain(value, 6) == told


def test_a_law_through_one_row_a_setting_does_not_fit_only_just(tmp_path, capsys):
    """Nothing can be asked of such a table: "if only just (p = 0)", it said of an exact step."""
    rows = [f"{x},{12 if x <= 1970 else 25}" for x in range(1950, 2001, 2)]
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows, ""]))
    (tmp_path / "q.toml").write_text("\n".join([
        'id = "t"', 'laws = ["constant", "linear", "step"]', *THE_STEP, "[experiment]",
        'kind = "table"', 'table = "data.csv"', ""]))  # fmt: skip
    out = lab(tmp_path, capsys, "go", tmp_path / "q.toml")
    assert out["law"] == "step" and out["jumps"] == [[1970.0, 1972.0]]
    assert "step fits everything measured, and every law or curve as simple is" in out["note"]


def test_where_laws_part_company_the_figures_show_it():
    """They "allow anything from 12400 to 12400" at 100020, said a report."""
    ends = [(100020.0, 12365.3712, 12365.4418), (100030.0, 11.234, 15.678)]
    step = {"what": "", "beyond": [{"x": x, "low": low, "high": high} for x, low, high in ends]}
    text = "\n".join(report_go._next({"next": [step]}, {"x": "x"}, True, {}))
    assert "at 100020 they allow anything from 12365.37 to 12365.44" in text
    assert "at 100030 they allow anything from 11.2 to 15.7" in text


@pytest.mark.parametrize("known, effect", [(4e-7, "again"), (1e-3, "replaced")])
def test_an_exact_answer_again_is_no_news_for_being_taken_as_known_more_exactly(known, effect):
    """A millionth is what it is taken to be known to at each setting; over more settings that comes
    to less, and the fourth time that it was asked an answer took the place of its own finding. A
    constant that y hardly hangs on is really known better by then."""
    xs = np.geomspace(1, 10, 25)

    def told(k):
        curve = [(x, 3 * x**0.6, 3 * x**0.6 * (1 - k), 3 * x**0.6 * (1 + k)) for x in xs]
        constants = {"a": [3.0, 3 - 3 * k, 3 + 3 * k], "c": [0.0, -k, k]}
        law = "shifted_power"
        return findings.Said(law, constants, 1.0, 10.0, k, "log", True, [law], curve, largest=12.0)

    assert findings.beside(told(known), told(3 * known)).effect == effect


def test_a_setting_kept_aside_beyond_the_jump_is_not_told_as_one_in_it(tmp_path, capsys):
    """Of 10 the laws had nothing to say, with only 9 measured on that side of the jump."""
    draw = np.random.default_rng(7)
    rows = [f"{x},{(2.0 if x > 8 else 5.0) * math.exp(0.03 * draw.normal()):.5g}"
            for x in range(1, 11) for _ in range(4)]  # fmt: skip
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows, ""]))
    (tmp_path / "q.toml").write_text("\n".join([
        'id = "t"', 'laws = ["constant", "linear", "step"]', *THE_STEP, "[experiment]",
        'kind = "table"', 'table = "data.csv"', ""]))  # fmt: skip
    out = lab(tmp_path, capsys, "go", tmp_path / "q.toml")
    ((low, high),) = out["jumps"]
    (aside,) = [c for c in out["caveats"] if "kept aside for the last test" in c]
    assert (low, high) == (8.0, 9.0) and aside.startswith("10 was kept aside")
    assert "jumps" not in aside and "did not tell the laws how y goes there" in aside
