"""The data ledger: intake, the split, the seal, and seeds."""

import pytest
from helpers import project, table

from research_loop import data


def test_intake_records_every_file_and_notices_a_change(tmp_path):
    p = project(tmp_path)
    csv = table(p.root / "data" / "t.csv")
    body = data.add(p, "t", csv, note="made for the test", seen="nothing")["body"]
    assert body["path"] == "data/t.csv" and body["format"] == "csv"
    assert body["files"][0]["bytes"] == csv.stat().st_size
    assert data.Source(p, "t").changed() == []
    with pytest.raises(data.DataError, match="already"):
        data.add(p, "t", csv)
    csv.write_text(csv.read_text().replace("2,4,g2", "2,5,g2"))
    assert data.Source(p, "t").changed() == ["t: t.csv has changed"]


def test_an_unsplit_source_is_all_open(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "t.csv", 30))
    src = data.Source(p, "t")
    assert src.parts == ["open"] and len(list(src.rows())) == 30


def test_a_split_by_row_seals_its_share_in_tranches(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "t.csv", 2000))
    body = data.split(p, "t", "row", 0.3, tranches=3)["body"]
    counts = body["rows_in"]
    assert sum(counts.values()) == 2000 and 1300 < counts["open"] < 1500
    assert all(150 < counts[f"heldout-{k}"] < 250 for k in (1, 2, 3))
    src = data.Source(p, "t")
    assert len(list(src.rows("open"))) == counts["open"]
    with pytest.raises(data.Sealed):
        list(src.rows("heldout-1"))
    with pytest.raises(data.Sealed):
        src.keep(["open", "heldout-2"])
    with pytest.raises(data.DataError, match="already split"):
        data.split(p, "t", "row", 0.5)


def test_a_split_by_key_keeps_a_group_together(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "t.csv", 400))
    data.split(p, "t", "key", 0.5, key="group", salt="s")
    src = data.Source(p, "t")
    open_groups = {row["group"] for row in src.rows("open")}
    keep = src.keep("open")
    assert open_groups and len(open_groups) < 10
    assert {g for g in (f"g{i}" for i in range(10)) if keep(g)} == open_groups


def test_a_split_by_order_holds_out_the_end(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "t.csv", 100))
    body = data.split(p, "t", "order", 0.4, tranches=2)["body"]
    assert body["rows_in"] == {"heldout-1": 20, "heldout-2": 20, "open": 60}
    src = data.Source(p, "t")
    assert [int(r["x"]) for r in src.rows("open")] == list(range(60))
    assert src.keep("open")(59) and not src.keep("open")(60)
    assert (
        data.part_of(body, None, 79) == "heldout-1" and data.part_of(body, None, 80) == "heldout-2"
    )


def test_a_directory_is_split_by_file(tmp_path):
    p = project(tmp_path)
    folder = p.root / "data" / "raw" / "docs"
    folder.mkdir(parents=True)
    for i in range(60):
        (folder / f"{i:03}.txt").write_text(f"document {i}\n")
    data.add(p, "docs", folder)
    counts = data.split(p, "docs", "file", 0.5)["body"]["rows_in"]
    src = data.Source(p, "docs")
    assert len(src.files("open")) == counts["open"] and counts["heldout-1"] == 60 - counts["open"]
    with pytest.raises(data.Sealed):
        src.files("heldout-1")


def test_a_file_in_another_format_is_split_with_keep(tmp_path):
    p = project(tmp_path)
    blob = p.root / "t.parquet"
    blob.write_bytes(b"\x00" * 64)
    data.add(p, "t", blob)
    with pytest.raises(data.DataError, match="number of rows"):
        data.split(p, "t", "order", 0.25)
    data.split(p, "t", "order", 0.25, units=1000)
    src = data.Source(p, "t")
    assert sum(src.keep("open")(i) for i in range(1000)) == 750
    with pytest.raises(data.DataError, match="does not read"):
        list(src.rows())


def test_a_tranche_is_claimed_then_spent_and_only_then_read(tmp_path):
    p = project(tmp_path)
    data.add(p, "t", table(p.root / "t.csv", 300))
    data.split(p, "t", "row", 0.4, tranches=2)
    src = data.Source(p, "t")
    assert src.state("heldout-1")["state"] == "sealed"
    with pytest.raises(data.DataError, match="not claimed"):
        data.spend(p, ["t:heldout-1"], "studies/a", "run")
    data.claim(p, ["t:heldout-1"], "studies/a", "question")
    with pytest.raises(data.DataError, match="already claimed"):
        data.claim(p, ["t:heldout-1"], "studies/b", "another")
    with pytest.raises(data.Sealed):
        list(data.Source(p, "t").rows("heldout-1"))
    data.spend(p, ["t:heldout-1"], "studies/a", "run")
    src = data.Source(p, "t")
    assert src.state("heldout-1") == {"state": "spent", "study": "studies/a"}
    assert list(src.rows("heldout-1")) and src.state("heldout-2")["state"] == "sealed"
    assert data.check_uses(p, "studies/a", "question", "run", ["t:heldout-1"]) == []
    assert data.check_uses(p, "studies/a", "question", "other-run", ["t:heldout-1"])
    assert data.ledger(p).verify() == []


def test_seeds_are_never_handed_out_twice(tmp_path):
    p = project(tmp_path)
    first = data.claim_seeds(p, 16, "study a")["body"]
    second = data.claim_seeds(p, 8, "study b")["body"]
    assert (first["first"], first["last"]) == (10_001, 10_016)
    assert (second["first"], second["last"]) == (10_017, 10_024)
