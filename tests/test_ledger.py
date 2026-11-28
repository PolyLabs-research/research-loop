"""The ledger: a chain that shows any edit, and the order check."""

import json

import pytest

from research_loop.ledger import GENESIS, Ledger, LedgerError, canonical, clean


def _ledger(path):
    ledger = Ledger(path)
    ledger.append("question", {"id": "q"})
    ledger.append("prediction", {"law": "y = 2x"})
    return ledger


def test_entries_are_chained_and_reload(tmp_path):
    path = tmp_path / "ledger.jsonl"
    ledger = _ledger(path)
    assert ledger.entries[0]["prev"] == GENESIS
    assert ledger.entries[1]["prev"] == ledger.entries[0]["hash"] == Ledger(path).entries[0]["hash"]
    assert Ledger(path).verify() == []
    assert Ledger(path).head == ledger.entries[1]["hash"]


def test_an_edited_entry_breaks_the_chain(tmp_path):
    path = tmp_path / "ledger.jsonl"
    _ledger(path)
    lines = path.read_text().splitlines()
    entry = json.loads(lines[0])
    entry["body"]["id"] = "another"
    path.write_text("\n".join([canonical(entry), lines[1]]) + "\n")
    assert any("does not match its hash" in p for p in Ledger(path).verify())


def test_a_removed_entry_breaks_the_chain(tmp_path):
    path = tmp_path / "ledger.jsonl"
    _ledger(path)
    path.write_text(path.read_text().splitlines()[1] + "\n")
    assert Ledger(path).verify()


def test_a_partial_last_line_is_reported_and_blocks_appending(tmp_path):
    path = tmp_path / "ledger.jsonl"
    _ledger(path)
    with path.open("a") as f:
        f.write('{"seq": 2, "kind"')
    ledger = Ledger(path)
    assert ledger.truncated and len(ledger) == 2
    with pytest.raises(LedgerError):
        ledger.append("verdict", {})


def test_unknown_kinds_are_refused_and_kinds_can_be_set():
    with pytest.raises(ValueError):
        Ledger(None).append("source", {})
    assert Ledger(None, kinds=("source",)).append("source", {})["seq"] == 0


def test_clean_needs_no_numpy_and_drops_non_finite_numbers():
    class Scalar:
        def item(self):
            return 3

    class Array:
        def tolist(self):
            return [1.5, float("nan")]

    assert clean({"a": (1, Scalar()), "b": Array(), 3: float("inf")}) == {
        "a": [1, 3],
        "b": [1.5, None],
        "3": None,
    }
