"""Relations between settings (research_loop.relations): found when they are there, tested on
settings the scan did not see, and turned into the measurement that settles a target."""

import math
from fractions import Fraction

import numpy as np
import pytest

from research_loop import cli
from research_loop.experiment import Measurement, Pending, observe
from research_loop.ledger import Ledger, check_order
from research_loop.question import Question
from research_loop.relations import (
    AWAITING,
    Classes,
    Reading,
    Relation,
    ask_relations,
    exponents,
    fit_relation,
    generators,
    settle,
)

FIT = tuple(range(3, 31))
POOL = tuple(range(31, 90))


def odd_part(x: int) -> int:
    while x % 2 == 0:
        x //= 2
    return x


def level(m: int) -> float:
    """A value of its own for every m, with no pattern."""
    return float(np.random.default_rng([77, m]).uniform(5, 500))


def doubling(x: int) -> float:
    return level(odd_part(x)) * 3.0 ** int(math.log2(x // odd_part(x)))


def digits(x: int) -> float:
    """The repeating block of 1/x in decimal."""
    while x % 2 == 0:
        x //= 2
    while x % 5 == 0:
        x //= 5
    n, r = 1, 10 % x
    while x > 1 and r != 1:
        n, r = n + 1, r * 10 % x
    return float(n)


class Known:
    """An experiment whose truth is a function of x, with a log-normal scatter."""

    def __init__(self, truth, repeats=1, spread=0.0, seed=0, stop_at=None):
        self.truth, self.repeats, self.spread = truth, repeats, spread
        self.rng, self.stop_at, self.asked = np.random.default_rng(seed), stop_at, []

    def offset(self):
        return 0

    def measure(self, labels, since):
        if self.stop_at is not None and len(self.asked) == self.stop_at:
            raise Pending("measure these by hand")
        self.asked.append(sorted(labels))
        rows = []
        for x in sorted(labels):
            y = self.truth(int(x))
            noise = np.exp(self.spread * self.rng.normal(size=self.repeats))
            rows.append(observe(x, [
                {"x": x, "seed": s, "y": None if y is None else y * noise[s]}
                for s in range(self.repeats)
            ]))  # fmt: skip
        return Measurement(rows, runs=self.repeats * len(rows))


def question(repeats=1, fit=FIT, pool=POOL, **extra) -> Question:
    return Question(
        id="tied", fit_at=fit, heldout_pool=pool, repeats=repeats,
        experiment={"kind": "function", "function": "none:run"}, **extra,
    )  # fmt: skip


def ask(truth, targets=(), ledger=None, repeats=1, spread=0.0, seed=0, **kw):
    ledger = ledger or Ledger(None)
    known = Known(truth, repeats, spread, seed)
    return ask_relations(question(repeats), known, ledger, targets=targets, **kw), ledger


def test_doubling_is_found_and_the_revealing_setting_is_named():
    out, ledger = ask(doubling, targets=(176, 148, 189), check=True)
    assert out.verdict == "relations hold"
    assert [(r.multiplier, r.slope) for r in out.relations] == [(2, 1.0)]
    assert out.relations[0].formula() == "y(2x) = 3 y(x)"
    a = {t["target"]: t for t in out.targets}
    # 176 = 16 x 11: settled by what is measured already (22 or 44), not by 96, 128 or 175
    assert a[176]["status"] == "settled" and odd_part(int(a[176]["by"])) == 11
    # 148 = 4 x 37: nothing measured at first has the odd part 37, so 37 or 74 must be
    assert a[148]["status"] == "measure" and a[148]["options"] == [37.0, 74.0]
    assert a[189]["status"] == "out of reach"  # odd, and itself the smallest of its class
    for t in (176, 148):
        assert a[t]["right"] and a[t]["predicted"] == pytest.approx(doubling(t))
    assert check_order(ledger, ".") == []


def test_predictions_are_recorded_before_the_run_that_tests_them():
    out, ledger = ask(doubling, targets=(148,), check=True)
    kinds = [(e["kind"], e["body"].get("round"), e["body"].get("role")) for e in ledger.entries]
    first = kinds.index(("run_started", 1, "heldout"))
    assert all(k[0] != "prediction" or i < first for i, k in enumerate(kinds) if k[1] == 1)
    assert kinds.index(("run_started", 2, "advised")) < kinds.index(("prediction", 3, None))
    assert kinds.index(("prediction", 3, None)) < kinds.index(("run_started", 3, "heldout"))
    asked = ledger.of("run_started")
    assert 148 not in {x for e in asked[:-1] for x in e["body"]["labels"]}
    assert out.verdict_hash == ledger.entries[-1]["hash"]


def test_nothing_is_claimed_where_every_setting_stands_alone():
    for seed in range(5):
        out, _ = ask(lambda x, seed=seed: level(1000 * (seed + 1) + x), targets=(176,))
        assert out.verdict == "none holds" and out.relations == []
        assert out.targets == [{"target": 176.0, "status": "out of reach", "by": None}]


def test_two_relations_together_and_a_good_guess_thrown_out():
    out, ledger = ask(digits, targets=(176, 143))
    assert [r.multiplier for r in out.relations] == [2, 5]
    # 3 is right at most settings, fitted and held out, and is still no relation: it fails
    # wherever 27 divides the setting, and 54 was not in a class already known to fail
    scanned = {r["multiplier"]: r for r in ledger.of("plan")[0]["body"]["scanned"]}
    assert scanned[3]["agreed"] == 7 and scanned[3]["exceptions"] == [27.0]
    tests = {t["multiplier"]: t for t in ledger.of("verdict")[-1]["body"]["tests"]}
    assert tests[3]["status"] == "rejected" and tests[3]["missed"] == [54.0]
    assert "a guess, no relation" in tests[3]["note"] and tests[3]["agreed"] >= 12
    assert tests[2]["may_fail"] < 0.21  # none of 13 or more missed
    a = {t["target"]: t for t in out.targets}
    assert a[176]["predicted"] == pytest.approx(2) and a[143]["status"] == "out of reach"


def test_a_class_with_an_exception_gets_no_advice():
    broken = lambda x: 7.0 if odd_part(x) == 1 else doubling(x)  # noqa: E731
    out, _ = ask(broken, targets=(128, 176))
    a = {t["target"]: t for t in out.targets}
    # seen to fail at 8 and 16 while fitting: 32 and 64 are of the same class, so they are neither
    # tested nor counted against it, and 128 gets no advice
    assert a[128]["status"] == "exception" and a[128]["failed_at"] == [8.0, 16.0]
    assert a[176]["status"] == "settled"
    assert "known to fail in the classes of 8, 16" in out.note
    # the same outcome out of line in a class the fit settings do not show: no relation
    hidden = lambda x: 7.0 if x in (52, 104) else doubling(x)  # noqa: E731
    out, ledger = ask(hidden, targets=(176,))
    assert out.verdict == "none holds" and out.targets[0]["status"] == "out of reach"
    assert ledger.of("verdict")[-1]["body"]["tests"][0]["missed"] == [52.0]


def test_a_target_whose_setting_gives_no_number_is_not_predicted():
    out, _ = ask(lambda x: None if x in (37, 74) else doubling(x), targets=(148,))
    assert out.targets[0]["status"] == "measure" and out.targets[0]["predicted"] is None


def test_a_stopped_question_carries_on_from_the_ledger():
    whole, _ = ask(doubling, targets=(148,), check=True)
    ledger = Ledger(None)
    known = Known(doubling, stop_at=1)
    first = ask_relations(question(), known, ledger, targets=(148,), check=True)
    assert first.verdict == AWAITING and first.note == "measure these by hand"
    before = len(ledger)
    again = ask_relations(question(), known, ledger, targets=(148,), check=True,
                          resume=ledger.questions()[0])  # fmt: skip
    assert again.verdict == AWAITING and len(ledger) == before  # nothing written twice
    known.stop_at = None
    done = ask_relations(question(), known, ledger, targets=(148,), check=True,
                         resume=ledger.questions()[0])  # fmt: skip
    assert (done.verdict, done.relations) == (whole.verdict, whole.relations)
    assert done.targets == whole.targets and len(ledger.questions()) == 1


def test_noise_is_allowed_for_and_too_much_of_it_is_said_to_be_too_much():
    wild = lambda x: 40.0 * math.exp(0.5 * math.log(doubling(x) / 40.0))  # noqa: E731
    fine, _ = ask(wild, targets=(148,), repeats=40, spread=0.35, seed=3)
    assert [r.multiplier for r in fine.relations] == [2]
    t = fine.targets[0]
    assert t["low"] < wild(148) < t["high"] and t["by"] == 74  # one step away, not two
    coarse, ledger = ask(wild, targets=(148,), repeats=3, spread=1.5, seed=3)
    assert coarse.relations == []
    assert any(x["status"] == "undecided" for x in ledger.of("verdict")[-1]["body"]["tests"])


def test_a_constant_is_no_relation():
    out, ledger = ask(lambda x: 4.0, targets=(176,))
    assert out.verdict == "inconclusive" and out.relations == []
    assert "a constant says as much" in ledger.of("verdict")[-1]["body"]["tests"][0]["note"]


def test_steps_on_the_linear_scale():
    """The steps from x down to 1, halving evens and taking 3x + 1 of odds: one more at 2x."""

    def steps(x):
        n = 0
        while x != 1:
            x, n = (x // 2 if x % 2 == 0 else 3 * x + 1), n + 1
        return float(n)

    out = ask_relations(question(space="linear"), Known(steps), Ledger(None), targets=(176,))
    assert [r.formula() for r in out.relations] == ["y(2x) = y(x) + 1"]
    assert out.targets[0]["predicted"] == pytest.approx(steps(176))


def test_a_free_slope_needs_more_than_two_values():
    exact = lambda a, b: (0, Reading(math.log(a)), Reading(math.log(b)))  # noqa: E731
    two = [exact(1, 6), exact(1, 6), exact(1, 6), exact(6, 42), exact(1, 6)]
    assert fit_relation(7, two, "log").slope == 1.0  # 6 y^1.09 would take in all five
    curve = [exact(a, 2 * a**1.5) for a in (1, 2, 3, 5, 9)]
    free = fit_relation(2, curve, "log")
    assert free.slope == pytest.approx(1.5) and free.agreed == 5


def test_which_settings_are_tied():
    assert exponents([2], Fraction(16)) == (4,)
    assert exponents([4], Fraction(2)) is None  # y(4x) known: 2x is another class
    assert exponents([4, 6], Fraction(9)) == (-1, 2)
    assert exponents([2, 5], Fraction(88, 55)) == (3, -1)
    assert exponents([2, 5], Fraction(3)) is None
    hold = lambda k: Relation(k, 1.0, math.log(k), "log", 5, 5)  # noqa: E731
    assert [r.multiplier for r in generators([hold(8), hold(2), hold(6), hold(4)])] == [2, 6]


def test_one_measurement_for_each_class_not_yet_measured():
    classes = Classes((Relation(2, 1.0, 0.0, "log", 5, 5),))
    # the settings of the missing-law study: the odd parts 1, 3 and 5 are covered, 11 is not
    measured = (8, 10, 12, 16, 20, 24, 32, 64, 128)
    assert classes.count([176], measured) == 1
    assert classes.count([176, 88, 352, 112, 96, 160], measured) == 2  # 11 and 7
    assert classes.count([96, 160, 256], measured) == 0
    values = {x: Reading(1.0) for x in measured}
    assert settle(classes, 176, values, (96, 100, 144))["status"] == "out of reach"
    assert settle(classes, 176, values, (96, 100, 88, 44))["by"] == 44


def test_a_maps_error_adds_up_over_its_steps():
    """The same wrong constant is used at every step: the spread of simulated chains is the
    standard error `carry` gives."""
    rng = np.random.default_rng(5)
    q, c, mid, se_level, se_slope, se = 1.1, 0.4, 3.0, 0.03, 0.02, 0.05
    told = Relation(2, q, c, "log", 9, 9, (), se_level**2, se_slope**2, mid)
    for t, steps in ((104, 3), (13 / 4, -2)):
        z = Classes((told,)).carry(13, Reading(3.4, se), t)
        draws = []
        for _ in range(4000):
            slope = q + se_slope * rng.normal()
            at_middle = q * mid + c + se_level * rng.normal()
            v = 3.4 + se * rng.normal()
            for _ in range(abs(steps)):
                if steps > 0:
                    v = at_middle + slope * (v - mid)
                else:
                    v = mid + (v - at_middle) / slope
            draws.append(v)
        assert z.value == pytest.approx(np.mean(draws), abs=0.02)
        assert z.se == pytest.approx(np.std(draws), rel=0.06)


def test_the_command(tmp_path, capsys):
    (tmp_path / "digits.py").write_text(
        "def run(x, seed):\n"
        "    r, seen, n = 1, {}, 0\n"
        "    while r not in seen:\n"
        "        seen[r], r, n = n, r * 10 % x, n + 1\n"
        "    return n - seen[r]\n"
    )
    (tmp_path / "q.toml").write_text(
        'id = "digits"\nx = "N"\ny = "digits that repeat"\n'
        f"fit_at = {list(range(3, 31))}\nheldout_pool = {list(range(31, 90))}\nrepeats = 1\n"
        '[experiment]\nkind = "function"\nfunction = "digits.py:run"\n'
    )
    command = ["relate", str(tmp_path / "q.toml"), "--targets", "176,143", "--check"]
    assert cli.main(command) == 0
    out = capsys.readouterr().out
    assert '"y(5x) = y(x)"' in out and '"relations hold"' in out
    report = next((tmp_path / "lab" / "reports").glob("*.md")).read_text()
    assert "| 176 | settled by 88, already measured | 2 | 2, as predicted |" in report
    assert "| 143 | nothing in the pool settles it | - | - |" in report
    assert cli.main(["verify", str(tmp_path / "lab"), "--rerun", "5"]) == 0
    size = len(Ledger(tmp_path / "lab" / "ledger.jsonl"))
    assert cli.main(command) == 0  # already answered: nothing is run or written again
    assert len(Ledger(tmp_path / "lab" / "ledger.jsonl")) == size
    capsys.readouterr()
    assert cli.main(["report", "--lab", str(tmp_path / "lab")]) == 0
