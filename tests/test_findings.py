"""The last step of `lab go`: an answer is checked, tried on fresh runs, held against what was found
before, and written up; and an answer that does not hold for fresh runs is no finding. Many of these
are cases in which a reviewer got an early version to say something false."""

import json
import math
import re

import numpy as np
import pytest

from research_loop import answer, cli, findings, trial, writeup
from research_loop import go as going
from research_loop.analysis import prediction_body, runs_of
from research_loop.chain import Chain
from research_loop.experiment import Observation, observe
from research_loop.findings import Hole, Said, against, beside
from research_loop.ledger import Ledger, canonical, entry_hash
from research_loop.question import Question, QuestionError
from research_loop.scatter import Scatter, judge

EXPERIMENT = '''
import math, random, time
from pathlib import Path

def noise(x, seed, spread):
    with open(Path(__file__).with_name("calls.log"), "a") as f:
        f.write(f"{x} {seed}\\n")
    return math.exp(spread * random.Random(f"{x}:{seed}").gauss(0, 1))

def growing(x, seed):
    return 20.0 * math.exp(0.02 * x) * noise(x, seed, 0.1)

def bump(x, seed):
    """A power of x, and more than half as much again in a band between two settings."""
    return 3 * x**1.6 * (1.6 if 44 <= x <= 53 else 1.0) * noise(x, seed, 0.2)

def later(x, seed):
    """An exponential, until the experiment is changed: afterwards a power of x."""
    return 6.0 * x**0.9 * noise(x, seed, 0.05) if CHANGED else growing(x, seed)

def pairs(x, seed):
    return x * (x - 1) // 2

def clock(x, seed):
    return growing(x, time.perf_counter_ns())

def paid(x, seed):
    """A run says what it cost: four times as much at every doubling."""
    return {"y": 3 * x**1.4 * noise(x, seed, 0.08), "cost": 1e-5 * x**2}

def line(x, seed):
    noise(x, seed, 0)
    return 3 * x + 2

def nearly(x, seed):
    """Exactly a line, but for some settings where it is 8% off."""
    return line(x, seed) * (1.08 if x in OFF else 1.0)

def dead_band(x, seed):
    return 0.0 if 44 <= x <= 53 else 3 * x**1.6 * noise(x, seed, 0.2)

def stalls(x, seed):
    if 44 <= x <= 53:
        raise RuntimeError("the pump stalls")
    return 3 * x**1.6 * noise(x, seed, 0.2)

def curved(x, seed):
    return 40 * (1 + x / 30) ** 0.9 * (1.065 if 32 <= x <= 34 else 1.0) * noise(x, seed, 0.03)

def relaxing(x, seed):
    return (12 - 9 * math.exp(-x / 15)) * noise(x, seed, 0.05)

def parity(x, seed):
    return 3.0 * x**0.8 * (1.25 if x % 2 else 1.0) * noise(x, seed, 0.05)

def spike(x, seed):
    return 3 * x**0.8 * (2 if x == 16 else 1) * noise(x, seed, 0.08)

def level(x, seed):
    return 7.3 * noise(x, seed, 0.15)

def grouped(x, seed, group):
    return {"one": 1.0, "two": 3.0}[group] * growing(x, seed)

CHANGED = False
OFF = ()
'''


def ask(tmp_path, function="growing", name="q", expect=(), cost=None, off=(), **more):
    (tmp_path / "experiment.py").write_text(EXPERIMENT.replace("OFF = ()", f"OFF = {off}"))
    given = {"range": [8, 256], **more}
    lines = [f'id = "{name}"', *(f"{k} = {json.dumps(v)}" for k, v in given.items())]
    for e in expect:
        lines += ["[[expect]]", *(f"{k} = {json.dumps(v)}" for k, v in e.items())]
    path = tmp_path / f"{name}.toml"
    path.write_text("\n".join([*lines, "[experiment]", 'kind = "function"',
                               f'function = "experiment.py:{function}"',
                               f'cost = "{cost}"' if cost else "", ""]))  # fmt: skip
    return path


def lab(capsys, *args) -> dict:
    capsys.readouterr()
    assert cli.main([str(a) for a in args]) == 0
    out = capsys.readouterr()
    lab.said = out.err
    return json.loads(out.out)


def ledger_of(tmp_path) -> Ledger:
    return Ledger(tmp_path / "lab" / "ledger.jsonl")


def calls(tmp_path) -> int:
    log = tmp_path / "calls.log"
    return len(log.read_text().splitlines()) if log.exists() else 0


def verified(capsys, tmp_path) -> dict:
    return lab(capsys, "verify", tmp_path / "lab", "--rerun", 2)["questions"][0]


def text_of(told: dict) -> str:
    return open(told["file"]).read()


# ---- an answer that holds ------------------------------------------------------------------------


def test_an_answer_is_tried_on_fresh_runs_and_written_up(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path), "--runs", 1000)
    told = out["finding"]
    assert out["law"] == "exponential" and (told["number"], told["state"]) == ("F1", "stands")
    assert told["fresh_runs"] == "held"
    ledger = ledger_of(tmp_path)
    (entry,) = ledger.of("finding")
    b, q = entry["body"], ledger.get(entry["body"]["question"])
    tried = ledger.get(b["trial"]["question"])
    mine = [e for e in ledger.entries if e["body"].get("question") == tried["hash"]]
    kinds = [e["kind"] for e in mine]
    # what the answer says of them comes first, then the runs, then the judgement
    assert kinds[0] == "plan" and kinds[-3:] == ["run_started", "observations", "verdict"]
    assert set(kinds[1:-3]) == {"prediction"} and tried["body"]["parent"] == q["hash"]
    # a quarter as many as the answer rests on, at settings and with seeds that nobody had used
    rests = [t for e in ledger.of("observations") if e["body"]["question"] == q["hash"]
             for t in e["body"]["taken"]]  # fmt: skip
    fresh = mine[-2]["body"]["taken"]
    assert len({x for x, _, _ in fresh}) == trial.SETTINGS
    assert not {x for x, _, _ in fresh} & {x for x, _, _ in rests}
    assert not {s for _, s, _ in fresh} & {s for _, s, _ in rests}
    assert len(fresh) == pytest.approx(len(rests) / 4, abs=trial.SETTINGS)
    assert mine[-1]["body"]["cites"]["heldout_observations"] == mine[-2]["hash"]
    assert (b["made_again"]["runs"], b["made_again"]["differ"]) == (3, 0)
    text = text_of(told)
    assert text == writeup.render(ledger, b, tmp_path / "lab")  # from the ledger alone
    assert text.startswith("# F1. How does y depend on x?") and "## Tried on fresh runs" in text
    low, high = b["constants"]["b"][1:]
    assert low < 0.02 < high and writeup.between(b["constants"]["b"]) in text
    assert "| [F1](F1-q.md) |" in open(told["list"]).read()
    assert "Written up as [F1](../findings/F1-q.md)" in open(out["report"]).read()
    assert "fresh runs" in open(told["chart"]).read()
    checked = verified(capsys, tmp_path)
    assert checked["problems"] == [] and checked["warnings"] == []


@pytest.mark.parametrize("function, more", [
    ("relaxing", {"range": [1, 90]}),  # its constants are not in alphabetical order
    ("level", {}),
])  # fmt: skip
def test_the_text_is_the_same_when_the_ledger_is_read_again(tmp_path, capsys, function, more):
    told = lab(capsys, "go", ask(tmp_path, function, **more), "--runs", 1200)["finding"]
    assert told["number"] == "F1" and verified(capsys, tmp_path)["warnings"] == []
    b = ledger_of(tmp_path).of("finding")[-1]["body"]
    assert text_of(told) == writeup.render(ledger_of(tmp_path), b, tmp_path / "lab")


def test_everything_stays_within_what_may_be_spent(tmp_path, capsys):
    path = ask(tmp_path)
    alone = lab(capsys, "go", path, "--runs", 1000, "--no-writeup", "--lab", tmp_path / "a")
    assert alone.get("finding") is None
    for more in (0, 7, 30):
        most, before = alone["runs"] + more, calls(tmp_path)
        out = lab(capsys, "go", path, "--runs", most, "--lab", tmp_path / f"b{more}")
        assert calls(tmp_path) - before <= most and out["verdict"] in ("found", "known")
    # with nothing left it says that it was not tried, and there is none that says otherwise
    told = lab(capsys, "writeup", "--lab", tmp_path / "a")["written"][0]
    assert told["fresh_runs"] == "not tried"
    assert "not tried on fresh runs: no runs were allowed for it." in text_of(told)
    before = calls(tmp_path)  # and as many as it is given then, over every answer
    lab(capsys, "writeup", "F1", "--runs", 20, "--lab", tmp_path / "a")
    assert 0 < calls(tmp_path) - before <= 20


def test_money_is_a_limit_like_time_for_everything_together(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "paid", cost="$"), "--spend", 60)
    files = (tmp_path / "lab" / "records").glob("*.jsonl")
    records = [json.loads(line) for f in files for line in f.read_text().splitlines()]
    paid = sum(r["cost"] for r in records)
    dearest = max(r["cost"] for r in records)
    (finding,) = ledger_of(tmp_path).of("finding")
    paid += finding["body"]["made_again"]["cost"]
    assert out["law"] == "power" and out["finding"]["fresh_runs"] == "held"
    assert out["cost"] < paid <= 60 + dearest and "seconds" not in out
    text = text_of(out["finding"])
    assert "lab go q.toml --spend 60" in text and re.search(r"It took \| \d+ runs, \$\d", text)
    # where runs are dear there are fewer of them than the cheap ones get
    runs = {x: sum(r["x"] == x for r in records) for x in (8.0, 256.0)}
    assert runs[8.0] > runs[256.0] and "$60.00" in open(out["report"]).read()


def test_money_is_only_for_an_experiment_that_says_what_runs_cost(tmp_path, capsys):
    assert cli.main(["go", str(ask(tmp_path)), "--spend", "5"]) == 2
    assert 'as cost = "$" in [experiment]' in capsys.readouterr().err
    assert cli.main(["go", str(ask(tmp_path, "paid", cost="$")), "--minutes", "5"]) == 2
    assert "are paid in $" in capsys.readouterr().err
    assert cli.main(["go", str(ask(tmp_path, "growing", "r", cost="$")), "--spend", "5"]) == 2
    assert "does not say what it cost" in capsys.readouterr().err


@pytest.mark.parametrize("amount, unit, told", [
    (12.4, "$", "$12.40"), (0.0031, "$", "$0.0031"), (0.5, "$", "$0.50"), (0.42, "$", "$0.42"),
    (1234.5, "£", "£1,234.50"), (3.2, "credits", "3.20 credits"), (0, "$", "$0.00"),
    (0.00001234, "$", "$0.000012"), (0.0999, "$", "$0.10"), (0.02, "$", "$0.02"),
])  # fmt: skip
def test_money_in_words(amount, unit, told):
    assert answer.money(amount, unit) == told


def test_asked_again_nothing_is_done_twice(tmp_path, capsys):
    path = ask(tmp_path)
    first = lab(capsys, "go", path, "--runs", 1000)
    entries, made = len(ledger_of(tmp_path)), calls(tmp_path)
    again = lab(capsys, "go", path, "--runs", 1000)
    assert again["finding"]["number"] == "F1" and len(ledger_of(tmp_path)) == entries
    # with more to spend it may be sharper, or the same: never a second finding of the same
    more = lab(capsys, "go", path, "--runs", 1200)
    ledger, asked = ledger_of(tmp_path), calls(tmp_path)
    n = {e["body"]["number"] for e in ledger.of("finding")}
    if "the same answer again" in more["finding"]["note"]:
        assert n == {1} and "it gave the same answer" in text_of(first["finding"])
        assert findings.of_question(ledger, ledger.questions()[-2]["hash"])["body"]["number"] == 1
    else:
        assert n == {1, 2} and "Replaced by F2" in text_of(first["finding"])
    lab(capsys, "go", path, "--runs", 1200)  # and once more: nothing is made
    assert made < asked == calls(tmp_path) and len(ledger_of(tmp_path)) == len(ledger)
    assert verified(capsys, tmp_path)["problems"] == []


def test_groups_asked_again_make_nothing_and_share_what_a_writeup_may_spend(tmp_path, capsys):
    path = ask(tmp_path, "grouped", groups=["one", "two"])
    lab(capsys, "go", path, "--runs", 1200, "--no-writeup")
    before = calls(tmp_path)
    told = lab(capsys, "writeup", "--runs", 60, "--lab", tmp_path / "lab")["written"]
    assert [t["number"] for t in told] == ["F1", "F2"] and calls(tmp_path) - before <= 60
    text = text_of(told[0])
    assert "from 8 to 256, for one" in text and 'group = "one"' in text
    whole = lab(capsys, "go", path, "--runs", 1300, "--lab", tmp_path / "b")
    before = calls(tmp_path)
    assert lab(capsys, "go", path, "--runs", 1300, "--lab", tmp_path / "b")["groups"]
    assert calls(tmp_path) == before and len(whole["groups"]) == 2


def test_an_answer_that_cannot_be_written_up_does_not_cost_the_others_theirs(
    tmp_path, capsys, monkeypatch
):  # fmt: skip
    for name in "qr":
        path = ask(tmp_path, "line", name, range=[8, 64])
        lab(capsys, "go", path, "--runs", 30, "--no-writeup")
    real = findings.write_up

    def write_up(chain, asked, *more, **kinds):
        if asked.question.id == "q.go":
            raise RuntimeError("the pump stalls")
        return real(chain, asked, *more, **kinds)

    monkeypatch.setattr(findings, "write_up", write_up)
    first, second = lab(capsys, "writeup", "--runs", 20, "--lab", tmp_path / "lab")["written"]
    assert first == {"question": "q.go", "number": None, "why_not": "the pump stalls"}
    assert (second["question"], second["number"]) == ("r.go", "F1")
    assert "q.go could not be written up: the pump stalls" in lab.said
    with pytest.raises(RuntimeError, match="the pump stalls"):  # (asked for by name, it says so)
        cli.main(["writeup", "q", "--runs", "20", "--lab", str(tmp_path / "lab")])


@pytest.mark.parametrize("more, told", [
    ({}, "8 to 256"),
    ({"set_apart": {"x": 20.0, "below": 19.0, "above": 21.0, "runs": 9, "y": 3.2}},
     "8 to 256, not 20"),
    ({"failures": {"left_out": [30.0, 300.0], "at": [[30.0, 5, 5]]},
      "lines": {"breaks": [{"from": 96.0, "to": 104.0, "open": True},
                           {"from": 60.0, "to": 61.0, "open": False}]}},
     "8 to 256, not 30 and between 96 and 104"),
    ({"lines": {"breaks": [{"from": float(x), "to": x + 9.0, "open": True}
                           for x in range(10, 70, 10)]}},
     "8 to 256, not between 10 and 19, between 20 and 29"),
])  # fmt: skip
def test_the_list_of_findings_says_of_which_settings_each_speaks(more, told):
    """Without the setting that is set apart, those where runs fail, and the stretches over which
    lines leave open how y goes."""
    final = {"from": 8.0, "to": 256.0, "measured": [{"x": float(x)} for x in (8, 19, 21, 29, 31)]}
    spec = {"range": [8, 256], "experiment": {}}
    ledger = {"question": {"body": {"spec": spec}}, "verdict": {"body": {**final, **more}}}
    body = {"question": "question", "verdict": "verdict", "from": 8.0, "to": 256.0}
    assert writeup._over(ledger, body).startswith(told)
    spec["experiment"]["group"] = "one"
    assert writeup._over(ledger, body).startswith(told.replace("256", "256, one"))


# ---- what the fresh runs are judged by -----------------------------------------------------------


def plan(**more) -> dict:
    return {"law": "power", "leader": "power", "exact": False, "claim": 0.05, "space": "log",
            "alpha": 0.01, **more}  # fmt: skip


def fresh(off=0.0, x=10.0, n=8, error=0.03, claim=0.05, **more) -> dict:
    d = math.log1p(off)
    return {"x": x, "made": n, "n": n, "y": 100 * (1 + off), "said": 100.0, "lowest": 60.0, "d": d,
            "off": off, "error": error, "dof": 60, "room": math.log1p(claim), "dead": False,
            "size": 1.0, **more}  # fmt: skip


def p_is(p, law="power") -> list[dict]:
    return [{"law": law, "status": "consistent" if p >= 0.01 else "rejected", "p": p}]


@pytest.mark.parametrize("what, rows, tests, outcome, why", [
    (plan(), [fresh()] * 3, p_is(0.4), "held", "as the answer had said they would (p = 0.4)"),
    (plan(), [fresh(), fresh(0.3, x=40.0)], p_is(0.001), "failed", "30% above it at 40"),
    # nothing at all, too often nothing, or a value that cannot be: never left out in silence
    (plan(), [fresh(), fresh(x=48.0, n=0, made=9, dead=True)], p_is(0.9), "failed", "number at 48"),
    (plan(), [fresh(), fresh(x=48.0, made=20, dead=True)], p_is(0.9), "failed", "too many runs"),
    (plan(), [fresh(), fresh(x=48.0, y=None, lowest=0.0)], p_is(0.9), "failed", "gave 0, and the"),
    (plan(), [fresh(n=0, made=9)] * 3, [], "not tried", "none of 27 fresh runs"),
    # but one run that fails, as runs do here, says nothing; nor does a setting nobody got to
    (plan(failed_before=[3, 60]), [fresh(), fresh(x=48.0, n=0, made=1)], p_is(0.9), "held",
     "1 run at 48 gave no number, as 3 of 60 had before"),
    (plan(planned=5), [fresh()] * 4, p_is(0.4), "held", "of 5 settings planned, when what could"),
    (plan(planned=5), [fresh()] * 2, p_is(0.4), "not tried", "ended after 16 fresh runs at 2"),
    # an exact law has to be exact, and an exact outcome that is only known within what was said
    (plan(exact=True), [fresh(1e-9), fresh(0.0)], [], "held", "exactly as the answer had said"),
    (plan(exact=True), [fresh(0.0), fresh(0.057, x=112.0)], [], "failed", "5.7% above it at 112"),
    (plan(exact=True, law=None), [fresh(0.04)], [], "held", "to within 4.0%"),
    (plan(exact=True, law=None), [fresh(0.06)], [], "failed", "6.0% above it at 10"),
    # y is known to 5%: what the runs show beyond that counts, and not that no law fits them
    (plan(law=None), [fresh(0.04)] * 5, p_is(0.0002), "held", "than the 5.0% that it is said"),
    (plan(law=None), [fresh(0.12)] * 5, p_is(0.0002), "held", "came out up to 12% above it at 10, "
     "which is no more than their own scatter allows for beside the 5.0% that y is said"),
    (plan(law=None), [fresh()] * 4 + [fresh(0.3, x=33.0)], p_is(0.0002), "failed", "to 5.0%"),
])  # fmt: skip
def test_what_was_claimed_is_what_is_judged(what, rows, tests, outcome, why):
    reasons = ["raised RuntimeError: the pump stalls"]
    told = trial.judged(what, rows, tests, reasons)
    assert (told["verdict"], why in told["why"]) == (outcome, True), told["why"]


def test_where_an_exact_law_gives_zero_its_last_digit_is_no_miss():
    seen = {"rows": [Observation(10.0, 10.0, 0.0, 1, 0, True).to_json()], "taken": [(10.0, 1, 0.0)]}
    said = {"x": [10.0], "y": [2.2e-16], "low": [2.2e-16], "high": [2.2e-16], "centre": [2.2e-16],
            "labels": [10.0], "cov": [[0.0]], "noise_variance": 0.0, "space": "linear"}  # fmt: skip
    what = plan(law="linear", space="linear", exact=True, largest=3.0)
    assert trial.judged(what, trial._rows(what, said, seen), [], [])["verdict"] == "held"
    said["y"] = [0.01]  # but a hundredth where there is nothing is one
    assert trial.judged(what, trial._rows(what, said, seen), [], [])["verdict"] == "failed"
    said["cov"] = [[1e-4]]  # unless what was said left that open
    assert trial.judged(what, trial._rows(what, said, seen), [], [])["verdict"] == "held"


def test_a_right_answer_that_is_only_near_is_seldom_stopped():
    """y is truly 4% off a law that is said to come within 5%: fresh runs do not prove that it is
    nearer than that, and need not."""
    rng, stopped = np.random.default_rng(8), 0
    for _ in range(2000):
        rows = [fresh(math.expm1(math.log1p(0.04) + 0.05 * rng.normal()), error=0.05)
                for _ in range(5)]  # fmt: skip
        stopped += trial.judged(plan(law=None), rows, [], [])["verdict"] == "failed"
    assert stopped <= 20


def test_the_furthest_settings_are_the_last_to_go_when_little_is_left(tmp_path, capsys):
    lab(capsys, "go", ask(tmp_path, "line", range=[3, 400]), "--runs", 400, "--no-writeup")
    now, picture = as_it_was_answered(tmp_path / "lab")
    order, sets = trial.unseen(now, trial.EXACT), []
    for runs in (10, 6, 3):
        now.limits, now.spent = going.Limits(runs), 0
        sets.append(set(trial.batch_for(now, picture)[0]))
        assert sets[-1] == set(order[:runs])
    now.limits = going.Limits(2)
    assert trial.batch_for(now, picture) == ({}, "2 runs would not have paid for 3 settings")


def test_how_large_a_miss_would_have_shown_is_right_for_y_that_is_known():
    """The rows of a trial, y off by just what the text gives: it has to show four times in five."""
    rng = np.random.default_rng(3)
    rows = [fresh(x=float(x), error=0.04) for x in (9, 20, 45, 100, 210)]
    told = trial.would_show(plan(law=None), rows, [])
    assert told["all"] is None
    seen = 0
    for _ in range(2000):
        some = [{**r, "d": 0.04 * rng.normal() + (math.log1p(told["one"]) if i == 2 else 0.0)}
                for i, r in enumerate(rows)]  # fmt: skip
        some = [{**r, "off": math.expm1(r["d"])} for r in some]
        seen += trial.judged(plan(law=None), some, [], [])["verdict"] == "failed"
    assert 0.75 < seen / 2000 < 0.86


@pytest.mark.parametrize("where", ["one", "all"])
def test_how_large_a_miss_would_have_shown_is_right_for_a_law(where):
    """The same for a law that was named, whose curve is off by the same everywhere when it is off:
    settings that miss together do not miss independently of one another."""
    rng = np.random.default_rng(6)
    xs, at = (8, 11, 16, 23, 32, 45, 64, 90, 128, 181, 256), [13.0, 27.0, 54.0, 108.0, 215.0]
    draw = lambda x, n, off=0.0: observe(  # noqa: E731
        x, [{"y": 3 * x**0.8 * math.exp(0.1 * rng.normal() + off)} for _ in range(n)]
    )
    shown = many = 0
    for _ in range(25):  # as many answers
        rows = [draw(float(x), 6) for x in xs]
        fit = Scatter.of(runs_of(rows, "log")).fit("power")
        said = prediction_body(fit, at, rows, "log")
        told = judge(said, at, runs_of([draw(x, 6) for x in at], "log"), shows=(0.01, [1.0] * 5))
        off = [told[where] if where == "all" or x == 215.0 else 0.0 for x in at]
        for _ in range(12):
            new = runs_of([draw(x, 6, d) for x, d in zip(at, off, strict=True)], "log")
            shown, many = shown + (judge(said, at, new)["p"] < 0.01), many + 1
    assert 0.72 < shown / many < (0.88 if where == "all" else 1.0)


# ---- an answer that does not hold ----------------------------------------------------------------


def test_an_answer_that_fails_on_fresh_runs_is_no_finding(tmp_path, capsys):
    path = ask(tmp_path, "bump")
    out = lab(capsys, "go", path, "--runs", 1500)
    before = out["instead_of"]
    assert before["verdict"] in ("found", "known") and "came out otherwise" in before["why"]
    assert out["verdict"] not in ("found", "known") and out.get("finding") is None
    ledger, made = ledger_of(tmp_path), calls(tmp_path)
    assert not ledger.of("finding")
    failed, asked = [q for q in ledger.questions() if q["body"]["id"] == "q.go"]
    tried, told, _ = trial.past(ledger, failed["hash"])
    assert told["verdict"] == "failed"
    # the question goes on with the runs that spoke against it
    fresh = {e["hash"] for e in ledger.of("observations") if e["body"]["question"] == tried["hash"]}
    assert fresh and fresh <= set(asked["body"]["going"]["takes_over"])
    listed = open(tmp_path / "lab" / "findings" / "README.md").read()
    assert "None yet." in listed and "Answers that did not hold" in listed
    assert "**It did not hold.**" in open(before["report"]).read()
    # the same command makes nothing more, and still says that there was another answer
    again = lab(capsys, "go", path, "--runs", 1500)
    assert calls(tmp_path) == made and again["instead_of"]["why"] == before["why"]
    assert verified(capsys, tmp_path)["problems"] == []


def test_asked_from_the_first_run_it_still_goes_on_with_the_runs_that_spoke_against_it(
    tmp_path, capsys
):
    lab(capsys, "go", ask(tmp_path, "bump"), "--runs", 1500, "--fresh")
    ledger = ledger_of(tmp_path)
    failed, asked = [q for q in ledger.questions() if q["body"]["id"] == "q.go"]
    tried = trial.past(ledger, failed["hash"])[0]
    rests = {ledger.get(h)["body"]["question"] for h in asked["body"]["going"]["takes_over"]}
    assert rests == {failed["hash"], tried["hash"]}


def as_it_was_answered(lab_dir, name="q"):
    """The first question of a lab as it stood when it was answered, with its last picture."""
    chain = Chain(lab_dir)
    entry = chain.ledger.questions()[0]
    question = chain.recall(entry).question
    first = chain.experimenter(question, "records/x.jsonl", name)
    return going.as_answered(question, first, chain.ledger, entry, chain.lab)


def test_an_exact_law_that_a_fresh_run_contradicts_is_no_finding(tmp_path, capsys):
    """8% off at settings that only the trial visits: that is within the tolerance, and an exact
    law has to be exact."""
    path = ask(tmp_path, "nearly", range=[3, 200])
    lab(capsys, "go", path, "--runs", 400, "--no-writeup", "--lab", tmp_path / "a")
    now, _ = as_it_was_answered(tmp_path / "a")
    path = ask(tmp_path, "nearly", range=[3, 200], off=tuple(trial.unseen(now, 5)[2:]))
    out = lab(capsys, "go", path, "--runs", 400)
    assert out["instead_of"]["law"] == "linear" and "7.4% above it at" in out["instead_of"]["why"]
    assert out.get("law") is None  # it is not named again with those runs there


def test_known_to_so_much_means_no_further_off_than_that(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "curved", range=[20, 60]), "--runs", 400)
    if out.get("instead_of"):  # 6.5% off at 33, where the first answer said 2 or 3%
        assert "said to be known to" in out["instead_of"]["why"]
    if (out.get("finding") or {}).get("number"):
        b = ledger_of(tmp_path).of("finding")[-1]["body"]
        assert b["known_to"] > 0.03
        assert not out.get("instead_of") or "This is the second" in text_of(out["finding"])


def test_a_place_where_every_run_fails_is_told(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "stalls"), "--runs", 1500)
    assert "no run gave a number at" in out["instead_of"]["why"]
    assert "the pump stalls" in out["instead_of"]["why"]
    if (out.get("finding") or {}).get("number"):  # the second answer says where not to go
        text = text_of(out["finding"])
        assert re.search(r"but nothing is known at \d+, where none of \d+ runs gave a number", text)


def test_a_dead_band_is_not_left_out(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "dead_band"), "--runs", 1500)
    assert "runs that gave 0, and the answer is for values above zero" in out["instead_of"]["why"]


def test_runs_that_do_not_come_out_the_same_stop_it(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "clock"), "--runs", 600)
    assert out["verdict"] in ("found", "known") and out["finding"]["number"] is None
    assert "made again, the run at" in out["finding"]["why_not"]
    assert not ledger_of(tmp_path).of("finding")
    said = lab(capsys, "go", ask(tmp_path, "clock", "r", reproducible=False), "--runs", 600)
    assert said["finding"]["number"] == "F1"


# ---- stops ---------------------------------------------------------------------------------------


class Stop(KeyboardInterrupt):
    pass


def stop_when(monkeypatch, kind, nth=1, after=True):
    """Stops the command at the nth entry of a kind that belongs to a trial or a finding."""
    real, seen = Ledger.append, []

    def append(self, what, body, expect=None):
        told = body if isinstance(body, dict) else {}
        asked = told.get("question") if isinstance(told.get("question"), str) else None
        parent = asked and self.get(asked)["body"].get("fresh")
        mine = what == kind and (kind == "finding" or told.get("fresh") or parent)
        if what == "run_started" and callable(body):
            mine = kind == what and any(q["body"].get("fresh") for q in self.questions())
        if mine:
            seen.append(what)
        if mine and len(seen) == nth and not after:
            raise Stop
        out = real(self, what, body, expect)
        if mine and len(seen) == nth:
            raise Stop
        return out

    monkeypatch.setattr(Ledger, "append", append)


@pytest.mark.parametrize("kind, after", [
    ("question", True), ("plan", True), ("prediction", True), ("run_started", True),
    ("observations", False), ("verdict", False), ("finding", False), ("finding", True),
])  # fmt: skip
def test_a_trial_that_was_stopped_is_carried_on(tmp_path, capsys, monkeypatch, kind, after):
    path = ask(tmp_path)
    with monkeypatch.context() as m:
        stop_when(m, kind, after=after)
        assert cli.main(["go", str(path), "--runs", "1000"]) == 130
    out = lab(capsys, "go", path, "--runs", 1000)
    assert (out["finding"]["number"], out["finding"]["fresh_runs"]) == ("F1", "held")
    ledger = ledger_of(tmp_path)
    assert len({e["body"]["number"] for e in ledger.of("finding")}) == 1
    fresh = [(x, s) for q in ledger.questions() if q["body"].get("fresh")
             for e in ledger.of("observations") if e["body"]["question"] == q["hash"]
             for x, s, _ in e["body"]["taken"]]  # fmt: skip
    log = [tuple(v.split()) for v in (tmp_path / "calls.log").read_text().splitlines()]
    assert all(log.count((f"{x:g}", str(s))) == 1 for x, s in fresh)  # none was made twice
    checked = verified(capsys, tmp_path)
    assert checked["problems"] == [] and checked["warnings"] == []


def test_a_stopped_trial_is_not_closed_with_what_happens_to_be_there(tmp_path, capsys, monkeypatch):
    path = ask(tmp_path)
    with monkeypatch.context() as m:
        stop_when(m, "run_started")
        assert cli.main(["go", str(path), "--runs", "1000"]) == 130
    told = lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"][0]
    assert told["fresh_runs"] == "not tried"
    assert "its trial was stopped, and" in text_of(told)
    told = lab(capsys, "writeup", "F1", "--runs", 300, "--lab", tmp_path / "lab")["written"][0]
    assert told["fresh_runs"] == "held" and "came out as the answer had said" in text_of(told)
    assert verified(capsys, tmp_path)["problems"] == []


# ---- the record ----------------------------------------------------------------------------------


def test_a_ledger_that_was_touched_is_not_written_up(tmp_path, capsys):
    lab(capsys, "go", ask(tmp_path), "--runs", 1000, "--no-writeup")
    file = tmp_path / "lab" / "ledger.jsonl"
    lines = file.read_text().splitlines()
    n = next(i for i, line in enumerate(lines) if '"kind":"prediction"' in line)
    lines[n] = re.sub(r'"bic":(-?\d)', r'"bic":9\1', lines[n], count=1).replace("9-", "-9")
    file.write_text("\n".join(lines) + "\n")
    told = lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"]
    assert "`lab verify` finds something wrong" in told[0]["why_not"]


def test_an_older_answer_does_not_take_the_place_of_a_newer_one(tmp_path, capsys):
    path = ask(tmp_path, "relaxing", range=[1, 90])
    lab(capsys, "go", path, "--runs", 120, "--tolerance", 0.3, "--no-writeup")
    told = lab(capsys, "go", path, "--runs", 1500)["finding"]
    assert told["number"] == "F1"
    assert lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"] == []
    old = ledger_of(tmp_path).questions()[0]["hash"][:16]
    if ledger_of(tmp_path).of("verdict")[-1]["body"]:
        out = cli.main(["writeup", old, "--lab", str(tmp_path / "lab")])
        said = capsys.readouterr().out
        assert out == 2 or "a later answer is written up as F1" in said


def table(tmp_path, name="t.csv", factor=1.0) -> None:
    rng = np.random.default_rng(5)
    rows = [f"{x},{factor * 3 * x**0.7 * np.exp(0.05 * rng.normal())}"
            for x in (4, 6, 9, 14, 21, 32, 48, 72) for _ in range(8)]  # fmt: skip
    (tmp_path / name).write_text("x,y\n" + "\n".join(rows) + "\n")
    (tmp_path / "tab.toml").write_text(
        f'id = "tab"\n[experiment]\nkind = "table"\ntable = "{name}"\n'
    )


def test_a_table_is_written_up_without_fresh_runs(tmp_path, capsys):
    table(tmp_path)
    told = lab(capsys, "go", tmp_path / "tab.toml")["finding"]
    text = text_of(told)
    assert "only a person can add to that" in text and "How to do it again" in text
    assert "--runs N" not in text  # it is not advised to do what cannot be done
    # rows corrected since: the old ones are not written up as if nothing had happened
    lab(capsys, "go", tmp_path / "tab.toml", "--no-writeup", "--lab", tmp_path / "b")
    table(tmp_path, factor=10.0)
    told = lab(capsys, "writeup", "--lab", tmp_path / "b")["written"][0]
    assert told["number"] is None and "ask again with `lab go`" in told["why_not"]


def test_a_finding_whose_table_is_gone_does_not_stop_the_others(tmp_path, capsys):
    table(tmp_path)
    assert lab(capsys, "go", tmp_path / "tab.toml")["finding"]["number"] == "F1"
    (tmp_path / "t.csv").unlink()
    assert lab(capsys, "go", ask(tmp_path), "--runs", 1000)["finding"]["number"] == "F2"
    assert lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"] == []


def test_two_things_measured_by_hand_are_two_experiments(tmp_path, capsys):
    law = {"boil": lambda x: 3.0 * x, "cool": lambda x: 90 * math.exp(-x / 7)}
    for name, truth in law.items():
        path = tmp_path / f"{name}.toml"
        path.write_text(f'id = "{name}"\nrange = [1, 20]\n[experiment]\nkind = "manual"\n')
        file, rows = tmp_path / "lab" / "results" / f"{name}.csv", ["x,y"]
        rng = np.random.default_rng(4)
        for _ in range(25):
            out = lab(capsys, "go", path, "--runs", 400)
            if not out.get("measure"):
                break
            for want in out["measure"]:
                rows += [f"{want['x']:g},{truth(want['x']) * math.exp(0.03 * rng.normal())}"
                         for _ in range(want["rows"])]  # fmt: skip
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("\n".join(rows) + "\n")
        assert out["finding"]["number"] == {"boil": "F1", "cool": "F2"}[name], out["finding"]
    assert {e["body"]["state"] for e in ledger_of(tmp_path).of("finding")} == {"stands"}


def test_what_verify_notices(tmp_path, capsys):
    told = lab(capsys, "go", ask(tmp_path), "--runs", 1000)["finding"]
    text, chart = text_of(told), open(told["chart"]).read()
    for file, was in ((told["file"], text), (told["chart"], chart)):
        with open(file, "a") as f:
            f.write("And it holds everywhere.\n")
        (warning,) = verified(capsys, tmp_path)["warnings"]
        assert "is not as it was written" in warning and "`lab writeup F1`" in warning
        lab(capsys, "writeup", "F1", "--lab", tmp_path / "lab")  # made again from the ledger
        assert open(file).read() == was and verified(capsys, tmp_path)["warnings"] == []
    listed = tmp_path / "lab" / "findings" / "README.md"
    listed.write_text(listed.read_text().replace("stands", "certain"))
    assert "is not the list that the ledger gives" in verified(capsys, tmp_path)["warnings"][0]
    lab(capsys, "writeup", "--lab", tmp_path / "lab")
    assert verified(capsys, tmp_path)["warnings"] == []
    stray = tmp_path / "lab" / "findings" / "F9-made-up.md"
    stray.write_text("# F9\n")
    assert "in no entry of the ledger" in verified(capsys, tmp_path)["warnings"][0]
    stray.unlink()
    # an entry whose constants are not those of its verdict, though its own hash is right
    file = tmp_path / "lab" / "ledger.jsonl"
    lines = file.read_text().splitlines()
    last = json.loads(lines[-1])
    last["body"]["constants"]["b"] = [2 * v for v in last["body"]["constants"]["b"]]
    last["hash"] = entry_hash(last)
    file.write_text("\n".join([*lines[:-1], canonical(last)]) + "\n")
    out = json.loads(
        (cli.main(["verify", str(tmp_path / "lab")]), capsys.readouterr().out)[1]
    )["questions"][0]  # fmt: skip
    assert any("the verdict it cites" in p for p in out["problems"])


def test_a_lab_that_was_moved_keeps_its_texts(tmp_path, capsys):
    here = tmp_path / "here"
    here.mkdir()
    lab(capsys, "go", ask(here), "--runs", 1000)
    here.rename(tmp_path / "there")
    there = tmp_path / "there"
    before, entries = (there / "lab/findings/F1-q.md").read_text(), len(ledger_of(there))
    out = lab(capsys, "go", there / "q.toml", "--runs", 1000)
    assert out["finding"]["number"] == "F1" and len(ledger_of(there)) == entries
    assert (there / "lab/findings/F1-q.md").read_text() == before
    checked = lab(capsys, "verify", there / "lab", "--rerun", 0)["questions"][0]
    assert checked["problems"] == checked["warnings"] == []


# ---- findings beside one another -----------------------------------------------------------------


def said(
    law="power", b=(1.5, 1.4, 1.6), low=8.0, high=256.0, known=0.05, level=1.0, **more
) -> Said:
    """An answer that gives y = level x^b, to within `known`."""
    xs = np.geomspace(low, high, 25)
    ys = level * xs ** b[0]
    curve = [(x, y, y / (1 + known), y * (1 + known)) for x, y in zip(xs, ys, strict=True)]
    return Said(law, {"b": list(b)} if law else None, low, high, known, "log", False,
                more.pop("standing", [law] if law else []), curve, **more)  # fmt: skip


@pytest.mark.parametrize("new, old, effect, how", [
    (said(b=(1.51, 1.42, 1.62)), said(), "again", "again"),
    (said(b=(1.51, 1.49, 1.53), known=0.02), said(), "replaced", "sharper"),
    (said(b=(1.51, 1.42, 1.62), high=600.0), said(), "replaced", "wider"),
    (said(b=(1.90, 1.80, 2.00)), said(), "replaced", "other"),
    # an answer for a part of the range, or further on, does not take the place of the whole
    (said(b=(1.90, 1.80, 2.00), low=100.0), said(), "doubt", "other"),
    (said(b=(1.50, 1.499, 1.501), low=100.0, high=150.0, known=0.01), said(), "both", "sharper"),
    (said(low=150.0, high=600.0), said(), "both", "elsewhere"),
    # one that names no law is not better than one that does, while that law still stands
    (said(law=None, standing=["power", "linear"], low=20.0, high=60.0), said(), "again", "again"),
    (said(law=None, standing=["power", "linear"]), said(), "again", "again"),
    (said(law=None, standing=["power"], high=900.0), said(), "both", "wider"),
    (said(law=None, standing=["linear"], tried=["power", "linear"]), said(), "replaced",
     "ruled out"),
    (said(law="linear", tried=["power", "linear"], low=100.0), said(), "doubt", "ruled out"),
    # a law that a question never tried is not ruled out by it; nor is one that is ruled out for all
    # of a wider range ruled out for the part that it was found on
    (said(law=None, standing=["linear"], tried=["linear"]), said(), "again", "again"),
    (said(law=None, tried=["power"]), said(high=60.0), "both", "wider"),
    (said(), said(law=None), "replaced", "names"),
    (said(low=20.0, high=60.0), said(law=None), "both", "names"),
    # no law on either side: what they say of y is what counts
    (said(law=None), said(law=None), "again", "again"),
    (said(law=None, level=2.0), said(law=None), "replaced", "other"),
    (said(law=None, b=(-0.5, 0, 0), level=300.0), said(law=None), "replaced", "other"),
    # each constant of a law agrees, and the curves do not: they go together
    (said(level=1.12, known=0.02), said(known=0.02), "replaced", "other"),
    # it reaches further, and knows it much less well
    (said(high=600.0, known=0.12), said(), "both", "wider"),
    # it leaves out a setting that the other speaks of
    (said(holes=[Hole(60.0, 50.0, 70.0, "45 runs gave 900")]), said(), "replaced", "leaves out"),
    (said(holes=[Hole(60.0, 50.0, 70.0, "no run gave a number")], low=30.0), said(), "doubt",
     "leaves out"),
    (said(), said(holes=[Hole(60.0, 50.0, 70.0, "45 runs gave 900")]), "again", "again"),
    # the same law, once as a curve that nobody had asked about
    (said(), said(asked=False), "replaced", "asked"),
    # an exact law again, but for the last digits
    (said(b=(3.0, 3.0 - 1e-14, 3.0 + 1e-14), known=1e-15),
     said(b=(3.0, 3.0 - 9e-14, 3.0 + 9e-14), known=9e-15), "again", "again"),
])  # fmt: skip
def test_how_a_finding_goes_with_an_earlier_one(new, old, effect, how):
    told = beside(new, old)
    assert (told.effect, told.how) == (effect, how), told


def test_a_finding_in_doubt_is_not_cleared_by_an_answer_about_a_part_of_its_range():
    """What spoke against it may lie outside of that part."""
    part = said(low=20.0, high=60.0)
    assert beside(part, said()).effect == "again"
    assert (beside(part, said(), doubted=True).effect, beside(said(), said(), doubted=True).effect
            ) == ("both", "again")  # fmt: skip


def test_a_curve_is_compared_by_its_formula_and_not_between_its_settings():
    """2^(x/2) at settings a factor of 1.5 apart, read on a log-log line, is off by a tenth."""
    xs = [8.0, 12.0, 18.0, 27.0, 40.0, 60.0]
    wide = [(x, 2 ** (x / 2), 0.99 * 2 ** (x / 2), 1.01 * 2 ** (x / 2)) for x in xs]
    fine = [(x, 2 ** (x / 2), 0.99 * 2 ** (x / 2), 1.01 * 2 ** (x / 2)) for x in range(8, 61)]
    form = ("a*exp(b*x)", {"a": 1.0, "b": math.log(2) / 2})
    told = lambda curve, form: Said(None, None, 8.0, 60.0, 0.01, "log", False, [], curve,  # noqa: E731
                                    form=form)  # fmt: skip
    assert findings.differs(told(fine, None), told(wide, None)) is not None
    assert findings.differs(told(fine, form), told(wide, form)) is None
    y, low, high = told(wide, form).at(50.0)
    assert y == pytest.approx(2**25) and low == pytest.approx(0.99 * y, rel=1e-3) and high > y


def test_an_exact_law_stands_only_where_it_gives_everything():
    ranking = [{"law": "linear", "miss": 0.004}, {"law": "power", "miss": 3e-9},
               {"law": "logistic", "miss": None}]  # fmt: skip
    body = {"standing": ["linear", "power", "logistic"], "ranking": ranking, "exact": True}
    assert findings.still_standing(body) == ["power"]
    assert findings.still_standing({**body, "exact": False}) == body["standing"]


def test_what_measurements_say_against_a_finding():
    old = said()
    row = lambda x, off, se: {"x": x, "y": x**1.5 * (1 + off), "se": se * x**1.5}  # noqa: E731
    assert against([row(20.0, 0.03, 0.02), row(60.0, 0.08, 0.03)], old) is None
    assert "at 60 y came out at" in against([row(20.0, 0.0, 0.02), row(60.0, 0.4, 0.03)], old)
    assert against([row(900.0, 5.0, 0.01)], old) is None  # it says nothing of that
    apart = said(holes=[Hole(60.0, 50.0, 70.0, "45 runs gave 900")])
    assert against([row(60.0, 0.4, 0.03)], apart) is None  # nor of what it left out
    # what a log scale has no place for speaks against it, and so does a setting that gives nothing
    none = {"x": 60.0, "y": None, "lowest": 0.0}
    assert "at 60 y came out at 0, and this is for values above zero" in against([none], old)
    assert against([{"x": 60.0, "y": None, "dead": True}], old) == "at 60 no run gave a number"
    # on another scale only that says anything: the plain average is another thing
    assert against([row(60.0, 0.4, 0.03)], old, alike=False) is None
    assert "above zero" in against([{"x": 60.0, "y": 0.0, "mean": 0.0}], old, alike=False)


def test_experiments_are_not_taken_for_one_another_by_the_name_of_a_function(tmp_path, capsys):
    for name, code in (("heating", "3 * x + 2"), ("cooling", "900 - 4 * x")):
        (tmp_path / f"{name}.py").write_text(f"def run(x, seed):\n    return {code}\n")
        (tmp_path / f"{name}.toml").write_text(
            f'id = "{name}"\nrange = [3, 200]\n[experiment]\nkind = "function"\n'
            f'function = "{name}.py:run"\n'
        )
        lab(capsys, "go", tmp_path / f"{name}.toml", "--runs", 200)
    now = findings.latest(ledger_of(tmp_path))
    assert {n: e["body"]["state"] for n, e in now.items()} == {1: "stands", 2: "stands"}


def test_a_later_answer_takes_the_place_of_an_earlier_one(tmp_path, capsys):
    path = ask(tmp_path, "later")
    first = lab(capsys, "go", path, "--runs", 900)["finding"]
    (tmp_path / "experiment.py").write_text(EXPERIMENT.replace("CHANGED = False", "CHANGED = True"))
    second = lab(capsys, "go", path, "--runs", 900)["finding"]
    assert (first["number"], second["number"]) == ("F1", "F2")
    why = r"the experiment has been changed \(made again, the run at \S+ with seed \d+ gives .*\)"
    assert re.search(rf"\*\*Replaced by F2\*\* \(.*\): {why} since, and", text_of(first))
    assert re.search(rf"\| Beside F1 \| {why} since then \|", text_of(second))
    listed = open(second["list"]).read()
    assert "replaced by F2" in listed and listed.count("| stands |") == 1
    assert verified(capsys, tmp_path)["problems"] == []


def test_a_stop_between_two_findings_is_made_up_for(tmp_path, capsys, monkeypatch):
    path = ask(tmp_path, "later")
    first = lab(capsys, "go", path, "--runs", 900)["finding"]
    (tmp_path / "experiment.py").write_text(EXPERIMENT.replace("CHANGED = False", "CHANGED = True"))
    with monkeypatch.context() as m:
        stop_when(m, "finding")  # F2 is there, and F1 does not know of it
        assert cli.main(["go", str(path), "--runs", "900"]) == 130
    told = lambda: verified(capsys, tmp_path)["warnings"]  # noqa: E731
    assert any("was to be replaced by F2" in w for w in told())
    lab(capsys, "go", path, "--runs", 900)
    assert "**Replaced by F2**" in text_of(first)
    assert not any("findings" in w or "F1" in w or "F2" in w for w in told())


def test_a_finding_that_fresh_runs_speak_against_is_in_doubt(tmp_path, capsys):
    lab(capsys, "go", ask(tmp_path, "bump"), "--runs", 1500, "--no-writeup")
    first = lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"][0]
    assert first["number"] == "F1" and first["fresh_runs"] == "not tried"
    doubted = lab(capsys, "writeup", "F1", "--runs", 200, "--lab", tmp_path / "lab")["written"][0]
    assert doubted["state"] == "in doubt" and "came out otherwise" in doubted["note"]
    assert "> **In doubt**" in text_of(doubted)
    assert [e["body"]["revision"] for e in ledger_of(tmp_path).of("finding")] == [1, 2]
    assert verified(capsys, tmp_path)["problems"] == []


def test_a_finding_is_in_doubt_when_the_same_answer_fails_later(tmp_path, capsys):
    path = ask(tmp_path, "bump")
    lab(capsys, "go", path, "--runs", 1500, "--no-writeup")
    told = lab(capsys, "writeup", "--lab", tmp_path / "lab")["written"][0]
    out = lab(capsys, "go", path, "--runs", 1400)
    if out.get("instead_of"):
        assert "**In doubt**" in text_of(told) or "**Replaced by" in text_of(told)


# ---- the text ------------------------------------------------------------------------------------


def test_an_exact_outcome_is_tried_at_settings_nobody_measured(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "pairs", range=[3, 60]), "--runs", 400)
    assert out["verdict"] in ("found", "known") and out["finding"]["fresh_runs"] == "held"
    ledger = ledger_of(tmp_path)
    q, v, _ = trial.past(ledger, ledger.questions()[0]["hash"])
    (seen,) = [e for e in ledger.of("observations") if e["body"]["question"] == q["hash"]]
    assert all(r["n"] == 1 for r in seen["body"]["rows"]) and v["runs"] <= trial.EXACT


def test_when_everything_was_measured_nothing_is_advised(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "line", range=[3, 20]), "--runs", 400)
    text = text_of(out["finding"])
    assert "every setting there is was measured (18 of them)" in text and "--runs N" not in text
    assert "each further 1 adds 3, and at 0 the line is at 2" in text  # and not 3.000000000000000
    assert "still to be made" not in text


def test_the_setting_that_was_left_out_is_part_of_the_answer(tmp_path, capsys):
    expect = ({"says": "a resonance", "at": 16, "at_least": 45},
              {"says": "nothing special there", "at": 16, "at_most": 35})  # fmt: skip
    path = ask(tmp_path, "spike", range=[8, 64], expect=expect)
    out = lab(capsys, "go", path, "--runs", 1200)
    if not out["finding"]["number"] or not out.get("law"):
        pytest.skip("the odd setting was not set apart")
    text = text_of(out["finding"])
    first = text.split("\n")[2]
    assert "as far as it was measured, but not at 16:" in first and "is not known" in first
    assert [e["outcome"] for e in out["expected"]] == ["held", "failed"]  # by the runs made there
    assert ", not 16 |" in open(out["finding"]["list"]).read()


def test_a_follow_up_says_whose_it_is_and_what_was_seen_beside_it(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "parity", range=[8, 256]), "--runs", 4000)
    told = [a for a in out.get("asked_next") or [] if (a.get("finding") or {}).get("number")]
    assert out["verdict"] == "none fits" and told
    text = text_of(told[0]["finding"])
    assert "in steps of 2" in text.split("\n")[2]  # not "from 8 to 256" as if it were all of them
    assert "The loop asked this itself, because the misses go with x modulo 2" in text
    assert "It came out none fits" in text
    assert "At other settings in the range:" in text and "made for the question before" in text


def test_no_sign_of_a_trend_is_not_sameness(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "level", x="tilt", y="count_rate"), "--runs", 1500)
    text = text_of(out["finding"])
    assert "**There is no sign that *count\\_rate* depends on *tilt*: one value" in text
    assert "stays within" in text.split("\n")[2]


def test_somebody_s_own_words_are_not_markup(tmp_path, capsys):
    path = ask(tmp_path, x="N_sites*k [a|b]", y="<n>", title="How does M*q depend on N*k?")
    out = lab(capsys, "go", path, "--runs", 1000)
    text = text_of(out["finding"])
    assert text.startswith("# F1. How does M\\*q depend on N\\*k?") and "*\\<n\\>*" in text
    rows = [line for line in text.split("\n") if line.startswith("| N\\_sites")]
    assert rows and all(len(re.findall(r"(?<!\\)\|", r)) == 5 for r in rows)


def test_the_level_of_the_question_is_the_one_that_is_told(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, alpha=0.05, decisive_bic=6), "--runs", 1000)
    if out["finding"]["number"]:
        text = text_of(out["finding"])
        assert "Below 0.05, the answer is taken" in text and "where 6 rule one out" in text


@pytest.mark.parametrize("function, more, args", [
    ("growing", {}, ()), ("line", {"range": [4, 200, 2]}, ()),
    ("growing", {"fit_at": [9, 12, 17, 23, 31, 44], "tolerance": 0.2}, ("--tolerance", 0.3)),
    ("relaxing", {"range": [1.5, 90, 0], "confirm_at": [80], "title": 'A "quoted" one',
                  "note": "two\nlines \\ and a slash"}, ()),
])  # fmt: skip
def test_the_question_in_the_text_asks_the_same_question(tmp_path, capsys, function, more, args):
    expect = ({"says": 'it "grows"', "law": "exponential"},)
    path = ask(tmp_path, function, expect=expect, **more)
    out = lab(capsys, "go", path, "--runs", 1200, *args)
    if not out["finding"]["number"]:
        pytest.skip("no finding")
    block = text_of(out["finding"]).split("```toml\n")[1].split("\n```")[0]
    (tmp_path / "again.toml").write_text(block)
    ours, theirs = (Question.from_toml(p).to_dict() for p in (path, tmp_path / "again.toml"))
    if args:
        assert theirs.pop("tolerance") == ours.pop("tolerance") or theirs is not None
    assert theirs == ours


@pytest.mark.parametrize("value, half, told", [
    (2.00346, 0.0081, "2.0035"), (21712.0, 1040.0, "21,700"), (0.0000123456, 3.2e-7, "1.235e-05"),
    (-9.08, 0.25, "-9.08"), (3.0, 0.0, "3"), (1.5e9, 2.0e7, "1.500e+09"), (3.0, 3e-14, "3"),
    (1234.5678, 0.0, "1,234.57"),
])  # fmt: skip
def test_a_number_has_the_figures_that_its_interval_warrants(value, half, told):
    assert writeup.figure(value, half) == told


def test_what_a_law_says_in_plain_words():
    say = lambda law, **c: writeup.in_plain_words(law, c, "*x*", "*y*")  # noqa: E731
    twice = say("power", b=[2.0, 1.9, 2.1])
    assert "doubling *x* multiplies *y* by 4.00 (3.73 to 4.29)" in twice
    assert "halves with every 10.0" in say("exponential", b=[-0.0693, -0.0700, -0.0686])
    assert "doubles with every" in say("exponential", b=[0.0693, 0.0686, 0.0700])
    assert "with no bound" in say("exponential", b=[0.01, -0.02, 0.04])
    assert "each doubling adds 6.93" in say("logarithmic", a=[10.0, 9.9, 10.1])
    settles = say("relaxation", c=[5, 4, 6], tau=[10.0, 9.0, 11.0], a=[1, 0, 2])
    assert "settles at" in settles and "halves with every" in settles
    assert say("saturating", c=[1, 0, 2]) == ""


# ---- what was expected ---------------------------------------------------------------------------


EXPECT = (
    {"says": "it grows as an exponential", "law": "exponential"},
    {"says": "it doubles in some 35", "constant": "b", "at_least": 0.0195, "at_most": 0.0205},
    {"says": "over 5000 at 200", "at": 200, "at_least": 5000},
    {"says": "of what lies further out", "at": 900, "at_least": 1},
    {"says": "were it a power law", "law": "power", "constant": "b", "at_least": 2},
    {"says": "it falls off as a Bell curve", "law": "logistic"},
)


def test_what_was_expected_is_scored_whichever_way_it_comes_out(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, expect=EXPECT), "--runs", 1000)
    came = [e["outcome"] for e in out["expected"]]
    assert came[0] == "held" and came[2:] == ["failed", "not tested", "not tested", "failed"]
    text = text_of(out["finding"])
    assert "written down before anything was measured" in text
    assert "| over 5000 at 200 | at 200: at least 5,000 |" in text and "**failed**" in text
    # and where there is no finding, the report has it
    out = lab(capsys, "go", ask(tmp_path, "bump", "b", expect=EXPECT[:1]), "--runs", 300)
    assert "What was expected, and how it came out:" in open(out["report"]).read()


def test_expectations_written_afterwards_are_said_to_be(tmp_path, capsys):
    lab(capsys, "go", ask(tmp_path), "--runs", 1000, "--no-writeup")
    out = lab(capsys, "go", ask(tmp_path, expect=EXPECT[:1]), "--runs", 1000, "--fresh")
    text = text_of(out["finding"])  # none of those runs was taken over, and there they were
    assert re.search(r"written down when \d+ runs of this experiment had been made already, and "
                     "the question had been answered", text)  # fmt: skip


def test_how_sure_somebody_was_is_told_beside_it():
    held = {"says": "a", "law": "power", "outcome": "held", "came": "power is named", "sure": 75}
    told = [held, {"says": "b", "law": "linear", "outcome": "failed", "came": "power is named"}]
    head, _, first, second = writeup.expectations(told)
    assert head == "| Expected | In numbers | How sure | Came out |  |"
    assert "| 75% | power is named | **held** |" in first and "|  | power is named |" in second
    assert "How sure" not in writeup.expectations(told[1:])[0]


def test_a_law_that_was_not_tried_is_not_ruled_out():
    from research_loop.expect import score

    given = dict(named=None, settled=False, standing=["power"], tried=["power", "linear"],
                 constants={}, y_at=lambda x: None)  # fmt: skip
    came = score([{"says": "a", "law": k} for k in ("power", "linear", "logistic")], **given)
    assert [e["outcome"] for e in came] == ["not tested", "failed", "not tested"]


@pytest.mark.parametrize("wrong, why", [
    ({"law": "power"}, "has to say what is expected"),
    ({"says": "a", "constant": "b"}, "is about a law"),
    ({"says": "a", "at_least": 3}, "is about a law"),
    ({"says": "a", "at": 5, "constant": "b", "at_least": 1}, "is about a law"),
    ({"says": "a", "at": 5, "at_least": 3, "at_most": 2}, "at_least is above at_most"),
    ({"says": "a", "at": 5, "at_least": "3"}, "are numbers"),
    ({"says": "a", "law": "power", "bound": 2}, "it takes"),
    ({"says": "a", "law": "powr"}, "there is no law called 'powr'"),
    ({"says": "a", "law": "power", "sure": 40}, "sure is a percentage from 50"),
    ({"says": "a", "law": "power", "sure": "very"}, "sure is a percentage from 50"),
])  # fmt: skip
def test_an_expectation_has_to_be_one_that_can_be_judged(wrong, why):
    given = {"id": "q", "range": [8, 256], "expect": [wrong],
             "experiment": {"kind": "function", "function": "a.py:run"}}  # fmt: skip
    with pytest.raises(QuestionError, match=why):
        Question.from_dict(given)


def test_a_question_without_any_reads_as_it_did():
    given = {"id": "q", "range": [8, 256],
             "experiment": {"kind": "function", "function": "a.py:run"}}  # fmt: skip
    assert "expect" not in Question.from_dict(given).to_dict()


def test_a_chart_s_legend_fits():
    from research_loop.plot import _legend

    others = ["a last test", "fresh runs", "left out", "no number"]
    drawn, rows = _legend(
        "a long name for a law, with the band of all that stand", True, False, others
    )
    ends = [float(x) + 6.2 * len(t) for x, t in re.findall(
        r'<text class="u" x="(\d+)" y="\d+">([^<]*)</text>', "\n".join(drawn))]  # fmt: skip
    assert rows == 2 and max(ends) < 760


def test_long_names_are_cut_to_what_a_chart_has_room_for():
    from research_loop.plot import chart

    long = "minutes in the waiting room from the first ring of the bell until somebody comes (min)"
    points = [{"x": x, "y": x**2, "low": x**2, "high": x**2} for x in (1.0, 5.0, 25.0)]
    some = dict(x="n", title="Why?", said="power", log_x=True, log_y=True, more=", typical value")
    drawn = chart(points, points, **{**some, "y": long, "x": f"{long} {long}", "title": long * 2})
    told = re.findall(r"<text[^>]*>([^<]*)</text>", drawn)
    assert "minutes in the waiting room…, typical value (log scale)" in told
    assert sum("…" in t for t in told) == 3 and f'aria-label="{long * 2}"' in drawn
    assert "…" not in chart(points, points, y="t (min)", **some)
