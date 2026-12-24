"""`lab go`: the choices it makes, what it writes down, and that it can be stopped anywhere."""

import csv
import json
import math
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from research_loop import cli
from research_loop import go as going
from research_loop.chain import Chain
from research_loop.experiment import Measurement, observe
from research_loop.ledger import Ledger, canonical, check_order, entry_hash
from research_loop.question import Question, QuestionError

EXPERIMENT = '''
import math, random

def noise(name, x, seed, spread):
    return math.exp(spread * random.Random(f"{name}:{x}:{seed}").gauss(0, 1))

def growing(x, seed):
    return 20.0 * math.exp(0.02 * x) * noise("growing", x, seed, 0.1)

def parity(x, seed):
    """A power law that is a quarter higher at odd settings."""
    return 3.0 * x**1.5 * (1.25 if x % 2 else 1.0) * noise("parity", x, seed, 0.05)

def ripple(x, seed):
    return 5.0 * x**0.8 * math.exp(0.3 * math.sin(4.5 * math.log(x))) * noise("r", x, seed, 0.05)

def repeating(x, seed):
    """The length of the repeating block of 1/x in base 10: exact, and no function of size."""
    n = x
    for p in (2, 5):
        while n % p == 0:
            n //= p
    length, r = 1, 10 % n if n > 1 else 1
    while n > 1 and r != 1:
        r, length = r * 10 % n, length + 1
    return length

def breaks(x, seed):
    if x > 100:
        raise MemoryError(f"too large: {x}")
    return growing(x, seed)

def glitch(x, seed):
    """The exponential, but for one size at which something goes wrong every time."""
    return growing(x, seed) * (0.6 if x == 25 else 1.0)

def grouped(x, seed, group):
    return {"one": 1.0, "two": 3.0}[group] * growing(x, seed)
'''


def ask(tmp_path, function="growing", name="q", **more):
    """A question file, with its experiment beside it."""
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    given = {"range": [8, 256], "repeats": 5, **more}
    lines = [f'id = "{name}"', *(f"{k} = {json.dumps(v)}" for k, v in given.items())]
    path = tmp_path / f"{name}.toml"
    path.write_text("\n".join([*lines, "[experiment]", 'kind = "function"',
                               f'function = "experiment.py:{function}"', ""]))  # fmt: skip
    return path


def lab(capsys, *args) -> dict:
    capsys.readouterr()
    assert cli.main([str(a) for a in args]) == 0
    return json.loads(capsys.readouterr().out)


def ledger_of(tmp_path) -> Ledger:
    return Ledger(tmp_path / "lab" / "ledger.jsonl")


def bodies(ledger: Ledger, kind: str) -> list[dict]:
    return [e["body"] for e in ledger.of(kind)]


class Drawn:
    """An experimenter in memory: y = truth(x) times a log-normal spread, `seconds(x)` a run."""

    def __init__(self, truth, spread=0.2, seconds=None, key=1):
        self.truth, self.spread, self.seconds, self.key = truth, spread, seconds, key

    def offset(self):
        return 0

    def y(self, x, seed):
        z = np.random.default_rng([self.key, round(1000 * (x + 100)), seed]).normal()
        return self.truth(x) * math.exp(self.spread * z)

    def measure(self, labels, since, runs=None):
        taken = [(x, s, self.y(x, s)) for x in sorted(labels) for s in range(
            runs[x][0], runs[x][0] + runs[x][1])]  # fmt: skip
        rows = [observe(x, [{"y": y} for v, _, y in taken if v == x]) for x in sorted(labels)]
        cost = self.seconds or (lambda x: 0.0)
        spent = {x: (cost(x) * runs[x][1], runs[x][1]) for x in labels}
        return Measurement(rows, runs=len(taken), taken=taken,
                           seconds=spent if self.seconds else {})  # fmt: skip


def question(**changes) -> Question:
    given = {"id": "t", "range": (8, 256), "repeats": 10,
             "experiment": {"kind": "function", "function": "a.py:run"}}  # fmt: skip
    return Question.from_dict({**given, **changes})


# ---- what it does with a question ----------------------------------------------------------------


def test_a_law_is_found_and_everything_is_written_down_first(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path), "--runs", 1000)
    assert (out["verdict"], out["law"]) == ("found", "exponential")
    assert out["runs"] <= 1000
    ledger = ledger_of(tmp_path)
    report = lab(capsys, "verify", tmp_path / "lab", "--rerun", 5)
    assert report["ok"] and report["questions"][0]["reruns"] == {"checked": 5, "identical": 5}
    # every round: a plan with its reason, predictions, then the runs, then a verdict
    plans, verdicts = bodies(ledger, "plan"), bodies(ledger, "verdict")
    assert len(plans) == len(verdicts) > 2
    assert [v["final"] for v in verdicts] == [False] * (len(verdicts) - 1) + [True]
    assert all(p["why"] and p["runs"] for p in plans)
    # the furthest setting is kept aside until a law can be named, and is the last thing measured
    assert plans[-1]["step"] == "last test" and list(plans[-1]["runs"]) == ["256.0"]
    assert not any("256.0" in p["runs"] for p in plans[:-1])
    # the claim was checked at settings across the whole range
    seen = {x for e in bodies(ledger, "observations") for x, _, _ in e["taken"]}
    at = sorted(math.log(x) for x in seen)
    assert max(b - a for a, b in zip(at, at[1:], strict=False)) <= math.log(1.6)


def test_the_files_beside_the_report(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path), "--runs", 1000)
    text = open(out["report"]).read()
    assert "**Verdict: found**: exponential" in text and "## What it did" in text
    assert "## y over the range" in text and "Checking this report" in text
    drawn = ET.parse(out["chart"]).getroot()
    assert drawn.tag.endswith("svg") and "nan" not in open(out["chart"]).read().lower()
    with open(out["table"], newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == out["runs"]
    assert rows[0]["step"] == "first settings" and rows[-1]["step"] == "last test"
    assert all(r["predicted"] for r in rows if int(r["round"]) > 0)
    # the report is rebuilt from the ledger alone
    again = lab(capsys, "report", "--lab", tmp_path / "lab")
    assert "**Verdict: found**: exponential" in open(again["report"]).read()


def test_no_run_is_used_twice(tmp_path, capsys):
    path = ask(tmp_path)
    lab(capsys, "go", path, "--runs", 150)
    lab(capsys, "go", path, "--runs", 600)
    taken = [(x, s) for e in bodies(ledger_of(tmp_path), "observations") for x, s, _ in e["taken"]]
    assert len(taken) == len(set(taken))


def test_a_ripple_is_not_called_known(tmp_path, capsys):
    """Runs that tell curves apart sit at the ends of the range, where a ripple does not show: the
    check across the range is there for that."""
    out = lab(capsys, "go", ask(tmp_path, "ripple"), "--runs", 1500)
    assert out["verdict"] == "none fits"
    last = bodies(ledger_of(tmp_path), "verdict")[0]
    assert last["final"] in (True, False)


def test_a_question_that_cannot_be_settled_says_what_it_would_take():
    """Scatter so wide that 10% is far out of reach: it stops early, and gives the price."""
    out = going.go(question(), Drawn(lambda x: 3 * x**0.5, spread=1.5), Ledger(None), runs=600)
    assert out.verdict == "inconclusive"
    assert out.runs < 600
    wants = [n for n in out.body["next"] if not n.get("beyond")]
    assert wants and all(n["runs"] > 600 for n in wants)


def test_the_price_is_about_right():
    """Told what it would take, and given that much, it gets there."""
    far = Drawn(lambda x: 4 * x**0.7, spread=0.6)
    first = going.go(question(), far, Ledger(None), runs=400)
    assert first.verdict == "inconclusive"
    price = min(n["runs"] for n in first.body["next"] if n.get("arrives"))
    checks = sum(first.body["unchecked"].values())
    second = going.go(question(), far, Ledger(None), runs=400 + 2 * price + checks + 400)
    assert second.verdict in ("found", "known")


@pytest.mark.parametrize("runs", [60, 100, 130, 200, 333, 500])
def test_it_never_spends_more_than_it_may(runs):
    out = going.go(question(), Drawn(lambda x: 4 * x**0.7), Ledger(None), runs=runs)
    assert out.runs <= runs


def test_minutes_are_spent_where_a_run_is_cheap():
    """A run costs x^3 / 1000 seconds. Limited in minutes, the loop keeps inside them."""
    slow = Drawn(lambda x: 4 * x**0.7, seconds=lambda x: x**3 / 1000)
    out = going.go(question(), slow, Ledger(None), minutes=2000)
    spent = out.body["seconds"]
    assert spent <= 2000 * 60
    free = going.go(question(), Drawn(lambda x: 4 * x**0.7), Ledger(None), runs=out.runs)
    far = lambda o, ledger=None: sum(b["runs"] for b in o.body["over_the_range"] if b["x"] > 100)  # noqa: E731
    assert far(out) <= far(free)


def test_nothing_said_of_what_may_be_spent_is_refused(tmp_path, capsys):
    assert cli.main(["go", str(ask(tmp_path))]) == 2
    assert "--runs" in capsys.readouterr().err


# ---- stopping and going on -----------------------------------------------------------------------


class Stop(BaseException):
    pass


@pytest.mark.parametrize("after", [3, 40, 61, 90])
def test_it_can_be_stopped_anywhere(tmp_path, capsys, monkeypatch, after):
    """Killed after so many runs and asked again, it ends with the same ledger as if it had never
    been stopped (but for the times)."""
    from research_loop import experiment

    whole, halves = tmp_path / "whole", tmp_path / "halves"
    whole.mkdir()
    halves.mkdir()
    lab(capsys, "go", ask(whole), "--runs", 400)
    path, call, made = ask(halves), experiment._call, []

    def limited(*args):
        made.append(args)
        if len(made) == after:
            raise Stop
        return call(*args)

    monkeypatch.setattr(experiment, "_call", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "400"])
    monkeypatch.setattr(experiment, "_call", call)
    lab(capsys, "go", path, "--runs", 400)

    def told(folder):
        """The entries, without what differs between two folders and two moments."""
        ledger, names = ledger_of(folder), {}
        out = []
        for e in ledger.entries:
            names[e["hash"]] = f"entry {e['seq']}"
            text = canonical({k: v for k, v in e["body"].items() if k not in ("seconds", "spec",
                              "provenance")})  # fmt: skip
            for digest, name in names.items():
                text = text.replace(digest, name)
            out.append((e["kind"], text))
        return out

    assert told(halves) == told(whole)


def test_asked_again_it_goes_on_from_where_it_was(tmp_path, capsys):
    path = ask(tmp_path, repeats=5)
    first = lab(capsys, "go", path, "--runs", 55)
    assert first["verdict"] == "inconclusive"
    same = lab(capsys, "go", path, "--runs", 55)  # answered: nothing is run again
    assert same["runs"] == first["runs"] and len(ledger_of(tmp_path).questions()) == 1
    more = lab(capsys, "go", path, "--runs", 1000)
    assert more["verdict"] == "found"
    second = ledger_of(tmp_path).questions()[1]["body"]
    assert sum(second["going"]["carried"].values()) == first["runs"]
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_it_takes_over_what_lab_ask_measured(tmp_path, capsys):
    path = ask(tmp_path, fit_at=[8, 12, 16, 24, 32], heldout_pool=[48, 64, 96], repeats=5)
    asked = lab(capsys, "ask", path)
    out = lab(capsys, "go", path, "--runs", 1000)
    started = ledger_of(tmp_path).questions()[1]["body"]["going"]
    assert sum(started["carried"].values()) == asked["runs"] and out["verdict"] == "found"
    # a setting measured before gets seeds that nobody has used there
    runs = [
        e["runs"] for e in bodies(ledger_of(tmp_path), "run_started")[len(started["carried"]) :]
    ]
    assert all(first > 1 for r in runs for x, (first, _) in r.items() if x in started["carried"])
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_runs_of_an_experiment_that_has_changed_are_left(tmp_path, capsys):
    path = ask(tmp_path, repeats=5)
    lab(capsys, "go", path, "--runs", 120)
    code = tmp_path / "experiment.py"
    code.write_text(code.read_text().replace("20.0 * math.exp", "21.0 * math.exp"))
    assert cli.main(["go", str(path), "--runs", "300"]) == 0
    assert "not taking over the runs of q.go: made again" in capsys.readouterr().err
    assert ledger_of(tmp_path).questions()[1]["body"]["going"]["carried"] == {}


def test_one_odd_setting_is_measured_again_and_then_set_apart(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "glitch"), "--runs", 1200)
    assert (out["verdict"], out["law"]) == ("found", "exponential")
    assert "the setting 25 is left out" in out["note"] and "below what the rest says" in out["note"]
    ledger = ledger_of(tmp_path)
    looks = [p["runs"] for p in bodies(ledger, "plan") if p["step"] == "look again"]
    assert sum("25.0" in runs for runs in looks) >= 2
    apart = bodies(ledger, "verdict")[-1]["set_apart"]
    assert apart["x"] == 25 and apart["off"] == pytest.approx(-0.4, abs=0.05)
    assert "It is worth asking why" in open(out["report"]).read()


def test_a_low_draw_does_not_end_a_question(tmp_path, capsys):
    """At odd settings this experiment's first runs at 25 are 3.5 standard errors low."""
    path = ask(tmp_path, "parity", range=[9, 255, 2])
    out = lab(capsys, "go", path, "--runs", 900)
    assert out["verdict"] in ("found", "known")


# ---- when no law fits: the next question ---------------------------------------------------------


def test_misses_that_go_with_odd_and_even_are_asked_apart(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "parity"), "--runs", 1500)
    assert out["verdict"] == "none fits" and "odd or even" in out["note"]
    even, odd = out["asked_next"]
    assert (even["question"], odd["question"]) == ("q.go.even", "q.go.odd")
    assert {even["verdict"], odd["verdict"]} <= {"found", "known"}
    ledger = ledger_of(tmp_path)
    for q, rest in zip(ledger.questions()[1:], (0, 1), strict=True):
        assert q["body"]["follows"]["question"] == ledger.questions()[0]["hash"]
        assert all(x % 2 == rest for x in q["body"]["going"]["menu"])
        # the class was seen in the runs taken over, so it is settled on runs made after that
        tested = [e for e in ledger.of("observations") if e["body"]["question"] == q["hash"]
                  and e["body"]["round"] > 0]  # fmt: skip
        assert tested
    assert sum(a["runs"] for a in (out, even, odd)) <= 1500
    assert "What it asked next" in open(out["report"]).read()
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]
    again = lab(capsys, "go", tmp_path / "q.toml", "--runs", 1500)  # nothing is asked twice
    assert len(ledger_of(tmp_path).questions()) == 3 and len(again["asked_next"]) == 2


def test_an_exact_outcome_with_no_law_is_asked_for_ties(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "repeating", range=[3, 200], repeats=2), "--runs", 400)
    assert out["verdict"] == "none fits"
    (ties,) = out["asked_next"]
    assert ties["verdict"] == "relations hold"
    assert ties["relations"] == ["y(2x) = y(x)", "y(5x) = y(x)"]
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_an_exact_law_takes_few_runs():
    exact = Drawn(lambda x: 2.7 * x**0.35, spread=0.0)
    out = going.go(question(repeats=2), exact, Ledger(None), runs=200)
    assert (out.verdict, out.law) == ("found", "power")
    assert out.runs < 45


@pytest.mark.parametrize("low, modulus", [(8, 2), (9, 2), (7, 3)])
def test_classes_start_where_they_should(low, modulus):
    q = question(range=(low, 200))
    body = {"misses": {"kind": "classes", "modulus": modulus, "worst": []}}
    out = going.Outcome(q, "h", going.NONE, None, "", 1, 10, None, body)
    raised = going.follow_ups(q, out, 1000)
    assert len(raised) == modulus
    for r, follow in enumerate(raised):
        settings = going.menu_for(follow.question).settings
        assert min(settings) >= low and all(x % modulus == r for x in settings)
        assert all(
            x % modulus == r for x in (*follow.question.fit_at, *follow.question.heldout_pool)
        )


# ---- experiments that fail, people, tables, groups -----------------------------------------------


def test_a_run_that_raises_is_a_run_that_failed(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "breaks"), "--runs", 600)
    ledger = ledger_of(tmp_path)
    notes = [n for e in bodies(ledger, "observations") for n in e["notes"]]
    assert notes and "gave no number" in notes[0]
    failed = {x for e in bodies(ledger, "observations") for x, _, y in e["taken"] if y is None}
    assert failed and min(failed) > 100
    after = [p["runs"] for p in bodies(ledger, "plan")]
    for i, plan in enumerate(after):  # a setting that failed is not tried again
        assert not any(x in later for x in plan if float(x) in failed for later in after[i + 1 :])
    assert out["runs"] <= 600
    assert lab(capsys, "verify", tmp_path / "lab", "--rerun", 20)["ok"]


def test_a_person_is_told_what_to_measure_and_when_to_stop(tmp_path, capsys):
    path = tmp_path / "bench.toml"
    path.write_text(
        'id = "bench"\nx = "load"\ny = "stretch"\nrange = [1, 40]\nrepeats = 3\n'
        '[experiment]\nkind = "manual"\n'
    )
    truth = Drawn(lambda x: 2.0 * x**0.5, spread=0.03)
    results, made, out = tmp_path / "lab" / "results" / "bench.go.csv", {}, None
    for _ in range(12):
        out = lab(capsys, "go", path, "--runs", 300)
        if out["verdict"] != "awaiting":
            break
        wanted = [line for line in out["note"].splitlines() if line.strip().startswith("load =")]
        assert wanted
        with results.open("a") as f:
            for line in wanted:
                x, more = line.split("=")[1].split(":")
                for _ in range(int(more.split()[0])):
                    made[float(x)] = made.get(float(x), 0) + 1
                    f.write(f"{x.strip()},{truth.y(float(x), made[float(x)])}\n")
    assert out["verdict"] in ("found", "known")
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_a_table_is_read_whole_and_the_next_measurement_named(tmp_path, capsys):
    truth = Drawn(lambda x: 2.0 * x**0.5, spread=0.2)
    rows = [f"{x},{truth.y(x, s)}" for x in (1, 2, 4, 8, 16) for s in range(1, 5)]
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows]) + "\n")
    path = tmp_path / "have.toml"
    path.write_text('id = "have"\nrange = [1, 64]\n[experiment]\nkind = "table"\n'
                    'table = "data.csv"\n')  # fmt: skip
    out = lab(capsys, "go", path, "--runs", 500)
    assert out["verdict"] == "awaiting" and "Add the rows to" in out["note"]
    first = bodies(ledger_of(tmp_path), "observations")[0]
    assert len(first["taken"]) == 20  # everything there was, at once


def test_each_group_is_asked_in_turn_on_one_budget(tmp_path, capsys):
    path = ask(tmp_path, "grouped", groups=["one", "two"])
    out = lab(capsys, "go", path, "--runs", 1200)
    both = [out, *out["asked_next"]]
    assert [a["question"] for a in both] == ["q.one.go", "q.two.go"]
    assert [a["law"] for a in both] == ["exponential"] * 2
    assert sum(a["runs"] for a in both) <= 1200


def test_counts_and_medians_are_refused(tmp_path, capsys):
    assert cli.main(["go", str(ask(tmp_path, data="counts")), "--runs", "500"]) == 2
    assert "plain means" in capsys.readouterr().err


# ---- the settings it may choose ------------------------------------------------------------------


def test_a_range_is_enough_of_a_question():
    q = question(range=(8, 512))
    assert q.fit_at[0] == 8 and q.heldout_pool[-1] == 512 and len(q.fit_at) == 7
    menu = going.menu_for(q)
    assert all(x.is_integer() for x in menu.settings) and len(menu.settings) > 20
    ratios = [b / a for a, b in zip(menu.settings, menu.settings[1:], strict=False)]
    assert max(ratios) < 1.35
    steps = menu.across(1.5)
    assert steps[0] == 8 and steps[-1] == 512
    assert max(b / a for a, b in zip(steps, steps[1:], strict=False)) <= 1.5 + 1e-9


def test_settings_are_used_exactly_as_they_are_written():
    for x in going.menu_for(question(range=(0.3, 7.7))).settings:
        assert float(f"{x:g}") == x


def test_a_range_that_takes_in_zero_is_evenly_spaced():
    q = question(range=(-5, 5.5), space="linear")
    menu = going.menu_for(q)
    assert not menu.logarithmic and menu.settings[0] == -5 and menu.settings[-1] == 5.5
    out = going.go(q, Drawn(lambda x: 50 + 3 * x, spread=0.02), Ledger(None), runs=600)
    assert out.verdict in ("found", "known")


@pytest.mark.parametrize("bad", [[5], [9, 8], [1, 2, 3, 4], "wide", [8, "x"]])
def test_a_range_that_is_none_is_refused(bad):
    with pytest.raises(QuestionError, match="range"):
        question(range=bad)


def test_a_question_without_a_range_reads_as_it_did():
    q = question(range=None, fit_at=[1, 2, 3, 4], heldout_pool=[5])
    assert "range" not in q.to_dict()


# ---- the ledger ----------------------------------------------------------------------------------


def test_a_run_that_was_fitted_and_then_tested_is_reported():
    ledger = Ledger(None)
    going.go(question(), Drawn(lambda x: 4 * x**0.7), ledger, runs=400)
    assert ledger.verify() == [] and check_order(ledger, ".") == []
    seen = [e for e in ledger.entries if e["kind"] == "observations"]
    seen[1]["body"]["taken"][0] = seen[0]["body"]["taken"][0]  # a fitted run passed off as new
    seen[1]["hash"] = entry_hash(seen[1])
    found = check_order(ledger, ".")
    assert found and "had been fitted before" in found[0]


def test_the_chain_can_be_used_from_python(tmp_path):
    path = ask(tmp_path)
    chain = Chain(tmp_path / "lab")
    (asked,) = chain.run(Question.from_toml(path), going.Limits(runs=1000))
    assert asked.verdict == "found" and asked.files["table"].is_file()
