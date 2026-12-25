"""The parts of `lab go` one by one: the menu, the runs, the fits and their routes, the misses."""

import json
import math
import os
import subprocess
import sys

import numpy as np
import pytest
from kepler import predict_covariance

from research_loop import curves
from research_loop.analysis import _fit_one, prediction_body, runs_of
from research_loop.experiment import in_children, load_function, observe, record_of, same_outcome
from research_loop.ledger import Ledger, LedgerError
from research_loop.menu import Menu, half_way, menu_for, right_beside
from research_loop.misses import classes, how_they_miss, odd_one, one_end
from research_loop.picture import Picture
from research_loop.provenance import Watch, experiment_files, experiment_sha256
from research_loop.question import Question, QuestionError
from research_loop.scatter import Scatter, drift, judge, without_repeats
from research_loop.taken import Taken

XS = (8, 10, 12, 16, 20, 24, 32, 46, 64, 96, 128, 192, 256)


def question(span=(8, 256), **changes) -> Question:
    return Question.from_dict({
        "id": "t", "range": span, "experiment": {"kind": "function", "function": "a.py:run"},
        **changes,
    })  # fmt: skip


def rows(truth, key=0, spread=0.2, n=10, xs=XS):
    rng = np.random.default_rng([9, key])
    return [observe(x, [{"y": truth(x) * math.exp(spread * z)} for z in rng.normal(size=n)])
            for x in xs]  # fmt: skip


def picture(some, laws=None, tolerance=0.1, **changes) -> Picture:
    q = question(**changes)
    space = "log" if all(o.log_mean is not None for o in some) else "linear"
    names = laws or (*q.laws, *curves.stand_ins(8, 256, space))
    return Picture(q, names, some, space, menu_for(q), tolerance)


def power(x):
    return 3 * x**0.6


# ---- the settings --------------------------------------------------------------------------------


@pytest.mark.parametrize("span", [
    (8, 256), (100, 200), (9, 200, 3), (20, 598, 10), (1, 5, 0.1), (0.3, 7.7), (100.0, 101.5),
    (-5, 5.5), (1, 1_000_000), (1, 8),
])  # fmt: skip
def test_a_menu_stays_in_its_range_and_covers_it(span):
    q = question(span)
    menu = menu_for(q)
    assert menu.low == span[0] and menu.high <= span[1]
    assert menu.high == span[1] or menu.high > span[1] - span[2]
    assert all(q.snap(x) == x and float(f"{x:.12g}") == x for x in menu.settings)
    path = menu.path(np.ones(len(menu.settings)), 1.5)
    assert path[0] == menu.low and path[-1] == menu.high and len(path) >= min(6, len(menu.settings))
    at = [menu.at(x) for x in path]
    most = max(menu.step(1.5) + 1e-9, max(np.diff(menu.where)))
    assert max(np.diff(at)) <= most + 1e-9


def test_a_path_prefers_what_is_paid_for_and_steps_over_what_cannot_be_used():
    menu = menu_for(question())
    cost = np.full(len(menu.settings), 10.0)
    cost[menu.index(28)] = cost[menu.index(42)] = 0.0
    cost[menu.index(56)] = math.inf
    path = menu.path(cost, 1.5)
    assert 28 in path and 42 in path and 56 not in path


def test_neighbours_of_a_setting():
    q = question()
    assert half_way(q, 25, 32) == 28 and half_way(q, 25, 26) is None
    assert right_beside(q, 64) == [63, 65] and right_beside(q, 256) == [255]
    fine = question((0.5, 8.0, 0.25))
    assert right_beside(fine, 2.0) == [1.75, 2.25]
    assert right_beside(question((0.5, 2.5)), 1.0) == [0.99, 1.01]


@pytest.mark.parametrize("bad", [[5], [9, 8], [1, 2, 3, 4], "wide", [8, "x"], [8, 256, 0],
                                 [8, 256, -2], [1, 3]])  # fmt: skip
def test_a_range_that_is_none_is_refused(bad):
    with pytest.raises(QuestionError, match="range"):
        question(bad)


def test_the_furthest_setting_may_be_kept_aside_by_name():
    q = question(confirm_at=[256])
    assert 256 not in (*q.fit_at, *q.heldout_pool) and menu_for(q).high == 256


# ---- the runs ------------------------------------------------------------------------------------


def test_runs_are_numbered_once_over_all_settings():
    taken = Taken()
    assert taken.next_seeds({8.0: 3, 10.0: 2}) == {8.0: (1, 3), 10.0: (4, 2)}
    for seed in range(1, 6):
        taken.add(8.0 if seed < 4 else 10.0, seed, 1.0)
    assert taken.next_seeds({8.0: 2}) == {8.0: (6, 2)}
    of_a_file = Taken(own_numbers=True)
    of_a_file.add(8.0, 1, 1.0)
    assert of_a_file.next_seeds({8.0: 2, 10.0: 1}) == {8.0: (2, 2), 10.0: (1, 1)}


def test_one_failure_in_many_does_not_cost_a_setting():
    taken = Taken()
    for seed in range(1, 21):
        taken.add(8.0, seed, None if seed == 7 else 1.0)
        taken.add(9.0, 100 + seed, None if seed % 2 == 0 else 1.0)
        taken.add(10.0, 200 + seed, None)
        taken.add(7.0, 300 + seed, None if seed < 3 else 1.0)
        taken.add(6.0, 400 + seed, 1.0)
    assert taken.count(8.0) == 19 and not taken.lost(8.0)
    assert taken.lost(9.0) and not taken.dead(9.0) and taken.dead(10.0)
    assert taken.settings() == [6.0, 7.0, 8.0] and taken.told()["left_out"] == [9.0, 10.0]


def test_failures_as_common_everywhere_cost_no_setting():
    """A quarter of all runs fail, wherever they are made: a question once ended after 35 of 600
    runs with "only 3 settings gave numbers", though all seven had."""
    lost = 0
    for key in range(200):
        taken, rng = Taken(), np.random.default_rng(key)
        for i, x in enumerate(range(8, 15)):
            for seed in range(5):
                taken.add(x, 10 * i + seed, None if rng.random() < 0.25 else 1.0)
        lost += len(taken.settings()) < 4
    assert lost <= 2


def test_one_death_as_the_next_task_is_handed_over():
    """The pool can break between two tasks: the one in hand is not to blame, nor lost."""
    for _ in range(5):
        tasks = [(3, 1), *((x, s) for x in (1, 2, 4, 5) for s in range(1, 6)), (3, 2)]
        got = dict(in_children(_maybe_die, tasks, 4))
        assert got == {(x, s): None if x == 3 else x * s for x, s in tasks}


def _maybe_die(x, seed):
    if x == 3:
        import os

        os._exit(7)
    return x * seed


@pytest.mark.parametrize("workers", [1, 4])
def test_only_the_task_whose_process_dies_is_blamed(workers):
    tasks = [(x, s) for x in range(1, 7) for s in (1, 2)]
    got = dict(in_children(_maybe_die, tasks, workers))
    assert got == {(x, s): None if x == 3 else x * s for x, s in tasks}


def test_the_keys_of_the_loop_are_its_own():
    record = record_of(8.0, 3, {"y": 1.5, "x": 99, "seed": 1, "load": 2})
    assert record == {
        "x": 8.0,
        "seed": 3,
        "y": 1.5,
        "x_reported": 99,
        "seed_reported": 1,
        "load": 2,
    }
    failed = {"x": 8.0, "seed": 3, "y": None, "note": "raised E: /tmp/a1", "seconds": 1.0}
    assert same_outcome(failed, {**failed, "note": "raised E: /tmp/b7", "seconds": 2.0})
    assert not same_outcome(record, {**record, "y": 1.6})


# ---- which laws stand ----------------------------------------------------------------------------


def test_a_true_law_is_seldom_rejected():
    fitted = [picture(rows(power, key), laws=("power",)).p["power"] for key in range(150)]
    assert np.mean(np.array(fitted) < 0.01) <= 0.04
    assert np.mean(np.array(fitted) < 0.5) > 0.25  # and the test is not asleep


def test_neighbours_that_miss_together_are_seen():
    def hump(x):
        return power(x) * (1 + 0.17 * math.exp(-0.5 * (math.log(x / 60) / 0.35) ** 2))

    grid = (8, 11, 16, 22, 30, 41, 56, 77, 105, 144, 197, 256)
    seen = [picture(rows(hump, key, 0.2, 18, grid), laws=("power",)).p["power"] < 0.01
            for key in range(40)]  # fmt: skip
    assert sum(seen) >= 12


def test_an_exact_outcome_is_told_from_one_pair_that_reads_alike():
    def two(value):
        return [{"y": value}, {"y": value}]

    assert picture([observe(x, two(power(x))) for x in XS]).repeats
    flat = picture([observe(x, two(4.0)) for x in XS])
    assert flat.exact and not flat.repeats  # it may be a rare thing not seen yet
    single = [observe(x, [{"y": power(x) * (1 + 0.05 * math.sin(9 * x))}]) for x in XS]
    single[3] = observe(XS[3], two(power(XS[3])))
    assert not picture(single).exact


def test_a_law_that_misses_an_exact_outcome_stands_only_within_the_tolerance():
    exact = [observe(x, [{"y": power(x) * (1.05 if x == 64 else 1)}] * 2) for x in XS]
    p = picture(exact)
    assert (
        p.fits("power")
        and not p.right("power")
        and p.miss["power"] == pytest.approx(0.047, abs=0.02)
    )
    assert not picture(exact, tolerance=0.02).fits("power")


# ---- the route, and its price --------------------------------------------------------------------


def test_a_curve_that_contains_the_leader_does_not_block_it_for_ever():
    """`shifted_power` and others can always do as well as `power`. They stop mattering when they
    can no longer differ from it by much, and a route can be planned to that."""
    p = picture(rows(power, 3, 0.5, 6, XS[:9]), equivalence=0.05)
    assert p.leader.n_constants == 2
    richer = [e for e, b in zip(p.standing, p.blocking(), strict=True) if b and e.n_constants > 2]
    assert richer
    free, cost = np.ones(len(p.menu.settings), dtype=bool), np.ones(len(p.menu.settings))
    route = p.route("name", 10, 10**6, free, cost)
    assert route.arrives and route.cost > 0


def test_a_route_to_knowing_y_costs_more_for_more():
    p = picture(rows(power, 3, xs=XS[:9]))
    free, cost = np.ones(len(p.menu.settings), dtype=bool), np.ones(len(p.menu.settings))
    routes = [p.route("know", 10, 50_000, free, cost, level) for level in (0.05, 0.1, 0.3)]
    assert all(r.arrives for r in routes)
    assert routes[0].cost > routes[1].cost > routes[2].cost


def test_one_runs_scatter_is_held_to_what_the_runs_show():
    """However steeply a fitted variance falls or climbs, a setting that was measured is not taken
    to scatter far less than its own runs did."""

    rng = np.random.default_rng(3)
    some = [
        observe(x, [{"y": power(x) * math.exp((1.5 if x == 8 else 0.05) * z)}
                    for z in rng.normal(size=10)]) for x in XS
    ]  # fmt: skip
    p = picture(some)
    assert p.standing
    own = {o.x: o.log_within / (o.n - 1) for o in p.rows}
    here = {x: float(p.variance[p.menu.index(x)] / v) for x, v in own.items() if x in p.menu}
    assert min(here.values()) > 0.1 and here[8] < 10
    assert np.median(list(here.values())) < 100  # beside a wild one others are taken for noisier


def test_the_direct_bound_needs_no_law():
    p = picture(rows(power, 5, n=40))
    told = {x: most for x, _, most in p.direct()}
    truth = {x: abs(power(x) / math.exp(c) - 1) for x, c in zip(
        p.menu.settings, p.centre[p.lead], strict=True)}  # fmt: skip
    assert all(truth[x] <= told[x] for x in told if x in truth)


# ---- how they miss -------------------------------------------------------------------------------


def test_the_smallest_number_that_splits_the_misses_is_told():
    rng = np.random.default_rng(1)
    split = [(x, (3 if x % 2 else -3) + rng.normal()) for x in range(8, 30)]
    m, p = classes(split)
    assert m == 2 and p < 0.01
    assert classes([(x, 3 * math.sin(x / 4)) for x in range(8, 30)]) is None


def test_the_odd_setting_and_the_end_are_found():
    p = picture(rows(lambda x: power(x) * (0.6 if x == 46 else 1), 2, 0.1))
    x, law, off, shared = odd_one(p)
    assert x == 46 and off == pytest.approx(-0.4, abs=0.08) and abs(shared) < 0.33
    # one that was measured better than its neighbours, which miss as much, is not odd
    p = picture(rows(lambda x: power(x) * (0.75 if x in (32, 46, 64) else 1), 2, 0.1))
    told = odd_one(p)
    assert told is None or told[3] > 0.33
    p = picture(rows(lambda x: power(x) * (1.5 if x > 100 else 1), 4, 0.05))
    left, law = one_end(p)
    assert left == [128, 192, 256] and law == "power"


def test_odd_settings_that_act_as_the_next_even_ones_are_told():
    """The steps a random walk takes to leave a square: side 5 is as good as side 6. The effect
    fades as the side grows, so that a law fits from 8 on; but each kind follows a law of its own,
    and that accounts for every side."""
    told = []
    for key in range(8):
        walk = lambda x: (x + x % 2) ** 2.0  # noqa: E731
        xs = (4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 23, 26, 31, 46, 68, 87)
        p = picture(rows(walk, key, 0.8, 120, xs), span=(4, 100))
        assert not p.standing
        told.append(how_they_miss(p)["kind"])
    assert told.count("classes") >= 7


# ---- how runs scatter ----------------------------------------------------------------------------


def of(noise, xs=XS, n=6, key=0):
    """Runs at each setting, as `noise(x, rng, n)` makes them."""
    rng = np.random.default_rng([11, key])
    return [observe(x, [{"y": float(v)} for v in noise(x, rng, n)]) for x in xs]


def test_a_straight_line_with_the_same_error_everywhere_stands():
    """As a share of y the error is ten times larger at one end. A law's constants have to be the
    best ones for the errors it is scored with, or the true law is ruled out by a richer one."""
    line, stood = lambda x, rng, n: 3 * x + rng.normal(size=n), 0
    for key in range(25):
        p = picture(of(line, xs=(2, 3, 4, 6, 9, 13, 18, 26, 37, 50), key=key), span=(2, 50))
        stood += "linear" in p.names()
        nested = {e.name: p.bics[e.name] - 2.31 * e.n_constants for e in p.eligible}
        assert nested["linear"] > nested["shifted_power"] - 1e-6  # and richer never fits worse
    assert stood >= 24


@pytest.mark.parametrize("noise", [
    lambda x, rng, n: 3 * x * np.exp(0.3 * rng.normal(size=n)),
    lambda x, rng, n: 40 + 3 * x + 5.0 * rng.normal(size=n),
    lambda x, rng, n: 3 * x * np.exp((0.05 if x % 3 else 0.5) * rng.normal(size=n)),
])  # fmt: skip
def test_the_level_holds_whatever_the_scatter(noise):
    fit, held = [], []
    for key in range(120):
        some = of(noise, key=key)
        s = Scatter.of(runs_of(some, "log"))
        law = s.fit("linear")
        asked = s.asks(law)
        fit.append(len(asked) * min(asked) < 0.01)
        body = prediction_body(law, [150, 300], some, "log")
        new = of(noise, xs=(150, 300), n=8, key=1000 + key)
        held.append(judge(body, [150, 300], runs_of(new, "log"))["p"] < 0.01)
    assert sum(fit) <= 5 and sum(held) <= 5


def test_a_setting_that_hardly_scatters_does_not_pass_its_quiet_on():
    """A percentage near its ceiling: a power of the mean, fitted where most runs are, said that
    five readings under 10 were known to within 190."""

    def percent(x, rng, n):
        m = min(100 * (1 - math.exp(-((x / 40) ** 2))) + 0.5, 99.8)
        return 100 * rng.beta(m * 0.4, (100.4 - m) * 0.4, n)

    many = of(percent, n=6, key=1)
    s = Scatter.of(runs_of(many, "log"))
    own = np.array([o.log_within / (o.n - 1) for o in many])
    assert np.all(s.variance < 30 * own) and np.all(s.variance > own / 30)


def test_an_error_that_every_visit_shares_is_found_and_allowed_for():
    rng = np.random.default_rng(2)

    def visits(shift):
        one = lambda x: power(x) * np.exp(shift * rng.normal() + 0.05 * rng.normal(size=6))  # noqa: E731
        return {float(x): {(x, v): [(0, float(y)) for y in one(x)] for v in range(3)}
                for x in XS[:8]}  # fmt: skip

    for shift, there in ((0.0, False), (0.08, True)):
        told = visits(shift)
        some = [observe(x, [{"y": y} for many in v.values() for _, y in many])
                for x, v in told.items()]  # fmt: skip
        s = Scatter.of(runs_of(some, "log"), visits=told)
        assert (s.visit > 0) == there
        if there:
            assert 0.03 < math.sqrt(s.visit) < 0.16 and np.all(s.per > s.variance / s.counts)
            assert s.fit("power").success


def over_time(change, visit=0.0, noise=0.05, key=0):
    """Rounds as `lab go` makes them, the first settings visited again at the end: y changes with
    the number of runs made so far, and every visit may have an error of its own."""
    rng, visits, t = np.random.default_rng([5, key]), {}, 0
    first = (8, 10, 13, 16, 20, 25, 32)
    rounds = [(first, 2), (first, 3), ((63, 125, 223), 5), ((42, 89, 167), 5), (first, 5)]
    for number, (xs, n) in enumerate(rounds):
        own, got = {x: visit * rng.normal() for x in xs}, {}
        for x in rng.permutation(np.repeat(xs, n)):
            t += 1
            y = power(x) * math.exp(change(t) + own[x] + noise * rng.normal())
            got.setdefault(float(x), []).append((t, y))
        for x, v in got.items():
            visits.setdefault(x, {})[number] = v
    some = [observe(x, [{"y": y} for v in visits[x].values() for _, y in v])
            for x in sorted(visits)]  # fmt: skip
    runs = runs_of(some, "log")
    return drift(runs, Scatter.of(runs).variance, visits)


def test_a_change_over_time_is_told_from_visits_that_differ():
    told = lambda *how: [over_time(*how, key=key) for key in range(40)]  # noqa: E731
    warm = told(lambda t: 0.5 * math.exp(-t / 30))
    assert sum(d.p < 0.001 for d in warm) >= 36 and np.mean([d.size for d in warm]) < -0.3
    assert sum(d.settles for d in warm) >= 30
    slow = told(lambda t: 0.004 * t)
    assert sum(d.p < 0.001 for d in slow) >= 36 and sum(d.settles for d in slow) <= 4
    for calm in (told(lambda t: 0.0), told(lambda t: 0.0, 0.1)):
        assert sum(d.p < 0.001 for d in calm) <= 1


def test_an_error_that_a_whole_round_shares_is_in_the_bands():
    """Another day, another calibration: the level is known no better than the days allow, however
    many runs were made on each. The bands once took each setting's days to err on their own."""
    holds = lone = seen = 0
    for key in range(60):
        rng, visits = np.random.default_rng([8, key]), {}
        for day in range(4):
            shift = 0.1 * rng.normal()
            for x in XS[day % 2 :: 2]:
                y = power(x) * np.exp(shift + 0.05 * rng.normal(size=5))
                visits.setdefault(float(x), {})[day] = [(0, float(v)) for v in y]
        some = [observe(x, [{"y": y} for v in visits[x].values() for _, y in v]) for x in visits]
        s = Scatter.of(runs_of(some, "log"), visits=visits)
        if not s.visit:
            continue
        seen += 1
        law = s.fit("power")
        centre, cov = (np.asarray(v, dtype=float) for v in predict_covariance(law, list(XS)))
        off = np.abs(centre - np.log([power(x) for x in XS])) / np.sqrt(np.diag(cov))
        holds += bool(np.all(off < 3.0))
        s.common = 0 * s.common
        centre, cov = (np.asarray(v, dtype=float) for v in predict_covariance(
            s.fit("power"), list(XS)))  # fmt: skip
        lone += bool(np.all(np.abs(centre - np.log([power(x) for x in XS])) < 3.0 * np.sqrt(
            np.diag(cov))))  # fmt: skip
    assert seen >= 45 and holds >= 0.8 * seen and holds > lone


def test_a_few_settings_that_scatter_do_not_run_away_with_the_rest():
    """7x exactly, but for a band where a run scatters by 30%: a power of the mean fitted to that
    once gave the settings beyond a spread of a factor of 10^11 in one run."""
    rng = np.random.default_rng(5)
    some = [observe(x, [{"y": 7.0 * x * math.exp((0.3 if 35 <= x <= 49 else 0.0) * z)}
                        for z in rng.normal(size=2)]) for x in XS]  # fmt: skip
    s = Scatter.of(runs_of(some, "log"))
    assert np.max(s.variance) < 3 * np.max(s.own) and np.max(s.function(s.z + 5)) < 3 * np.max(
        s.own
    )


def test_rows_that_somebody_sorted_are_no_drift():
    rng = np.random.default_rng(4)
    rows, t = {}, 0
    for x in XS:
        many = sorted(power(x) * np.exp(0.2 * rng.normal(size=5)))
        rows[float(x)] = {0: [(t := t + 1, float(y)) for y in many]}
    some = [observe(x, [{"y": y} for _, y in v[0]]) for x, v in rows.items()]
    runs = runs_of(some, "log")
    variance = Scatter.of(runs).variance
    assert drift(runs, variance, rows).p < 0.001  # had they been made in that order
    assert drift(runs, variance, rows, in_order=False).p == 1.0


def test_single_readings_are_asked_whether_neighbours_miss_together():
    xs = tuple(range(8, 38))

    def asked(f, key):
        z = np.random.default_rng(key).normal(size=len(xs))
        some = [observe(x, [{"y": f(x) * math.exp(0.03 * v)}]) for x, v in zip(xs, z, strict=True)]
        runs = runs_of(some, "log")
        two = without_repeats(_fit_one("power", runs, False), runs)
        return min(1.0, 2 * min(two))

    right = [asked(power, key) < 0.01 for key in range(200)]
    assert sum(right) <= 7
    for wrong in (
        lambda x: 40 + x**1.5,  # a bend over the whole range
        lambda x: power(x) * (1 + 0.2 * math.exp(-(((x - 32) / 6) ** 2))),  # a hump
        lambda x: power(x) * (1 + 0.06 * (-1) ** x),  # odd against even
    ):
        assert sum(asked(wrong, key) < 0.01 for key in range(60)) >= 45


# ---- the ledger and the experiment's files -------------------------------------------------------


def test_two_commands_may_write_to_one_ledger(tmp_path):
    path = tmp_path / "ledger.jsonl"
    code = (
        "import sys; from research_loop.ledger import Ledger; l = Ledger(sys.argv[1]); "
        "[l.append('plan', {'who': sys.argv[2], 'n': n}) for n in range(40)]"
    )
    both = [subprocess.Popen([sys.executable, "-c", code, str(path), w]) for w in "ab"]
    assert [p.wait() for p in both] == [0, 0]
    ledger = Ledger(path)
    assert len(ledger) == 80 and ledger.verify() == []
    with pytest.raises(LedgerError, match="ask again"):
        Ledger(path).append("plan", {}, expect=3)


def test_a_missing_last_newline_does_not_spoil_the_next_entry(tmp_path):
    path = tmp_path / "ledger.jsonl"
    ledger = Ledger(path)
    ledger.append("plan", {"n": 1})
    ledger.append("plan", {"n": 2})
    path.write_bytes(path.read_bytes()[:-1])
    Ledger(path).append("plan", {"n": 3})
    assert len(Ledger(path)) == 3 and Ledger(path).verify() == []


def test_an_unfinished_entry_is_cut_off(tmp_path):
    path = tmp_path / "ledger.jsonl"
    Ledger(path).append("plan", {"n": 1})
    with path.open("a") as f:
        f.write('{"seq": 1, "ki')
    ledger = Ledger(path)
    assert "unfinished" in ledger.mend() and ledger.mend() is None
    ledger.append("plan", {"n": 2})
    assert len(Ledger(path)) == 2 and Ledger(path).verify() == []


def test_the_files_of_an_experiment_have_one_hash(tmp_path):
    (tmp_path / "helper.py").write_text("SCALE = 2\n")
    (tmp_path / "e.py").write_text("import math\nimport helper\ndef run(x, seed): return x\n")
    spec = {"kind": "function", "function": f"{tmp_path / 'e.py'}:run"}
    assert [p.name for p in experiment_files(spec)] == ["e.py", "helper.py"]
    before = experiment_sha256(spec)
    (tmp_path / "helper.py").write_text("SCALE = 3\n")
    assert experiment_sha256(spec) != before
    assert experiment_sha256({"kind": "table", "table": "x.csv"}) is None
    command = {"kind": "command", "command": "sh -c 'python e.py {x} | tail -1'",
               "cwd": str(tmp_path)}  # fmt: skip
    assert [p.name for p in experiment_files(command)] == ["e.py", "helper.py"]
    (tmp_path / "params.json").write_text("{}")
    named = {**spec, "files": [str(tmp_path / "params.json")]}
    assert "params.json" in [p.name for p in experiment_files(named)]
    watch = Watch(named)
    before = watch()
    assert watch() == before
    (tmp_path / "params.json").write_text('{"a": 1}')
    assert watch() != before


def test_what_a_menu_holds_can_be_written_down():
    assert json.loads(json.dumps(list(Menu.of([3, 1, 2]).settings))) == [1.0, 2.0, 3.0]


def test_an_edit_in_the_same_second_is_what_runs_next(tmp_path, monkeypatch):
    """Python would take its compiled copy: it goes by the second and the length of a file."""
    monkeypatch.setattr(sys, "dont_write_bytecode", False)
    path = tmp_path / "e.py"
    path.write_text("SCALE = 2.0\ndef run(x, seed):\n    return SCALE * x\n")
    os.utime(path, (1.7e9, 1.7e9))
    assert load_function(f"{path}:run")(3.0, 0) == 6.0
    path.write_text(path.read_text().replace("2.0", "4.0"))
    os.utime(path, (1.7e9, 1.7e9))
    assert load_function(f"{path}:run")(3.0, 0) == 12.0
    assert not list(tmp_path.rglob("*.pyc"))
