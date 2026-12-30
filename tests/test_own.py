"""Whether each setting has something of its own, which no other one tells: that it is found where
it is, and told by its size; and that nothing else is taken for it (`research_loop.own`)."""

import math

import numpy as np
import pytest

from research_loop.own import AT_LEAST, SURE, Own, spread

XS = (8, 9, 10, 12, 14, 16, 19, 23, 28, 32, 39, 46, 55, 64, 76, 91, 108, 128, 152, 181, 215, 256)
U = np.log(XS)
CLOSE = tuple(b - a <= 1 for a, b in zip(XS, XS[1:], strict=False))  # 8 and 9, 9 and 10
# as it is once it was asked: eight, for where they lie, have one more right beside them
PAIRS = {12: 13, 16: 17, 23: 24, 39: 40, 55: 56, 91: 92, 128: 129, 215: 216}
ASKED = tuple(sorted({*XS, *PAIRS.values()}))
EVERY = tuple(range(8, 120))  # or as it is once they were all measured
ERROR = 0.03  # of each setting's mean, by its runs
MANY = 100


def smooth(u):
    return 0.6 * u + 0.1 * np.sin(2 * u)


def own(key, offsets=0.0, course=smooth, u=U, times=1.0, close=CLOSE, **more) -> Own:
    """What is found where the settings have offsets of that size (a standard deviation)."""
    rng = np.random.default_rng([7, key])
    y = course(u) + offsets * rng.normal(size=len(u)) + ERROR * rng.normal(size=len(u))
    return Own(u, times * y, np.full(len(u), (times * ERROR) ** 2), close, **more)


def asked(key, offsets=0.0, course=smooth, xs=ASKED, pairs=PAIRS, same=True, **more) -> Own:
    """The same, once it was asked. `pairs`: chosen whatever y does there; None: these are all the
    settings there are. `same`: visits to a setting are alike."""
    steps, every = list(zip(xs, xs[1:], strict=False)), pairs is None
    fair = [not every and pairs.get(a) == b for a, b in steps]
    close, near = [b - a <= 1 for a, b in steps], [b / a <= 1.06 for a, b in steps]
    return own(key, offsets, course, np.log(xs), close=close, near=near, fair=fair, asked=True,
               same=same, every=every, **more)  # fmt: skip


def test_nothing_is_said_before_it_was_asked():
    """It only looks like it, or does not: where y goes smoothly, in one of ten."""
    some = [own(key, 5 * ERROR) for key in range(MANY)]
    assert sum(o.hinted > 0 for o in some) >= 95
    assert all(o.shown == o.rough == 0 and not o.certain for o in some)
    assert sum(own(key).hinted > 0 for key in range(MANY)) <= 15


def test_where_y_goes_smoothly_there_are_none():
    assert sum(asked(key).shown > 0 for key in range(MANY)) <= 3
    # nor where a law's misses are looked at, that wind about it
    wind = lambda u: 0.3 * np.sin(3 * u)  # noqa: E731
    assert sum(asked(key, course=wind).shown > 0 for key in range(MANY)) <= 3


@pytest.mark.parametrize("at", [20, 60, 128, 170])
def test_a_jump_is_not_taken_for_them(at):
    """It is one place, and not every setting; also where it lies between the two of a pair."""
    step = lambda u: smooth(u) + 0.4 * (u > math.log(at + 0.5))  # noqa: E731
    assert sum(asked(key, course=step).shown > 0 for key in range(MANY)) <= 5


def test_a_y_that_goes_in_steps_is_not_taken_for_them():
    """The loop looks right beside what stands out, and there is a step more often than not. Those
    pairs differ, as they would if each setting had something of its own: every second y that goes
    in steps was taken for that. So only those speak that were chosen for where they lie; and one
    of them may lie on either side of a step all the same, as 128 and 129 do here."""
    stairs = lambda u: np.log(np.ceil(np.exp(u) / 32 - 1e-9))  # noqa: E731
    at = tuple(sorted({*ASKED, *(32 * i + j for i in range(1, 8) for j in (0, 1))}))
    some = [asked(key, course=stairs, xs=at) for key in range(MANY)]
    assert sum(o.shown > 0 for o in some) <= 10 and sum(o.certain for o in some) <= 2
    by_all = [asked(key, course=stairs, xs=at, pairs={}) for key in range(MANY)]
    assert sum(o.shown > 0 for o in by_all) >= 30


def test_which_settings_are_asked_goes_by_where_they_lie():
    """Each is the nearest to the middle of one of eight equal parts of the range."""
    others = XS[3:]  # (8, 9 and 10 lie right beside each other)
    at = spread(np.log(others), math.log(8), math.log(256))
    assert [others[i] for i in at] == list(PAIRS)
    assert spread([1.0, 2.0, 50.0], 0, 100) == [0, 1, 2] and spread([], 0, 100) == []
    assert spread(range(100), 0, 99, many=2) == [25, 74]


def test_they_are_found_and_measured():
    some = [asked(key, 3 * ERROR) for key in range(MANY)]
    assert sum(o.shown > 0 for o in some) >= 85
    assert np.median([o.size for o in some]) == pytest.approx(3 * ERROR, rel=0.15)
    # however large they are: few of them are told as much larger or smaller than they are
    for times in (10, 100):
        some = [own(key, times * ERROR).size / (times * ERROR) for key in range(MANY)]
        assert sum(not 0.4 < v < 2 for v in some) <= 5
        assert np.median(some) == pytest.approx(1, abs=0.15)
    # beside a jump as well
    step = lambda u: smooth(u) + 0.6 * (u >= math.log(60))  # noqa: E731
    some = [asked(key, 3 * ERROR, course=step) for key in range(MANY)]
    assert sum(o.shown > 0 for o in some) >= 85
    assert np.median([o.size for o in some]) == pytest.approx(3 * ERROR, rel=0.25)


def test_as_large_as_it_is_said_to_take_they_are_mostly_found():
    size = own(0).would_show
    assert ERROR < size < 5 * ERROR
    assert sum(asked(key, size).shown > 0 for key in range(MANY)) >= 88
    assert sum(asked(key, size / 4).shown > 0 for key in range(MANY)) <= 30


def test_that_there_are_some_is_said_only_beyond_what_visits_may_do():
    """All runs of one visit may share an error. Where the settings were visited once, that looks
    just like something of their own: it is allowed for, and not told as a fact."""
    known = [asked(key, 3 * ERROR) for key in range(MANY)]
    assert all(o.chance == o.apart for o in known)
    assert sum(o.certain for o in known) >= 75
    nothing = np.full(len(ASKED), math.inf)  # nothing is known of the visits
    some = [asked(key, 3 * ERROR, most=nothing, same=False) for key in range(MANY)]
    assert [o.shown for o in some] == [o.shown for o in known]
    assert not any(o.certain for o in some)
    # (unless they are said to be alike)
    some = [asked(key, 3 * ERROR, most=nothing) for key in range(MANY)]
    assert [o.certain for o in some] == [o.certain for o in known]
    # and with visits that may differ by as much as the runs leave open, less often
    more = np.full(len(ASKED), 3 * ERROR**2)
    some = [asked(key, 3 * ERROR, most=more, same=False) for key in range(MANY)]
    assert all(o.chance == o.beyond >= o.apart for o in some)
    assert 5 < sum(o.certain for o in some) < sum(o.certain for o in known)
    # without offsets it is hardly ever said
    assert sum(asked(key).certain for key in range(3 * MANY)) <= 3


def test_a_few_pairs_can_only_have_them_allowed_for():
    """Three pairs that were chosen for where they lie say too little; then those speak that were
    there, for one reason or another, and by them nothing is said to be so."""
    three = {x: PAIRS[x] for x in (16, 55, 215)}
    some = [asked(key, 3 * ERROR, pairs=three) for key in range(MANY)]
    assert all(o.pairs <= len(three) < AT_LEAST for o in some)
    assert sum(o.shown > 0 for o in some) >= 85 and not any(o.certain for o in some)
    assert sum(o.apart < SURE for o in some) >= 75  # (though chance would hardly do it)


def test_once_every_setting_was_measured_y_goes_there_and_back():
    """With offsets it does so from one setting to the next all along; where it goes in steps, it
    goes on from there. None of the settings was picked, and they are many: smaller offsets show."""
    left = lambda u: 0.1 * np.sin(2 * u)  # noqa: E731  (what the nearest law leaves)
    some = [asked(key, 1.5 * ERROR, left, EVERY, None) for key in range(20)]
    assert all(o.pairs == len(EVERY) - 1 for o in some) and sum(o.certain for o in some) >= 18
    assert np.median([o.shown for o in some]) == pytest.approx(1.5 * ERROR, rel=0.15)
    none = [asked(key, 0.0, left, EVERY, None) for key in range(40)]
    assert sum(o.shown > 0 for o in none) <= 8 and sum(o.certain for o in none) <= 2
    told, looks = [], 0
    for wide in (8, 16, 32):  # y for so many settings together, less the line that is nearest to it
        stairs = lambda u: np.log(np.ceil(np.exp(u) / wide - 1e-9))  # noqa: E731, B023
        line = np.polyfit(np.log(EVERY), stairs(np.log(EVERY)), 1)
        steps = lambda u: stairs(u) - np.polyval(line, u)  # noqa: E731, B023
        some = [asked(key, 0.0, steps, EVERY, None) for key in range(20)]
        told += [o.certain for o in some]
        looks += sum(o.p < 0.1 for o in some)
    assert looks >= 20 and sum(told) <= 2  # it does look like it


def test_a_unit_changes_nothing():
    for key in range(5):
        one, other = own(key, 2 * ERROR), own(key, 2 * ERROR, times=1000.0)
        assert (one.p, one.alike) == (other.p, other.alike)
        assert other.size == pytest.approx(1000 * one.size)
        assert other.off == pytest.approx(one.off)


def test_two_right_beside_each_other_tell_them_from_a_y_that_goes_fast():
    """Up and down once in every two or three settings looks like offsets, where only those are
    measured. With offsets two neighbours differ as much as any others do; without, hardly."""
    fast = lambda v: 0.6 * v + 0.12 * np.sin(14 * v)  # noqa: E731
    alone = [own(key, course=fast, close=()) for key in range(MANY)]
    assert sum(o.hinted > 0 for o in alone) >= 80
    assert not any(o.shown for o in alone)  # it looks like it, and nothing can tell
    some = [asked(key, course=fast) for key in range(MANY)]
    assert sum(o.shown > 0 for o in some) <= 40
    # what is left then is not lost: y does more between two settings than these show
    assert all((o.rough > 0) == (o.shown == 0 and o.p < 0.1) for o in some)
    assert sum(o.rough > 0 for o in some) >= 40
    # and the same measured closely, with hardly any error, is told from offsets every time
    sharp = lambda v: 100 * fast(v)  # noqa: E731  (an error of a hundredth of what it was)
    assert not any(asked(key, course=sharp).shown for key in range(MANY))


def test_a_hint_is_enough_to_be_asked_and_what_is_rare_is_asked_at_once():
    first = [own(key, 1.5 * ERROR) for key in range(3 * MANY)]
    hints = [o for o in first if 0.02 < o.p < 0.1]
    assert len(hints) > 10 and all(o.hinted > 0 == o.shown and not o.urgent for o in hints)
    assert all(o.urgent == (o.p < 0.02) for o in first)
    assert all(o.hinted == 0 for o in first if o.p >= 0.1)
    then = [asked(key, 1.5 * ERROR) for key in range(3 * MANY)]
    assert not any(o.hinted for o in then)  # it is asked once
    assert any(o.shown > 0 and 0.02 < o.p < 0.1 for o in then)


def test_nothing_is_said_where_nothing_can_be():
    few = own(0, 5 * ERROR, u=U[:5])
    assert few.shown == few.hinted == 0 and few.would_show == math.inf
    exact = Own(U, smooth(U), np.zeros(len(U)), CLOSE)  # an outcome that repeats
    assert exact.shown == exact.hinted == 0 and exact.would_show == math.inf
