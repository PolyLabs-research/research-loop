"""What is said of y when no law fits: straight lines from one measured setting to the next. The
settings have to give y by their own runs, y may bend between them no more than it is seen to around
them, a jump is looked into, and what cannot be told is left open."""

import copy
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
from test_go import Drawn, go, off_by

from research_loop import course, joined, trial
from research_loop import go as going
from research_loop.answer import in_short
from research_loop.curves import JOINED, TAKEN
from research_loop.experiment import observe
from research_loop.findings import Said, beside
from research_loop.joined import Joined, judge
from research_loop.ledger import Ledger
from research_loop.menu import half_way, menu_for
from research_loop.misses import how_they_miss
from research_loop.picture import Picture
from research_loop.plot import chart
from research_loop.question import Question

SPAN = (8, 256)
XS = (8, 11, 16, 23, 32, 46, 64, 91, 128, 181, 256)  # a check's step apart
DENSE = (8, 9, 10, 12, 14, 16, 19, 23, 28, 32, 39, 46, 55, 64, 76, 91, 108, 128, 152, 181, 215, 256)
# and settings right beside some of them, chosen for where these lie, as the loop asks for them
BESIDE = {12: 13, 16: 17, 23: 24, 39: 40, 55: 56, 91: 92, 128: 129, 215: 216}
ASKED = sorted({*DENSE, *BESIDE.values()})


def power(x):
    return 3 * x**0.6


def wave(x):
    """Twice up and down about a power of x: on no list."""
    return power(x) * math.exp(0.35 * math.sin(3.6 * math.log(x)))


def rough(truth, size, key=0):
    """The same with something of its own at each setting (`size`: a standard deviation), which no
    number of runs takes away and no other setting tells."""
    own = size * np.random.default_rng([11, key]).normal(size=600)
    return lambda x: truth(x) * math.exp(own[round(x)])


def question(span=SPAN, **changes) -> Question:
    given = {"id": "t", "range": span, "experiment": {"kind": "function", "function": "a.py:run"}}
    return Question.from_dict({**given, **changes})


def lines(truth, xs=XS, n=60, spread=0.1, level=0.1, key=0, added=False, some=None, sure=False,
          asked=False, pairs=(), **changes):  # fmt: skip
    """The lines through `n` runs (or `some[x]`) at each of the settings. `sure`: the runs at each
    centre on the truth, with no luck in it. `asked`: whether settings right beside one another
    were compared, or cannot be; `pairs`: those that were measured for it."""
    q, rng, rows = question(**changes), np.random.default_rng([5, key]), []
    for x in xs:
        z = rng.normal(size=(some or {}).get(x, n))
        z = (z - z.mean()) / z.std(ddof=1) if sure else z
        rows.append(observe(x, [
            {"y": truth(x) + spread * v if added else truth(x) * math.exp(spread * v)} for v in z
        ]))  # fmt: skip
    space = "log" if all(o.log_mean is not None for o in rows) else "linear"
    picture = Picture(q, ("power",), rows, space, menu_for(q), 0.1, repeats=spread == 0)
    return Joined(picture, level, asked=asked, pairs=pairs)


# ---- the lines -----------------------------------------------------------------------------------


def test_they_go_through_what_was_measured():
    told = lines(power)
    assert told.knots == list(map(float, XS)) and told.powers and told.width <= 0.1
    seen = [math.exp(v) for v in told.picture.seen]
    assert np.allclose(np.exp(told.says(XS)), seen)
    # half-way between two settings, on log-log paper: the geometric mean of both
    x = math.sqrt(64 * 91)
    assert math.exp(told.says([x])[0]) == pytest.approx(math.sqrt(seen[6] * seen[7]))
    # nothing is said outside of them
    assert np.isnan(told.says([7.0, 300.0])).all() and not told.claims(300.0)
    assert np.isinf(told.far([7.0, 300.0])).all()
    # and what is said holds: y lies within the band everywhere
    at = list(range(8, 257))
    _, low, high = told.band(at)
    assert all(a <= power(x) <= b for x, a, b in zip(at, low, high, strict=True))
    # one straight stretch, since y goes as one power of x
    assert told.pieces() == [(0, len(XS) - 1)] and told.breaks() == []


def test_a_setting_counts_by_its_own_runs_alone():
    """Whatever its neighbours show, and whatever any law has to say of it."""
    told = lines(power, some={64: 4})
    assert 64.0 not in told.knots and len(told.knots) == len(XS) - 1
    assert 4 < told.runs_for(64) < 60  # what it needs in all
    assert told.runs_for(64) == pytest.approx(told.runs_for(91), rel=0.2)
    # it does not take part in the lines, and does not speak against them either
    assert told.weights([70.0])[told.picture.xs.index(64)] == 0 and told.against() == []
    # but where it lies far off, it does
    odd = lines(lambda x: power(x) * (1.5 if x == 64 else 1), some={64: 4})
    assert odd.against() == [64.0]


def test_more_is_allowed_for_where_y_bends():
    """Between two settings y is taken to leave the line by twice what those around them show."""
    straight, bent = lines(power, n=300), lines(wave, n=300)
    assert max(g.bend for g in straight.gaps) < 0.02 < max(g.bend for g in bent.gaps)
    assert not straight.too_wide()
    wide = bent.too_wide()
    assert wide and all(g.low < g.middle < g.high and g.width > bent.want for g in wide)
    # where the two ends are known, and nothing else, y may be anywhere between them
    two = lines(power, xs=(8, 256), n=300)
    (gap,) = two.gaps
    assert gap.bend == pytest.approx(math.log(power(256) / power(8)) / 2, rel=0.05)


def test_a_jump_is_looked_into_until_it_is_next_door():
    step = lambda x: power(x) * (1.6 if x >= 100 else 1.0)  # noqa: E731
    first = lines(step, n=400)
    gap = max(first.in_doubt(), key=lambda g: g.off)
    assert (gap.low, gap.high) == (91.0, 128.0) and 91 < gap.middle < 128
    # looked at more closely, with nothing nearer to be had, that stretch is left open
    near = lines(step, xs=sorted({*XS, 95, 98, 101, 104, 109}), n=400)
    assert near.open() == [(98.0, 101.0)] and not near.in_doubt()
    assert not near.claims(99.0) and near.claims(98.0) and near.claims(101.0)
    assert near.width <= 0.1  # what y does there widens nothing elsewhere
    (told,) = near.told()["breaks"]
    assert told["open"] and told["y_to"] / told["y_from"] == pytest.approx(1.6, rel=0.1)
    assert all(math.exp(v) == pytest.approx(1.02, abs=0.05) for v in told["beside"])
    # and from one setting to the next there is, that y jumps is what was seen
    next_door = lines(step, xs=sorted({*XS, 95, 98, 99, 100, 104, 109}), n=400)
    assert next_door.breaks() == [
        (next_door.knots.index(99.0), next_door.knots.index(100.0), False)
    ]
    assert next_door.open() == [] and next_door.claims(99.0)
    # either way it is a stretch of its own
    assert len(near.pieces()) == len(next_door.pieces()) == 3


def test_open_stretches_side_by_side_are_told_as_one():
    """y climbs by half within a few settings, and two gaps in a row are out of line."""
    climb = lambda x: power(x) * (1.0 if x < 98 else 1.25 if x < 101 else 1.6)  # noqa: E731
    told = lines(climb, xs=sorted({*XS, 95, 97, 99, 102, 105, 109}), n=200)
    (only,) = told.open()
    assert only == (97.0, 102.0)
    (b,) = told.told()["breaks"]
    assert (b["from"], b["to"], b["open"]) == (97.0, 102.0, True)
    assert b["by"] is None and not told.claims(98.0) and not told.claims(100.0)


AROUND = sorted(
    {*XS, 88, 92, 96, 100, 104, 108, 112, 118}
)  # next to each other, as finely as it goes


def test_a_stretch_with_nothing_to_look_at_gets_more_runs_or_is_left_open(monkeypatch):
    """Where two settings are close by and y bends too much between them, more runs at both of them
    may do. Where twice as many would not, that stretch is left open, and it alone: one such held
    up the whole range."""
    hump = lambda x: power(x) * math.exp(0.2 * (100 <= x <= 104))  # noqa: E731
    few = dict.fromkeys((96, 100, 104, 108), 12)
    told = lines(hump, AROUND, some=few, sure=True)
    wide = next(g for g in told.gaps if g.low == 100)
    assert wide.width > told.want and wide.middle is None and not wide.open
    assert set(told.for_ends()) == {100, 104} and told.too_wide() == [wide]
    assert all(12 < n < 2.5 * 12 for n in told.for_ends().values())
    enough = lines(hump, AROUND, some={**few, 100: 30, 104: 30}, sure=True)
    assert not enough.too_wide() and not enough.for_ends()
    monkeypatch.setattr(joined, "TWICE", 1.0)  # as if more runs were of no use
    told = lines(hump, AROUND, some=few, sure=True)
    assert not told.too_wide() and told.width <= 0.1 and told.claims(98) != told.claims(110)
    assert told.open() == [(96, 108)]  # with the two steps up and down on either side of it


@pytest.mark.parametrize("high, open", [(0.05, []), (0.12, [(96, 100)]), (0.3, [(96, 100)])])
def test_a_step_is_left_open_only_when_the_line_across_it_could_be_too_far_off(high, open):
    """A line that is out of line, but along which y goes no further than the level, comes near
    enough wherever in between y may jump. (3% was once told as "climbs or jumps".)"""
    step = lambda x: power(x) * math.exp(high * (x >= 100))  # noqa: E731
    told = lines(step, AROUND, some=dict.fromkeys((96, 100, 104, 108), 24), sure=True)
    assert told.open() == open and not told.in_doubt()


def test_a_setting_that_y_jumps_to_and_straight_back_from_is_told_as_that():
    peak = lambda x: power(x) * (1.5 if x == 64 else 1.0)  # noqa: E731
    near = sorted({*XS, 61, 63, 65, 67})
    told = lines(peak, xs=near)
    assert told.alone() == [64.0]
    # seen from both sides, however steeply y goes there otherwise
    steep = lines(lambda x: 3 * (x / 8) ** -2.5 * (1.5 if x == 64 else 1.0), xs=near, n=200)
    assert steep.alone() == [64.0]
    (b,) = told.told()["breaks"]
    assert (b["from"], b["to"], b["open"]) == (63.0, 65.0, False) and b["by"]["x"] == 64
    assert b["by"]["y"] == pytest.approx(peak(64), rel=0.05)
    assert [x for x, _ in in_short(told.told())] == [8, 63, 64, 65, 256]
    # a bump that several settings share is none, nor is a step
    assert lines(lambda x: power(x) * (1.5 if 60 < x < 70 else 1), xs=near).alone() == []
    assert lines(lambda x: power(x) * (1.5 if x >= 64 else 1), xs=near).alone() == []
    # nor one whose neighbours were not looked at closely
    assert lines(peak).alone() == []


def test_the_top_of_a_hill_is_no_setting_by_itself():
    """From there y goes on down on both sides. Two feet of a wave were once taken for settings
    that have something in common, and nothing was said of y."""
    at = (8, 12, 18, 27, 40, *range(56, 72, 2), 80, 100, 128, 180, 256)
    foot = lambda x: 10 * math.exp(5 * abs(math.log(x / 62)))  # noqa: E731
    top = lambda x: 10 * math.exp(-0.5 * (math.log(x / 62) / 0.04) ** 2) + 10  # noqa: E731
    odd = lambda x: 16 if x == 62 else 10  # noqa: E731
    for truth, alone in ((foot, []), (top, []), (odd, [62])):
        told = lines(truth, xs=at, spread=0.05, n=100, sure=True)
        assert told.alone() == alone
        assert [b["by"]["x"] for b in told.told()["breaks"] if b["by"]] == alone
    # where every second setting is odd, it looks as if each had something of its own, which is to
    # be asked; and where that cannot be, it is allowed for, and is no fact
    every = lambda x: 16 if x % 4 else 10  # noqa: E731
    told = lines(every, xs=at, spread=0.05, n=100, sure=True)
    assert told.each.hinted > 0.2 and told.unsure() and told.own == 0
    told = lines(every, xs=at, spread=0.05, n=100, sure=True, asked=True)
    assert told.own > 0.2 and told.width > 1 and told.alone() == [] and not told.each.certain


def test_what_each_setting_has_of_its_own_is_counted_in():
    """Each setting's own runs give y there as well as before; between them, and at the ends of a
    line, y may be off by what they have of their own as well."""
    asked = {"xs": ASKED, "key": 3, "spread": 0.2, "asked": True, "pairs": BESIDE.items()}
    truth = rough(power, 0.08, key=3)
    same, some = lines(power, **asked), lines(truth, **asked)
    assert same.own == 0 and same.least == 0 and same.told()["own"] is None
    assert 0.06 < some.own < 0.13 and some.knots == same.knots
    assert some.margins == pytest.approx(same.margins, rel=0.3)
    assert same.width < 0.1 and all(g.width == g.bare for g in same.gaps)
    assert all(g.width > 2 * g.bare for g in some.gaps if g.between)
    # further from the nearest settings measured, no less than that of the setting itself
    assert some.least >= math.sqrt(2) * 3 * some.own * 0.95 and some.picture.share(some.least) > 0.2
    far = [abs(math.log(truth(x)) - some.says([x])[0]) for x in range(8, 257)]
    assert np.mean(np.array(far) > some.far(range(8, 257))) < 0.01 < np.mean(np.array(far) > 0.1)
    # to look half-way between two settings does nothing about it
    assert {g.low for g in some.too_wide()} <= {g.low for g in some.gaps if g.bare > some.want}
    told = some.told()
    assert told["own"]["size"] == pytest.approx(math.expm1(some.own)) and told["own_rough"] == 0
    assert told["own"]["shows"] and told["own"]["pairs"] == len(BESIDE) and told["own"]["same"]
    assert not told["own"]["every"] and not told["own"]["visits"] and told["own"]["p"] < 0.02
    assert json.loads(json.dumps(told)) == told
    slower = [b["error"] / a["error"] for a, b in zip(same.told()["pieces"], told["pieces"],
                                                      strict=False)]  # fmt: skip
    assert min(slower) > 1.5  # how fast y goes along a stretch is less sure, too


def test_a_miss_is_back_right_beside_it_only_where_the_runs_show_it():
    """The setting looked at is the one that seems to miss most, so chance has mostly helped it."""
    times = {8: 1.1, 11: 0.9, 16: 1.1, 23: 0.9, 32: 0.9, 37: 1.44, 38: 1.18, 46: 0.9, 64: 1.1,
             91: 0.9, 128: 1.1, 181: 0.9, 256: 1.05}  # fmt: skip
    for n, kind in ((3, "unclear"), (20, "jumpy")):
        some = lines(lambda x: power(x) * times[x], xs=tuple(times), some={37: n, 38: n}, sure=True)
        how = how_they_miss(some.picture, lambda x, off: [38] if x == 37 else [])
        assert how["largest"][0] == 37 and how["kind"] == kind


def test_where_y_goes_through_zero_its_share_is_of_the_largest():
    truth = lambda x: 10 * math.cos(1.3 * math.log(x))  # noqa: E731
    told = lines(truth, spread=0.4, added=True, n=80, xs=sorted({*XS, 9, 13, 19, 27, 38, 54, 76}))
    assert not told.powers and told.space == "linear"
    at = [x for x in range(8, 257) if told.claims(x)]
    _, low, high = told.band(at)
    held = np.mean([a <= truth(x) <= b for x, a, b in zip(at, low, high, strict=True)])
    assert held > 0.97 and all(np.isfinite([*low, *high]))
    assert told.told()["powers"] is False


def test_a_gap_is_as_wide_as_it_is_on_the_paper():
    """From 0 on the settings lie closer and closer towards it: "the widest gap is 0.02 to 0.044"
    was said of a range up to 4, and the lines were tried there."""
    xs = (0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8, 1.5, 2, 2.5, 3, 3.6, 4)
    told = lines(lambda x: 5 + x, xs=xs, span=(0, 4, 0)).told()
    assert not told["powers"] and told["widest"] == [[0.8, 1.5], [3, 3.6], [1.5, 2]]
    whole = lines(wave, xs=(8, 12, 16, 24, 32, 64, 128, 256))  # by factors, where x is above zero
    assert whole.told()["widest"][0] == [32, 64] and whole.apart(8, 16) == whole.apart(16, 32)


def test_an_outcome_that_repeats_is_known_at_a_setting_by_one_run():
    told = lines(wave, spread=0, n=2)
    assert told.picture.exact and told.scatter is None and told.knots == list(map(float, XS))
    assert told.runs_for(70) == 1 and all(told.margin(x) == 0 for x in told.knots)
    # what is left is how far y may bend, and there more is allowed for
    noisy = lines(wave, spread=1e-4, n=2)
    at = max(range(len(told.gaps)), key=lambda i: told.gaps[i].bend)
    assert told.gaps[at].bend == pytest.approx(1.5 * noisy.gaps[at].bend, rel=0.05)


def test_visits_that_differ_are_allowed_for_sooner_than_by_a_law():
    """What rests on single settings has the error of a visit in full."""
    told = lines(power)
    assert told.visit == 0 and told.visits_for(70) == 1
    sooner = 0
    for key in range(12):
        rng, rows, visits = np.random.default_rng([3, key]), [], {}
        for x in XS:
            ys, visits[float(x)] = [], {}
            for v in range(2):
                shift, n = 0.035 * rng.normal(), len(ys)
                ys += [power(x) * math.exp(shift + 0.1 * z) for z in rng.normal(size=8)]
                visits[float(x)][v] = [(n + i, y) for i, y in enumerate(ys[n:])]
            rows.append(observe(x, [{"y": y} for y in ys]))
        q = question()
        picture = Picture(q, ("power",), rows, "log", menu_for(q), 0.1, visits)
        strict, loose = picture.scatter, Joined(picture, 0.1).scatter
        assert loose.visit in (strict.visit, strict.visit_guess)
        assert (loose.visit > 0) == (strict.visit_p < 0.05) and np.all(loose.per >= strict.per)
        sooner += loose.visit > 0 and strict.visit == 0
    assert sooner >= 2


# ---- what a verdict keeps, and fresh runs --------------------------------------------------------


def test_what_is_told_is_plain_and_complete():
    step = lambda x: wave(x) * (1.6 if x >= 100 else 1.0)  # noqa: E731
    some = lines(step, xs=sorted({*XS, 95, 98, 101, 104, 109}), n=200)
    told = some.told()
    assert json.loads(json.dumps(told)) == told  # goes into the ledger as it is
    assert [k["x"] for k in told["knots"]] == some.knots
    assert told["level"] == some.level and told["unseen"] >= 0.1
    ends = [(p["from"], p["to"]) for p in told["pieces"]]
    assert ends[0][0] == 8 and ends[-1][1] == 256
    assert all(a[1] == b[0] for a, b in zip(ends, ends[1:], strict=False))  # end to end
    assert [p["breaks"] for p in told["pieces"]].count(True) == 1
    curve = some.curve(lambda x: 0)
    assert not any(98 < c["x"] < 101 for c in curve) and all(c["low"] <= c["high"] for c in curve)


@pytest.mark.parametrize("space", ["log", "linear"])
def test_fresh_runs_speak_against_the_lines_only_beyond_what_is_claimed(space):
    added = space == "linear"
    truth = (lambda x: 20 * math.cos(math.log(x) / 2)) if added else power
    spread = 0.5 if added else 0.1
    some = lines(truth, spread=spread, added=added)
    at = [13.0, 38.0, 76.0]
    said = some.prediction([*at, 900.0])
    assert said["law"] == JOINED and said["labels"] == at  # nothing is said of 900
    largest = some.picture.largest

    def fresh(times, key, n=40):
        rng, out = np.random.default_rng([8, key]), []
        for x in at:
            y = truth(x) * times
            many = [y + spread * z if added else y * math.exp(spread * z)
                    for z in rng.normal(size=n)]  # fmt: skip
            out.append(observe(x, [{"y": v} for v in many]))
        return judge(said, out, 0.05, largest=largest)

    held = [fresh(1.0, key) for key in range(20)]
    assert sum(h["status"] == "rejected" for h in held) <= 1
    assert all(h["within"] >= h["off"] >= 0 for h in held)
    # off by no more than what is claimed: that is what was said
    assert sum(fresh(1.06, key)["status"] == "rejected" for key in range(20)) <= 2
    assert all(fresh(1.4, key)["status"] == "rejected" for key in range(5))
    assert judge(said, [], 0.05)["status"] == "untested"


def test_an_exact_outcome_is_off_when_it_is_further_than_what_is_claimed():
    told = lines(wave, spread=0.0, n=1)
    prediction = told.prediction([13, 100])
    for off, status in ((0.05, "consistent"), (0.15, "rejected")):
        rows = [observe(x, [{"y": y * (1 + off)}]) for x, y in zip(
            prediction["x"], prediction["y"], strict=True)]  # fmt: skip
        found = judge(prediction, rows, 0.01)
        assert found["status"] == status and found["off"] == pytest.approx(off)
        assert found["within"] == pytest.approx(off)  # nothing is left open by one run


def test_that_the_lines_fail_says_nothing_of_laws():
    """What fresh runs say of the lines is not told as "every law was rejected too"."""
    row = {"x": 10.0, "made": 8, "n": 8, "y": 130.0, "said": 100.0, "lowest": 60.0, "size": 1.0,
           "d": 0.26, "off": 0.3, "error": 0.02, "dof": 60, "room": 0.09, "dead": 0}  # fmt: skip
    plan = {"law": None, "leader": JOINED, "exact": False, "claim": 0.094, "space": "log",
            "alpha": 0.01}  # fmt: skip
    told = trial.judged(plan, [row] * 3, [{"law": JOINED, "status": "rejected", "p": 1e-9}], [])
    assert told["verdict"] == "failed" and not told["laws_rejected"]
    assert "30% above it at 10, where y was said to be known to 9.4%" in told["why"]


def test_nobody_can_ask_for_a_law_of_that_name():
    assert JOINED in TAKEN


# ---- what the loop does with them ----------------------------------------------------------------


def test_a_wave_is_known_though_no_law_fits():
    out = go(Drawn(wave, 0.15, key=3), runs=1500, laws=["power", "linear"])
    assert (out.verdict, out.law) == ("known", None) and out.body["known_to"] <= 0.1
    assert off_by(out, wave) < 0.1
    lines, steps = out.body["lines"], [p["step"] for p in out.plans]
    assert steps.index("join the settings") < steps.index("last test")
    last = out.body["last_tests"][-1]
    assert last["law"] == JOINED and len(last["at"]) == going.TRIALS == 3
    assert "it lay at most" in out.note
    # it says that no law fits, first, and on what condition the rest holds
    assert out.note.startswith("no law on the list") and "if nothing sudden happens" in out.note
    assert "straight lines from one measured setting to the next" in out.note
    assert out.body["misses"]["kind"] in ("smooth", "fast", "end", "two parts")
    assert "constants" not in out.body and not out.body.get("standing")
    # every setting that it rests on gives y by its own runs
    assert all(k["margin"] <= 0.1 + 1e-9 for k in lines["knots"])
    seen = {m["x"]: m["runs"] for m in out.body["measured"]}
    assert all(seen[k["x"]] == k["runs"] for k in lines["knots"])


def test_a_jump_is_told_and_the_rest_is_known():
    """(With one key in a hundred it seems that each setting has something of its own, as `own`
    says of itself, and y is known less well. The third is such a one.)"""
    step = lambda x: wave(x) * (1.5 if x >= 100 else 1.0)  # noqa: E731
    out = go(Drawn(step, 0.12, key=1), runs=2500, laws=["power", "linear"])
    assert out.verdict == "known" and off_by(out, step) < 0.1
    breaks = out.body["lines"]["breaks"]
    assert any(b["from"] < 100 <= b["to"] for b in breaks)
    assert "climbs or jumps there is not known" in out.note or "it jumps" in out.note


def test_what_is_left_may_only_pay_for_a_rougher_answer():
    out = go(Drawn(wave, 0.3, key=4), runs=700, laws=["power", "linear"])
    assert out.verdict == "none fits" and out.law is None
    told = out.body["lines"]
    assert 0.1 < told["level"] <= 1.0 and off_by(out, wave) < told["level"]
    assert out.body["known_to"] == told["level"]
    assert "not to the 10% asked for" in out.note
    assert any("to 10%" in n["what"] for n in out.body["next"])


class Asked:
    """As much of a question as it takes to say to which level some lines hold."""

    compared, back, joins, pairs, lasts, _each = 0, 0, 0, (), [], None
    middle = lambda self, a, b: half_way(question(), a, b)  # noqa: E731
    partners = lambda self, lines: dict.fromkeys(range(8), 9.0)  # noqa: E731  (it can be asked)
    trying = lambda self, lines: {}  # noqa: E731
    to_try = lambda self, lines, anywhere=False: ()  # noqa: E731  (nothing is left to try)
    tried_to = lambda self, level: self.off <= level  # noqa: E731
    unit = lambda self, picture: 1  # noqa: E731

    def __init__(self, off: float) -> None:
        self.off = off  # by how much the last test missed

    def to_join(self, lines):
        return {g.low: 1 for g in (*lines.in_doubt(), *lines.too_wide())}

    lines, as_finely, joining = going.Going.lines, going.Going.as_finely, going.Going.joining


def test_what_is_said_is_about_the_finest_that_holds():
    """It is not the level that the lines were made for, when they do better; and no finer than the
    last test found them."""
    some = lines(wave, DENSE, n=400, level=1.0)
    fine = Asked(0.02).as_finely(some)
    assert some.width <= fine.level < 0.4 and fine.width <= fine.level
    assert 0.4 <= Asked(0.4).as_finely(some).level < 0.42
    assert Asked(0.02).as_finely(lines(wave, n=400, level=0.01)).level == 0.01  # never rougher


def test_what_was_not_looked_into_is_allowed_for():
    """Every eighth setting gives 60% more. At a level of a factor of two such steps are let pass,
    and the lines by themselves are far narrower than that; but nobody looked half-way in those
    steps, and what is said must be no finer than what was let pass."""
    eighth = lambda x: power(x) * (1.6 if x % 8 == 0 else 1.0)  # noqa: E731
    xs = (8, 10, 13, 16, 19, 22, 24, 28, 34, 40, 46, 52, 56, 64, 75, 90, 110, 140, 180, 220, 256)
    some = lines(eighth, xs=xs, n=60, spread=0.05, level=1.0)
    assert not some.in_doubt() and some.width < 0.45
    fine = Asked(0.02).as_finely(some)
    assert fine.level > 0.6
    far = [abs(math.log(eighth(x)) - fine.says([x])[0]) for x in range(8, 257)]
    assert 0.45 < math.expm1(max(far)) < fine.level


def test_what_the_lines_take_is_kept_with_room_for_more():
    """What is measured shows where the lines may be off, and that asks for more settings. What is
    left goes to the tolerance first; when it does not pay for that, to twice the tolerance."""
    picture = lines(wave).picture

    class Kept:
        tolerance, compared, pairs, _each = 0.1, 0, (), None
        middle = lambda self, a, b: half_way(question(), a, b)  # noqa: E731
        partners = lambda self, lines: dict.fromkeys(range(8), 9.0)  # noqa: E731
        lines, for_lines = going.Going.lines, going.Going.for_lines
        can_be_joined = lambda self, picture, how=None: True  # noqa: E731
        alone = lambda self, picture: []  # noqa: E731
        levels = lambda self: [0.1, 0.15, 0.2, 0.3]  # noqa: E731
        covers = lambda self, batch: sum(batch.values()) <= self.left  # noqa: E731

        def joining(self, lines):
            runs = {0.1: 400, 0.15: 200, 0.2: 100, 0.3: 50}[lines.level]
            return going.Bill(going.JOIN, lines.level, True, check={16.0: runs}), ()

    now, more = Kept(), {}
    for level in (0.1, 0.2):
        some = Joined(picture, level)
        more[level] = going.SPARE * float(np.median([some.runs_for(x) for x in picture.xs]))
    for left, runs, level in ((400, 400, 0.1), (399, 100, 0.2), (99, 50, 0.3), (49, 0, None)):
        now.left = left
        kept = sum(now.for_lines(picture).values())
        assert runs <= kept <= math.ceil(runs + more.get(level, 100))
        assert level != 0.1 or kept == math.ceil(400 + more[0.1])


def test_a_law_that_only_comes_near_is_not_followed_at_any_price():
    """7% off at the most, where 10% is wanted: only a great many runs can show that it is no more
    than 10%. Lines between the settings say what y is for far fewer."""
    near = lambda x: power(x) * (1 + 0.07 * math.sin(3 * math.log(x)))  # noqa: E731
    for key in (2, 4):  # (880 and 1,650 runs before)
        out = go(Drawn(near, 0.1, key=key), runs=2000, repeats=5, laws=["power", "linear"])
        assert out.verdict == "known" and out.runs < 750 and off_by(out, near) < 0.1


def test_neighbours_are_not_compared_where_y_goes_smoothly():
    """Whether each setting has something of its own is asked where it looks like that, since it
    takes runs. (Where they have: `test_along_lines.py`.)"""
    out = go(Drawn(wave, 0.15, key=3), runs=1500, laws=["power", "linear"])
    assert out.verdict == "known" and going.COMPARE not in [p["step"] for p in out.plans]


def test_there_are_as_many_rounds_as_the_visits_take():
    """Where every visit has an error of its own, a setting is visited several times, a round
    each: that is no sign that the lines get nowhere."""

    class Some:
        lasts, compared, menu = [], 0, SimpleNamespace(low=8.0, high=256.0)
        to_join = lambda self, lines: {16.0: 5}  # noqa: E731
        to_try = lambda self, lines, anywhere: (20.0,)  # noqa: E731
        tried_to = lambda self, level: False  # noqa: E731
        unit = lambda self, picture: 5  # noqa: E731
        come_back = lambda self, picture, level: {}  # noqa: E731
        trying = lambda self, lines: {}  # noqa: E731
        joining = going.Going.joining

    now, some = Some(), lines(power)
    for visits in (1, 3):
        some.__class__ = type("Visited", (Joined,), {"visits": visits})
        for now.joins, goes_on in ((going.JOINS * visits - 1, True), (going.JOINS * visits, False)):
            assert now.joining(some)[0].arrives == goes_on


def test_it_carries_on_where_it_was_stopped():
    """A question that ends in lines, cut off after some of its entries and asked again: the ledger
    comes out the same, entry by entry."""
    step = lambda x: x * (1.6 if x > 64 else 1)  # noqa: E731
    asked = question(repeats=5, laws=["power", "linear"])

    def ledger_of(entries=()):
        out = Ledger(None, clock=lambda: "2026-01-01T00:00:00Z")
        out._entries = copy.deepcopy(list(entries))
        out._by_hash = {e["hash"]: e for e in out._entries}
        return out

    whole = ledger_of()
    out = going.go(asked, Drawn(step, 0.05), whole, runs=400)
    assert out.body["lines"]
    rounds = [i for i, e in enumerate(whole.entries) if e["body"].get("law") == JOINED]
    assert len(rounds) >= 3
    for k in (rounds[0] + 1, rounds[len(rounds) // 2], rounds[-1] + 1):
        cut = ledger_of(whole.entries[:k])
        going.go(asked, Drawn(step, 0.05), cut, runs=400, resume=cut.questions()[0])
        assert [e["hash"] for e in cut.entries] == [e["hash"] for e in whole.entries]


def test_no_lines_are_drawn_where_they_would_mean_nothing():
    """Odd and even settings each have a law of their own: from one to the next y goes back and
    forth, and a line between two that were measured says nothing of those in between."""
    parity = lambda x: power(x) * (1.5 if x % 2 else 1.0)  # noqa: E731
    out = go(Drawn(parity, 0.05), runs=1500, laws=["power"], repeats=5)
    assert out.verdict == "none fits" and "lines" not in out.body
    assert out.body["misses"]["kind"] == "classes"


def test_no_lines_are_drawn_where_single_settings_stand_out():
    """Half as much again at powers of two. Lines through the others gave all of the range to
    within 10%, and 128, which had not been measured, was 50% off."""
    truth = lambda x: power(x) * (1.5 if int(x) & (int(x) - 1) == 0 else 1.0)  # noqa: E731
    for key in range(3):
        out = go(Drawn(truth, 0.05, key=key), runs=400, repeats=5, laws=["power"])
        assert out.verdict == "none fits" and "lines" not in out.body
    assert "says nothing of the settings in between" in out.note


def test_an_exact_outcome_is_known_by_a_run_a_setting():
    out = go(Drawn(wave, 0.0), runs=120, laws=["power"], repeats=2)
    assert out.verdict == "known" and out.body["exact"] and off_by(out, wave) < 0.1
    last = out.body["last_tests"][-1]
    assert last["law"] == JOINED and len(last["at"]) >= 3  # tried at several, since one run does


def test_looking_for_the_reason_does_not_use_up_what_the_answer_takes():
    """While it looks where the laws miss, the loop keeps the runs that knowing y takes."""
    known = 0
    for key in range(3):
        out = go(Drawn(wave, 0.15, key=30 + key), runs=1300, laws=["power", "linear"], repeats=5)
        known += out.verdict == "known" and off_by(out, wave) < 0.1
    assert known == 3


# ---- the words -----------------------------------------------------------------------------------


def final_of(some: Joined, single=None, **more) -> dict:
    """As much of a verdict as the words need."""
    told = {**some.told(), "single": single}
    return {
        "from": some.knots[0], "to": some.knots[-1], "lines": told, "space": some.space,
        "largest": some.picture.largest, "ranking": [{"law": "power", "p": 1e-9}] * 21,
        "measured": [{"x": x, "runs": 60} for x in some.knots], "exact": False, **more,
    }  # fmt: skip


def test_the_words_name_no_law_and_say_what_is_not_known():
    step = lambda x: power(x) * (1.6 if x >= 100 else 1.0)  # noqa: E731
    final = final_of(lines(step, xs=sorted({*XS, 95, 98, 101, 104, 109}), n=200))
    s = SimpleNamespace(final=final, x="size", y="*time*", group=None, width=lambda v: f"{v:.1%}")
    text = course.answer(s)
    assert text.startswith("**None of the 21 laws and curves that were tried fits.")
    assert "Everywhere from 8 to 256 but between 98 and 101 it is known to within" in text
    assert "Whether it climbs or jumps there is not known." in text
    assert "It goes up all the way" in text or "It goes up from 8 to 98" in text
    assert "if nothing sudden happens between two settings that were measured" in text
    assert "says nothing of size below 8 or above 256" in text
    table = "\n".join(course.stretches(final, "size", "*time*"))
    assert "not known: it climbs or jumps" in table and "With a tenth more size" in table
    at = [x for x, _ in in_short(final["lines"])]
    assert at == [8, 98, 101, 256]  # both ends of the jump
    for word in ("bend", "formula", "power of", "leads", "R²", "constant"):
        assert word not in f"{text}\n{table}"


@pytest.mark.parametrize("slopes, said", [
    ([0.5], "It goes up all the way."),
    ([-0.5], "It goes down all the way."),
    ([0.0], "It stays level all the way."),
    ([0.6, 0.0], "It goes up from 8 to 32 and stays level from 32 to 256."),
    ([0.6, 0.1], "It goes up from 8 to 32 and hardly goes up any more from 32 to 256."),
    ([0.6, -0.6], "It goes up from 8 to 32 and goes down from 32 to 256."),
])  # fmt: skip
def test_which_way_it_goes(slopes, said):
    ends = [8, 32, 256] if len(slopes) == 2 else [8, 256]
    y, pieces = 10.0, []
    for low, high, slope in zip(ends, ends[1:], slopes, strict=False):
        up = y * (high / low) ** slope
        pieces.append({"from": low, "to": high, "y_from": y, "y_to": up, "slope": slope,
                       "error": 0.01, "breaks": False, "step": False})  # fmt: skip
        y = up
    told = {"powers": True, "level": 0.1, "pieces": pieces, "breaks": []}
    assert course.direction({"from": 8, "to": 256, "space": "log", "lines": told}) == said


def test_a_break_does_not_make_the_same_way_two():
    step = lambda x: power(x) * (0.5 if x >= 100 else 1.0)  # noqa: E731
    final = final_of(lines(step, xs=sorted({*XS, 95, 98, 101, 104, 109}), n=200))
    assert course.direction(final) == "It goes up from 8 to 98 and again from 101 to 256."
    (told,) = course.breaks(final)
    assert told.startswith("Between 98 and 101 it goes from ") and "slides or drops" in told


def test_a_stretch_that_is_not_known_is_drawn_apart():
    """The band has a hole there, and a dashed line crosses it."""
    band = [
        {"x": x, "y": x, "low": x / 1.1, "high": 1.1 * x} for x in (8.0, 32.0, 90.0, 112.0, 256.0)
    ]
    points = [{"x": b["x"], "y": b["y"], "low": b["low"], "high": b["high"]} for b in band]
    drawn = lambda open: chart(band, points, x="size", y="y", title="t", said="the lines",  # noqa: E731
                               log_x=True, log_y=True, open=open)  # fmt: skip
    whole, apart = drawn(()), drawn([(90.0, 112.0)])
    assert (whole.count("<polygon"), whole.count('stroke-dasharray="3 5"')) == (1, 0)
    assert (apart.count("<polygon"), apart.count('stroke-dasharray="3 5"')) == (2, 1)


# ---- beside other findings -----------------------------------------------------------------------


def said(none_fits=False, low=8.0, high=256.0, known=0.09, whole=False, standing=()) -> Said:
    xs = np.geomspace(low, high, 25)
    curve = [(x, x, x / (1 + known), x * (1 + known)) for x in xs]
    return Said(None, None, low, high, known, "log", whole, list(standing), curve,
                none_fits=none_fits, whole=whole)  # fmt: skip


def test_that_no_law_fits_is_one_thing_and_that_some_stand_another():
    """The part on which laws do fit is a finding of its own beside the whole, where none does."""
    whole, part = said(none_fits=True), said(high=90.0, standing=("power", "linear"))
    told = beside(part, whole)
    assert (told.effect, told.how) == ("both", "fits")
    assert "no law fits" in told.new and "laws still stand" in told.old
    assert beside(said(standing=("power", "linear")), whole).effect == "replaced"
    assert beside(said(none_fits=True), whole).effect == "again"
    # and once every setting was measured, what was read from lines gives way to that
    table = said(none_fits=True, known=0.0, whole=True)
    told = beside(table, whole)
    assert (told.effect, told.how) == ("replaced", "whole") and "every setting" in told.new
    assert beside(whole, table).effect == "again"


# ---- whether it is the size at all ---------------------------------------------------------------


@pytest.mark.parametrize("truth, kind", [
    (lambda x: wave(x), None),
    (lambda x: wave(x) * (1.2 if x % 2 else 1.0), "classes"),
    (lambda x: power(x) * (1.2 if x % 2 else 1.0), "classes"),
])  # fmt: skip
def test_a_row_of_settings_tells_odd_from_even_where_y_bends(truth, kind):
    """Misses that bend slowly go with odd and even by which settings happened to be measured; one
    after another, the settings show which it is."""
    row, told = range(99, 124), []
    for key in range(6):
        some = lines(truth, xs=sorted({*XS, *row}), n=8, spread=0.1, key=key)
        told.append(how_they_miss(some.picture)["kind"])
    assert (told.count("classes") == 0) if kind is None else (told.count("classes") >= 5), told
