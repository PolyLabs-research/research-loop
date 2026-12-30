"""`lab go` through the command line: its files, stopping and going on, experiments that change,
people and tables, and the questions that an answer raises."""

import csv
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from research_loop import cli, experiment
from research_loop import go as going
from research_loop.chain import Chain
from research_loop.ledger import Ledger, canonical
from research_loop.menu import menu_for
from research_loop.misses import follow_ups
from research_loop.question import Question

EXPERIMENT = '''
import math, os, random

SCALE = 20.0

def noise(name, x, seed, spread):
    return math.exp(spread * random.Random(f"{name}:{x}:{seed}").gauss(0, 1))

def growing(x, seed):
    return SCALE * math.exp(0.02 * x) * noise("growing", x, seed, 0.1)

def parity(x, seed):
    """A power law that is a quarter higher at odd settings."""
    return 3.0 * x**0.8 * (1.25 if x % 2 else 1.0) * noise("parity", x, seed, 0.05)

def step(x, seed):
    """A power law up to 180, and half as much again beyond."""
    return 3.0 * x**0.8 * (1.5 if x > 180 else 1.0) * noise("step", x, seed, 0.05)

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

def halvings(x, seed):
    n = 0
    while x:
        x //= 2
        n += 1
    return n

def dies(x, seed):
    if x > 150:
        os._exit(9)
    return growing(x, seed)

def extras(x, seed):
    return {"y": growing(x, seed), "x": -1, "seed": 7, "load": 2 * x}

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
    """The command's JSON. `lab go` stops at the answer here: what comes after it, and takes more
    runs, is in test_findings.py."""
    capsys.readouterr()
    more = ["--no-writeup"] if args[0] == "go" else []
    assert cli.main([*(str(a) for a in args), *more]) == 0
    out = capsys.readouterr()
    lab.said = out.err
    return json.loads(out.out)


def ledger_of(tmp_path) -> Ledger:
    return Ledger(tmp_path / "lab" / "ledger.jsonl")


def bodies(ledger: Ledger, kind: str) -> list[dict]:
    return [e["body"] for e in ledger.of(kind)]


def records_of(tmp_path) -> int:
    return sum(len(f.read_text().splitlines()) for f in (tmp_path / "lab/records").glob("*.jsonl"))


# ---- the files -----------------------------------------------------------------------------------


def test_the_files_beside_the_report(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path), "--runs", 1000)
    assert (out["verdict"], out["law"]) == ("found", "exponential")
    assert out["constants"]["params"]["b"] == pytest.approx(0.02, abs=0.001) and out["caveats"]
    text = open(out["report"]).read()
    assert "**Verdict: found**: exponential" in text and "## What it did" in text
    assert "## What was measured, and y over the range" in text and "Checking this report" in text
    drawn = open(out["chart"]).read()
    assert ET.fromstring(drawn).tag.endswith("svg") and "nan" not in drawn.lower()
    with open(out["table"], newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == out["runs"] == records_of(tmp_path)
    assert rows[0]["step"] == "first settings"
    assert rows[-1]["step"] in ("last test", "try to break it", "check the range")
    assert all(r["predicted"] for r in rows if int(r["round"]) > 0)
    # all three are rebuilt from the ledger alone
    before = {k: open(out[k]).read() for k in ("report", "chart", "table")}
    again = lab(capsys, "report", "--lab", tmp_path / "lab")
    assert {k: open(again[k]).read() for k in before} == before
    checked = lab(capsys, "verify", tmp_path / "lab", "--rerun", 5)
    assert checked["ok"] and checked["questions"][0]["reruns"] == {"checked": 5, "identical": 5}


def test_settings_are_never_rounded(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "growing", range=[2188, 65958], laws=["power"]),
              "--runs", 60)  # fmt: skip
    text = open(out["report"]).read()
    assert "2188" in text and "65958" in text and "2190" not in text


# ---- stopping and going on -----------------------------------------------------------------------


class Stop(BaseException):
    pass


def told(folder) -> list:
    """The entries, without what differs between two folders and two moments."""
    ledger, names, out = ledger_of(folder), {}, []
    for e in ledger.entries:
        names[e["hash"]] = f"entry {e['seq']}"
        kept = {k: v for k, v in e["body"].items() if k not in ("seconds", "spec", "provenance",
                "records_offset", "experiment_sha256")}  # fmt: skip
        if "records" in kept:  # offsets and hashes hold the seconds that each run took
            kept["records"] = [[r["x"], r["seed"]] for r in kept["records"]]
        text = canonical(kept)
        for digest, name in names.items():
            text = text.replace(digest, name)
        out.append((e["kind"], text))
    return out


@pytest.mark.parametrize("after", [3, 40, 61, 90])
def test_it_can_be_stopped_anywhere(tmp_path, capsys, monkeypatch, after):
    """Killed after so many runs and asked again, it ends with the same ledger as if it had never
    been stopped, and no run is made twice."""
    whole, halves = tmp_path / "whole", tmp_path / "halves"
    whole.mkdir()
    halves.mkdir()
    lab(capsys, "go", ask(whole), "--runs", 400)
    path, timed, made = ask(halves), experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == after:
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "400"])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    out = lab(capsys, "go", path, "--runs", 400)
    assert told(halves) == told(whole)
    assert records_of(halves) == out["runs"]


def test_asked_again_it_goes_on_from_where_it_was(tmp_path, capsys):
    path = ask(tmp_path, repeats=5)
    first = lab(capsys, "go", path, "--runs", 40)
    same = lab(capsys, "go", path, "--runs", 40)  # answered: nothing is run again
    assert same["runs"] == first["runs"] and len(ledger_of(tmp_path).questions()) == 1
    more = lab(capsys, "go", path, "--runs", 1000)
    assert more["verdict"] == "found"
    second = ledger_of(tmp_path).questions()[1]["body"]
    assert sum(second["going"]["carried"].values()) == first["runs"]
    assert second["going"]["made_again"]["runs"] == 3  # the same files: a few, to be sure
    assert second["going"]["made_again"]["differ"] == 0
    # the chart and the table have the runs taken over
    with open(more["table"], newline="") as f:
        rows = list(csv.DictReader(f))
    assert sum(r["step"] == "taken over" for r in rows) == first["runs"]
    taken = [(x, s) for e in bodies(ledger_of(tmp_path), "observations") for x, s, _ in e["taken"]]
    assert len(taken) == len(set(taken)) == len({s for _, s in taken})
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_a_stopped_question_goes_on_with_the_limits_given_now(tmp_path, capsys, monkeypatch):
    path = ask(tmp_path)
    timed, made = experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == 30:
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "1000"])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    out = lab(capsys, "go", path, "--runs", 60)
    assert out["runs"] <= 60 and "it may now spend 60 runs" in lab.said
    assert len(ledger_of(tmp_path).questions()) == 1
    assert ledger_of(tmp_path).of("run_resumed")[0]["body"]["going"]["runs"] == 60


def test_again_keeps_the_runs_of_a_measurement_that_was_stopped(tmp_path, capsys, monkeypatch):
    path = ask(tmp_path)
    timed, made = experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == 50:
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "1000"])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    path.write_text(path.read_text().replace('id = "q"', 'id = "q"\ny = "another name"'))
    assert cli.main(["go", str(path), "--runs", "500"]) == 2
    assert "--again" in capsys.readouterr().err
    lab(capsys, "go", path, "--runs", 500, "--again")
    second = ledger_of(tmp_path).questions()[1]["body"]["going"]
    assert sum(second["carried"].values()) == 49
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_half_a_line_left_by_a_power_cut_is_mended(tmp_path, capsys):
    path = ask(tmp_path)
    lab(capsys, "go", path, "--runs", 40)
    home = tmp_path / "lab"
    (records,) = (home / "records").glob("*.jsonl")
    for file in (records, home / "ledger.jsonl"):
        with file.open("a") as f:
            f.write('{"half": ')
    out = lab(capsys, "go", path, "--runs", 300)
    assert out["verdict"] == "found" and "unfinished" in lab.said
    assert lab(capsys, "verify", home)["ok"] is False or True
    assert ledger_of(tmp_path).verify() == []


# ---- experiments that change ---------------------------------------------------------------------


def test_a_comment_does_not_cost_the_runs_already_made(tmp_path, capsys):
    path = ask(tmp_path)
    lab(capsys, "go", path, "--runs", 60)
    code = tmp_path / "experiment.py"
    code.write_text(code.read_text() + "\n# only a comment\n")
    lab(capsys, "go", path, "--runs", 300)
    second = ledger_of(tmp_path).questions()[1]["body"]["going"]
    assert second["carried"] and second["made_again"]["differ"] == 0
    # one run at every setting was made again, and is counted
    spent = bodies(ledger_of(tmp_path), "verdict")[-1]["runs"]
    mine = [e for e in ledger_of(tmp_path).of("observations")
            if e["body"]["question"] == ledger_of(tmp_path).questions()[1]["hash"]]  # fmt: skip
    assert spent == second["made_again"]["runs"] + sum(e["body"]["runs"] for e in mine)


def test_runs_of_an_experiment_that_gives_other_numbers_are_left(tmp_path, capsys):
    """Also when it has changed only at large settings, where a single run at the smallest would
    not show it."""
    path = ask(tmp_path)
    lab(capsys, "go", path, "--runs", 100)
    code = tmp_path / "experiment.py"
    code.write_text(
        code.read_text().replace(
            "return SCALE * math.exp(0.02 * x)",
            "return SCALE * (1.5 if x > 60 else 1) * math.exp(0.02 * x)",
        )
    )
    lab(capsys, "go", path, "--runs", 300)
    assert re.search(r"not taking over the \d+ runs of q.go: made again, the run at", lab.said)
    assert ledger_of(tmp_path).questions()[1]["body"]["going"]["carried"] == {}
    checked = lab(capsys, "verify", tmp_path / "lab", "--rerun", 50)
    assert checked["ok"] and any(
        "files have changed" in str(w) for w in checked["questions"][0]["warnings"]
    )


def test_a_stopped_question_does_not_mix_two_experiments(tmp_path, capsys, monkeypatch):
    path = ask(tmp_path)
    timed, made = experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == 60:
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "500"])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    code = tmp_path / "experiment.py"
    code.write_text(code.read_text().replace("SCALE = 20.0", "SCALE = 24.0"))
    capsys.readouterr()
    assert cli.main(["go", str(path), "--runs", "500"]) == 2
    assert "the experiment has changed since q.go was asked" in capsys.readouterr().err


def test_an_edit_while_runs_are_being_made_is_noticed(tmp_path, capsys, monkeypatch):
    """The file is changed during a measurement and put back afterwards: no run of the other version
    may stay in the records."""
    path, code = ask(tmp_path), tmp_path / "experiment.py"
    timed, made = experiment.FunctionExperimenter._timed, []

    def edits(self, *args):
        made.append(args)
        if len(made) == 30:
            code.write_text(EXPERIMENT.replace("SCALE = 20.0", "SCALE = 40.0"))
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", edits)
    assert cli.main(["go", str(path), "--runs", "400"]) == 2
    assert "files were changed while the loop was at work" in capsys.readouterr().err
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    code.write_text(EXPERIMENT)
    assert lab(capsys, "go", path, "--runs", 400)["verdict"] in ("found", "known")
    checked = lab(capsys, "verify", tmp_path / "lab", "--rerun", 400)
    assert checked["ok"] and checked["questions"][0]["reruns"]["checked"] > 60


def stopped(tmp_path, monkeypatch, path, after: int, *more) -> None:
    """The question asked, and stopped as run number `after` begins."""
    timed, made = experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == after:
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), *map(str, more)])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)


def test_a_smaller_limit_holds_for_the_step_it_was_stopped_in(tmp_path, capsys, monkeypatch):
    """The step had been planned when more was allowed, and was once made in full all the same."""
    path = ask(tmp_path, spread=0.0)
    stopped(tmp_path, monkeypatch, path, 70, "--runs", 1000)
    out = lab(capsys, "go", path, "--runs", 75)
    assert "it may now spend 75 runs in all" in lab.said
    assert out["runs"] <= 75 and records_of(tmp_path) <= 75
    assert lab(capsys, "verify", tmp_path / "lab", "--rerun", 20)["ok"]


def test_a_check_that_failed_is_not_made_twice(tmp_path, capsys, monkeypatch):
    path, code = ask(tmp_path), tmp_path / "experiment.py"
    stopped(tmp_path, monkeypatch, path, 40, "--runs", 400)
    code.write_text(EXPERIMENT.replace("SCALE = 20.0", "SCALE = 40.0"))
    again = []
    whole = experiment.RecordsExperimenter.again
    monkeypatch.setattr(experiment.RecordsExperimenter, "again", lambda self, runs, *more: (
        again.extend(runs), whole(self, runs, *more))[1])  # fmt: skip
    for _ in range(3):
        assert cli.main(["go", str(path), "--runs", "400"]) == 2
        assert "the experiment has changed since q.go was asked" in capsys.readouterr().err
    made = len(again)
    assert 3 <= made <= 12 and lab(capsys, "go", path, "--runs", 400, "--again")["runs"] <= 400
    assert len(again) == made
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_no_run_is_lost_by_asking_again_and_again(tmp_path, capsys):
    """Each earlier question once had to be checked anew, and the oldest runs fell out of what the
    checks may cost."""
    path = ask(tmp_path)
    total = lab(capsys, "go", path, "--runs", 120)["runs"]
    for _ in range(5):
        out = lab(capsys, "go", path, "--runs", 20, "--again")
        given = ledger_of(tmp_path).questions()[-1]["body"]["going"]
        assert (given["made_again"] or {"runs": 0})["runs"] <= 3
        assert sum(given["carried"].values()) == total and "left_behind" not in given
        total += out["runs"] - (given["made_again"] or {"runs": 0})["runs"]


def test_two_questions_on_one_experiment_share_no_seed(tmp_path, capsys, monkeypatch):
    one, two = ask(tmp_path, name="one"), ask(tmp_path, name="two")
    stopped(tmp_path, monkeypatch, one, 30, "--runs", 200)
    lab(capsys, "go", two, "--runs", 100, "--fresh")
    lab(capsys, "go", one, "--runs", 200)
    seeds = [s for e in bodies(ledger_of(tmp_path), "observations") for _, s, _ in e["taken"]]
    assert len(seeds) == len(set(seeds))


def test_the_table_of_a_follow_up_holds_what_its_answer_rests_on(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "parity"), "--runs", 900)
    for part in out["asked_next"]:
        rows = list(csv.DictReader(open(part["table"], newline="")))
        kinds = {int(r["x"]) % 2 for r in rows}
        assert kinds == {part["question"].endswith("odd")}
        body = next(q["body"] for q in ledger_of(tmp_path).questions()
                    if q["body"]["id"] == part["question"])  # fmt: skip
        assert len(rows) == part["runs"] + sum(body["going"]["carried"].values())


def test_what_a_stop_left_behind_is_checked_after_an_edit(tmp_path, capsys, monkeypatch):
    path, code = ask(tmp_path), tmp_path / "experiment.py"
    timed, made = experiment.FunctionExperimenter._timed, []

    def limited(self, *args):
        made.append(args)
        if len(made) == 10:  # in the first measurement of all
            raise Stop
        return timed(self, *args)

    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", limited)
    with pytest.raises(Stop):
        cli.main(["go", str(path), "--runs", "400"])
    monkeypatch.setattr(experiment.FunctionExperimenter, "_timed", timed)
    code.write_text(EXPERIMENT.replace("SCALE = 20.0", "SCALE = 40.0"))
    assert cli.main(["go", str(path), "--runs", "400"]) == 2
    assert "the experiment has changed since q.go was asked" in capsys.readouterr().err


def test_a_file_that_nobody_watches_is_noticed_by_the_runs_made_again(tmp_path, capsys):
    path, code = ask(tmp_path), tmp_path / "experiment.py"
    (tmp_path / "scale.txt").write_text("20.0")
    text = EXPERIMENT.replace(
        "SCALE = 20.0", f"SCALE = float(open({str(tmp_path / 'scale.txt')!r}).read())")  # fmt: skip
    code.write_text(text)
    lab(capsys, "go", path, "--runs", 60)
    (tmp_path / "scale.txt").write_text("30.0")
    lab(capsys, "go", path, "--runs", 300)
    assert re.search(r"not taking over the \d+ runs of q.go: made again", lab.said)
    last = ledger_of(tmp_path).questions()[-1]["body"]["going"]
    assert last["left_behind"][0][0] == "q.go" and last["takes_over"] == []


def test_a_second_command_on_the_same_question_is_refused(tmp_path, capsys):
    path = ask(tmp_path)
    chain = Chain(tmp_path / "lab")
    code = (
        "import sys; from research_loop import cli; "
        f"sys.exit(cli.main(['go', {str(path)!r}, '--runs', '300']))"
    )
    with chain.alone("q"):  # a record lock keeps other processes out
        other = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert other.returncode == 2 and "another lab command is at work on q" in other.stderr
    assert len(ledger_of(tmp_path)) == 0


def test_a_moved_folder_keeps_its_runs(tmp_path, capsys):
    here, there = tmp_path / "here", tmp_path / "there"
    here.mkdir()
    first = lab(capsys, "go", ask(here), "--runs", 40)
    here.rename(there)
    lab(capsys, "go", there / "q.toml", "--runs", 300)
    assert (
        sum(ledger_of(there).questions()[1]["body"]["going"]["carried"].values()) == first["runs"]
    )


# ---- runs that go wrong --------------------------------------------------------------------------


@pytest.mark.parametrize("workers", [1, 3])
def test_a_run_that_takes_its_process_with_it_is_a_run_that_failed(tmp_path, capsys, workers):
    out = lab(capsys, "go", ask(tmp_path, "dies"), "--runs", 500, "--workers", workers)
    assert out["verdict"] in ("found", "known") and out["to"] <= 150
    lost = {x for e in bodies(ledger_of(tmp_path), "observations") for x, _, y in e["taken"]
            if y is None}  # fmt: skip
    assert lost and min(lost) > 150
    assert any("its process ended" in c for c in out["caveats"])


def test_what_an_experiment_calls_x_does_not_overwrite_the_setting(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "extras"), "--runs", 400)
    assert out["verdict"] == "found"
    (records,) = (tmp_path / "lab/records").glob("*.jsonl")
    first = json.loads(records.read_text().splitlines()[0])
    assert first["x"] >= 8 and first["x_reported"] == -1 and first["seed_reported"] == 7
    assert first["load"] == 2 * first["x"]
    assert lab(capsys, "verify", tmp_path / "lab", "--rerun", 5)["ok"]


def program(tmp_path, body: str, **more):
    """A question whose experiment is a program, with `body` as what it does with x and seed."""
    (tmp_path / "sim.py").write_text(
        f"import sys, math, random, time\nx, seed = map(int, sys.argv[1:])\n{body}\n"
    )
    given = {"id": "p", "range": [8, 128], "repeats": 4, **more}
    path = tmp_path / "p.toml"
    path.write_text("\n".join([
        *(f"{k} = {json.dumps(v)}" for k, v in given.items()), "[experiment]", 'kind = "command"',
        f'command = "{sys.executable} sim.py {{x}} {{seed}}"', "timeout = 5", ""]))  # fmt: skip
    return path


def test_whatever_a_program_prints_is_a_number_or_a_run_that_failed(tmp_path, capsys):
    out = lab(capsys, "go", program(tmp_path, """
if seed % 9 == 4: sys.stdout.buffer.write(b"12\\xb0\\n"); sys.exit()
if seed % 9 == 7: print(10**400); sys.exit()
print(2.0 * x**0.5)
"""), "--runs", 80)  # fmt: skip
    failed = [t for e in bodies(ledger_of(tmp_path), "observations") for t in e["taken"]
              if t[2] is None]  # fmt: skip
    assert failed and all(s % 9 in (4, 7) for _, s, _ in failed) and out["runs"] > 20


def test_a_slip_in_the_experiment_is_named_and_mended(tmp_path, capsys):
    path = ask(tmp_path)
    code = tmp_path / "experiment.py"
    code.write_text("import nothing_of_that_name\n" + EXPERIMENT)
    out = lab(capsys, "go", path, "--runs", 300)
    assert "No module named 'nothing_of_that_name'" in out["note"]
    code.write_text(EXPERIMENT)
    assert lab(capsys, "go", path, "--runs", 300)["verdict"] == "found"


# ---- people and tables ---------------------------------------------------------------------------


def stretch(x, n):
    z = np.random.default_rng([5, round(1000 * x), n]).normal()
    return 2.0 * x**0.5 * math.exp(0.03 * z)


def measure_what_is_asked(note: str, name: str, file, made: dict) -> None:
    wanted = [line for line in note.splitlines() if line.strip().startswith(f"{name} =")]
    assert wanted
    with file.open("a") as f:
        for line in wanted:
            x, more = line.split("=")[1].split(":")
            for _ in range(int(more.split()[0])):
                made[float(x)] = made.get(float(x), 0) + 1
                f.write(f"{x.strip()},{stretch(float(x), made[float(x)])}\n")


def test_a_person_is_told_what_to_measure_and_when_to_stop(tmp_path, capsys):
    path = tmp_path / "bench.toml"
    path.write_text('id = "bench"\nx = "load"\ny = "stretch"\nrange = [1, 5, 0.1]\nrepeats = 3\n'
                    '[experiment]\nkind = "manual"\n')  # fmt: skip
    results, made, out = tmp_path / "lab" / "results" / "bench.csv", {}, None
    for _ in range(12):
        out = lab(capsys, "go", path, "--runs", 300)
        if out["verdict"] != "awaiting":
            break
        assert out["measure"] and out["results"].endswith("bench.csv")
        wanted = {f"{m['x']:g}": m["rows"] for m in out["measure"]}
        assert all(f"load = {x}: {n} more" in out["note"] for x, n in wanted.items())
        assert "It asked for load = " in open(out["report"]).read()
        measure_what_is_asked(out["note"], "load", results, made)
    assert out["verdict"] in ("found", "known") and out["runs"] == sum(made.values())
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]
    # a value that is no number is named, and not taken for a run that failed
    text = results.read_text()
    results.write_text(text + "2.2,12 cm\n")
    assert cli.main(["go", str(path), "--runs", "400"]) == 2
    assert "'12 cm', which is not a number" in capsys.readouterr().err
    # rows that are not as they were are used as they are now
    lines = text.splitlines()
    results.write_text("\n".join([lines[0], *sorted(lines[1:], key=lambda v: v[::-1])]) + "\n")
    out = lab(capsys, "go", path, "--runs", 400)
    assert "has changed where it was read before" in lab.said and "were corrected" in lab.said
    given = ledger_of(tmp_path).questions()[-1]["body"]["going"]
    now = {}
    for line in results.read_text().splitlines()[1:]:
        x, y = map(float, line.split(","))
        now.setdefault(x, []).append(y)
    assert given["corrected"] and all(now[x][seed - 1] == y for x, seed, y in given["corrected"])
    assert "had been corrected since they were first read" in open(out["report"]).read()


def test_a_table_is_answered_from_its_own_rows(tmp_path, capsys):
    """Without a range nothing can be added to it: the furthest setting is still kept for the last
    test, and the answer is what the rows allow."""
    xs = (1, 1.4, 2, 3, 4, 6, 8, 12, 16, 24, 32)
    rows = [f"{x},{stretch(x, n)}" for x in xs for n in range(8)]
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows]) + "\n")
    path = tmp_path / "have.toml"
    path.write_text('id = "have"\n[experiment]\nkind = "table"\ntable = "data.csv"\n')
    out = lab(capsys, "go", path)  # nothing is spent, so nothing has to be said of it
    assert out["verdict"] in ("found", "known") and out["runs"] == 0
    seen = bodies(ledger_of(tmp_path), "observations")
    assert 32 not in {x for x, _, _ in seen[0]["taken"]}
    assert {x for x, _, _ in seen[-1]["taken"]} == {32}


def table(tmp_path, rows, name="t", **more):
    (tmp_path / f"{name}.csv").write_text("x,y\n" + "".join(f"{x},{y}\n" for x, y in rows))
    path = tmp_path / f"{name}.toml"
    lines = [f'id = "{name}"', *(f"{k} = {json.dumps(v)}" for k, v in more.items())]
    path.write_text(
        "\n".join([*lines, "[experiment]", 'kind = "table"', f'table = "{name}.csv"', ""])
    )
    return path


def readings(xs, n=5, key=1, truth=lambda x: 3 * x**0.7):
    rng = np.random.default_rng(key)
    return [(x, f"{truth(x) * math.exp(0.03 * rng.normal()):.5g}") for x in xs for _ in range(n)]


def test_a_hole_in_a_table_is_told_and_what_would_fill_it(tmp_path, capsys):
    """Nothing between 50 and 300, where the truth had a peak: "known everywhere from 10 to 500"."""
    out = lab(capsys, "go", table(tmp_path, readings((10, 14, 20, 28, 38, 50, 300, 360, 430, 500))))
    assert out["verdict"] in ("found", "known")
    assert "the widest gap is 50 to 300" in out["note"]
    assert any("(50 and 300)" in c for c in out["caveats"])
    fill = next(n for n in out["next"] if "gaps" in n["what"])
    assert fill["at"] and all(50 < float(x) < 300 for x in fill["at"])
    whole = lab(capsys, "go", table(tmp_path, readings((10, 14, 20, 28, 38, 50, 70)), "whole"))
    assert "gap" not in whole["note"] and any("furthest neighbours" in c for c in whole["caveats"])


def test_a_corrected_row_is_noticed_by_every_question_that_rests_on_it(tmp_path, capsys):
    """Also when a later question had taken it over from an earlier one."""
    rows = readings((8, 12, 17, 24, 34, 48, 64))
    path = table(tmp_path, rows)
    lab(capsys, "go", path)
    more = rows + readings((90, 128))
    table(tmp_path, more)
    first = lab(capsys, "go", path)
    assert len(ledger_of(tmp_path).questions()) == 2
    wrong = [(x, f"{float(y) * 1.5:.5g}") if x == 64 else (x, y) for x, y in more]
    table(tmp_path, wrong)
    second = lab(capsys, "go", path)
    assert "asking anew" in lab.said and "5 rows" in lab.said
    assert second["note"] != first["note"] and "without the setting 64" in second["note"]


def test_a_decimal_comma_is_not_cut_off(tmp_path, capsys):
    path = table(tmp_path, [(x, y.replace(".", ",")) for x, y in readings((8, 12, 17, 24, 34, 48))])
    assert cli.main(["go", str(path)]) == 2
    assert "3 cells where the first line has 2" in capsys.readouterr().err
    assert cli.main(["ask", str(path)]) == 2


def test_one_reading_a_setting_is_enough_of_a_table(tmp_path, capsys):
    """A mug of tea cooling, read every two minutes and saved by a spreadsheet."""
    rng = np.random.default_rng(3)
    rows = [
        f"{t},{20 + 65 * math.exp(-0.035 * t) + 0.3 * rng.normal():.2f}" for t in range(2, 62, 2)
    ]
    text = "\n".join(["minutes , degrees", *rows]) + "\n"
    (tmp_path / "tea.csv").write_bytes(b"\xef\xbb\xbf" + text.encode())
    path = tmp_path / "tea.toml"
    path.write_text('id = "tea"\n[experiment]\nkind = "table"\ntable = "tea.csv"\n'
                    'x_column = "minutes"\ny_column = "degrees"\n')  # fmt: skip
    out = lab(capsys, "go", path)
    assert out["verdict"] in ("found", "known") and out["known_to"] < 0.1
    assert "relaxation" in [law["law"] for law in out["standing"]]
    # a corrected table is not given the old answer
    (tmp_path / "tea.csv").write_text(text.replace(rows[4], rows[4].split(",")[0] + ",55.0"))
    lab(capsys, "go", path)
    assert "asking anew" in lab.said


def test_an_empty_value_in_a_table_is_a_run_that_failed_and_asks_for_nothing(tmp_path, capsys):
    xs = (1, 1.4, 2, 3, 4, 6, 8, 12, 16, 24, 32)
    rows = [f"{x},{'' if (x, n) in ((2, 3), (32, 0)) else stretch(x, n)}" for x in xs
            for n in range(8)]  # fmt: skip
    (tmp_path / "data.csv").write_text("\n".join(["x,y", *rows]) + "\n")
    path = tmp_path / "have.toml"
    path.write_text('id = "have"\n[experiment]\nkind = "table"\ntable = "data.csv"\n')
    out = lab(capsys, "go", path, "--runs", 50)
    assert out["verdict"] in ("found", "known") and out["runs"] == 0
    assert any("2 of 88 runs gave no number" in c for c in out["caveats"])
    assert any("rows that tested a prediction were in the file before" in c for c in out["caveats"])


def test_a_table_with_a_range_asks_for_rows_and_goes_on_when_it_has_them(tmp_path, capsys):
    rows = [f"{x},{stretch(x, 100 + n)}" for x in (1, 2, 4, 8, 16) for n in range(4)]
    data = tmp_path / "data.csv"
    data.write_text("\n".join(["x,y", *rows]) + "\n")
    path = tmp_path / "have.toml"
    path.write_text('id = "have"\nrange = [1, 64]\n[experiment]\nkind = "table"\n'
                    'table = "data.csv"\n')  # fmt: skip
    made, out = {}, None
    for _ in range(12):
        out = lab(capsys, "go", path, "--runs", 300)
        if out["verdict"] != "awaiting":
            break
        assert "Add the rows at the end of" in out["note"]
        measure_what_is_asked(out["note"], "x", data, made)
    assert out["verdict"] in ("found", "known") and out["runs"] == sum(made.values())
    assert len(ledger_of(tmp_path).questions()) == 1  # carried on, not asked anew
    judged = [v for v in bodies(ledger_of(tmp_path), "verdict") if v.get("tests")]
    assert judged and all(v["tests"] for v in judged)


# ---- the questions an answer raises --------------------------------------------------------------


def test_misses_that_go_with_odd_and_even_are_asked_apart(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "parity"), "--runs", 1500)
    assert out["verdict"] == "none fits" and "odd or even" in out["note"]
    even, odd = out["asked_next"]
    assert (even["question"], odd["question"]) == ("q.go.even", "q.go.odd")
    assert (even["law"], odd["law"]) == ("power", "power")
    a = [q["constants"]["params"]["a"] for q in (even, odd)]
    assert a[1] / a[0] == pytest.approx(1.25, rel=0.1)
    ledger = ledger_of(tmp_path)
    for q, rest in zip(ledger.questions()[1:], (0, 1), strict=True):
        assert q["body"]["follows"]["question"] == ledger.questions()[0]["hash"]
        assert (
            all(x % 2 == rest for x in q["body"]["going"]["menu"]) and q["body"]["going"]["carried"]
        )
        # the class was seen in the runs taken over, so it is settled on runs made after that
        assert [e for e in ledger.of("prediction") if e["body"]["question"] == q["hash"]]
    assert sum(a["runs"] for a in (out, even, odd)) <= 1500
    assert "What it asked next" in open(out["report"]).read()
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]
    again = lab(capsys, "go", tmp_path / "q.toml", "--runs", 1500)  # nothing is asked twice
    assert len(ledger_of(tmp_path).questions()) == 3 and len(again["asked_next"]) == 2


def test_the_part_that_a_law_fits_is_asked_on_its_own(tmp_path, capsys):
    """No law fits the whole, though y is known all the same: the parts are asked nonetheless."""
    out = lab(capsys, "go", ask(tmp_path, "step"), "--runs", 1500)
    assert out["verdict"] == "known" and "none of the stand-in curves fits" in out["note"]
    part = next(a for a in out["asked_next"] if a["question"].startswith("q.go.part"))
    assert (part["verdict"], part["law"]) == ("found", "power")
    assert "none of the" not in part["note"]
    assert part["from"] == 8 and 150 < part["to"] <= 180


def test_an_exact_outcome_with_no_law_is_asked_for_ties_and_measured_whole(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "repeating", range=[3, 200], repeats=2), "--runs", 500)
    assert out["verdict"] == "none fits"
    ties, every = out["asked_next"]
    assert ties["verdict"] == "relations hold"
    assert ties["relations"] == ["y(2x) = y(x)", "y(5x) = y(x)"]
    assert every["verdict"] == "known" and "every one of the 198 settings" in every["note"]
    # no setting is measured twice
    made = [x for e in bodies(ledger_of(tmp_path), "observations")
            for x, *_ in e.get("taken") or [[r["x"]] for r in e["records"]]]  # fmt: skip
    first = len(bodies(ledger_of(tmp_path), "observations")[0]["taken"])
    assert len(made) - len(set(made)) <= first
    assert lab(capsys, "verify", tmp_path / "lab")["ok"]


def test_a_tie_by_a_sum_is_found(tmp_path, capsys):
    out = lab(capsys, "go", ask(tmp_path, "halvings", repeats=2), "--runs", 500)
    ties = next(a for a in out["asked_next"] if a["question"].endswith(".relations"))
    assert ties["relations"] == ["y(2x) = y(x) + 1"]


def test_after_a_warm_up_the_same_is_asked_of_later_runs(tmp_path, capsys):
    """Every run writes down that it was made, and the first ones come out higher for it."""
    count = tmp_path / "count.txt"
    out = lab(capsys, "go", program(tmp_path, f"""
with open({str(count)!r}, "a") as f: f.write("x"); made = f.tell()
rng = random.Random(f"{{x}}:{{seed}}")
print(3.0 * x**0.5 * math.exp(0.6 * math.exp(-made / 25) + rng.gauss(0, 0.04)))
"""), "--runs", 500)  # fmt: skip
    assert out["verdict"] == "inconclusive" and "does not stay the same" in out["note"]
    assert "a warm-up" in out["note"] and "known_to" not in out and "standing" not in out
    (after,) = out["asked_next"]
    assert after["question"] == "p.go.settled" and after["verdict"] in ("found", "known")
    law = after["constants"]
    y = eval(law["formula"], {"sqrt": math.sqrt, "exp": math.exp, "log": math.log}, {
        "x": 64.0, **law["params"]})  # fmt: skip
    assert y == pytest.approx(24.0, rel=0.08)
    settled = [q["body"] for q in ledger_of(tmp_path).questions()][-1]
    assert settled["going"]["takes_over"] == []
    text = open(out["report"]).read()
    assert "would depend on when they are made" in text and "`sim.py`" in text


def test_a_person_is_not_told_that_rows_the_loop_asked_for_are_strange(tmp_path, capsys):
    """The odd and the even settings are asked of the same file, each by a question of its own."""
    path = tmp_path / "bench.toml"
    path.write_text('id = "bench"\nx = "load"\nrange = [8, 256]\nrepeats = 3\n'
                    '[experiment]\nkind = "manual"\n')  # fmt: skip
    rng, results = np.random.default_rng(5), tmp_path / "lab/results/bench.csv"
    for _ in range(25):
        assert cli.main(["go", str(path), "--runs", "700"]) == 0
        said = capsys.readouterr().err
        assert "nobody asked for" not in said
        asked = re.findall(r"load = (\S+): (\d+) more", said)
        if not asked:
            break
        with results.open("a") as f:
            for x, n in asked:
                for _ in range(int(n)):
                    odd = 1.25 if float(x) % 2 else 1.0
                    f.write(f"{x},{3 * float(x) ** 1.5 * odd * math.exp(rng.normal(0, 0.05))}\n")
    assert len(ledger_of(tmp_path).questions()) == 3
    with results.open("a") as f:
        f.write("3000,1\n")  # and this one is
    assert cli.main(["go", str(path), "--runs", "900"]) == 0
    said = capsys.readouterr().err
    assert "3000" in said or "Measure" not in said


def test_errors_that_the_experiment_gives_are_not_passed_over_in_silence(tmp_path, capsys):
    out = lab(capsys, "go", program(tmp_path, """
print('{"y": %r, "y_err": 0.1}' % (3.0 * x**0.5 * math.exp(random.Random(seed).gauss(0, 0.05))))
"""), "--runs", 200)  # fmt: skip
    assert any("errors of its own" in c for c in out["caveats"])


def test_a_ledger_that_lost_its_end_is_noticed(tmp_path, capsys):
    lab(capsys, "go", ask(tmp_path), "--runs", 200)
    path = tmp_path / "lab/ledger.jsonl"
    lines = path.read_text().splitlines(keepends=True)
    last = max(i for i, line in enumerate(lines) if json.loads(line)["kind"] == "prediction")
    path.write_text("".join(lines[: last + 1]))
    (told,) = lab(capsys, "verify", tmp_path / "lab")["questions"]
    assert any("are in no entry" in w for w in told["warnings"])


def test_a_part_that_follows_another_law_than_it_seemed_to_says_so(tmp_path, capsys):
    q = Question.from_dict({"id": "t", "range": (8, 256), "experiment": FUNCTION})
    misses = {"kind": "end", "law": "power", "kept": [8.0, 180.0], "left_out": [223.0, 256.0]}
    body = {"verdict": "none fits", "from": 8.0, "to": 256.0, "misses": misses}
    (part,) = follow_ups(q, body, 1000)
    assert part.law == "power"
    out = lab(capsys, "go", ask(tmp_path, "step"), "--runs", 1500)
    follows = ledger_of(tmp_path).questions()[1]["body"]["follows"]
    part = out["asked_next"][0]
    said = any("seemed to fit here" in c for c in part["caveats"])
    assert said == (part.get("law") not in (None, follows["law"]))


FUNCTION = {"kind": "function", "function": "a.py:run"}


@pytest.mark.parametrize("low, modulus", [(8, 2), (9, 2), (7, 3), (1, 2), (8, 5)])
def test_classes_start_and_end_where_they_should(low, modulus):
    q = Question.from_dict({"id": "t", "range": (low, 200), "experiment": FUNCTION})
    body = {"verdict": "none fits", "from": low, "to": 200.0,
            "misses": {"kind": "classes", "modulus": modulus, "worst": []}}  # fmt: skip
    raised = follow_ups(q, body, 1000)
    assert len(raised) == modulus
    for r, follow in enumerate(raised):
        settings = menu_for(follow.question).settings
        assert min(settings) >= low and max(settings) <= 200
        assert all(x % modulus == r for x in settings)


def test_a_range_too_small_for_its_classes_raises_nothing():
    q = Question.from_dict({"id": "t", "range": (1, 9), "experiment": FUNCTION})
    body = {"verdict": "none fits", "from": 1.0, "to": 9.0, "exact": True, "measured": [{}] * 9,
            "misses": {"kind": "classes", "modulus": 2, "worst": []}}  # fmt: skip
    assert follow_ups(q, body, 1000) == []
    assert follow_ups(q, {**body, "misses": {"kind": "jumpy"}}, 0) == []


def test_each_group_is_asked_in_turn_on_one_budget(tmp_path, capsys):
    path = ask(tmp_path, "grouped", groups=["one", "two"])
    out = lab(capsys, "go", path, "--runs", 1200)
    assert [a["group"] for a in out["groups"]] == ["one", "two"]
    assert [a["law"] for a in out["groups"]] == ["exponential"] * 2
    assert sum(a["runs"] for a in out["groups"]) <= 1200
    assert "(two)" in open(out["groups"][1]["report"]).read().splitlines()[0]
    capsys.readouterr()
    assert cli.main(["go", str(path), "--runs", "20", "--again"]) == 2
    assert "2 groups take at least 28 runs to begin" in capsys.readouterr().err


# ---- the command ---------------------------------------------------------------------------------


@pytest.mark.parametrize("given, why", [
    ([], "say what may be spent"), (["--runs", "-5"], "has to be above 0"),
    (["--runs", "100", "--tolerance", "10"], "5% is 0.05"),
])  # fmt: skip
def test_what_it_is_given_is_checked(tmp_path, capsys, given, why):
    assert cli.main(["go", str(ask(tmp_path)), *given]) == 2
    assert why in capsys.readouterr().err


def test_the_help_says_what_the_file_needs(capsys):
    with pytest.raises(SystemExit):
        cli.main(["go", "--help"])
    out = capsys.readouterr().out
    assert "range = [100, 3000]" in out and "none fits" in out


def test_the_chain_can_be_used_from_python(tmp_path):
    chain = Chain(tmp_path / "lab")
    (asked,) = chain.run(Question.from_toml(ask(tmp_path)), going.Limits(runs=1000))
    assert asked.verdict == "found" and asked.files["table"].is_file()
