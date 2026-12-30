"""The discovery loop end to end, through each kind of experiment: the ledger it writes, the
order it keeps, carrying on after a stop, and the report."""

import json
import math
import sys

import numpy as np
import pytest

from research_loop import cli
from research_loop.experiment import observe
from research_loop.ledger import Ledger, check_order
from research_loop.question import Question, QuestionError, split_table

EXPERIMENT = '''
import math, random

def run(x, seed):
    """An exponential, with a few percent of scatter that depends only on x and the seed."""
    return 20.0 * math.exp(0.05 * x) * math.exp(0.03 * random.Random(f"{x}:{seed}").gauss(0, 1))

def flaky(x, seed):
    return None if (x == 40 and seed == 1) else run(x, seed)

def survive(x, seed):
    """Yes or no, with probability 1 / (1 + e^(-0.5 (x - 10)))."""
    return random.Random(f"survive:{x}:{seed}").random() < 1 / (1 + math.exp(-0.5 * (x - 10)))

def events(x, seed):
    """A Poisson count with rate 3 x^0.7."""
    rng = random.Random(f"events:{x}:{seed}")
    rate, k, total = 3.0 * x ** 0.7, 0, rng.expovariate(1.0)
    while total < rate:
        k += 1
        total += rng.expovariate(1.0)
    return k

def sinking(x, seed):
    """A decaying signal read with constant absolute noise: it scatters more, in proportion,
    the smaller it gets."""
    return 100.0 * math.exp(-0.05 * x) + 1.2 * random.Random(f"sinking:{x}:{seed}").gauss(0, 1)

def wild(x, seed):
    """The exponential, but about one run in ten comes out three times too large."""
    rng = random.Random(f"wild:{x}:{seed}")
    return run(x, seed) * (3.0 if rng.random() < 0.1 else 1.0)
'''

QUESTION = """
id = "growth"
x = "size"
y = "time"
fit_at = [8, 10, 12, 16, 20, 24, 32]
heldout_pool = [40, 48, 64, 96]
repeats = 6
{extra}
[experiment]
{experiment}
"""


def _question(tmp_path, experiment: str, extra: str = "", name: str = "growth.toml"):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / name
    path.write_text(QUESTION.format(experiment=experiment, extra=extra))
    return path


def _ask(path, capsys, *more):
    capsys.readouterr()
    assert cli.main(["ask", str(path), *more]) == 0
    return json.loads(capsys.readouterr().out)


def test_a_function_experiment_is_run_analysed_and_reported(tmp_path, capsys):
    path = _question(tmp_path, 'kind = "function"\nfunction = "experiment.py:run"')
    summary = _ask(path, capsys, "--workers", "2")
    assert (summary["verdict"], summary["law"], summary["rounds"]) == ("found", "exponential", 1)
    lab = tmp_path / "lab"
    ledger = Ledger(lab / "ledger.jsonl")
    kinds = [e["kind"] for e in ledger.entries]
    assert kinds[:4] == ["question", "run_started", "observations", "plan"]
    assert kinds[-3:] == ["run_started", "observations", "verdict"]
    assert ledger.verify() == [] and check_order(ledger, lab) == []
    # every prediction was written before the held-out settings were measured
    held_run = ledger.of("run_started")[-1]
    assert all(p["seq"] < held_run["seq"] for p in ledger.of("prediction"))
    assert set(held_run["body"]["labels"]) <= {40.0, 48.0, 64.0, 96.0}
    verdict = ledger.of("verdict")[-1]["body"]
    assert verdict["final"] and all(v["agrees"] for v in verdict["robustness"])
    assert summary["runs"] == 6 * (7 + len(held_run["body"]["labels"]))
    report = (lab / "reports" / "growth-0.md").read_text()
    assert "**Verdict: found**: exponential" in report and "recorded before the run" in report
    # the records are made again and come out the same
    result = cli.verify_lab(lab, rerun=5)
    assert result["problems"] == [] and result["reruns"] == {"checked": 5, "identical": 5}
    # asked again, an answered question is not run again
    again = _ask(path, capsys)
    assert again["verdict"] == "found" and len(Ledger(lab / "ledger.jsonl")) == len(ledger)


def test_a_changed_record_fails_verify(tmp_path, capsys):
    path = _question(tmp_path, 'kind = "function"\nfunction = "experiment.py:run"')
    _ask(path, capsys)
    records = tmp_path / "lab" / "records" / "growth-0.jsonl"
    lines = records.read_text().splitlines()
    first = json.loads(lines[0])
    first["y"] *= 1.5
    records.write_text("\n".join([json.dumps(first), *lines[1:]]) + "\n")
    capsys.readouterr()
    assert cli.main(["verify", str(tmp_path / "lab")]) == 1


def test_a_run_that_fails_leaves_its_setting_out(tmp_path, capsys):
    path = _question(tmp_path, 'kind = "function"\nfunction = "experiment.py:flaky"')
    summary = _ask(path, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    held = ledger.of("observations")[-1]["body"]
    if any(row["x"] == 40 for row in held["rows"]):
        row = next(r for r in held["rows"] if r["x"] == 40)
        assert not row["complete"] and row["failed"] == 1
        tests = ledger.of("verdict")[-1]["body"]["tests"]
        assert all(40.0 in t["skipped"] for t in tests)
    assert summary["verdict"] in ("found", "inconclusive", "fragile")


def test_any_program_can_be_the_experiment(tmp_path, capsys):
    program = tmp_path / "sim.py"
    program.write_text(
        "import sys, json, math\n"
        "x, seed = float(sys.argv[1]), int(sys.argv[2])\n"
        "print('working...')\n"
        "print(json.dumps({'y': 3.0 * x + 5.0 + 0.02 * ((seed * 7919) % 11 - 5), 'seed': seed}))\n"
    )
    path = _question(
        tmp_path,
        f'kind = "command"\ncommand = "{sys.executable} sim.py {{x}} {{seed}}"',
        extra='laws = ["constant", "linear", "exponential"]',
    )
    summary = _ask(path, capsys, "--workers", "4")
    assert (summary["verdict"], summary["law"]) == ("found", "linear")
    assert cli.verify_lab(tmp_path / "lab", rerun=3)["reruns"]["identical"] == 3


def test_a_table_with_one_row_per_setting_is_judged_by_its_scatter(tmp_path, capsys):
    xs = [2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64, 96]
    rows = ["x,y"] + [f"{x},{27.0 * x**0.5 * (1 + 0.01 * ((x * 37) % 7 - 3)):.6f}" for x in xs]
    (tmp_path / "measured.csv").write_text("\n".join(rows) + "\n")
    path = tmp_path / "table.toml"
    path.write_text('id = "table"\n[experiment]\nkind = "table"\ntable = "measured.csv"\n')
    question = Question.from_toml(path)
    fit, held = split_table(xs)
    assert (list(question.fit_at), list(question.heldout_pool)) == (fit, held)
    assert max(xs) in held and len(fit) >= 4
    summary = _ask(path, capsys)
    assert (summary["verdict"], summary["law"], summary["runs"]) == ("found", "power", 0)
    verdict = Ledger(tmp_path / "lab" / "ledger.jsonl").of("verdict")[-1]["body"]
    assert all(t["errors"] == "scatter" for t in verdict["tests"] if t["status"] != "untested")
    assert "tested against the scatter" in (tmp_path / "lab/reports/table-0.md").read_text()


def test_an_experiment_run_by_hand_waits_and_carries_on(tmp_path, capsys):
    path = _question(tmp_path, 'kind = "manual"')
    path.write_text(path.read_text().replace("repeats = 6", "repeats = 2"))
    lab = tmp_path / "lab"
    results = lab / "results" / "growth.csv"

    def measure(xs):
        with results.open("a") as f:
            for x in xs:
                for k in (1, 2):
                    f.write(f"{x},{20.0 * math.exp(0.05 * x) * (1 + 0.01 * k)}\n")

    first = _ask(path, capsys)
    assert first["verdict"] == "awaiting" and "size = 8: 2 more" in first["note"]
    assert results.read_text() == "x,y\n"
    kinds = [e["kind"] for e in Ledger(lab / "ledger.jsonl").entries]
    assert kinds == ["question", "run_started"]

    measure([8, 10, 12, 16, 20, 24])
    assert "size = 32: 2 more" in _ask(path, capsys)["note"]  # one setting still to do
    measure([32])
    second = _ask(path, capsys)
    assert second["verdict"] == "awaiting" and second["rounds"] == 1
    ledger = Ledger(lab / "ledger.jsonl")
    assert len(ledger.questions()) == 1  # the same question, carried on
    wanted = ledger.of("plan")[0]["body"]["chosen"]
    assert ledger.of("prediction") and not ledger.of("verdict")  # predictions wait in the ledger

    measure(wanted)
    done = _ask(path, capsys)
    assert (done["verdict"], done["law"]) == ("found", "exponential")
    ledger = Ledger(lab / "ledger.jsonl")
    assert ledger.verify() == [] and check_order(ledger, lab) == []


def test_an_unfinished_question_cannot_be_changed_under_its_id(tmp_path, capsys):
    path = _question(tmp_path, 'kind = "manual"')
    assert _ask(path, capsys)["verdict"] == "awaiting"
    path.write_text(path.read_text().replace("repeats = 6", "repeats = 3"))
    capsys.readouterr()
    assert cli.main(["ask", str(path)]) == 2
    assert "has changed" in capsys.readouterr().err
    assert _ask(path, capsys, "--again")["verdict"] == "awaiting"
    assert len(Ledger(tmp_path / "lab" / "ledger.jsonl").questions()) == 2


def test_questions_are_checked_before_anything_runs(tmp_path):
    with pytest.raises(QuestionError, match="both fitted and held out"):
        Question(id="q", fit_at=(1, 2, 3, 4), heldout_pool=(4, 5), experiment={"kind": "manual"})
    with pytest.raises(QuestionError, match="min_points"):
        Question(id="q", fit_at=(1, 2), heldout_pool=(5,), experiment={"kind": "manual"})
    with pytest.raises(QuestionError, match="needs `command`"):
        Question(id="q", fit_at=(1, 2, 3, 4), heldout_pool=(5,), experiment={"kind": "command"})


def test_what_changes_nothing_in_a_question_is_said(tmp_path, capsys):
    """A slip of the pen would else leave a question with a default that its author did not mean."""
    slips = 'tolerence = 0.05\nremark = "for the workshop"\n'
    path = _question(
        tmp_path, 'kind = "function"\nfunction = "experiment.py:run"\nmax_runs = 5', slips
    )
    capsys.readouterr()
    assert cli.main(["ask", str(path)]) == 0
    out, err = capsys.readouterr()
    assert json.loads(out)["verdict"] == "found"  # what is said goes beside the answer
    said = [line for line in err.splitlines() if "changes nothing" in line]
    assert len(said) == 3 and all(line.startswith("lab: growth.toml: ") for line in said)
    assert "'tolerence'" in said[0] and "is 'tolerance' meant?" in said[0]
    assert "'remark'" in said[1] and "meant" not in said[1]
    assert "'max_runs' stands under [experiment]" in said[2]
    kept = Ledger(tmp_path / "lab" / "ledger.jsonl").of("question")[0]["body"]["spec"]["extra"]
    assert kept == {"tolerence": 0.05, "remark": "for the workshop"}
    assert (
        Question.from_toml(_question(tmp_path, 'kind = "function"\nfunction = "e.py:f"')).astray()
        == []
    )


def test_observe_keeps_what_a_pooled_fit_needs_and_marks_failures():
    full = observe(4, [{"x": 4, "seed": s, "y": y} for s, y in enumerate([9.0, 10.0, 11.0, 30.0])])
    assert (full.y, full.n, full.failed, full.complete) == (15.0, 4, 0, True)
    assert full.within == pytest.approx(36 + 25 + 16 + 225)
    logs = np.log([9.0, 10.0, 11.0, 30.0])
    assert full.log_mean == pytest.approx(logs.mean())
    assert full.log_within == pytest.approx(((logs - logs.mean()) ** 2).sum())
    assert full.scatter("linear") == pytest.approx(math.sqrt(302 / 3))
    part = observe(4, [{"x": 4, "seed": 1, "y": 9.0}, {"x": 4, "seed": 2, "y": None}])
    assert (part.n, part.failed, part.complete) == (1, 1, False)
    one = observe(4, [{"x": 4, "seed": 1, "y": 9.0, "y_err": 0.5}])
    assert (one.se, one.scatter("linear"), one.complete) == (0.5, None, True)
    negative = observe(4, [{"x": 4, "seed": 1, "y": -1.0}, {"x": 4, "seed": 2, "y": 2.0}])
    assert negative.log_mean is None and negative.centre("log") is None


def test_a_robust_question_shrugs_off_wild_runs(tmp_path, capsys):
    path = _question(
        tmp_path,
        'kind = "function"\nfunction = "experiment.py:wild"',
        extra="robust = true",
    )
    path.write_text(path.read_text().replace("repeats = 6", "repeats = 8"))
    summary = _ask(path, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    predictions = ledger.of("prediction")
    assert predictions and all(p["body"]["robust_scale"] for p in predictions)
    rows = ledger.of("observations")[0]["body"]["rows"]
    assert all(len(r["values"]) == r["n"] == 8 for r in rows)
    assert (summary["verdict"], summary["law"]) == ("found", "exponential")
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []


def test_a_table_with_errors_in_x_carries_them_into_the_fit_and_the_test(tmp_path, capsys):
    rng = np.random.default_rng(6)
    x_true = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 24], dtype=float)
    sx = 0.5
    x = x_true + sx * rng.standard_normal(len(x_true))
    y = 2.0 + 0.7 * x_true + 0.2 * rng.standard_normal(len(x_true))
    rows = ["x,y,dy,dx"] + [f"{a:.6f},{b:.6f},0.2,{sx}" for a, b in zip(x, y, strict=True)]
    (tmp_path / "measured.csv").write_text("\n".join(rows) + "\n")
    path = tmp_path / "xerr.toml"
    path.write_text(
        'id = "xerr"\nlaws = ["constant", "linear", "power"]\nspace = "linear"\n'
        '[experiment]\nkind = "table"\ntable = "measured.csv"\n'
        'y_err_column = "dy"\nx_err_column = "dx"\n'
    )
    summary = _ask(path, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    rows = ledger.of("observations")[0]["body"]["rows"]
    assert all(r["x_se"] == sx and r["se"] == 0.2 for r in rows)
    linear = next(p for p in ledger.of("prediction") if p["body"]["law"] == "linear")
    assert linear["body"]["slopes"] == pytest.approx([linear["body"]["params"]["a"]] * 3, rel=1e-4)
    assert (summary["verdict"], summary["law"]) == ("found", "linear")


def test_a_question_about_successes_fits_a_probability_and_judges_by_simulation(tmp_path, capsys):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / "survival.toml"
    path.write_text(
        'id = "survival"\ndata = "successes"\nfit_at = [4, 6, 8, 10, 12, 14, 16]\n'
        "heldout_pool = [2, 18, 20]\nrepeats = 80\n"
        '[experiment]\nkind = "function"\nfunction = "experiment.py:survive"\n'
    )
    summary = _ask(path, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    spec = ledger.questions()[0]["body"]["spec"]
    assert spec["laws"] == ["constant", "logistic_p", "window"]  # the probability laws
    rows = ledger.of("observations")[0]["body"]["rows"]
    assert all(r["size"] == 80 and r["total"] == round(r["y"] * 80) for r in rows)
    verdict = ledger.of("verdict")[-1]["body"]
    assert all(t["reference"].startswith("simulated") for t in verdict["tests"] if t.get("p"))
    assert (summary["verdict"], summary["law"]) == ("found", "logistic_p")
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []


def test_a_question_about_counts_fits_a_rate(tmp_path, capsys):
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    path = tmp_path / "events.toml"
    path.write_text(
        'id = "events"\ndata = "counts"\nfit_at = [1, 2, 3, 4, 6, 8, 11]\n'
        "heldout_pool = [20, 40, 80]\nrepeats = 30\n"
        'laws = ["constant", "linear", "power", "exponential"]\n'
        '[experiment]\nkind = "function"\nfunction = "experiment.py:events"\n'
    )
    summary = _ask(path, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    power = next(p for p in ledger.of("prediction") if p["body"]["law"] == "power")
    assert power["body"]["likelihood"] == "poisson"
    assert (summary["verdict"], summary["law"]) == ("found", "power")
    report = (tmp_path / "lab" / "reports" / "events-0.md").read_text()
    assert "| Counts | Exposure |" in report and "Each run is a tally" in report


def test_counts_whose_scatter_grows_are_judged_as_kepler_judges_them():
    """The recorded prediction carries what the held-out test needs for a dispersion that grows
    with the count, and the loop's test from the ledger is Kepler's own, whichever of the
    predicted settings came back."""
    from kepler import fit_tally, heldout_test, tally

    from research_loop.analysis import _judge_tallies, prediction_body, tallies_of

    rng = np.random.default_rng(5)
    law = lambda v: 4.0 * np.asarray(v, dtype=float) ** 0.8  # noqa: E731
    draw = lambda v: rng.negative_binomial(3.0, 3.0 / (3.0 + law(v)))  # noqa: E731
    fit_at, held = [1.0, 2, 3, 4, 6, 8, 11], [14.0, 18, 24]
    seen = [observe(x, [{"y": float(c)} for c in draw([x] * 6)], "counts") for x in fit_at]
    new = [observe(x, [{"y": float(c)} for c in draw([x] * 6)], "counts") for x in held]
    f = fit_tally("power", tallies_of(seen, "counts"))
    assert f.dispersion_design["growing"] and f.dispersion_design["psi"] > 0
    body = prediction_body(f, held, seen, "linear")
    prediction = json.loads(json.dumps(body, default=np.ndarray.tolist))
    assert np.shape(prediction["parts"]) == (7, 3)
    question = Question.from_dict(
        {"id": "q", "data": "counts", "fit_at": fit_at, "heldout_pool": held,
         "experiment": {"kind": "function", "function": "e.py:f"}}
    )  # fmt: skip
    for rows in (new, new[1:]):  # every predicted setting, and two of the three
        mine = _judge_tallies(question, prediction, rows)
        runs = np.concatenate([o.values for o in rows])
        theirs = heldout_test(f, tally(np.repeat([o.x for o in rows], 6), runs, "counts"))
        assert mine["p"] == pytest.approx(theirs.p) and mine["d2"] == pytest.approx(theirs.d2)
        assert mine["reference"].startswith("simulated")


def test_scatter_that_follows_the_mean_is_a_question_setting(tmp_path, capsys):
    """Constant absolute noise on a decaying signal, fitted in log space: with one variance for
    every setting (scatter = "pooled") the true law fails its held-out test where the signal
    has sunk into the noise; with a variance that follows the mean, the default, it is found.
    The report says which was done."""
    (tmp_path / "experiment.py").write_text(EXPERIMENT)
    text = (
        'id = "{id}"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\nheldout_pool = [40, 48, 56]\n'
        'repeats = 5\nlaws = ["power", "exponential", "logarithmic"]\nspace = "log"\n{extra}'
        '[experiment]\nkind = "function"\nfunction = "experiment.py:sinking"\n'
    )
    pooled, varying = tmp_path / "pooled.toml", tmp_path / "varying.toml"
    pooled.write_text(text.format(id="pooled", extra='scatter = "pooled"\n'))
    varying.write_text(text.format(id="varying", extra=""))  # varying is the default for values
    first = _ask(pooled, capsys)
    second = _ask(varying, capsys)
    ledger = Ledger(tmp_path / "lab" / "ledger.jsonl")
    assert (second["verdict"], second["law"]) == ("found", "exponential")
    assert first["verdict"] != "found"
    tests = ledger.of("verdict")[-1]["body"]["tests"]
    exponential = next(t for t in tests if t["law"] == "exponential")
    assert exponential["errors"] == "varying" and exponential["reference"].startswith("simulated")
    prediction = next(
        p["body"] for p in ledger.of("prediction")
        if p["body"]["law"] == "exponential" and p["body"]["errors"] == "varying"
    )  # fmt: skip
    assert np.shape(prediction["parts"]) == (7, 3)
    assert prediction["dispersion_design"]["b"] == pytest.approx(-2.0, abs=1.5)
    reports = tmp_path / "lab" / "reports"
    warned = next(reports.glob("pooled-*.md")).read_text()
    assert "do not scatter alike" in warned and "asked for pooled errors" in warned
    told = next(reports.glob("varying-*.md")).read_text()
    assert "let the variance follow the mean" in told and "simulating the whole procedure" in told
    # scatter of a fixed size, fitted on the log scale: the report says the scale may not suit
    assert "**The log scale may not suit these runs.**" in told and 'space = "linear"' in told
    after = ledger.of("verdict")[-1]["body"]["scatter"]
    assert after["settings"] == 10 and after["power"] == pytest.approx(-2.0, abs=0.8)
    assert ledger.verify() == [] and check_order(ledger, tmp_path / "lab") == []
    # left out, scatter is "varying" for values, and "pooled" where varying does not apply
    base = {"id": "q", "fit_at": [1, 2, 3, 4], "heldout_pool": [5],
            "experiment": {"kind": "function", "function": "e.py:f"}}  # fmt: skip
    assert Question.from_dict(base).scatter == "varying"
    assert Question.from_dict({**base, "robust": True}).scatter == "pooled"
    assert Question.from_dict({**base, "data": "counts"}).scatter == "pooled"
    assert Question.from_dict(Question.from_dict(base).to_dict()).scatter == "varying"
    with pytest.raises(QuestionError, match="does not go with robust"):
        Question.from_dict(
            {"id": "q", "fit_at": [1, 2], "heldout_pool": [3], "scatter": "varying", "robust": True,
             "experiment": {"kind": "function", "function": "e.py:f"}}
        )  # fmt: skip
