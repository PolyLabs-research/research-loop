"""An experiment may import what lies beside it, as a script may, wherever `lab` is started."""

import json
import os
import sys

import pytest

from research_loop import cli, experiment
from research_loop.ledger import Ledger


def folder(tmp_path, name, factor, more=""):
    """An experiment y = factor x, with the factor in a module beside it."""
    d = tmp_path / name
    d.mkdir()
    (d / "helper.py").write_text(f"READ = []\nREAD.append(1)\nFACTOR = {factor}\n{more}")
    (d / "sim.py").write_text(
        "from helper import FACTOR, READ\n\ndef run(x, seed):\n"
        "    import helper\n    READ.append(1)\n"
        "    return {'y': FACTOR * x, 'note': len(READ), 'same': helper.FACTOR == FACTOR}\n"
    )
    (d / f"{name}.toml").write_text(
        f'id = "{name}"\nrange = [3, 40]\n[experiment]\nkind = "function"\n'
        'function = "sim.py:run"\nfiles = ["helper.py"]\n'
    )
    return d


@pytest.mark.parametrize("command", [
    ["go", "--runs", "120"], ["go", "--runs", "120", "--workers", "3"],
])  # fmt: skip
def test_an_experiment_finds_what_lies_beside_it(tmp_path, capsys, monkeypatch, command):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", [p for p in sys.path if p not in ("", str(tmp_path))])
    before = list(sys.path)
    for name, factor in (("one", 2.0), ("two", 7.0)):
        d = folder(tmp_path, name, factor)
        capsys.readouterr()
        assert cli.main([command[0], str(d / f"{name}.toml"), *command[1:]]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["law"] == "linear" and out["constants"]["params"]["a"] == pytest.approx(factor)
        taken = Ledger(d / "lab" / "ledger.jsonl").of("observations")[0]["body"]["taken"]
        assert all(y == factor * x for x, _, y in taken)
    assert sys.path == before


def test_two_helpers_of_one_name_are_told_apart_and_read_once(tmp_path):
    one, two = folder(tmp_path, "one", 2.0), folder(tmp_path, "two", 7.0)
    before = list(sys.path)
    for d, factor in ((one, 2.0), (two, 7.0), (one, 2.0)):
        told = [experiment._call(f"{d / 'sim.py'}:run", 5.0, s) for s in (1, 2)]
        assert [t["y"] for t in told] == [5 * factor] * 2 and all(t["same"] for t in told)
        # what a module holds lasts from run to run: a client, a cache
        assert told[1]["note"] == told[0]["note"] + 1
    assert told[0]["note"] == 4  # also when another experiment came between
    assert sys.path == before and "helper" in sys.modules


def test_what_the_loop_itself_uses_is_never_taken_away(tmp_path):
    """An experiment in the very folder that holds a package of the loop's."""
    home = os.path.dirname(os.path.dirname(os.path.abspath(experiment.__file__)))
    assert "research_loop" not in {n.partition(".")[0] for n in experiment._imported_from(home)}
    d = folder(tmp_path, "one", 2.0)
    (d / "statistics.py").write_text("raise RuntimeError('not the one that anybody meant')\n")
    assert experiment._call(f"{d / 'sim.py'}:run", 5.0, 1)["y"] == 10.0
    assert str(d) not in sys.path  # so that nothing here finds that file


def test_a_module_that_is_nowhere_is_still_said_to_be_missing(tmp_path):
    d = folder(tmp_path, "one", 2.0)
    (d / "sim.py").write_text("import nowhere_at_all\n\ndef run(x, seed):\n    return x\n")
    told, _ = experiment._timed_call(f"{d / 'sim.py'}:run", 5.0, 1, None, True)
    assert told["y"] is None and "No module named 'nowhere_at_all'" in told["note"]
