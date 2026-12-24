"""Experiments that repeat exactly, and other ways a program that drives the loop can trip it."""

import json
import math

import pytest

from research_loop.experiment import Measurement, experimenter_for, observe
from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.question import Question, QuestionError
from research_loop.relations import ask_relations

LAWS = {
    "linear": lambda x: 0.1 * x + 0.3,
    "power": lambda x: 2.7 * x**0.35,
    "exponential": lambda x: 5 * math.exp(0.03 * x),
    "logarithmic": lambda x: 3 * math.log(x) + 1,
}


class Exact:
    """An experiment with nothing random in it, run `repeats` times at every setting."""

    def __init__(self, value, repeats):
        self.value, self.repeats = value, repeats

    def offset(self):
        return 0

    def measure(self, labels, since):
        rows = [
            observe(x, [{"x": x, "seed": s, "y": self.value(x)} for s in range(self.repeats)])
            for x in sorted(labels)
        ]
        return Measurement(rows, runs=self.repeats * len(rows))


def question(**changes):
    given = dict(
        id="exact", fit_at=(8, 10, 12, 16, 20, 24, 32), heldout_pool=(40, 48, 64, 96, 128),
        experiment={"kind": "function", "function": "exact.py:run"},
    )  # fmt: skip
    return Question(**{**given, **changes})


@pytest.mark.parametrize("law", LAWS)
@pytest.mark.parametrize("repeats", [1, 2, 3, 5, 20])
def test_equal_runs_do_not_fail_a_law_that_is_exactly_right(law, repeats):
    """Rounding used to give equal runs a scatter of some 1e-32, which passed for an error bar."""
    outcome = ask(question(repeats=repeats), Exact(LAWS[law], repeats), Ledger(None))
    assert (outcome.verdict, outcome.law) == ("found", law)


@pytest.mark.parametrize("value", [1.1, 0.1, 1e-9, 7.0, -3.3, 1e12 / 7])
def test_equal_runs_have_no_scatter_and_their_own_mean(value):
    o = observe(8.0, [{"y": value} for _ in range(7)])
    assert (o.y, o.within) == (value, 0.0)
    if value > 0:
        assert (o.log_mean, o.log_within) == (math.log(value), 0.0)


def test_runs_equal_but_for_rounding_have_no_scatter():
    o = observe(8.0, [{"y": 1.0}, {"y": 1.0 + 2e-16}, {"y": 1.0 - 1e-16}])
    assert (o.within, o.log_within) == (0.0, 0.0)


def test_runs_that_differ_keep_their_scatter():
    o = observe(8.0, [{"y": 1.0}, {"y": 1.0 + 1e-6}])
    assert o.within > 0 and o.log_within > 0


def test_relate_is_as_strict_with_repeats_as_without():
    """The repeating block of 1/N in base 10 is as long at 3N as at N, except when 9 divides N."""

    def block(n):
        n = int(n)
        for p in (2, 5):
            while n % p == 0:
                n //= p
        length, r = 1, 10 % n if n > 1 else 0
        while n > 1 and r != 1:
            r, length = r * 10 % n, length + 1
        return float(length)

    held = {}
    for repeats in (1, 3):
        asked = question(
            fit_at=tuple(range(3, 41)), heldout_pool=tuple(range(41, 121)), repeats=repeats
        )
        outcome = ask_relations(asked, Exact(block, repeats), Ledger(None))
        held[repeats] = sorted(r.multiplier for r in outcome.relations)
    assert held[1] == held[3] == [2, 5]


def test_a_pool_may_not_repeat_a_value():
    with pytest.raises(QuestionError, match="heldout_pool repeats a value"):
        question(heldout_pool=(96, 96.0, 40))


def test_runs_made_before_a_stop_are_counted(tmp_path):
    """45 of 100 runs were made, then the process died: the question has spent 100, not 55."""
    (tmp_path / "exact.py").write_text("def run(x, seed):\n    return x + seed / 100\n")
    asked = question(
        repeats=10, experiment={"kind": "function", "function": f"{tmp_path}/exact.py:run"}
    )
    records = tmp_path / "records.jsonl"
    whole = experimenter_for(asked, records).measure([8, 10, 12], 0)
    assert whole.runs == 30
    lines = records.read_text().splitlines(keepends=True)
    records.write_text("".join(lines[:13]))
    again = experimenter_for(asked, records).measure([8, 10, 12], 0)
    assert again.runs == 30
    assert [json.loads(line)["seed"] for line in records.read_text().splitlines()] == [
        json.loads(line)["seed"] for line in lines
    ]
