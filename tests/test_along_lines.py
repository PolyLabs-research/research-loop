"""What hostile readers found in the lines that are drawn where no law fits, a test each: what each
setting has of its own, steps, visits that differ, settings that give nothing, a range so short that
every setting is measured, and the words for all of it. (What the lines are: `test_joined.py`.)"""

import copy
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
from test_go import Drawn, go, off_by, power
from test_joined import (
    AROUND,
    ASKED,
    BESIDE,
    DENSE,
    XS,
    Asked,
    final_of,
    lines,
    question,
    rough,
    wave,
)

from research_loop import answer, course, curves, misses, report_go, writeup
from research_loop import go as going
from research_loop.curves import JOINED
from research_loop.experiment import observe
from research_loop.joined import Joined, judge
from research_loop.ledger import canonical
from research_loop.misses import how_they_miss
from research_loop.own import AT_LEAST

LAWS = ["power", "linear"]


# ---- the lines by themselves ---------------------------------------------------------------------


@pytest.mark.parametrize("spread", [0.02, 0.15])
def test_a_jump_of_the_size_that_is_told_would_have_been_looked_into(spread):
    """`unseen` is told as a jump that would have been looked into nine times in ten. One of that
    size is put into each gap in turn, up and down. (Where y bends, a part of the jump makes up for
    the bend: with little scatter half of them went unseen.)"""
    some = lines(wave, DENSE, n=400 if spread > 0.1 else 60, spread=spread)
    hits, wide = [], []
    for g in some.gaps:
        for way in (1, -1) if g.between and not g.open else ():
            other = copy.copy(some.picture)
            jump = way * math.log1p(some.unseen) * (np.array(other.xs) > g.low)
            other.seen = some.picture.seen + jump
            (h,) = (h for h in Joined(other, some.level).gaps if (h.low, h.high) == (g.low, g.high))
            hits.append(h.open or h.middle is not None and (h.doubt or h.bare > some.want))
            wide.append(some.apart(g.low, g.high))
    assert len(hits) > 30 and np.average(hits, weights=wide) >= 0.85
    assert 0.1 < some.unseen < 0.6


def test_a_setting_that_nobody_measured_has_something_of_its_own_as_well():
    """And so have the two that the line there goes through."""
    out, half = [], []
    for key in range(40):
        truth = rough(power, 0.08, key=key)
        some = lines(truth, ASKED, key=key, spread=0.2, asked=True, pairs=BESIDE.items())
        if not some.own:
            continue
        rest = [x for x in range(8, 257) if x not in ASKED]
        off = [abs(math.log(truth(x)) - v) for x, v in zip(rest, some.says(rest), strict=True)]
        out.append(np.mean(np.array(off) > some.far(rest)))
        i, g = max(enumerate(some.gaps), key=lambda t: t[1].high / t[1].low)
        a, b = some.at[i], some.at[i + 1]
        reach = max(some.reach[a], some.reach[b])
        runs = math.hypot(some.reach[a] * some.errors[a] / 2, some.reach[b] * some.errors[b] / 2)
        allowed = math.hypot(runs, reach * some.own * math.sqrt(1.5)) + g.bend
        half.append(some.far([math.sqrt(g.low * g.high)])[0] / allowed)
    assert len(out) >= 25 and np.mean(out) < 0.02
    assert half == pytest.approx([1.0] * len(half), rel=0.02)


def test_a_step_from_one_setting_to_the_next_has_none_between():
    """It said "from 18 to 20, the next setting there is, it jumps", with 19 measured and told in
    the table: either side of a jump was taken for a setting by itself, by a law that climbs
    there."""
    step = lambda x: wave(x) * (1.4 if x >= 20 else 1.0)  # noqa: E731
    xs, placed = sorted({*DENSE, *range(17, 23)}), 0
    for key in range(25):
        told = lines(step, xs, n=60, spread=0.05, level=0.045, key=key).told()
        assert told["alone"] == []
        for b in told["breaks"]:
            inside = [k["x"] for k in told["knots"] if b["from"] < k["x"] < b["to"]]
            assert not inside and not b["by"]
        placed += (19, 20) in [(b["from"], b["to"]) for b in told["breaks"]]
    assert placed == 25


def test_a_miss_beside_a_jump_is_no_setting_by_itself():
    """Stairs: the setting that misses most lies right beside a jump, and one of its two neighbours
    misses with it. "Right beside it y is back" was said of that, and then no lines were drawn."""
    stairs = lambda x: 7 * 1.5 ** math.floor(math.log2(x / 8))  # noqa: E731
    xs = sorted({*XS, 31, 33, 62, 63, 65, 126, 127, 129})
    picture = lines(stairs, xs, spread=0.05).picture
    for x in (32, 64, 128):
        assert misses.beside(picture, x, [x - 1, x + 1]) == ("step", [x + 1], [x - 1])
    how = how_they_miss(picture, lambda x, off: [v for v in (x - 1, x + 1) if v in xs])
    assert how["kind"] == "step" and "a long way in that one step" in how["note"]


def test_what_a_row_of_settings_clears_up():
    """Settings that go with a wave, odd ones where it is up and even ones where it is down, look
    just like odd and even; a row of them one after another shows that they are not."""

    def matched(x: int) -> int:
        return x if (x % 2 == 1) == (math.sin(3.6 * math.log(x)) > 0) else x + 1

    some = {matched(x) for x in DENSE if not 95 < x < 128 and x < 256}
    for more, kind in (((), "classes"), (range(99, 124), "smooth")):
        told = [
            how_they_miss(lines(wave, sorted({*some, *more}), n=8, spread=0.1, key=key).picture)
            for key in range(6)
        ]
        assert [how["kind"] for how in told] == [kind] * 6


def test_fresh_runs_that_lie_at_the_edge_of_what_is_claimed_are_let_pass():
    """Off by just the level at five settings, they are rejected one time in twenty at most; off by
    twice that, nearly always. The lines rest on as few runs as the new ones, and that counts."""
    at, count = [13.0, 27.0, 54.0, 107.0, 215.0], {1: 0, 2: 0}
    for key in range(100):
        said = lines(power, n=14, key=1000 + key).prediction(at)
        rng = np.random.default_rng([9, key])
        for times in count:
            rows = [
                observe(x, [{"y": power(x) * 1.1**times * math.exp(0.1 * z)}
                            for z in rng.normal(size=14)])
                for x in at
            ]  # fmt: skip
            count[times] += judge(said, rows, 0.05)["status"] == "rejected"
    assert count[1] <= 10 and count[2] >= 92
    # how far off they lie is told of the settings that it is asked about
    rows = [observe(x, [{"y": power(x) * (1.3 if x == 13 else 1) * math.exp(0.1 * z)}
                        for z in np.linspace(-1, 1, 14)]) for x in at]  # fmt: skip
    said = lines(power).prediction(at)
    whole, part = judge(said, rows, 0.05), judge(said, rows, 0.05, about=at[1:])
    assert part["off"] < 0.05 and whole["off"] > 0.25


# ---- what the loop makes of them -----------------------------------------------------------------


def test_offsets_that_nobody_can_ask_about_are_allowed_for_and_no_fact():
    """Eight settings right beside others are asked for as long as there is room for four. Where
    there is not, those that are there speak, which were chosen for what y does."""
    picture = lines(rough(power, 0.08, key=3), ASKED, key=3).picture
    now = Asked(0.0)
    some = now.lines(picture, 0.1)
    assert some.each.hinted > 0.05 and not some.own and some.unsure()
    now._each, now.partners = None, lambda lines: dict.fromkeys(range(AT_LEAST - 1), 9.0)
    some = now.lines(picture, 0.1)
    assert some.own > 0.05 and not some.unsure() and not some.each.certain
    told = some.told()["own"]
    assert told["pairs"] == 0 and not told["shows"] and not told["visits"]


def test_which_settings_get_another_one_right_beside_them():
    """Those that have none yet, at the nearest that can be measured there."""

    class Now:
        question, aside = question(), (12.0,)
        gone = lambda self, x: x == 45.0  # noqa: E731  (all its runs failed)
        taken = SimpleNamespace(made=lambda x: 4 if x == 129.0 else 0)

    some = lines(power, xs=(8, 11, 16, 17, 23, 46, 64, 91, 128, 181, 256))
    assert going.Going.partners(Now(), some) == {
        8.0: 9.0, 11.0: 10.0, 23.0: 22.0, 46.0: 47.0, 64.0: 63.0, 91.0: 90.0, 128.0: 127.0,
        181.0: 180.0, 256.0: 255.0,
    }  # fmt: skip


class Now:
    """As much of a question on its way as it takes to see what is still lacking."""

    lasts, rounds, joins, compared, back, aside = [], 5, 0, 0, False, ()
    menu, question = lines(power).menu, question()
    taken = SimpleNamespace(count=lambda x: 12, lost=lambda x: False, visits=dict)
    cost, luck = (lambda self, x: 1.0), (lambda self, x: 0.0)
    gone, unit = (lambda self, x: False), (lambda self, picture: 5)
    takes_every = lambda self, lines: None  # noqa: E731
    to_compare = lambda self, lines: {}  # noqa: E731
    to_try = lambda self, lines, anywhere=False: (20.0,)  # noqa: E731
    come_back = lambda self, picture, level: {}  # noqa: E731
    joining, to_join = going.Going.joining, going.Going.to_join
    to_be_joined, times = going.Going.to_be_joined, going.Going.times
    trying, tried_to = going.Going.trying, going.Going.tried_to
    kept_for_the_end = going.Going.kept_for_the_end


def test_after_three_last_tests_that_failed_no_more_are_made():
    now, some = Now(), lines(power)
    failed = {"law": JOINED, "at": [20.0], "off": 0.2, "round": 3}
    for n, goes_on in ((0, True), (2, True), (3, False)):
        now.lasts = [failed] * n
        assert now.joining(some)[0].arrives == goes_on
    now.lasts = [{**failed, "law": "power"}] * 3  # (those of a law are another matter)
    assert now.joining(some)[0].arrives


def test_both_ends_of_a_gap_get_more_runs_where_nothing_lies_between():
    hump = lambda x: power(x) * math.exp(0.2 * (100 <= x <= 104))  # noqa: E731
    few = dict.fromkeys((96, 100, 104, 108), 12)
    told, now = lines(hump, AROUND, some=few, sure=True), Now()
    assert set(told.for_ends()) == {100, 104}
    now.menu = SimpleNamespace(settings=(), low=8, high=256, path=lambda cost, step: ())
    more = now.to_join(told)
    assert set(more) == {100, 104} and all(n % 5 == 0 and 5 <= n <= 20 for n in more.values())


def test_lines_that_lack_nothing_can_still_be_wider_than_their_level():
    """For what each setting has of its own, and then they do not hold to it."""
    found = 0
    for key in range(20):
        some = lines(rough(power, 0.02, key=key), ASKED, n=100, key=key, asked=True,
                     pairs=BESIDE.items())  # fmt: skip
        whole = len(some.knots) == len(ASKED) and not (some.in_doubt() or some.too_wide())
        if some.own and whole and some.least <= some.want and some.width > some.level:
            found += 1
            assert not Asked(0.02).joining(some)[0].arrives
        elif whole and some.width <= some.level:
            assert Asked(0.02).joining(some)[0].arrives
    assert found


# ---- the words -----------------------------------------------------------------------------------


def story(final: dict, **more) -> SimpleNamespace:
    """As much of a finding as the words need."""
    return SimpleNamespace(
        final=final, x="size", y="*time*", group=None, width=lambda v: f"{v:.1%}", others=(),
        spec={"x": "size"}, exact=final["exact"], trial=None, ledger=None, **more,
    )  # fmt: skip


@pytest.fixture
def no_fresh(monkeypatch):
    monkeypatch.setattr(course, "_fresh", lambda ledger, trial: ([], None))


def sure_of(final: dict) -> str:
    """The part on how sure it is, of a verdict that went through the ledger."""
    return "\n".join(course.sure(story(json.loads(canonical(final))), []))


@pytest.mark.parametrize("truth, space", [
    (wave, "log"), (lambda x: 12 * math.exp(-x / 90) * math.cos(x / 17), "linear"),
])  # fmt: skip
def test_an_outcome_that_repeats_can_be_written_up(no_fresh, truth, space):
    """There is no size from which offsets would show, and the page ended in a TypeError or had
    them "come to 1.01e+306%"."""
    some = lines(truth, DENSE, spread=0, n=2, level=0.3)
    final = {**final_of(some), "exact": True}
    text = sure_of(final)
    assert some.space == space and final["lines"]["own_shows_from"] is None
    assert "not looked for in an outcome that repeats exactly" in text and "e+" not in text


def test_in_which_words_offsets_are_told(no_fresh):
    """As surely as it is known: seen, allowed for, or not looked at; and never as a reason."""
    own = {"size": 0.08, "p": 0.004, "shows": True, "visits": False, "pairs": 8, "every": False,
           "same": True, "least": 0.3}  # fmt: skip
    final = final_of(lines(power, DENSE))

    def told(**changes) -> tuple[str, str, str]:
        given = None if changes.get("none") else {**own, **changes}
        body = {**final, "lines": {**final["lines"], "own": given, "own_shows_from": 0.05,
                                   "own_hinted": changes.get("hinted", 0.0)}}  # fmt: skip
        note = answer._of_its_own(given) if given else ""
        return note, course.answer(story(body)), sure_of(body)

    note, text, sure = told()
    assert "each has something of its own, which no runs at the others can tell" in note
    assert "Each setting has something of its own" in text and "At nearly every setting" in text
    assert "At 8 places, chosen for where they lie and not for what was seen there" in sure
    assert "in fewer than 1 in 200 such experiments" in sure and "visits to one setting" not in sure
    assert "Whether each setting has something of its own" not in sure  # (it was seen)
    # where visits may differ, that is said with it
    assert "visits to one setting differed by as much as" in told(same=False)[2]
    # allowed for: the runs show it, and it may be the visits'
    note, text, sure = told(shows=False, visits=True, p=0.3)
    assert "or each visit to one, and that is allowed for" in note
    assert "something of its own" not in text and "Whether each setting has" in sure
    assert "which of the two it is does not show. What is said leaves room for either." in sure
    # or a little of it, which chance does now and then
    note, text, sure = told(shows=False, p=0.06)
    assert "there or not" in note and "than chance does now and then" in sure
    # or nobody could ask
    note, text, sure = told(shows=False, pairs=0, p=0.03)
    assert "or like a course that goes up and down faster than these settings can" in sure
    assert "or like a course that goes up and down faster" in told(none=True, hinted=0.01)[2]
    # nothing of the kind
    note, text, sure = told(none=True)
    assert "Everywhere from 8 to 256" in text and "nine times in ten; less, or in only a" in sure
    assert "Had it come to 5% (one standard deviation) or more at every setting" in sure
    for some in (told(), told(shows=False)):
        assert not any(" p " in t or "p =" in t for t in some)


def test_every_setting_measured_leaves_nothing_in_between(no_fresh):
    """No word of gaps, of what may happen in them, or of settings that were not measured."""
    xs = tuple(range(8, 31))
    some = lines(rough(power, 0.08, key=2), xs, n=40, asked=True, range=(8, 30))
    final = final_of(some)
    final["lines"]["own"] = {"size": 0.08, "p": 0.0004, "shows": True, "visits": False, "pairs": 22,
                             "every": True, "same": True, "least": 0.0}  # fmt: skip
    text, sure = course.answer(story(final)), sure_of(final)
    assert final["lines"]["widest"] == [] and "if nothing sudden happens" not in f"{text}{sure}"
    assert "Everywhere from 8 to 30 it is known to within" in text
    assert "Each setting has something of its own" in text and "was not measured" not in text
    assert "Every setting was measured. If only the runs scattered, *time* would go up and" in sure
    assert "fewer than 1 in 1,000 such experiments" in sure and "widest gap" not in sure


def test_stairs_are_told_as_steps():
    stairs = lambda x: 16 * min(math.ceil(x / 16), 6)  # noqa: E731
    xs = sorted({*DENSE, *(k * 16 + d for k in range(1, 6) for d in (0, 1))})
    final = final_of(lines(stairs, xs, n=60, spread=0.02))
    steps = final["lines"]["breaks"]
    assert len(steps) >= 5 and not any(b["by"] for b in steps)
    told = course.direction(final)
    assert told.startswith(f"It goes up in {len(steps)} steps, and changes by no more than")
    text = course.answer(story(final))
    assert " between 16 and 17 (" in text and text.count(" times as much") == 1
    table = "\n".join(course.stretches(final, "size", "*time*"))
    assert "Nothing was seen to happen where one ends" not in table and "it jumps" in table


def test_many_places_are_told_in_one_go():
    """More than three are not told one by one, in the note and at the head of a page; and more
    than eight are counted."""
    some = [{"from": 10 * k, "to": 10 * k + 1, "y_from": 10.0 * k, "y_to": 15.0 * k, "by": None,
             "open": k % 2 == 0} for k in range(1, 11)]  # fmt: skip
    told = answer.places({"breaks": some[:4]}, "log")
    assert told == (
        "climbs or jumps between 10 and 11 (1.5 times as much), 20 and 21 (1.5), 30 and 31 (1.5) "
        "and 40 and 41 (1.5)"
    )
    assert answer.places({"breaks": some}, "log").endswith("and 2 more")
    but = [course._open({"lines": {"breaks": some[:n]}}) for n in (1, 4, 10)]
    assert but[0] == "" and but[1] == " but between 20 and 21 and between 40 and 41"
    assert but[2] == " but for 5 stretches (dashed on the chart)"


def test_what_to_measure_next_is_not_what_was_measured_since():
    """A page said that nobody had looked at 53 to 63, and had ten fresh runs at 57."""
    final = {
        "measured": [{"x": x} for x in (10, 20, 40, 80)],
        "next": [
            {"what": "see whether anything happens in the widest gaps", "gaps": True, "runs": 30,
             "price": "about 30 runs", "at": {"15": 10, "30": 10, "60": 10}},
            {"what": "know y to 5% everywhere in the range", "price": "about 900 runs", "runs": 900,
             "at": {"30": 900}},
            {"what": "ask again", "price": None},
        ],
    }  # fmt: skip
    assert course.next_ones(final) == final["next"]
    one, *others = course.next_ones(final, [33.0, 61.0])  # (in the same gaps, at other settings)
    assert one["at"] == {"15": 10} and one["price"] == "about 10 runs"
    assert others == final["next"][1:]
    assert course.next_ones(final, [15.0, 30.0, 60.0]) == final["next"][1:]
    assert course.next_ones({"next": final["next"]}) == final["next"]  # an older verdict
    assert course._gap(20, 40, [33.0, 61.0]) == "20 to 40 (fresh runs at 33)"


@pytest.mark.parametrize("ways, said", [
    ([1, 0, 1, 0, 1, 0, 1], "It goes up or stays level."),
    ([1, -1, 1, -1, 1, -1, 1], "It goes up and down, and turns 6 times."),
    ([1, 0, 1, 0, 1, 0, -1], "It goes up and down, and turns once."),
    ([0.1, 1, 0.1, 1, 0.1, 1, 0.1], "It goes up."),
])  # fmt: skip
def test_which_way_it_goes_over_many_stretches(ways, said):
    """Stairs that only climb were said to go up and down."""
    y, x, pieces = 10.0, 8.0, []
    for way in ways:
        up = y * 1.5**way
        pieces.append({"from": x, "to": 1.5 * x, "y_from": y, "y_to": up, "slope": way,
                       "error": 0.01, "breaks": False, "step": False})  # fmt: skip
        x, y = 1.5 * x, up
    told = {"powers": True, "level": 0.1, "pieces": pieces, "breaks": []}
    assert course.direction({"from": 8, "to": x, "space": "log", "lines": told}) == said


# ---- whole questions -----------------------------------------------------------------------------


@pytest.fixture
def few(monkeypatch):
    """The first four of the curves that stand in for none: these questions are about lines, and
    the others take most of the time."""
    real = curves.stand_ins
    monkeypatch.setattr(curves, "stand_ins", lambda low, high, space: real(low, high, space)[:4])


def asked_at(plan: dict) -> set[float]:
    return set(map(float, plan["runs"]))


@pytest.mark.parametrize("kept, at", [((50, 256), {50}), ((41, 118), {41, 118})])
def test_a_setting_that_the_question_keeps_for_the_end_is_measured_there(few, kept, at):
    """It was forgotten as soon as lines were drawn, and never measured."""
    out = go(Drawn(wave, 0.15, key=3), runs=1500, laws=LAWS, confirm_at=list(kept))
    assert out.verdict == "known" and off_by(out, wave) < out.body["known_to"] <= 0.1
    first = next(i for i, p in enumerate(out.plans) if p["step"] == "last test")
    assert not any(asked_at(p) & at for p in out.plans[:first])
    assert at <= set(out.body["last_tests"][-1]["at"])


@pytest.mark.parametrize("truth, span, broken", [
    (lambda x: power(x) * (1.6 if x > 4.7 else 1), (1, 22), (4, 5)),
    (lambda x: power(x) * (1.6 if x > 5.5 else 1), (1, 14), (5, 6)),
])  # fmt: skip
def test_a_plain_jump_between_two_whole_numbers(few, truth, span, broken):
    """Either side of it was taken for a setting that y jumps to and straight back from; with two of
    these nothing was said of y."""
    out = go(Drawn(truth, 0.05, key=1), runs=3000, laws=LAWS, range=span)
    assert out.verdict == "known" and off_by(out, truth) < out.body["known_to"] <= 0.1
    told = out.body["lines"]
    assert [(b["from"], b["to"], b["open"], b["by"]) for b in told["breaks"]] == [
        (*broken, False, None)
    ]
    assert told["alone"] == [] and told["own"] is None


def test_where_no_setting_tells_of_another_every_one_is_measured(few):
    """Of a range with few settings, that is: half as much again at every odd one, and at powers of
    two. The answer says so, and says nothing of "something of its own" for what goes by odd and
    even."""
    odd = lambda x: power(x) * (1.5 if int(x) % 2 else 1.0)  # noqa: E731
    twos = lambda x: power(x) * (1.5 if int(x) & (int(x) - 1) == 0 else 1.0)  # noqa: E731
    for truth, kind, alone in ((odd, "classes", []), (twos, "some settings", [16, 32])):
        out = go(Drawn(truth, 0.05, key=1), runs=900, laws=LAWS, range=(8, 40), repeats=5)
        assert out.verdict == "known" and off_by(out, truth) < out.body["known_to"] <= 0.1
        assert [m["x"] for m in out.body["measured"]] == list(range(8, 41))
        told = out.body["lines"]
        assert out.body["misses"]["kind"] == kind and told["alone"] == alone
        assert told["own"] is None and told["widest"] == [] and out.body["next"] == []
        assert "at every setting there is from 8 to 40" in out.note
        assert "something of its own" not in out.note
        assert ("no setting tells how y is at another" in out.note) == bool(alone)
    # nine settings, and a wave through them
    out = go(Drawn(wave, 0.05, key=1), runs=3000, laws=LAWS, range=(1, 9))
    assert out.verdict == "known" and len(out.body["measured"]) == 9 and out.runs < 300


def test_offsets_in_a_short_range_are_measured_one_by_one(few):
    """5% at each setting for good, and 23 settings. A last test that fails is made again at others,
    and the answer rests on every setting."""
    failed = 0
    for key in (4, 5, 102):
        truth = rough(power, 0.05, key=key)
        out = go(Drawn(truth, 0.05, key=key), runs=900, laws=LAWS, range=(8, 30), repeats=5)
        assert out.verdict == "known" and off_by(out, truth) < out.body["known_to"] <= 0.1
        assert len(out.body["measured"]) == 23 and out.runs < 400
        *before, last = out.body["last_tests"]
        assert last["stood_it"] and all(t["off"] > 0.1 for t in before)
        assert not any(set(last["at"]) & set(t["at"]) for t in before)
        failed += len(before)
    assert failed == 2


def test_offsets_in_a_long_range_are_asked_about_once_and_visited_again(few):
    """8% at each setting. One more is measured right beside each of eight that are spread over the
    range; those that stand out then are visited again; and what is said holds at settings that
    nobody measured."""
    shown = 0
    for key in (1, 2, 5):
        truth = rough(power, 0.08, key=key)
        out = go(Drawn(truth, 0.1, key=key), runs=600, laws=LAWS, repeats=5)
        first, second = (p for p in out.plans if p["step"] == going.COMPARE)
        seen = {x for p in out.plans[: out.plans.index(first)] for x in asked_at(p)}
        opening = out.ledger.of("observations")[0]["body"]  # (which no plan asks for)
        seen |= {x for x, *_ in opening["taken"]}
        assert len(first["runs"]) == 8 and not asked_at(first) & seen
        assert all({x - 1, x + 1} & seen for x in asked_at(first))
        assert max(asked_at(first)) > 150 > 50 > min(asked_at(first))
        assert "chosen for where they lie and not for what y does there" in first["why"]
        assert asked_at(second) <= seen | asked_at(first) and "at another visit" in second["why"]
        told = out.body["lines"]["own"]
        assert out.verdict == "none fits" and 0.04 < told["size"] < 0.14
        assert 8 <= told["pairs"] <= 16  # (one that lies between two others counts beside each)
        assert off_by(out, truth) < out.body["known_to"] < 0.8
        shown += told["shows"]
        assert ("each has something of its own" in out.note) == told["shows"]
        (more, *_) = out.body["next"]
        assert "at a setting that was not measured" in more["what"] and more["runs"] < 100
    assert shown >= 2


def test_with_enough_runs_every_setting_of_a_long_range_is_measured(few):
    """Where offsets are more than the level nothing else gives y to it; and once each was, no
    setting is left for which they would have to be allowed for."""
    truth = rough(power, 0.08, key=4)
    out = go(Drawn(truth, 0.1, key=4), runs=1500, laws=LAWS, repeats=5)
    told = out.body["lines"]["own"]
    assert out.verdict == "none fits" and len(out.body["measured"]) == 249
    assert told["every"] and told["shows"] and told["least"] == 0 and 0.06 < told["size"] < 0.1
    assert off_by(out, truth) < out.body["known_to"] < 0.25
    assert course._not_by_chance(told, "y").startswith("Every setting was measured. If only")


def test_visits_that_differ_are_not_taken_for_offsets(few):
    """3% to 8% at every visit. The settings are visited again, and so are those of a last test,
    before it is judged; one test of it is enough."""
    for size, keys in ((0.03, (1, 2)), (0.05, (3,)), (0.08, (3,))):
        for key in keys:
            out = go(Drawn(wave, 0.05, key=key, visit=size), runs=2500, laws=LAWS, repeats=5)
            assert out.verdict == "known" and off_by(out, wave) < 0.1
            assert out.body["lines"]["own"] is None and out.rounds < 60
            (last,) = out.body["last_tests"]
            assert last["stood_it"]
            if size > 0.03:
                times = [sum(x in asked_at(p) for p in out.plans) for x in last["at"]]
                assert min(times) > 1


def test_a_bump_is_measured_and_its_two_sides_are_left_open(few):
    bump = lambda x: wave(x) * (1.6 if 98 <= x <= 104 else 1.0)  # noqa: E731
    out = go(Drawn(bump, 0.15, key=3), runs=2500, laws=LAWS)
    assert out.verdict == "known" and off_by(out, bump) < 0.1
    open_ = [(b["from"], b["to"]) for b in out.body["lines"]["breaks"] if b["open"]]
    assert open_ == [(96, 98), (101, 106)]


def test_settings_that_give_nothing_are_asked_once(few):
    """58 to 75 fail. That stretch is left open; the loop went back to it round after round."""
    dies = Drawn(wave, 0.1, key=3, fails=lambda x, seed: 58 <= x <= 75)
    out = go(dies, runs=1500, laws=LAWS, repeats=5)
    assert out.verdict == "known" and off_by(out, wave) < out.body["known_to"] <= 0.1
    assert (56, 84) in [(b["from"], b["to"]) for b in out.body["lines"]["breaks"] if b["open"]]
    tried = [x for p in out.plans for x in asked_at(p) if 58 <= x <= 75]
    assert tried and len(tried) == len(set(tried))
    # and nothing is asked for there next
    assert not any(58 <= float(x) <= 75 for n in out.body["next"] for x in n["at"] or {})


@pytest.mark.parametrize("truth, many", [
    (lambda x: 16 * math.ceil(x / 16), 6), (lambda x: 32 * math.ceil(x / 32), 6),
    (lambda x: 7 * 1.5 ** math.floor(math.log2(x / 8)), 5),
])  # fmt: skip
def test_stairs_are_known_with_their_steps(few, truth, many):
    """A y that goes in steps is no y with something of its own at each setting, and its steps are
    not each a setting by itself."""
    out = go(Drawn(truth, 0.05, key=1), runs=1500, laws=LAWS, repeats=5)
    assert out.verdict == "known" and off_by(out, truth) < 0.1 and out.runs < 800
    told = out.body["lines"]
    assert len(told["breaks"]) >= many and told["own"] is None and told["alone"] == []
    assert all(truth(b["from"]) < truth(b["to"]) and b["by"] is None for b in told["breaks"])


@pytest.mark.parametrize("truth, key", [
    (lambda x: 5 * math.ceil(x / 32), 2),
    (lambda x: 10 * 1.8 ** math.floor(math.log(x / 8) / math.log(1.9) + 1e-9), 3),
])  # fmt: skip
def test_steps_are_found_where_single_runs_scatter(few, truth, key):
    """By 15%: every step lies in a stretch that is told, and there is no such stretch without."""
    out = go(Drawn(truth, 0.15, key=key), runs=1500, laws=LAWS, repeats=5)
    assert out.verdict == "known" and off_by(out, truth) < out.body["known_to"] <= 0.1
    steps = [x for x in range(9, 257) if truth(x) != truth(x - 1)]
    told = [(b["from"], b["to"]) for b in out.body["lines"]["breaks"]]
    assert len(told) == len(steps) >= 5 and out.body["lines"]["own"] is None
    assert all(a < x <= b for (a, b), x in zip(told, steps, strict=True))


def test_how_things_stand_after_a_round_is_told_by_what_was_measured():
    some = {"level": 0.1, "known": 5, "of": 9, "width": math.inf}
    told = course.afterwards({"joined": {**some, "margin": 0.07}})
    assert "to within 7.0% at 5 of 9 settings" in told and "straight lines" not in told
    told = course.afterwards({"joined": {**some, "width": 0.12}})  # (an older ledger)
    assert "to within 10.0% at 5 of 9" in told and "to within 12.0% along straight lines" in told


def test_a_long_batch_is_told_in_short():
    runs = {float(x): 5 for x in range(8, 48)}
    told = report_go._batch(runs, 12)
    assert told.startswith("8 × 5, 9 × 5, ")
    assert told.endswith("19 × 5 and 28 more (the ledger has them all)")
    assert report_go._batch(runs).count("×") == 40 and "more" not in report_go._batch(runs)


def test_that_visits_differ_is_told_as_softly_as_it_is_known():
    told = [
        answer._visits(SimpleNamespace(space="log"), SimpleNamespace(visit=0.0009, visit_p=p))
        for p in (0.02, 1e-6)
    ]
    assert all("about 3.0% of y" in t for t in told)
    assert ["That may be chance" in t for t in told] == [True, False]
    assert answer._visits(SimpleNamespace(space="log"), SimpleNamespace(visit=0.0)) is None


def test_fresh_runs_can_speak_against_what_the_lines_say_of_an_expectation():
    """It was held by the lines alone, at a setting that nobody had measured; and then it was."""
    held = {"says": "y is 5 to 6 at 20", "at": 20, "at_least": 5, "at_most": 6, "value": 5.5,
            "low": 5.4, "high": 5.6, "outcome": "held", "by_the_lines": True}  # fmt: skip
    for y, against in ((5.6, False), (6.1, False), (7.0, True)):
        *_, came, outcome = writeup._expectation(held, {"y": y, "se": 0.1})
        assert "by the lines; the fresh runs gave" in came
        assert ("the fresh runs speak against it" in outcome) == against
    assert "by the lines alone: nobody measured there" in writeup._expectation(held)[2]


def test_a_last_test_counts_until_what_is_measured_there_speaks_against_it():
    """Where every visit has an error of its own, more visits are made to the settings of a last
    test, and all of them count."""
    for far, tests, stood in (
        (0.08, [], True), (0.12, [], False), (0.0, [{"off": 0.2, "status": "rejected"}], False),
    ):  # fmt: skip
        test = {"law": JOINED, "at": [20.0], "off": 0.05, "level": 0.1, "round": 3, "stood": [],
                "within": [JOINED], "passed": [JOINED], "stood_it": True}  # fmt: skip
        now = SimpleNamespace(rejected={}, lasts=[test], joins=0, found_off=lambda *a: far)  # noqa: B023
        plan = {"step": going.JOIN, "round": 4, "largest": 10.0}
        going.Going.close(now, plan, {}, [{"law": JOINED, **t} for t in tests])
        assert test["stood_it"] == stood and test["off"] == max(far, 0.2 * bool(tests))


def test_what_a_question_showed_is_the_same_when_it_is_taken_up_again(few):
    """A trial of an answer, and `lab writeup`, look at the lines as the loop left them; also when
    the last thing that it did was to compare neighbours."""
    truth, changes = rough(power, 0.08, key=1), {"laws": LAWS, "repeats": 5}
    experiment = Drawn(truth, 0.1, key=1)
    out = go(experiment, runs=600, **changes)
    entry = out.ledger.questions()[0]
    now, picture = going.as_answered(question(**changes), experiment, out.ledger, entry, None)
    assert now.compared and now.back and len(now.pairs) >= 8
    some = now.lines(picture, out.body["lines"]["level"])
    assert some.told_own() == out.body["lines"]["own"] and some.told()["knots"] == [
        {k: v for k, v in knot.items()} for knot in out.body["lines"]["knots"]
    ]


def test_what_a_comparison_showed_is_told_also_where_no_lines_come_out(few):
    """It was the last thing that the runs paid for. What it showed is told all the same, with what
    it takes to know y; and it is there when the question is taken up again."""
    changes = {"laws": LAWS, "repeats": 5}
    experiment = Drawn(rough(power, 0.2, key=24), 0.05, key=24)
    out = go(experiment, runs=315, **changes)
    assert out.verdict == "none fits" and "lines" not in out.body
    assert out.plans[-1]["step"] == going.COMPARE
    own, ahead = out.body["own"], out.body["next"]
    assert own["shows"] and own["pairs"] == 8 and 0.1 < own["size"] < 0.3
    assert "each has something of its own" in out.note and "for the last test" in out.note
    assert [n["what"] for n in ahead] == ["know y to 10% at every setting there is"]
    entry = out.ledger.questions()[0]
    now, picture = going.as_answered(question(**changes), experiment, out.ledger, entry, None)
    assert now.compared == 1 and answer.compared(now, picture).told_own() == own


def test_what_has_to_be_asked_first_is_not_told_as_the_price_of_knowing_y(few):
    """Settings right beside one another differ by more than their runs explain, and nothing is
    left for another visit to them. That visit does not give y to the tolerance."""
    experiment = Drawn(rough(wave, 0.12, key=36), 0.2, key=36)
    out = go(experiment, runs=301, laws=LAWS, repeats=5)
    assert out.verdict == "none fits" and out.body["own"]["shows"]
    first, every = out.body["next"][:2]
    assert first["what"].endswith("comes back at another visit") and len(first["at"]) == 8
    assert first["runs"] > 301 - out.runs and every["runs"] > 5000
    assert out.note.endswith(f"to {every['what']} would take {every['price']}")
    assert "whether" not in first


def test_a_y_that_crosses_zero_is_known_along_lines(few):
    """On plain paper, with an outcome that repeats and with one that scatters."""
    truth = lambda x: 10 * math.cos(1.3 * math.log(x))  # noqa: E731
    for spread, runs, more in ((0.0, 200, {"repeats": 2}), (0.4, 3000, {})):
        out = go(Drawn(truth, spread, key=1, added=True), runs=runs, laws=["linear"], **more)
        assert out.verdict == "known" and out.body["space"] == "linear"
        off = [abs(b["y"] - truth(b["x"])) / max(abs(b["y"]), 1.0)
               for b in out.body["over_the_range"]]  # fmt: skip
        assert max(off) <= out.body["known_to"] <= 0.1
        assert "a tenth of the largest y, where y is nearer to zero" in out.note
