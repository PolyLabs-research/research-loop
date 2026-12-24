"""The parts of `lab go` one by one: the menu, the runs, the fits and their routes, the misses."""

import json
import math
import subprocess
import sys

import numpy as np
import pytest

from research_loop import curves
from research_loop.experiment import in_children, observe, record_of, same_outcome
from research_loop.ledger import Ledger, LedgerError
from research_loop.menu import Menu, half_way, menu_for, right_beside
from research_loop.misses import classes, drift, odd_one, one_end
from research_loop.picture import Picture
from research_loop.provenance import experiment_files, experiment_sha256
from research_loop.question import Question, QuestionError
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
        taken.add(9.0, 100 + seed, None if seed % 3 == 0 else 1.0)
        taken.add(10.0, 200 + seed, None)
    assert taken.count(8.0) == 19 and not taken.lost(8.0)
    assert taken.lost(9.0) and not taken.dead(9.0) and taken.dead(10.0)
    assert taken.settings() == [8.0] and taken.told()["left_out"] == [9.0, 10.0]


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
    from kepler import lack_of_fit

    def hump(x):
        return power(x) * (1 + 0.17 * math.exp(-0.5 * (math.log(x / 60) / 0.35) ** 2))

    grid, new, old = (8, 11, 16, 22, 30, 41, 56, 77, 105, 144, 197, 256), 0, 0
    for key in range(40):
        p = picture(rows(hump, key, 0.2, 18, grid), laws=("power",))
        new += p.p["power"] < 0.01
        old += lack_of_fit(p.ranking.entries[0].fit, p.runs).p < 0.01
    assert new >= old and new >= 10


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
    to scatter far more, or less, than its own runs did."""

    rng = np.random.default_rng(3)
    some = [
        observe(x, [{"y": power(x) * math.exp((1.5 if x == 8 else 0.05) * z)}
                    for z in rng.normal(size=10)]) for x in XS
    ]  # fmt: skip
    p = picture(some)
    assert p.standing
    own = {o.x: o.log_within / (o.n - 1) for o in p.rows}
    for x, v in own.items():
        if x in p.menu:
            assert v / 10 < p.variance[p.menu.index(x)] < 10 * v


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
    x, law, off = odd_one(p)
    assert x == 46 and off == pytest.approx(-0.4, abs=0.08)
    p = picture(rows(lambda x: power(x) * (1.5 if x > 100 else 1), 4, 0.05))
    left, law = one_end(p)
    assert left == [128, 192, 256] and law == "power"


def test_runs_that_differ_from_visit_to_visit():
    p, rng = picture(rows(power)), np.random.default_rng(2)
    spread = lambda x, off: list(power(x) * np.exp(off + 0.2 * rng.normal(size=10)))  # noqa: E731
    same = {x: [spread(x, 0), spread(x, 0)] for x in XS[:6]}
    moved = {x: [spread(x, 0), spread(x, 0.4)] for x in XS[:6]}
    assert drift(p, same) > 0.001 > drift(p, moved)
    assert drift(p, {8: same[8]}) is None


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
    command = {"kind": "command", "command": "python e.py {x}", "cwd": str(tmp_path)}
    assert [p.name for p in experiment_files(command)] == ["e.py"]


def test_what_a_menu_holds_can_be_written_down():
    assert json.loads(json.dumps(list(Menu.of([3, 1, 2]).settings))) == [1.0, 2.0, 3.0]
