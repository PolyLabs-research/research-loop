"""The same experiment told in other units of x and y is one experiment: what is measured next, what
is said of it and how surely have to come out the same, down to the last run."""

import math
from itertools import pairwise
from types import SimpleNamespace

import numpy as np
import pytest

from research_loop import answer, cli, experiment, own_laws, plot, report
from research_loop import go as going
from research_loop.analysis import judge_prediction
from research_loop.curves import stand_ins
from research_loop.experiment import Measurement, observe
from research_loop.ledger import Ledger, _rows_agree
from research_loop.loop import ask
from research_loop.menu import Menu, menu_for, number, steps_of
from research_loop.picture import Picture
from research_loop.question import Question, QuestionError, table_rows, tidy
from research_loop.relations import Reading, Relation, agrees, ask_relations, pairs_of
from research_loop.scatter import without_repeats

# x told in thousandths, in a billion times its unit, and in metres for miles; y in millionths, in
# billionths, and in metres for feet
UNITS = [(1e3, 1e-6), (1e-9, 1e9), (1609.344, 0.3048)]


class Told:
    """y = truth(x) with a spread of its own for every run (`added`: on y itself), x and y told in
    other units: x times `by_x`, y times `by_y`."""

    def __init__(self, truth, spread, by_x=1.0, by_y=1.0, *, key=0, added=False, repeats=5):
        self.truth, self.spread, self.by_x, self.by_y = truth, spread, by_x, by_y
        self.key, self.added, self.repeats, self.made = key, added, repeats, []

    def offset(self):
        return 0

    def y(self, x, seed):
        own = float(f"{x / self.by_x:.9g}")
        rng = np.random.default_rng([self.key, round(1000 * (own + 100)), seed])
        z = self.spread * rng.normal()
        self.made.append((own, seed))
        return self.by_y * (self.truth(own) + z if self.added else self.truth(own) * math.exp(z))

    def measure(self, labels, since, runs=None, stop_after=math.inf):
        runs = runs or dict.fromkeys(labels, (1, self.repeats))
        taken = [(float(x), s, self.y(x, s))
                 for x in sorted(labels) for s in range(runs[x][0], sum(runs[x]))]  # fmt: skip
        rows = [observe(x, [{"y": y} for v, _, y in taken if v == x]) for x in sorted(labels)]
        return Measurement(rows, runs=len(taken), taken=taken, seconds={})


def told(value: float, unit: float) -> float:
    return float(f"{value * unit:.12g}")


def question(by_x=1.0, **given) -> Question:
    for key in ("range", "fit_at", "heldout_pool"):
        if key in given:
            given[key] = [told(x, by_x) for x in given[key]]
    spec = {"id": "t", "repeats": 5, "experiment": {"kind": "function", "function": "a.py:run"}}
    return Question.from_dict({**spec, **given})


def bent(x):
    return 1 + 9 * math.exp(-x / 30)


def odd_ones(x):
    return 3 * x**0.6 * (1.25 if x % 2 else 1.0)


@pytest.mark.parametrize("truth, spread, span, runs", [
    (lambda x: 3 * x**0.6, 0.2, (8, 256, 1), 600),
    (bent, 0.1, (0, 120, 1), 500),
    (odd_ones, 0.1, (8, 256, 1), 500),
    (lambda x: 7 * x / (x + 40), 0.1, (8.5, 256.5, 0.5), 400),
])  # fmt: skip
def test_lab_go_makes_the_same_runs_in_every_unit(truth, spread, span, runs):
    def asked(by_x, by_y):
        experiment = Told(truth, spread, by_x, by_y)
        out = going.go(question(by_x, range=span), experiment, Ledger(None), runs=runs)
        return experiment.made, (out.verdict, out.law, out.rounds), out.body

    made, end, body = asked(1.0, 1.0)
    for by_x, by_y in UNITS:
        again, other_end, other = asked(by_x, by_y)
        assert again == made and other_end == end
        assert (other.get("width") or 0) == pytest.approx(body.get("width") or 0, rel=1e-6)
        for a, b in zip(body.get("over_the_range", ()), other.get("over_the_range", ()),
                        strict=True):  # fmt: skip
            assert (b["x"] / by_x, b["y"] / by_y) == pytest.approx((a["x"], a["y"]), rel=1e-7)
        assert len(other.get("caveats", ())) == len(body.get("caveats", ()))


@pytest.mark.parametrize("truth, laws", [
    (lambda x: 20 * math.exp(0.05 * x), None),
    (lambda x: 5 + 3 * math.log(x), None),
    (lambda x: 2.0 * x**0.7, ("power", "logarithmic", "linear", "shifted_power")),
])  # fmt: skip
def test_lab_ask_says_the_same_in_every_unit(truth, laws):
    def asked(by_x, by_y):
        given = {} if laws is None else {"laws": laws}
        ledger, experiment = Ledger(None), Told(truth, 0.04, by_x, by_y)
        out = ask(question(by_x, fit_at=(8, 10, 12, 16, 20, 24, 32), heldout_pool=(40, 48, 64, 96),
                           **given), experiment, ledger)  # fmt: skip
        body = ledger.of("verdict")[-1]["body"]
        return experiment.made, out.verdict, out.law, body["tests"]

    made, verdict, law, tests = asked(1.0, 1.0)
    for by_x, by_y in UNITS:
        again = asked(by_x, by_y)
        assert again[:3] == (made, verdict, law)
        for one, other in zip(tests, again[3], strict=True):
            assert (one["law"], one["status"]) == (other["law"], other["status"])
            assert other["p"] == pytest.approx(one["p"], rel=1e-6)


def test_a_tie_by_a_sum_is_found_in_every_unit():
    """y(2x) = y(x) + 1, with y on both sides of zero: what is small beside 1e-12 of y's unit was
    once said to agree, and values were told apart at nine decimals."""
    level = {m: float(np.random.default_rng([5, m]).normal(0, 3)) for m in range(1, 100, 2)}

    def truth(x):
        n = round(x)
        return level[n // (n & -n)] + math.log2(n & -n)

    fit, pool = tuple(range(3, 31)), tuple(range(31, 90))
    for by_x, by_y in [(1.0, 1.0), *UNITS, (0.1, 1e-13)]:
        out = ask_relations(
            question(by_x, fit_at=fit, heldout_pool=pool, repeats=1, max_runs=200, id="r"),
            Told(truth, 0.0, by_x, by_y, repeats=1), Ledger(None))  # fmt: skip
        (held,) = [r for r in out.relations if r.multiplier == 2]
        assert out.verdict == "relations hold"
        assert (held.slope, held.shift / by_y) == (pytest.approx(1.0), pytest.approx(1.0))


def test_a_setting_worked_out_from_another_is_found():
    for by_x in (0.1, 0.7, 1e-9, 1609.344):
        values = {told(n, by_x): Reading(float(n), 0.0) for n in range(5, 45)}
        assert len(pairs_of(values, 3)) == 10
    assert agrees(Reading(1e-20, 0.0), Reading(0.0, 0.0), "linear", size=1.0)
    assert not agrees(Reading(1e-13, 0.0), Reading(2e-13, 0.0), "linear")
    assert Relation(2, 1.0, 2e-13, "linear", 9, 9).formula() == "y(2x) = y(x) + 2e-13"


# ---- what a setting is ---------------------------------------------------------------------------


def test_settings_are_counted_in_steps():
    assert steps_of([8, 9, 12]) == 1 and steps_of([8000, 9000, 12000]) == 1000
    assert steps_of([1.5, 4.5, 6]) == 1.5 and steps_of([0, 0.3048, 0.9144]) == 0.3048
    assert steps_of([1.37, 2.913, 311.77]) is None and steps_of([0.0]) is None
    assert number(12000.0, 1000.0) == 12 and number(1.05, 0.1) is None
    assert menu_for(question(range=(1, 200, 10))).number(1.0) is None  # 1, 11, 21 ...
    assert menu_for(question(range=(8.5, 256.7))).number(8.5) is None


def test_zero_stays_zero():
    for step in (1.0, 0.1, 1e-6, 1e-15, 0.3048):
        q = question(range=[told(-60, step), told(60, step), step])
        assert 0.0 in menu_for(q).settings and q.snap(0.3 * step) == 0.0
        assert question(range=[told(-6, step), told(6, step), step], fit_at=[
            told(n, step) for n in (-6, -4, -2, 0, 2, 4, 6)]).fit_at[3] == 0.0  # fmt: skip


def test_a_check_goes_across_zero_in_every_unit():
    for by_x in (1e-19, 1e-12, 1.0, 1e19):
        menu = menu_for(question(by_x, range=(-60, 60, 1)))
        path = menu.path(np.ones(len(menu.settings)), 1.5)
        assert len(path) == 11 and max(b - a for a, b in pairwise(path)) <= 120 * by_x / 9 * 1.01


def test_distances_that_are_the_same_are_the_same():
    for by_x in (1.0, 10.0, 1e-3, 1e6):
        menu = Menu.of([told(2**k, by_x) for k in range(3, 9)])
        assert menu.widest([told(2**k, by_x) for k in (3, 5, 7)]) == (told(8, by_x), told(32, by_x))


# ---- errors --------------------------------------------------------------------------------------


def rows(truth, by_x=1.0, by_y=1.0, xs=(8, 12, 18, 27, 40, 60, 90, 135, 200, 256), n=5, spread=0.1):
    out = Told(truth, spread, by_x, by_y, repeats=n).measure([told(x, by_x) for x in xs], 0)
    return out.observations


@pytest.mark.parametrize("law", ["power", "exponential_area", "exp_cube", "shifted_power",
                                 "drifting_power", "line_in_cube"])  # fmt: skip
def test_a_curve_s_error_is_the_same_in_every_unit(law):
    def curve(x):
        return 3 * x**0.6

    bands = []
    for by_x, by_y in [(1.0, 1.0), *UNITS, (1e6, 1e-15)]:
        q = question(by_x, range=(8, 256, 1))
        stand_ins(8 * by_x, 256 * by_x, "log")
        p = Picture(q, [law], rows(curve, by_x, by_y), "log", menu_for(q), 0.1)
        (e,) = p.ranking.entries
        bands.append((e.fit.error_dof, p.p.get(law), p.reach[0] if p.standing else None,
                      *(p._sd()[0][[0, 5, -1]] if p.standing else ())))  # fmt: skip
        first = np.array([v for v in bands[0] if v is not None], dtype=float)
        this = np.array([v for v in bands[-1] if v is not None], dtype=float)
        assert this == pytest.approx(first, rel=1e-5), (by_x, by_y)


def test_a_table_of_single_readings_is_judged_the_same():
    seen = []
    for by_x, by_y in [(1.0, 1.0), *UNITS, (1e3, 1e9)]:
        some = rows(lambda x: 3 * x**0.6, by_x, by_y, n=1, spread=0.02)
        stand_ins(8 * by_x, 256 * by_x, "log")
        q = question(by_x, range=(8, 256, 1))
        p = Picture(q, ["exp_cube", "line_in_cube", "power"], some, "log", menu_for(q), 0.1)
        seen.append([min(without_repeats(e.fit, p.runs)) for e in p.ranking.entries])
        assert seen[-1] == pytest.approx(seen[0], rel=1e-6)


# ---- words ---------------------------------------------------------------------------------------


def test_a_law_of_ones_own_is_asked_where_its_log_begins():
    metres = {"formula": "c + a*log(x + d)", "start": {"c": 1, "a": 2, "d": 0.4}}
    assert not own_laws.build("m", metres).positive_x  # fine at 0, as log(x + 400) is
    for formula, needs in (("a*sqrt(x)", True), ("a/x", True), ("a*log(x)", True),
                           ("a*x**2", False), ("a*x/(x + 3)", False),
                           ("a*exp(-x)", False)):  # fmt: skip
        for a in (3.0, 3e-13, 3e13):
            assert own_laws.build("m", {"formula": formula, "start": {"a": a}}).positive_x == needs


def test_numbers_are_told_whatever_their_size():
    assert plot._numbers([1.2e6, 1.4e6, 1.6e6]) == ["1.2e6", "1.4e6", "1.6e6"]
    assert plot._numbers([1.2e-6, 1.4e-6]) == ["1.2e-6", "1.4e-6"]
    assert plot._numbers([1e6, 1e7, 1e8]) == ["1e6", "1e7", "1e8"]
    assert plot._numbers([0, 50, 100, 1500]) == ["0", "50", "100", "1,500"]
    assert plot._numbers([0.25, 0.5, 0.75]) == ["0.25", "0.5", "0.75"]
    assert report._fmt(2.6e-13) == "2.6e-13" and report._fmt(0.0) == "0"


# ---- what is written down ------------------------------------------------------------------------


def test_settings_worked_out_in_another_unit_are_kept_to_twelve_figures():
    inches = [0.3937007874015748 * x for x in (8, 11, 16, 23, 32, 45, 64, 90, 128)]
    q = question(fit_at=inches[:6], heldout_pool=inches[6:8], confirm_at=inches[8:])
    named = (*q.fit_at, *q.heldout_pool, *q.confirm_at)
    assert all(x == float(f"{x:.12g}") for x in named) and named == pytest.approx(inches)
    assert all(x in menu_for(q) and q.snap(x) == x for x in named)


def test_a_question_in_inches_goes_on_from_runs_made_for_an_earlier_one(tmp_path):
    (tmp_path / "a.py").write_text(
        "import numpy as np\ndef run(x, seed):\n"
        "    rng = np.random.default_rng([seed, round(1e4 * x)])\n"
        "    return 3 * x**0.6 * np.exp(0.1 * rng.normal())\n"
    )
    inches = [0.3937007874015748 * x for x in (8, 11, 16, 23, 32, 45, 64, 90, 128)]
    given = {"fit_at": inches[:6], "heldout_pool": inches[6:], "repeats": 6, "max_runs": 400}
    experiment_ = ["[experiment]", 'kind = "function"', 'function = "a.py:run"']
    for name, command in (("first", "ask"), ("second", "go")):
        lines = [f"{k} = {v}" for k, v in given.items()]
        (tmp_path / f"{name}.toml").write_text("\n".join([f'id = "{name}"', *lines, *experiment_]))
        assert cli.main([command, str(tmp_path / f"{name}.toml")]) == 0
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    first, second = [q for q in ledger.questions() if not q["body"].get("fresh")]
    told = [v["body"]["verdict"] for q in (first, second) for v in ledger.of("verdict")
            if v["body"]["question"] == q["hash"] and "verdict" in v["body"]]  # fmt: skip
    assert told[0] == "found" and told[-1] in ("found", "known")
    # every run of the first question is used again
    assert sum(second["body"]["going"]["carried"].values()) == 54
    made = {x for e in ledger.of("observations") for x, _, _ in e["body"].get("taken") or []}
    assert made <= {tidy(x) for x in inches}


def test_a_whole_setting_is_handed_over_as_a_whole_number(tmp_path):
    """However large: what an experiment does with it (a seed, a remainder) may need one."""
    (tmp_path / "a.py").write_text(
        "import random\ndef run(x, seed):\n    return {'y': x & 1, 'note': type(x).__name__}\n"
    )
    spec = f"{tmp_path / 'a.py'}:run"
    assert experiment._call(spec, 5.0, 1) == {"y": 1, "note": "int"}
    assert experiment._call(spec, 4e9 + 1, 1) == {"y": 1, "note": "int"}


def test_a_count_without_what_it_was_counted_in_is_refused(tmp_path):
    lines = ["x,events,seconds", "1,12,30", "2,9,30", "3,11,", "4,8,30"]
    (tmp_path / "t.csv").write_text("\n".join(lines))
    read = lambda: table_rows(tmp_path / "t.csv", "x", "events", None, None, None, "seconds")  # noqa: E731
    with pytest.raises(QuestionError, match="row 3 has a events and no seconds"):
        read()
    lines[3] = "3,,"  # a run that failed has no need of one
    (tmp_path / "t.csv").write_text("\n".join(lines))
    assert [r["exposure"] for r in read()] == [30, 30, None, 30]
    records = [{"x": 1.0, "seed": s, "y": 9, "exposure": 30.0} for s in (1, 2)]
    experiment._sized(records, "counts")
    experiment._sized([{"x": 1.0, "seed": 1, "y": 9}], "counts")  # none has one: 1 for each
    for wrong in ({"x": 2.0, "seed": 3, "y": 9}, {"x": 2.0, "seed": 3, "y": 0, "exposure": 0.0}):
        with pytest.raises(QuestionError, match="x = 2, run 3"):
            experiment._sized([*records, wrong], "counts")


def test_a_miss_counts_by_its_own_error_however_small_that_is():
    """Two settings missed by 40 of their own errors, far smaller than the third's."""
    q = question(fit_at=[1, 2, 3, 4, 5, 6], heldout_pool=[7, 8, 9])
    here = {"law": "linear", "labels": [7.0, 8.0, 9.0], "centre": [0.0, 0.0, 0.0],
            "cov": np.zeros((3, 3)).tolist(), "errors": "given", "slopes": [0, 0, 0],
            "y": [0, 0, 0], "low": [0, 0, 0], "high": [0, 0, 0],
            "likelihood": "gaussian"}  # fmt: skip
    for small in (1.0, 1e-6, 1e-12):
        seen = [observe(x, [{"y": y, "y_err": e}])
                for x, y, e in ((7.0, 0.0, 1.0), (8.0, 40 * small, small),
                                (9.0, 40 * small, small))]  # fmt: skip
        told = judge_prediction(q, here, seen, "linear")
        assert told["status"] == "rejected" and told["d2"] == pytest.approx(3200, rel=1e-3)


def test_a_mean_of_runs_that_cancel_agrees_with_them():
    for unit in (1.0, 1e3, 1e-9):
        y = [0.1 * unit, 0.2 * unit, -0.3 * unit]
        taken, mean = [[1.0, s, v] for s, v in enumerate(y, 1)], float(np.mean(y))
        assert _rows_agree([{"x": 1.0, "n": 3, "y": mean}], taken)
        assert not _rows_agree([{"x": 1.0, "n": 3, "y": mean + 0.01 * unit}], taken)


def test_a_range_can_allow_any_number_between_two_whole_ones():
    whole, any_number = question(range=(1, 9)), question(range=(1, 9, 0))
    assert whole.step == 1.0 and any_number.step is None
    assert menu_for(whole).settings == tuple(range(1, 10))
    assert any(x % 1 for x in menu_for(any_number).settings) and any_number.snap(2.5) == 2.5
    assert any(x % 1 for x in any_number.fit_at)
    with pytest.raises(QuestionError):
        question(range=(1, 9, -1))


def test_the_gaps_in_a_table_are_filled_alike():
    found = []
    for by_x in (1.0, 1e3, 1e-3):
        xs = [x * by_x for x in (1, 2, 8, 64, 1024)]
        menu = Menu.of(xs, complete=True)
        asked = SimpleNamespace(range=None)
        way = SimpleNamespace(
            question=asked, menu=menu, covered=lambda _: False, meter="seconds"
        )  # fmt: skip
        (step,) = answer.fill_gaps(way, SimpleNamespace(xs=xs, counts=dict.fromkeys(xs, 3)))
        found.append([float(f"{float(x) / by_x:.9g}") for x in step["at"]])
    assert found[0] == found[1] == found[2] and all(x % 1 == 0 for x in found[0])
