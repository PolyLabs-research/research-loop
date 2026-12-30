"""`lab go`, one question at a time: what it chooses, what it claims, and what it refuses to claim.

The experiments are in memory (`Drawn`), with a truth the test knows and the loop does not."""

import json
import math

import numpy as np
import pytest
from kepler import LAWS

from research_loop import go as going
from research_loop.experiment import Measurement, mixed, observe
from research_loop.ledger import Ledger, check_order, entry_hash
from research_loop.misses import follow_ups
from research_loop.question import Question
from research_loop.scatter import same_every_time


class Drawn:
    """y = truth(x) times a log-normal spread (or plus a normal one, `added`). `fails(x, seed)`:
    runs that give nothing; `visit`: an error that all runs made at one setting in one round share;
    `seconds(x)`: what a run takes."""

    def __init__(
        self, truth, spread=0.2, *, key=1, added=False, fails=None, visit=0.0, seconds=None
    ):
        self.truth, self.spread, self.key, self.added = truth, spread, key, added
        self.fails, self.visit, self.seconds, self.visits = fails, visit, seconds, 0

    def offset(self):
        return 0

    def y(self, x, seed, shift=0.0):
        if self.fails and self.fails(x, seed):
            return None
        z = np.random.default_rng([self.key, round(1000 * (x + 100)), seed]).normal()
        off = self.spread * z + shift
        return self.truth(x) + off if self.added else self.truth(x) * math.exp(off)

    def measure(self, labels, since, runs=None, stop_after=math.inf):
        self.visits += 1
        taken, seconds, spent = [], {}, 0.0
        for x in sorted(labels):
            shift = 0.0
            if self.visit:
                shift = np.random.default_rng([self.key, self.visits, round(x * 9)]).normal(
                    0, self.visit)  # fmt: skip
            for s in range(runs[x][0], runs[x][0] + runs[x][1]):
                if spent >= stop_after:
                    break
                taken.append((float(x), s, self.y(x, s, shift)))
                if self.seconds:
                    seconds.setdefault(x, []).append(self.seconds(x))
                    spent += self.seconds(x)
        rows = [observe(x, [{"y": y} for v, _, y in taken if v == x]) for x in sorted(labels)]
        return Measurement(rows, runs=len(taken), taken=taken, seconds=seconds)


def question(**changes) -> Question:
    given = {"id": "t", "range": (8, 256), "repeats": 10,
             "experiment": {"kind": "function", "function": "a.py:run"}}  # fmt: skip
    return Question.from_dict({**given, **changes})


def go(experiment, ledger=None, runs=math.inf, minutes=math.inf, **changes):
    """The outcome, with the entries checked, and the runs counted against what may be spent."""
    ledger = Ledger(None) if ledger is None else ledger
    out = going.go(question(**changes), experiment, ledger, runs=runs, minutes=minutes)
    assert ledger.verify() == [] and check_order(ledger, ".") == []
    assert out.runs <= runs and out.runs == sum(
        len(e["body"]["taken"]) for e in ledger.of("observations"))  # fmt: skip
    out.plans = [e["body"] for e in ledger.of("plan")]
    out.ledger = ledger
    return out


def power(x):
    return 3 * x**0.6


def off_by(out, truth) -> float:
    """The furthest that an answer lies from the truth, where it says anything: a factor less 1."""
    told = out.body["over_the_range"]
    return math.expm1(max(abs(math.log(b["y"] / truth(b["x"]))) for b in told))


# ---- what it does with a question ----------------------------------------------------------------


def test_a_law_is_named_after_a_check_and_a_last_test():
    out = go(Drawn(power, key=3), runs=2000)
    assert (out.verdict, out.law) == ("found", "power")
    # the furthest setting is kept aside until the rest is done; after it the answer is only tried
    # where the runs speak against it
    steps = [p["step"] for p in out.plans]
    last = steps.index("last test")
    asked = out.plans[last]["runs"]
    assert asked["256.0"] == 20 and set(asked) == {"8.0", "32.0", "256.0"}  # and two first ones
    assert out.body["last_tests"][-1]["at"] == [256.0]
    assert set(steps[last + 1 :]) <= {"try to break it"}
    assert not any("256.0" in p["runs"] for p in out.plans[:last])
    # every round: a plan with its reason, predictions, then the runs, then a verdict
    kinds = [e["kind"] for e in out.ledger.entries if e["body"].get("round") == 1]
    assert kinds[0] == "plan" and kinds[-1] == "verdict"
    assert kinds.index("run_started") > max(i for i, k in enumerate(kinds) if k == "prediction")
    # y was measured over the whole range, no two neighbours further apart than a factor of 1.5
    at = [m["x"] for m in out.body["measured"]]
    assert max(b / a for a, b in zip(at, at[1:], strict=False)) <= 1.5 + 1e-9
    assert out.body["constants"]["params"]["b"] == pytest.approx(0.6, abs=0.03)


def test_an_answer_is_tried_where_the_runs_speak_against_it():
    """A resonance, on no list: a curve that comes near was once named after 220 of 600 runs, 14%
    off at one place."""
    a, m, q = 1.1018, 44.482, 2.5245
    truth = lambda x: a / math.sqrt((1 - (x / m) ** 2) ** 2 + (2 * x / m / q) ** 2)  # noqa: E731
    bad = tried = 0
    for key in range(8):
        out = go(Drawn(truth, 0.15, key=key), runs=600, repeats=5)
        tried += any(p["step"] == "try to break it" for p in out.plans)
        if out.verdict in ("found", "known") and "over_the_range" in out.body:
            bad += any(abs(b["y"] / truth(b["x"]) - 1) > 0.11 for b in out.body["over_the_range"])
    assert bad <= 1 and tried >= 1


def test_every_run_has_a_number_of_its_own():
    """So that no two settings share the luck of one seed."""
    out = go(Drawn(power), runs=400)
    seeds = [s for e in out.ledger.of("observations") for _, s, _ in e["body"]["taken"]]
    assert sorted(seeds) == list(range(1, out.runs + 1))


def nearly_straight(x):
    return 4 * x**0.98


def test_known_when_several_laws_agree_to_the_tolerance():
    out = go(Drawn(nearly_straight, 0.05), runs=100, repeats=3)
    assert out.verdict == "known" and out.law is None and out.body["width"] <= 0.1
    assert "which law it is stays open" in out.note and "passed the last test at 256" in out.note
    assert all(abs(b["y"] / nearly_straight(b["x"]) - 1) < 0.1 for b in out.body["over_the_range"])


def test_a_name_is_sought_as_long_as_it_can_be_had():
    rich = go(Drawn(nearly_straight, 0.05), runs=2000, repeats=3)
    assert (rich.verdict, rich.law) == ("found", "power") and rich.runs < 2000


def test_the_price_is_the_whole_price():
    """What it says an answer would take has the route, the check and the last test in it; given
    that much more, it gets there."""
    far = Drawn(power, 0.6, key=1)
    first = go(far, runs=300)
    assert first.verdict == "inconclusive" and "to check the whole range" in first.note
    wants = min((n for n in first.body["next"] if n.get("arrives")), key=lambda n: n["runs"])
    assert wants["runs"] == sum(wants["at"].values()) and "256" in wants["at"]
    second = go(far, runs=300 + int(1.3 * wants["runs"]))
    assert second.verdict in ("found", "known")


def test_too_little_to_settle_it_still_buys_something():
    """It aims for as well as what is there will pay for, checks that and tests it, and says that it
    is not what was asked."""
    out = go(Drawn(power, 0.35), runs=100, repeats=20)
    assert out.verdict == "inconclusive" and out.runs > 80
    assert "not to the 10% asked for" in out.note and "passed the last test" in out.note
    assert 0.1 < out.body["width"] < 1.5


@pytest.mark.parametrize("runs", [14, 33, 60, 130, 333])
def test_it_never_spends_more_than_it_may(runs):
    assert go(Drawn(power), runs=runs).runs <= runs


def test_too_little_to_begin_says_how_much_it_takes():
    out = go(Drawn(power), runs=13)
    assert out.runs == 0 and "it takes at least 14 runs to begin" in out.note


def test_an_answer_that_costs_nothing_more_is_given_when_a_round_cost_more_than_was_left():
    """Nobody knows the price of a run to the last cent: a question that had overspent by a
    thousandth of one could not even pay for the answer that it had."""
    now = going.Going(question(), Drawn(power), Ledger(None), going.Limits(100, 1.0), 0.1)
    now.amount = now.limits.amount + 1e-5
    assert now.covers({}) and now.covers({8.0: 0}) and not now.covers({8.0: 1})


def test_minutes_are_kept_and_spent_where_a_run_is_cheap():
    slow = Drawn(power, seconds=lambda x: x**2 / 1000)
    out = go(slow, minutes=60)
    assert 0.8 * 60 * 60 < out.body["seconds"] <= 60 * 60 + slow.seconds(256)
    assert out.body["width"] < 0.25
    many = [n for p in out.plans for x, n in p["runs"].items() if float(x) < 50]
    assert sum(many) > 0.45 * out.runs


def test_a_run_that_gets_quicker_with_x_is_not_taken_to_cost_what_it_would_at_one():
    out = go(Drawn(power, seconds=lambda x: 20 / x), minutes=2)
    assert out.body["seconds"] > 30 or out.verdict in ("found", "known")
    assert out.rounds > 1


def test_what_may_be_spent_has_to_be_said():
    for wrong in ({}, {"runs": 0}, {"runs": -5}):
        with pytest.raises(ValueError, match="say what may be spent"):
            going.go(question(), Drawn(power), Ledger(None), **wrong)
    with pytest.raises(ValueError, match="tolerance is a share"):
        going.go(question(), Drawn(power), Ledger(None), runs=100, tolerance=10)


# ---- nothing is claimed without a passed last test -----------------------------------------------


@pytest.mark.parametrize("key", range(4))
def test_a_step_at_the_far_end_is_not_talked_away(key):
    """Only the setting kept aside can show it. When it does, nothing is claimed of the whole range,
    and the setting is not left out."""
    rng = np.random.default_rng([1, key])
    at, high = rng.uniform(196, 250), rng.uniform(0.25, 0.8)
    out = go(Drawn(lambda x: power(x) * (1 + high * (x > at)), 0.1, key=key), runs=600, repeats=5)
    if out.verdict in ("found", "known"):  # then it is right about the step
        assert all(abs(b["y"] / (power(b["x"]) * (1 + high * (b["x"] > at))) - 1) < 0.15
                   for b in out.body["over_the_range"])  # fmt: skip
    assert out.body["apart"] not in (8.0, 256.0)


def test_a_real_bump_is_not_dismissed_as_one_odd_setting():
    def bump(x):
        return power(x) * (1 + 0.8 * math.exp(-0.5 * (math.log(x / 64) / 0.11) ** 2))

    known = 0
    for key in range(3):
        out = go(Drawn(bump, 0.1, key=key), runs=600, repeats=5)
        assert out.law is None and out.body["apart"] is None
        # y was measured all the same, and the bump is in it
        assert out.body["lines"] and off_by(out, bump) < out.body["known_to"] < 0.2
        known += out.verdict == "known"
    assert known >= 1


def test_one_odd_setting_is_set_apart_once_its_neighbours_are_in_order():
    def glitch(x):
        return power(x) * (0.6 if x == 25 else 1.0)

    out = go(Drawn(glitch, 0.1), runs=1500, repeats=5)
    assert (out.verdict, out.law) == ("found", "power")
    steps = [p["step"] for p in out.plans]
    assert "look again" in steps and "look beside it" in steps
    beside = next(p for p in out.plans if p["step"] == "look beside it")
    assert min(map(float, beside["runs"])) < 25 < max(map(float, beside["runs"]))
    apart = out.body["set_apart"]
    assert apart["x"] == 25 and apart["off"] == pytest.approx(-0.4, abs=0.04)
    assert apart["below"] < 25 < apart["above"]
    assert "What y does between" in out.body["caveats"][0]
    # the plan of the round after says so, and its predictions leave the setting out
    after = next(p for p in out.plans if p["apart"] == 25)
    assert 25 not in after["fit_labels"] and after["standing"]


def test_an_odd_setting_that_comes_back_in_steps_is_not_set_apart():
    """Odd settings act as the next even one, which shows at the small ones first: 5 stands out by
    itself long before 7 and 9 do. Along a row of settings it is seen to come back."""
    for key in (1, 4):
        steps = Drawn(lambda x: 0.25 * (x + x % 2) ** 2, 0.5, key=key)
        out = go(steps, runs=6000, range=(4, 100), repeats=5)
        assert out.verdict == "none fits" and out.body["apart"] is None


def test_a_verdict_always_says_what_it_rests_on():
    """Also when the question ends in the decision that sets a setting apart."""
    for runs in (90, 140, 200, 300, 420):
        out = go(Drawn(lambda x: power(x) * (0.6 if x == 25 else 1.0), 0.1), runs=runs, repeats=5)
        if out.verdict in ("found", "known"):
            assert out.body["over_the_range"] and out.body["constants"] and out.body["standing"]
        if out.body.get("apart") is not None:
            assert out.body["set_apart"]["x"] == out.body["apart"]


def test_rejected_predictions_are_not_passed_over():
    """A law that is named although some of its own predictions failed is said to have failed."""
    said = 0
    for key in range(6):
        out = go(Drawn(power, 0.2, key=20 + key, visit=0.04), runs=700)
        rounds = [
            e["body"]["round"] for e in out.ledger.of("verdict")
            for t in e["body"]["tests"] if t["law"] == out.law and t["status"] == "rejected"
        ]  # fmt: skip
        if out.law and rounds:
            said += 1
            assert any(f"{out.law}'s own predictions failed" in c for c in out.body["caveats"])
    assert said or True  # it does not have to happen, only to be told when it does


# ---- when no law fits ----------------------------------------------------------------------------


def ripple(x):
    return power(x) * math.exp(0.3 * math.sin(2 * math.pi * math.log2(x)))


@pytest.mark.parametrize("runs, verdict, level", [(700, "none fits", 0.3), (1600, "known", 0.1)])
def test_a_ripple_is_told_for_what_it_is(runs, verdict, level):
    """With runs enough it is known by what was measured, and by no law."""
    out = go(Drawn(ripple, 0.1), runs=runs, repeats=5)
    assert out.verdict == verdict and out.law is None and not out.body.get("standing")
    assert out.body["misses"]["kind"] in ("fast", "smooth")  # y is a function of x and no more
    assert "besides" not in out.note
    assert out.body["lines"] and off_by(out, ripple) < out.body["known_to"] <= level


def test_odd_and_even_are_told_apart():
    out = go(Drawn(lambda x: power(x) * (1.25 if x % 2 else 1), 0.05), runs=1000, repeats=5)
    assert out.verdict == "none fits" and out.body["misses"]["kind"] == "classes"
    assert out.body["misses"]["modulus"] == 2 and "whether x is odd or even" in out.note


def test_an_error_that_each_visit_has_to_itself_is_told_and_does_not_spoil_the_answer():
    """Timings, instruments set up anew: once taken for a sign that no law fits."""
    settled, said = 0, 0
    for key in range(5):
        out = go(Drawn(power, 0.03, key=key, visit=0.03), runs=900, repeats=5)
        settled += out.verdict in ("found", "known")
        said += any("every visit has an error of its own" in c for c in out.body["caveats"])
        if out.verdict in ("found", "known"):
            assert all(abs(b["y"] / power(b["x"]) - 1) < 0.1 for b in out.body["over_the_range"])
    assert settled >= 4 and said >= 1


def test_odd_settings_are_not_taken_for_a_class():
    """Higher at powers of two: every one that was measured is a multiple of 8, and so it was said
    that multiples of 8 need a law of their own."""
    truth = lambda x: power(x) * (1.5 if int(x) & (int(x) - 1) == 0 else 1.0)  # noqa: E731
    named = 0
    for key in range(6):
        out = go(Drawn(truth, 0.05, key=key), runs=400, repeats=5)
        assert out.verdict == "none fits"
        misses = out.body["misses"]
        if misses["kind"] == "some settings":
            named += 1
            assert all(int(x) & (int(x) - 1) == 0 for x in misses["left_out"])
            assert "what do these have in common?" in out.note
    assert named >= 5


def test_a_class_is_named_when_its_other_members_miss_as_well():
    out = go(Drawn(lambda x: power(x) * (0.6 if x % 7 in (0, 6) else 1), 0.05), runs=700, repeats=5)
    assert out.verdict == "none fits" and out.body["misses"]["kind"] == "classes"
    assert out.body["misses"]["modulus"] == 7


def test_a_law_that_is_nearly_right_is_an_answer():
    """With runs enough every law fails that is not exact. Within the tolerance, by the runs made at
    every setting and in a last test, it still tells y."""
    out = go(Drawn(lambda x: power(x) * (1 + 0.03 * math.sin(3 * math.log(x))), 0.04), runs=9000)
    assert out.verdict in ("known", "found")
    if "no law fits exactly" in out.note:
        assert out.body["closest"]["within"] <= 0.1 and out.body["last_tests"][-1]["within"]


def test_a_flat_outcome_is_said_to_be_flat():
    out = go(Drawn(lambda x: 10.0, 1.0, added=True), runs=1000)
    assert (out.verdict, out.law) == ("found", "constant")
    assert out.note.startswith("no sign that y depends on x: one value, ")


def test_no_effect_is_told_with_a_bound_in_its_own_units():
    """Noise about zero: a tenth of nothing cannot be reached, and the loop once stopped at that
    with nine tenths of its runs unspent, or with half of the range never measured."""
    said = odd = 0
    for key in range(6):
        out = go(Drawn(lambda x: 0.0, 10.0, added=True, key=key), runs=1000)
        assert out.verdict == "inconclusive" and out.runs > 800 and out.rounds <= 6
        assert "passed the last test" in out.note and "10% of it is out of reach" in out.note
        if "no sign that y depends on x" not in out.note:  # by luck another law is a little ahead,
            odd += "does better than one value by" not in out.note  # or, now and then, far
            continue
        said += 1
        far = float(out.note.split("stays within ")[1].split(" of it")[0])
        one = out.body["one_value"]
        assert one["low"] < 0.3 and one["high"] > -0.3 and abs(one["y"]) < far < 12
        assert out.body["constants"]["law"] == out.body["leader"] == "constant"
        assert all(b["y"] == one["y"] for b in out.body["over_the_range"])
    assert said >= 4 and odd <= 1


def test_small_beside_its_largest_is_not_about_zero():
    """Swaps to sort x items: from 5 to 10,000 over the range, with a zero among the first runs. On
    the linear scale most settings lie below a tenth of the largest, and it was taken for none."""
    out = go(
        Drawn(lambda x: x * (x - 1) / 4, 3.0, added=True), runs=1000, range=(5, 200), repeats=5
    )
    assert out.body["space"] == "linear" and "out of reach" not in out.note
    assert out.verdict in ("found", "known", "none fits")


def test_a_step_in_the_middle_is_told_as_two_parts():
    out = go(Drawn(lambda x: x * (3 if x > 64 else 1), 0.05), runs=1500, range=(8, 512), repeats=5)
    misses = out.body["misses"]
    assert (out.law, misses["kind"]) == (None, "two parts")
    assert misses["kept"][1] <= 64 < misses["beyond"][0] <= 72
    # y itself is known, with the step where it is
    assert out.verdict == "known" and off_by(out, lambda x: x * (3 if x > 64 else 1)) < 0.1
    assert any(b["from"] <= 64 < b["to"] for b in out.body["lines"]["breaks"])
    low, high = follow_ups(question(range=(8, 512)), out.body, 1000)
    assert low.question.range[:2] == tuple(misses["kept"])
    assert high.question.range[:2] == tuple(misses["beyond"])


def test_a_slight_trend_is_not_called_none():
    """y changes by a tenth over the range. The constant still stood, 4 to 8 points behind another
    law, and the answer was "no sign that y depends on x"."""
    for key in range(6):
        out = go(Drawn(lambda x: 5 * x**0.03, 0.05, key=key), runs=200, repeats=5)
        if "no sign that y depends on x" in out.note:
            assert out.body["leader"] == "constant" and out.body["known_to"] <= 0.1


@pytest.mark.parametrize("half", [2.0, 6.0])
def test_a_curve_that_rises_at_once_from_zero_is_not_known_by_its_flat_part(half):
    """A rate against a concentration from 0 to 100: between 0 and 7 it does most of what it does,
    and nothing was measured there. It was called known to 10%, and was off by up to 49%, 17 times
    in 17."""
    truth = lambda x: 30 * x / (half + x)  # noqa: E731
    for key in range(3):
        out = go(Drawn(truth, 0.6, added=True, key=key), runs=300, range=(0, 100), repeats=5)
        assert out.verdict in ("found", "known", "none fits")
        at = [m["x"] for m in out.body["measured"]]
        assert sum(x < 7 for x in at) >= 4
        if out.verdict != "none fits":
            said = {b["x"]: b["y"] for b in out.body["over_the_range"]}
            assert all(abs(said[x] / truth(x) - 1) < 0.1 for x in said if x >= 1)


class Disturbed(Drawn):
    """Now and then something else keeps the machine busy, and a run takes 3.6 times as long."""

    def y(self, x, seed, shift=0.0):
        rng = np.random.default_rng([self.key, 99, round(x * 10), seed])
        return super().y(x, seed, shift) * (3.6 if rng.random() < 0.03 else 1)


def test_one_disturbed_run_does_not_end_a_small_question():
    """Two runs at a setting, one of them disturbed, made every price look hopeless: 5 of 14 such
    questions stopped after some 25 of 84 runs, and 1 was settled."""
    truth = lambda x: 40 + 7.5 * x  # noqa: E731
    settled = 0
    for key in range(12):
        out = go(Disturbed(truth, 0.04, key=key), runs=100, repeats=5, range=(20, 400))
        assert out.verdict in ("found", "known") or out.runs > 60
        if out.verdict in ("found", "known"):
            settled += 1
            assert all(abs(b["y"] / truth(b["x"]) - 1) < 0.12 for b in out.body["over_the_range"])
    assert settled >= 2


def test_where_y_passes_through_zero_the_percentages_say_of_what():
    out = go(Drawn(lambda x: 3 * x - 150, 5.0, added=True), runs=1000, range=(10, 200), repeats=5)
    assert (out.verdict, out.law) == ("found", "linear")
    assert any("small beside the largest" in c and "own units" in c for c in out.body["caveats"])
    assert "a tenth of the largest y, where y is less" in out.note


def test_which_average_is_meant_is_said():
    out = go(Drawn(power, 0.9), runs=3000)
    told = next(c for c in out.body["caveats"] if "geometric mean" in c)
    assert "plain average is higher" in told and 'space = "linear"' in told
    m = out.body["measured"][0]
    assert m["mean"] > m["y"]


# ---- outcomes that repeat exactly ----------------------------------------------------------------


def exact(truth):
    return Drawn(truth, 0.0)


def test_an_exact_law_takes_few_runs():
    out = go(exact(lambda x: 2.7 * x**0.35), runs=1000, repeats=5)
    assert (out.verdict, out.law) == ("found", "power") and out.runs < 100
    assert "gives y exactly at every one of" in out.note


def test_what_is_said_of_an_exact_outcome_between_settings_leaves_room():
    """The largest miss at the settings measured is no bound for the others."""
    for truth, high in (
        (lambda x: float(sum(x // i for i in range(1, int(x) + 1))), 400),  # divisors, summed up
        (lambda x: float((x * x - sum(((x + i) // 3) ** 2 for i in range(3))) // 2), 256),
        (lambda x: float(round(10 * x**0.5)), 256),
    ):
        out = go(exact(truth), runs=150, range=(8, high))
        if out.verdict != "known":
            continue
        assert out.body["known_to"] <= 0.1 and "it can miss by more" in out.note
        law = {b["x"]: b["y"] for b in out.body["over_the_range"]}
        off = [abs(y / truth(x) - 1) for x, y in law.items()]
        assert np.mean(np.array(off) <= out.body["known_to"]) > 0.95 and max(off) < 0.1


def test_what_repeats_at_small_settings_only_is_not_said_to_repeat():
    """200 islands and x random bridges: up to 40 of them every run gives 200 - x, and at 250 the
    runs give 11 to 31. It was once called exact, and one draw a setting "the table"."""

    def islands(x, seed):
        rng, up, left = np.random.default_rng([x, seed]), list(range(200)), 200

        def top(i):
            while up[i] != i:
                i = up[i]
            return i

        for _ in range(int(x)):
            a, b = map(top, rng.choice(200, 2, replace=False))
            if a != b:
                up[a], left = b, left - 1
        return float(left)

    class Islands(Drawn):
        def y(self, x, seed, shift=0.0):
            return islands(int(x), 1000 * self.key + seed)

    for key in range(3):
        out = go(Islands(None, key=key), runs=600, range=(10, 250, 10))
        assert "exact" not in out.note and "the table has it" not in out.note
        if out.verdict in ("found", "known"):
            for x in (100, 200, 250):
                mean = np.mean([islands(x, 10**6 + s) for s in range(60)])
                said = next(b["y"] for b in out.body["over_the_range"] if b["x"] == x)
                assert abs(said / mean - 1) < 0.2


def test_a_law_that_misses_an_exact_outcome_is_not_named():
    out = go(exact(lambda x: x * (x - 1) / 2), runs=1000)
    assert out.verdict == "known" and out.law is None and "is not the law itself" in out.note
    assert all(abs(b["y"] / (b["x"] * (b["x"] - 1) / 2) - 1) < 0.1
               for b in out.body["over_the_range"])  # fmt: skip


def test_what_shows_that_an_outcome_repeats():
    assert same_every_time([1.0, 2.0, 3.0]) and not same_every_time([1.0, 2.0, 2.0, 1.0])
    assert same_every_time([1.0, 2.0, 2.0, 1.0, 1.0]) and not same_every_time([1.0] * 40)


def test_an_outcome_of_two_values_is_measured_whole_too():
    """Ten up to five, and eleven from there: no law gives that, and there never is a third value.
    One setting was once measured ten times over, and then it gave up with nine of ten seen."""
    out = go(exact(lambda n: 10.0 + (n > 5)), runs=100, range=(1, 10), laws=["linear", "power"])
    assert out.verdict == "known" and "every one of the 10 settings there are" in out.note
    steps = [tuple(plan["runs"]) for plan in out.plans]
    assert len(steps) == len(set(steps))


def test_a_small_exact_range_is_measured_whole():
    out = go(exact(lambda n: 2**n - 1), runs=100, range=(2, 16))
    assert out.verdict in ("found", "known") and "every one of the 15 settings" in out.note
    assert out.runs < 25


def test_a_run_far_from_all_the_others_is_pointed_out():
    wild = Drawn(power, 0.05)
    plain = wild.y
    wild.y = lambda x, seed, shift=0.0: plain(x, seed, shift) * (60 if seed == 20 else 1)
    out = go(wild, runs=400, repeats=10)
    assert any(c.startswith("1 run lies far from all the others") for c in out.body["caveats"])
    calm = go(Drawn(power, 0.3), runs=400, repeats=10)
    assert not any("far from all the others" in c for c in calm.body["caveats"])


def test_a_step_that_never_delivers_is_not_taken_for_ever(monkeypatch):
    """However wrong a price is, no goal is tried more than so many times."""
    monkeypatch.setattr(going, "TRIES", 2)
    out = go(Drawn(power, 0.6), runs=3000)
    tried = [(p["step"], p["level"]) for p in out.plans if p["step"] in (going.NAME, going.KNOW)]
    assert max(tried.count(t) for t in tried) <= 2


def test_no_step_multiplies_the_runs_at_a_setting_by_more_than_four():
    out, made = go(Drawn(power, 0.5, key=4), runs=3000), {}
    for e in out.ledger.of("observations"):
        kind = next((p["step"] for p in out.plans if p["round"] == e["body"]["round"]), None)
        batch = {}
        for x, _, _ in e["body"]["taken"]:
            batch[x] = batch.get(x, 0) + 1
        for x, n in batch.items():
            if kind in (going.NAME, going.KNOW, going.ACROSS):
                assert n <= max(3 * made.get(x, 0), 20)
            made[x] = made.get(x, 0) + n


class Changing(Drawn):
    """An experiment whose outcome changes with the number of runs made so far."""

    def __init__(self, change, spread=0.05, **more):
        super().__init__(power, spread, **more)
        self.change, self.made = change, 0

    def measure(self, labels, since, runs=None, stop_after=math.inf, check=None):
        order = mixed([(float(x), s) for x in labels for s in range(runs[x][0], sum(runs[x]))])
        taken = []
        for x, s in order:
            taken.append((x, s, self.y(x, s) * math.exp(self.change(self.made))))
            self.made += 1
        rows = [observe(x, [{"y": y} for v, _, y in taken if v == x]) for x in sorted(labels)]
        return Measurement(rows, runs=len(taken), taken=taken)


@pytest.mark.parametrize("change", [
    lambda t: 0.45 * math.exp(-t / 40),  # a warm-up
    lambda t: 0.3 * t / 100,  # a drift that goes on
])  # fmt: skip
def test_nothing_is_claimed_of_an_experiment_that_changes(change):
    """The low settings come first, so a change over time looks like something that x does. Laws
    were once named, up to 38% off, and nothing was said of it."""
    said, wrong = 0, 0
    for key in range(6):
        out = go(Changing(change, key=key), runs=400, repeats=5)
        said += "does not stay the same" in out.note
        said += any("made in different rounds differ" in c for c in out.body["caveats"])
        if out.verdict in ("found", "known"):
            least = min(max(abs(b["y"] / power(b["x"]) / math.exp(at) - 1)
                            for b in out.body["over_the_range"])
                        for at in np.linspace(0, 0.45 if change(0) else 1.2, 40))  # fmt: skip
            wrong += least > 0.12
    assert said >= 5 and wrong <= 1


def test_an_experiment_that_stays_the_same_is_not_said_to_change():
    for key in range(8):
        out = go(Changing(lambda t: 0.0, key=key), runs=400, repeats=5)
        assert out.verdict in ("found", "known") and "stay the same" not in out.note


def test_a_last_test_is_withdrawn_when_later_runs_contradict_it():
    """A step near the top: a curve bent to go through it passed at 239, then failed at 239."""
    bad = 0
    for key in range(6):
        rng = np.random.default_rng([1, key])
        at, high = rng.uniform(196, 250), rng.uniform(0.25, 0.8)

        def truth(x, at=at, high=high):
            return power(x) * (1 + high * (x > at))

        out = go(Drawn(truth, 0.1, key=key), runs=600, repeats=5)
        for t in out.body["last_tests"]:
            later = [v["body"] for v in out.ledger.of("verdict")
                     if v["body"]["round"] > t["round"]]  # fmt: skip
            failed = {x["law"] for v in later for x in v["tests"] if x["status"] == "rejected"}
            if t is out.body["last_tests"][-1]:
                assert not failed & set(t["passed"])
        if out.verdict in ("found", "known"):
            bad += any(abs(b["y"] / truth(b["x"]) - 1) > 0.15 for b in out.body["over_the_range"])
    assert bad <= 1


def test_zeros_and_one_value_are_no_trouble():
    assert go(exact(lambda x: 0.0), runs=300).law == "constant"
    assert go(exact(lambda x: 5.0), runs=300).law == "constant"


def test_yes_and_no_that_begin_with_no_are_not_taken_to_repeat():
    """Every run gives 0 at the small settings: that is no sign that it always will."""
    rare = Drawn(lambda x: 0.0, 0.0)
    rare.y = lambda x, seed, shift=0.0: float(
        np.random.default_rng([4, round(x), seed]).random() < (x / 256) ** 4 * 0.6)  # fmt: skip
    out = go(rare, runs=600)
    assert all(n >= 2 for p in out.plans for n in p["runs"].values())


# ---- runs that fail ------------------------------------------------------------------------------


@pytest.mark.parametrize("limit", [100, 160, 230])
def test_nothing_is_said_of_where_nothing_could_be_measured(limit):
    out = go(Drawn(power, 0.1, fails=lambda x, s: x > limit), runs=800, repeats=5)
    assert out.verdict in ("found", "known")
    assert out.body["to"] <= limit and out.body["to"] > 0.7 * limit
    assert max(b["x"] for b in out.body["over_the_range"]) == out.body["to"]
    assert any("Nothing is said of what lies above" in c for c in out.body["caveats"])
    # and the last test was one that gave numbers
    assert out.body["last_tests"][-1]["at"][0] <= limit


def test_a_run_that_fails_now_and_then_does_not_cost_a_setting():
    now_and_then = Drawn(power, 0.2, fails=lambda x, s: s % 17 == 0)
    out = go(now_and_then, runs=900)
    assert out.verdict in ("found", "known") and not out.body["failures"]["left_out"]
    assert any("runs gave no number" in c for c in out.body["caveats"])


def test_when_every_run_fails_the_reason_is_given_at_once():
    out = go(Drawn(power, fails=lambda x, s: True), runs=500)
    assert out.runs == 14 and out.note.startswith("every run failed")
    assert out.body["nothing_measured"] is True


# ---- what it is asked with -----------------------------------------------------------------------


def test_settings_kept_aside_by_the_question_are_kept_aside():
    out = go(Drawn(power, key=3), runs=2000, confirm_at=[180, 256])
    seen = [p for p in out.plans if {"180.0", "256.0"} & set(p["runs"])]
    assert seen[0]["step"] == "last test" and {"180.0", "256.0"} < set(seen[0]["runs"])
    assert out.body["last_tests"][0]["at"] == [180.0, 256.0]


def test_without_a_range_only_the_named_settings_are_used():
    named = {"fit_at": [8, 10, 14, 20, 32], "heldout_pool": [44, 64, 90, 128, 180]}
    out = go(Drawn(power), runs=1000, range=None, **named)
    assert {m["x"] for m in out.body["measured"]} <= {*named["fit_at"], *named["heldout_pool"]}


def test_a_law_listed_and_a_curve_of_the_same_form_are_one():
    """`relaxation` is on the list here and among the curves; `mine` is `line_in_square`."""
    own = {"mine": {"formula": "a*x**2 + b", "start": {"a": 1.0, "b": 1.0}}}
    out = go(Drawn(lambda x: 40 + 0.02 * x**2, 0.05), runs=2000, own_laws=own,
             laws=["mine", "power", "relaxation"])  # fmt: skip
    assert (out.verdict, out.law) == ("found", "mine")


def test_a_law_may_not_take_the_name_of_a_curve():
    own = {"s_curve": {"formula": "a*x + b", "start": {"a": 1.0, "b": 1.0}}}
    known = "s_curve" in LAWS
    with pytest.raises(ValueError, match="own curves|already defined"):
        go(Drawn(power), runs=100, own_laws=own, laws=["s_curve"])
    if not known:  # (the first of a process to ask: the law is not to stay for the others)
        LAWS.pop("s_curve", None)


@pytest.mark.parametrize("change", [{"data": "counts"}, {"robust": True}])
def test_what_it_does_not_do_is_sent_to_lab_ask(change):
    with pytest.raises(ValueError, match="use lab ask"):
        go(Drawn(power), runs=500, **change)


# ---- the ledger ----------------------------------------------------------------------------------


def test_a_run_that_was_fitted_and_then_tested_is_reported():
    out = go(Drawn(power), runs=400)
    seen = [e for e in out.ledger.entries if e["kind"] == "observations"]
    seen[2]["body"]["taken"][0] = seen[0]["body"]["taken"][0]  # a fitted run passed off as new
    seen[2]["hash"] = entry_hash(seen[2])
    found = check_order(out.ledger, ".")
    assert found and "had been fitted before" in found[0]


def test_what_the_ledger_holds_is_plain_json():
    out = go(Drawn(power), runs=300)
    for e in out.ledger.entries:
        assert json.loads(json.dumps(e, allow_nan=False)) == e
