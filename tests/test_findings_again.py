"""More of the last step of `lab go`: what happens to answers and findings over several commands.
Every one of these is a case in which a reviewer got the version before to lose money, work or the
truth."""

import json
import math
import re

import numpy as np
import pytest
from test_findings import EXPERIMENT, ask, calls, lab, ledger_of, text_of, verified

from research_loop import answer, cli, findings, trial, writeup
from research_loop import go as going
from research_loop.ledger import Ledger
from research_loop.taken import root_of

MORE = '''

def holed(x, seed):
    """A power of x, and nothing at all between two settings."""
    return 0.0 if 21 <= x <= 24 else 3 * x**1.6 * noise(x, seed, 0.1)

def resonant(x, seed):
    return 3 * x**1.6 * (2 if x == 22 else 1) * noise(x, seed, 0.1)

def primes(x, seed):
    noise(x, seed, 0)
    return sum(all(n % k for k in range(2, int(n**0.5) + 1)) for n in range(2, x + 1))

def dear(x, seed):
    noise(x, seed, 0)
    return {"y": 3 * x + 2, "cost": 1.0}

def threads(x, seed):
    """The last digits hang on the order in which threads add up."""
    return growing(x, seed) * (1 + 1e-13 * random.random())

def broken_at(x, seed):
    if x in OFF:
        raise RuntimeError("no such size")
    return growing(x, seed)

def wavy(x, seed):
    """No law that there is, and no curve that stands in for one."""
    return 3 * x**1.2 * (1 + 0.6 * math.sin(4 * math.log(x))) * noise(x, seed, 0.05)

def fickle(x, seed):
    """Six runs in ten give nothing between two settings."""
    if 18 <= x <= 24 and random.Random(f"f{x}:{seed}").random() < 0.6:
        raise RuntimeError("it slipped")
    return 3 * x**1.1 * noise(x, seed, 0.08)
'''


def question(tmp_path, function, name="q", off=(), **more):
    path = ask(tmp_path, function, name, **more)
    whole = (EXPERIMENT + MORE).replace("OFF = ()", f"OFF = {tuple(off)}")
    (tmp_path / "experiment.py").write_text(whole)
    return path


def standing(tmp_path) -> dict:
    return {n: e["body"]["state"] for n, e in findings.latest(ledger_of(tmp_path)).items()}


# ---- what may be spent ---------------------------------------------------------------------------


@pytest.mark.parametrize("runs, outcome, why", [
    (7, "held", "of 10 settings planned, when what could be spent ended"),
    (3, "not tried", "what could be spent ended after 2 fresh runs at 2 settings, of 10 planned"),
])  # fmt: skip
def test_a_trial_that_the_limit_cuts_short_is_no_failure(
    tmp_path, capsys, monkeypatch, runs, outcome, why
):
    lab(capsys, "go", question(tmp_path, "line", range=[3, 400]), "--runs", 400, "--no-writeup")
    monkeypatch.setattr(going.Going, "covers", lambda self, batch: True)  # it had reckoned wrong
    lab(capsys, "writeup", "--runs", runs, "--lab", tmp_path / "lab")
    ledger = ledger_of(tmp_path)
    told = [v["body"] for v in ledger.of("verdict") if "settings" in v["body"]][-1]
    assert (told["verdict"], why in told["note"]) == (outcome, True), told["note"]
    monkeypatch.undo()
    out = lab(capsys, "writeup", "--runs", 60, "--lab", tmp_path / "lab")["written"]
    now = findings.latest(ledger_of(tmp_path)).get(1)["body"]
    assert (now["state"], findings.tried(now)["outcome"]) == ("stands", "held"), out
    assert verified(capsys, tmp_path)["problems"] == []


def test_the_same_command_again_spends_nothing(tmp_path, capsys):
    path = question(tmp_path, "dear", range=[3, 400], cost="$")
    alone = lab(capsys, "go", path, "--spend", 400, "--no-writeup", "--lab", tmp_path / "a")
    spend = alone["runs"] + 4  # too little for the three runs made again and a trial
    first = lab(capsys, "go", path, "--spend", spend)
    made, entries = calls(tmp_path), len(ledger_of(tmp_path))
    for _ in range(3):
        again = lab(capsys, "go", path, "--spend", spend)
    assert calls(tmp_path) == made and len(ledger_of(tmp_path)) == entries
    assert again["finding"]["number"] == first["finding"]["number"] == "F1"


def test_a_group_asked_again_is_idle(tmp_path, capsys):
    path = question(tmp_path, "grouped", groups=["one", "two"])
    lab(capsys, "go", path, "--runs", 500)
    made, entries = calls(tmp_path), len(ledger_of(tmp_path))
    lab(capsys, "go", path, "--runs", 500)
    assert calls(tmp_path) == made and len(ledger_of(tmp_path)) == entries


def test_what_a_failed_answer_took_before_is_not_taken_off_what_may_be_spent_now(tmp_path, capsys):
    lab(capsys, "go", question(tmp_path, "bump"), "--runs", 1500)  # its trial fails
    lab(capsys, "go", question(tmp_path, "growing", "r"), "--runs", 900, "--no-writeup")
    told = lab(capsys, "writeup", "--runs", 150, "--lab", tmp_path / "lab")["written"]
    (mine,) = [t for t in told if t["question"] == "r.go"]
    assert mine["fresh_runs"] == "held"


def test_a_second_answer_carried_on_with_another_limit_is_idle_then(
    tmp_path, capsys, monkeypatch
):  # fmt: skip
    path = question(tmp_path, "bump")
    with monkeypatch.context() as m:
        real, seen = Ledger.append, []

        def append(self, kind, body, expect=None):  # stops in the second asking
            out = real(self, kind, body, expect)
            told = [q for q in self.questions() if (q["body"].get("going") or {}).get("instead_of")]
            seen.extend(told and kind == "plan" and [out] or [])
            if len(seen) == 1 and kind == "plan":
                raise KeyboardInterrupt
            return out

        m.setattr(Ledger, "append", append)
        assert cli.main(["go", str(path), "--runs", "1500"]) == 130
    lab(capsys, "go", path, "--runs", 1700)
    made, entries = calls(tmp_path), len(ledger_of(tmp_path))
    lab(capsys, "go", path, "--runs", 1700)
    assert calls(tmp_path) == made and len(ledger_of(tmp_path)) == entries


# ---- where the experiment gives nothing ----------------------------------------------------------


def test_a_finding_does_not_go_on_standing_when_there_is_nothing_in_the_middle(tmp_path, capsys):
    path = question(tmp_path, "holed")
    lab(capsys, "go", path, "--runs", 300)
    before = standing(tmp_path)
    out = lab(capsys, "go", path, "--runs", 2500)
    if before.get(1) == "stands":
        assert standing(tmp_path)[1] != "stands", out["note"]


def test_a_setting_that_the_new_answer_leaves_out_is_not_lost(tmp_path, capsys):
    path = question(tmp_path, "resonant")
    first = lab(capsys, "go", path, "--runs", 300)["finding"]
    out = lab(capsys, "go", path, "--runs", 1800)
    if first and first["number"] and out.get("law") and "22" in out["note"]:
        assert standing(tmp_path) == {1: "replaced", 2: "stands"}
        assert re.search(r"Replaced by F2.*it leaves out 22, where \d+ runs gave", text_of(first))
        assert ", not 22 |" in open(out["finding"]["list"]).read()


def test_a_trial_at_settings_that_give_nothing_is_made_elsewhere_next_time(tmp_path, capsys):
    lab(capsys, "go", question(tmp_path, "growing"), "--runs", 400, "--no-writeup",
        "--lab", tmp_path / "a")  # fmt: skip
    from test_findings import as_it_was_answered

    now, _ = as_it_was_answered(tmp_path / "a")
    path = question(tmp_path, "broken_at", off=trial.unseen(now, 5))
    out = lab(capsys, "go", path, "--runs", 400)
    assert out["finding"]["number"] is None and "gave a number" in out["finding"]["why_not"]
    before = calls(tmp_path)
    told = lab(capsys, "writeup", "--runs", 200, "--lab", tmp_path / "lab")["written"][0]
    assert told["fresh_runs"] == "held" and calls(tmp_path) > before
    assert verified(capsys, tmp_path)["problems"] == []


def test_an_experiment_that_works_at_even_sizes_only_is_tried_at_those(tmp_path, capsys):
    path = question(tmp_path, "growing", range=[8, 256])
    whole = (tmp_path / "experiment.py").read_text()
    (tmp_path / "experiment.py").write_text(
        whole
        + """

def wraps(x, seed):
    if x % 2:
        raise ValueError("a grid of odd size does not wrap")
    return growing(x, seed)
"""
    )
    path.write_text(path.read_text().replace(":growing", ":wraps"))
    out = lab(capsys, "go", path, "--runs", 1200)
    assert not out.get("instead_of") and out["finding"]["fresh_runs"] == "held", out["finding"]
    text = text_of(out["finding"])
    where = r"but nothing is known at [\d, and]+, where none of \d+ runs gave a number"
    assert re.search(where, text)


def test_it_says_how_to_ask_when_every_other_setting_gives_nothing(tmp_path, capsys):
    (tmp_path / "e.py").write_text("def run(x, seed):\n    return 1 / 0 if x % 2 else 3.0 * x\n")
    (tmp_path / "e.toml").write_text(
        'id = "e"\nrange = [8, 200]\n[experiment]\nkind = "function"\nfunction = "e.py:run"\n'
    )
    out = lab(capsys, "go", tmp_path / "e.toml", "--runs", 200)
    if out["verdict"] == "inconclusive":
        assert "range = [8, 200, 2] asks for the others alone" in out["note"]


def test_runs_that_failed_are_told_by_the_second_answer_too(tmp_path, capsys):
    out = lab(capsys, "go", question(tmp_path, "fickle", range=[4, 200]), "--runs", 1500)
    ledger = ledger_of(tmp_path)
    asked = [q for q in ledger.questions() if (q["body"].get("going") or {}).get("instead_of")]
    if asked and out["finding"]["number"]:
        final = next(v["body"] for v in ledger.of("verdict") if v["body"]["final"]
                     and v["body"]["question"] == asked[-1]["hash"])  # fmt: skip
        failed = sum(y is None for e in ledger.of("observations") for *_, y in e["body"]["taken"])
        assert final["failures"]["failed"] >= failed / 2  # and not the last few alone
        if final["failures"]["left_out"]:
            assert "nothing is known at" in text_of(out["finding"]).split("\n")[2]


def test_nothing_is_said_to_hold_where_no_run_gave_a_number(tmp_path, capsys):
    expect = [{"says": "it still pumps there", "at": 48, "at_least": 1}]
    out = lab(capsys, "go", question(tmp_path, "stalls", expect=expect), "--runs", 2000)
    if out.get("instead_of"):  # (the trial goes to the setting that somebody asked about)
        assert "no run gave a number at" in out["instead_of"]["why"]
    (told,) = out["expected"]
    assert told["outcome"] == "not tested"


# ---- the experiment changes, or does not ---------------------------------------------------------


@pytest.mark.parametrize("args", [["--runs", 20], ["--runs", 300, "--fresh"]])
def test_a_comment_is_no_change_of_the_experiment(tmp_path, capsys, args):
    path = question(tmp_path, "line", range=[3, 200])
    lab(capsys, "go", path, "--runs", 400)
    with (tmp_path / "experiment.py").open("a") as f:
        f.write("\n# nothing but a comment\n")
    lab(capsys, "go", path, *args)
    said = standing(tmp_path)
    assert "of an earlier version" not in said.values()
    assert "has been changed" not in open(tmp_path / "lab" / "findings" / "F1-q.md").read()


def test_a_file_that_is_watched_from_now_on_makes_no_other_experiment(tmp_path, capsys):
    path = question(tmp_path, "line", range=[3, 200])
    lab(capsys, "go", path, "--runs", 400)
    (tmp_path / "scale.txt").write_text("1")
    path.write_text(path.read_text() + 'files = ["scale.txt"]\n')
    out = lab(capsys, "go", path, "--runs", 400)
    assert list(standing(tmp_path).values()).count("stands") == 1, out["finding"]


def test_last_digits_that_go_with_the_threads_are_no_change(tmp_path, capsys):
    out = lab(capsys, "go", question(tmp_path, "threads"), "--runs", 800)
    assert out["finding"]["number"] == "F1", out["finding"]
    assert verified(capsys, tmp_path)["problems"] == []


def test_a_table_that_was_mended_brings_its_finding_back(tmp_path, capsys):
    rng = np.random.default_rng(5)
    rows = [(x, 3 * x**0.7 * math.exp(0.05 * rng.normal()))
            for x in (4, 6, 9, 14, 21, 32, 48, 72) for _ in range(8)]  # fmt: skip

    def write(wrong):
        told = [f"{x},{y * (2 if x in wrong else 1)}" for x, y in rows]
        (tmp_path / "t.csv").write_text("\n".join(["x,y", *told]) + "\n")

    (tmp_path / "tab.toml").write_text(
        'id = "tab"\n[experiment]\nkind = "table"\ntable = "t.csv"\n'
    )
    write(())
    first = lab(capsys, "go", tmp_path / "tab.toml")["finding"]
    write((32, 48))
    lab(capsys, "go", tmp_path / "tab.toml")
    said = text_of(first)
    assert standing(tmp_path)[1] != "stands" and "have been corrected or taken out" in said
    write(())
    out = lab(capsys, "go", tmp_path / "tab.toml")
    assert out["finding"]["number"] and "stands" in standing(tmp_path).values(), out["note"]
    assert "corrected or taken out" not in text_of(out["finding"]).split("\n")[2]


# ---- several commands ----------------------------------------------------------------------------


def test_two_commands_at_once_lose_nothing(tmp_path, capsys, monkeypatch):
    """While F1 is asked about again, another command writes F2, which takes its place."""
    path = question(tmp_path, "growing", range=[8, 128])
    lab(capsys, "go", path, "--runs", 700)
    wide = question(tmp_path, "growing", "wide", range=[8, 256])
    real, done = Ledger.append, []

    def append(self, kind, body, expect=None):
        if kind == "finding" and not done:
            done.append(kind)
            assert cli.main(["go", str(wide), "--runs", "900"]) == 0
        return real(self, kind, body, expect)

    with monkeypatch.context() as m:
        m.setattr(Ledger, "append", append)
        assert cli.main(["go", str(path), "--runs", "900"]) == 0
    capsys.readouterr()
    lab(capsys, "writeup", "--lab", tmp_path / "lab")
    said = standing(tmp_path)
    assert done and said[1] == "replaced" and list(said.values()).count("stands") == 1
    checked = verified(capsys, tmp_path)
    assert checked["problems"] == [] and not any("was to be" in w for w in checked["warnings"])


def test_a_stopped_trial_whose_question_was_left_is_begun_anew(tmp_path, capsys, monkeypatch):
    path = question(tmp_path, "growing")
    lab(capsys, "go", path, "--runs", 1000, "--no-writeup")
    lab(capsys, "writeup", "--lab", tmp_path / "lab")
    real, seen = going.Going.measured, []

    def measured(self, role, batch, part=1):
        if role == "heldout" and self.experimenter.records_path.name.startswith("q.go.fresh"):
            seen.append(role)
            self.limits = going.Limits(4)  # a few of its runs, and then the power goes
            real(self, role, batch, part)
            raise KeyboardInterrupt
        return real(self, role, batch, part)

    with monkeypatch.context() as m:
        real_append = Ledger.append

        def append(self, kind, body, expect=None):
            told = body if isinstance(body, dict) else {}
            if seen and kind == "observations" and told.get("role") == "heldout":
                raise KeyboardInterrupt
            return real_append(self, kind, body, expect)

        m.setattr(going.Going, "measured", measured)
        m.setattr(Ledger, "append", append)
        assert cli.main(["writeup", "F1", "--runs", "200", "--lab", str(tmp_path / "lab")]) == 130
    capsys.readouterr()
    lab(capsys, "go", path, "--runs", 1300, "--no-writeup")  # closes what was stopped
    lab(capsys, "writeup", "F1", "--runs", 200, "--lab", tmp_path / "lab")
    told = findings.tried(findings.latest(ledger_of(tmp_path))[1]["body"])
    assert seen and told["outcome"] == "held", told
    assert standing(tmp_path)[1] in ("stands", "replaced")


def test_an_older_command_does_not_bring_an_old_doubt_back(tmp_path, capsys):
    path = question(tmp_path, "growing")
    lab(capsys, "go", path, "--runs", 1000)
    ledger = ledger_of(tmp_path)
    asked = [q for q in ledger.questions() if q["body"].get("going")][0]
    n = findings.latest(ledger)[1]["body"]["number"]
    assert findings.last_said(ledger, findings.latest(ledger)[n]["body"]) > asked["seq"]


def test_fresh_runs_that_fail_a_finding_speak_against_the_others_too(tmp_path, capsys):
    for name, span in (("a", [8, 100]), ("b", [40, 400])):
        path = question(tmp_path, "nearly", name, range=span)
        lab(capsys, "go", path, "--runs", 300, "--no-writeup")
    lab(capsys, "writeup", "--lab", tmp_path / "lab")
    if set(standing(tmp_path).values()) != {"stands"} or len(standing(tmp_path)) != 2:
        pytest.skip("the two were taken for the same")
    ledger = ledger_of(tmp_path)
    measured = {x for e in ledger.of("observations") for x, _, _ in e["body"]["taken"]}
    off = tuple(x for x in range(45, 96) if x not in measured)
    question(tmp_path, "nearly", "b", range=[40, 400], off=off)
    lab(capsys, "writeup", "F2", "--runs", 60, "--lab", tmp_path / "lab")
    if standing(tmp_path)[2] == "in doubt":
        assert standing(tmp_path)[1] == "in doubt"


def test_an_exact_question_can_be_asked_again(tmp_path, capsys):
    path = question(tmp_path, "primes", range=[8, 90])
    lab(capsys, "go", path, "--runs", 200)
    lab(capsys, "go", path, "--runs", 500)  # what it asks next had all been measured
    lab(capsys, "go", path, "--runs", 500, "--again")
    assert verified(capsys, tmp_path)["problems"] == []


# ---- names, and what the list says ---------------------------------------------------------------


@pytest.mark.parametrize("name, root", [
    ("tea.go", "tea"), ("tea.go.even", "tea"), ("tea.go.even.go.fresh", "tea"),
    ("tea.good", "tea.good"), ("tea.gold.go", "tea.gold"), ("tea.go.relations", "tea"),
])  # fmt: skip
def test_the_name_of_a_question_s_file(name, root):
    assert root_of(name) == root


def test_a_question_is_found_by_its_number_before_its_hash(tmp_path):
    ledger = Ledger(None)
    first = ledger.append("question", {"id": "a.go"})
    while True:  # one whose hash begins with a 0
        entry = ledger.append("question", {"id": f"b{len(ledger)}.go"})
        if entry["hash"].startswith("0"):
            break
    assert cli._find_question(ledger, "0") == first
    assert cli._find_question(ledger, entry["hash"][:8]) == entry


def test_what_is_known_at_every_setting_says_which_settings(tmp_path, capsys):
    path = question(tmp_path, "primes", range=[8, 90, 2])
    out = lab(capsys, "go", path, "--runs", 300)
    told = [a["finding"] for a in (out, *out.get("asked_next", [])) if a.get("finding")]
    text = text_of(told[-1])
    assert "from 8 to 90 in steps of 2, at every setting there is" in text.split("\n")[2]
    assert "is known at every setting; no law is named" in open(told[-1]["list"]).read()


def test_two_laws_that_are_one_curve_are_both_exact(tmp_path, capsys):
    (tmp_path / "e.py").write_text("def run(x, seed):\n    return 0.3 * x\n")
    (tmp_path / "e.toml").write_text('id = "e"\nrange = [8, 256]\n[experiment]\n'
                                     'kind = "function"\nfunction = "e.py:run"\n')  # fmt: skip
    out = lab(capsys, "go", tmp_path / "e.toml", "--runs", 80)
    assert "No law gives it exactly" not in text_of(out["finding"])
    assert "not the law itself" not in out["note"]


def test_what_was_expected_later_is_told_with_the_finding(tmp_path, capsys):
    path = question(tmp_path, "growing")
    first = lab(capsys, "go", path, "--runs", 1000)["finding"]
    question(tmp_path, "growing", expect=[{"says": "it is steeper", "constant": "b",
                                           "at_least": 0.05, "sure": 65}])  # fmt: skip
    lab(capsys, "go", path, "--runs", 1000, "--again")
    if standing(tmp_path)[1] == "stands":
        assert "What was expected when it was asked again:" in text_of(first)
        assert "| it is steeper | b: at least 0.05 | 65% |" in text_of(first)


def test_a_follow_up_tells_what_was_expected_of_the_whole(tmp_path, capsys):
    expect = [{"says": "one power for odd and even sizes", "law": "power"}]
    out = lab(capsys, "go", question(tmp_path, "parity", expect=expect), "--runs", 4000)
    told = [a for a in out.get("asked_next") or [] if (a.get("finding") or {}).get("number")]
    assert told
    text = text_of(told[0]["finding"])
    assert "Nothing was written down beforehand" not in text
    assert "written down in the question before it" in text and "one power for odd" in text


def test_the_numbers_of_a_formula_give_its_curve(tmp_path, capsys):
    """A straight line over years: each constant rounded by its own error takes it out of its own
    band."""
    (tmp_path / "e.py").write_text(
        "import random\ndef run(x, seed):\n"
        "    return 41.4 * x - 79700 + 20 * random.Random(f'{x}:{seed}').gauss(0, 1)\n"
    )
    (tmp_path / "e.toml").write_text(
        'id = "e"\nrange = [1950, 2020]\nspace = "linear"\n[experiment]\nkind = "function"\n'
        'function = "e.py:run"\n'
    )
    out = lab(capsys, "go", tmp_path / "e.toml", "--runs", 600)
    if out.get("law") == "linear":
        text = text_of(out["finding"])
        assert "from 1950 to 2020" in text
        a, b = (float(re.search(rf"\b{k} = (-?[\d,.]+)", text)[1].replace(",", "")) for k in "ab")
        band = out["constants"] and json.loads(json.dumps(out))["constants"]["params"]
        for x in (1950, 2020):
            assert abs((a * x + b) - (band["a"] * x + band["b"])) < 2


def _final(p, off=(1.0, 1.0, 1.0), **more) -> dict:
    """A verdict on y = x, measured to 2% at three settings and `off` by so much there."""
    xs = (10.0, 20.0, 40.0)
    return {
        "law": "power", "standing": ["power", "richer"], "space": "log", "largest": 40.0,
        "ranking": [{"law": "power", "p": p}, {"law": "richer", "p": 0.4}],
        "measured": [{"x": x, "y": x * o, "se": 0.02 * x * o}
                     for x, o in zip(xs, off, strict=True)],
        "over_the_range": [{"x": x, "y": x} for x in xs], **more,
    }  # fmt: skip


def test_a_law_that_fits_only_just_is_said_to():
    """The first finding of a real question rested on a curve that the runs all but ruled out
    (p = 0.011), and its text did not say so."""
    told = answer.only_just(_final(0.02, off=(1.0, 0.93, 1.09)))
    assert (told["law"], told["p"]) == ("power", 0.02)
    assert [x for x, _ in told["off"]] == [20.0, 40.0]
    assert answer.how_well(told) == (
        "power fits what was measured only just: a right law would miss by this much or more about "
        "once in 50 times (p = 0.02), and below 0.01 it would have been ruled out. Furthest off by "
        "their own errors: 20, where what was measured lies 7.0% below what is said here; 40, 9.0% "
        "above."
    )
    assert "Furthest" not in answer.how_well(answer.only_just(_final(0.02)))
    for fine in (_final(0.06), _final(None), _final(0.02, exact=True),
                 _final(0.02, law=None)):  # another that stands fits well  # fmt: skip
        assert answer.only_just(fine) is None
    linear = _final(0.02, off=(1.0, 1.0, 1.2), space="linear")
    assert answer.only_just(linear)["off"] == [(40.0, pytest.approx(0.2))]


def test_a_finding_says_that_its_law_fits_only_just(tmp_path, capsys):
    out = lab(capsys, "go", question(tmp_path, "growing"), "--runs", 1000)
    text = text_of(out["finding"])
    ledger = ledger_of(tmp_path)
    (entry,) = ledger.of("finding")
    p = {r["law"]: r["p"] for r in ledger.get(entry["body"]["verdict"])["body"]["ranking"]}
    assert ("only just" in text) == (p["exponential"] < 0.05)
    story = writeup.Story(ledger, entry["body"], tmp_path / "lab")
    for r in story.final["ranking"]:
        r["p"] = 0.031
    assert "It fits what was measured only just (p = 0.031). Then " in writeup._then(story)
    notes = "\n".join(writeup._sure(story)).split("**To be kept in mind**")[1]
    assert notes.strip().startswith("- `exponential` fits what was measured only just")
    assert writeup.headline(ledger, entry["body"]).endswith(", which fits only just")


def test_what_was_measured_where_no_law_fits_is_a_finding_too(tmp_path, capsys):
    asked = question(tmp_path, "wavy"), "--runs", 700
    out = lab(capsys, "go", *asked)
    told, lines = out["finding"], out["lines"]
    assert out["verdict"] == "known" and "law" not in out and lines["level"] == out["known_to"]
    assert (told["number"], told["state"], told["fresh_runs"]) == ("F1", "stands", "held")
    true = lambda x: 3 * x**1.2 * (1 + 0.6 * math.sin(4 * math.log(x)))  # noqa: E731
    assert all(abs(k["y"] / true(k["x"]) - 1) < 0.1 for k in lines["knots"])
    ledger, text = ledger_of(tmp_path), text_of(told)
    (entry,) = ledger.of("finding")
    assert text == writeup.render(ledger, entry["body"], tmp_path / "lab")
    assert "**None of the" in text and "The runs show how" in text
    assert "if nothing sudden happens between two settings that were measured" in text
    assert "This is a description and no law" in text
    known = f"it is known to within {answer.share(out['known_to'])}"
    assert known in text and f"to within {answer.share(out['known_to'])}" in out["note"]
    assert "no law fits; measured:" in open(told["list"]).read()
    checked = verified(capsys, tmp_path)
    assert checked["problems"] == [] and checked["warnings"] == []
    before = calls(tmp_path)  # and the same command again makes no run and no second finding
    again = lab(capsys, "go", *asked)
    assert calls(tmp_path) == before and again["finding"]["number"] == "F1"
    assert len(ledger_of(tmp_path).of("finding")) == 1 and text_of(told) == text


def test_what_was_expected_where_no_law_fits_is_judged_by_the_runs_made_there(tmp_path, capsys):
    """A real question measured what was expected at 100, and said that it had not been tested."""
    says = [{"says": "there", "at": 8, "at_least": 1, "at_most": 1000},
            {"says": "too much", "at": 64, "at_least": 1e6},
            {"says": "between two settings", "at": 9.5, "at_least": 1},
            {"says": "outside", "at": 300, "at_least": 1}]  # fmt: skip
    out = lab(capsys, "go", question(tmp_path, "wavy", expect=says), "--runs", 250)
    there, much, between, _ = out["expected"]
    assert "none of the stand-in curves fits" in out["note"] and not out.get("law")
    assert there["by_its_runs"] and much["by_its_runs"] and not between.get("by_its_runs")
    assert [e["outcome"] for e in out["expected"]] == ["held", "failed", "held", "not tested"]
    assert "by the runs made there alone" in open(out["report"]).read()
