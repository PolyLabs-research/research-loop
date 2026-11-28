"""The data ledger: what the project started from, what of it may be looked at, and what has
been kept back for registered tests.

In lattice-lab a registered test got data nobody had seen by running fresh seeds. A project
that starts from data somebody hands it cannot make more, so unseen data is the scarce thing
and this module is its account book. Three kinds of entry cover the three places unseen data
comes from:

    source   a file or directory taken in: every file's size and sha256, where it came from,
             and what was already known about it before intake
    split    the rule that divides a source, once, into an open part and sealed held-out
             tranches. Made before anything is looked at. Open data is for looks; each
             registered test claims and spends one or more tranches
    seeds    a range of seed numbers handed out, for data that is generated: a range is never
             handed out twice

and two record what happens to a sealed tranche:

    claim    a registration has named it (written by `study.register`)
    spend    the registered run has started and may read it (written by `study.run`)

Reading a tranche is refused until its registered run starts (`Sealed`). After that it is
*spent*: anyone may read it, and it can never again count as unseen. A source with no split is
all open.

The seal guards against accident and leaves a record; it is not a lock. The files are on the
disk, and anything that reads them without this module is not stopped. `verify` cannot see
that, which is why the working rule (CLAUDE.md) is that data is only ever read through here.

Units and rules. A split assigns *units*:

    by = "row"    each row of a CSV, JSONL or text file, by its number
    by = "key"    every row that shares a column's value goes together (one patient, one
                  site, one day): use this whenever rows are not independent
    by = "file"   each file of a directory, by its relative path
    by = "order"  the last share of the rows (or of the files, sorted by name) is held out,
                  the tranches in order: for data in time order, where the test must be
                  later than what was looked at

All but "order" assign a unit by a hash of a recorded salt and the unit's name, so the
assignment does not depend on file order and can be recomputed by anyone.

    from research_loop import data
    trades = data.source("trades", near=__file__)
    for row in trades.rows("open"): ...
    trades.files("heldout-1")            # raises Sealed unless a registered run has spent it
    keep = trades.keep("open")           # for formats this module does not read: keep(i)
"""

from __future__ import annotations

import csv
import hashlib
import json
import secrets
from collections.abc import Callable, Iterator
from pathlib import Path

from research_loop.ledger import Ledger
from research_loop.project import Project, need

KINDS = ("source", "split", "seeds", "claim", "spend")
OPEN = "open"
BY = ("row", "key", "file", "order")
FIRST_REGISTERED_SEED = 10_001  # seeds 1 to 10,000 are open for building, tests and looks


class DataError(RuntimeError):
    """The data ledger was asked for something it cannot give."""


class Sealed(DataError):
    """A held-out tranche was read before its registered run started."""


def ledger(project: Project) -> Ledger:
    return Ledger(project.data_ledger, kinds=KINDS)


def hash_file(path: Path) -> tuple[int, str]:
    digest, size = hashlib.sha256(), 0
    with Path(path).open("rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def _format(path: Path) -> str:
    if path.is_dir():
        return "directory"
    return {
        ".csv": "csv",
        ".tsv": "tsv",
        ".jsonl": "jsonl",
        ".ndjson": "jsonl",
        ".txt": "lines",
    }.get(path.suffix.lower(), "other")


def _files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*") if p.is_file())


def add(project: Project, name: str, path: str | Path, note: str = "", seen: str = "") -> dict:
    """Take a file or a directory in as source `name`. `note`: what it is and where it came
    from. `seen`: what is already known about its contents, by whom (nothing is also an
    answer, and is the one to write down if true)."""
    book = ledger(project)
    if any(e["body"]["name"] == name for e in book.of("source")):
        raise DataError(f"there is already a source called {name!r}")
    if not name or ":" in name or "/" in name:
        raise DataError("a source's name is a plain word (no ':' or '/')")
    path = Path(path).resolve()
    if not path.exists():
        raise DataError(f"{path} does not exist")
    files = []
    for file in _files(path):
        size, digest = hash_file(file)
        relative = file.relative_to(path).as_posix() if path.is_dir() else file.name
        files.append({"path": relative, "bytes": size, "sha256": digest})
    if not files:
        raise DataError(f"{path} holds no files")
    return book.append(
        "source",
        {
            "name": name,
            "path": project.relative(path),
            "format": _format(path),
            "files": files,
            "bytes": sum(f["bytes"] for f in files),
            "note": note,
            "seen_before_intake": seen,
        },
    )


def _unit_hash(salt: str, unit: object) -> float:
    digest = hashlib.sha256(f"{salt}\x00{unit}".encode()).hexdigest()
    return int(digest[:16], 16) / 16**16


def part_of(split: dict | None, unit: object, index: int | None = None) -> str:
    """The part a unit falls in under a split's rule: "open" or "heldout-<k>"."""
    if split is None:
        return OPEN
    tranches = split["tranches"]
    if split["by"] == "order":
        cut, total = split["cut"], split["units"]
        if index < cut:
            return OPEN
        return f"heldout-{min(tranches - 1, (index - cut) * tranches // (total - cut)) + 1}"
    u = _unit_hash(split["salt"], unit)
    if u >= split["heldout"]:
        return OPEN
    return f"heldout-{min(tranches - 1, int(u / split['heldout'] * tranches)) + 1}"


class Source:
    """One source, read through its split. Get one with `source(name)`."""

    def __init__(self, project: Project, name: str) -> None:
        book = ledger(project)
        found = [e for e in book.of("source") if e["body"]["name"] == name]
        if not found:
            names = ", ".join(e["body"]["name"] for e in book.of("source")) or "none"
            raise DataError(f"no source called {name!r} (sources: {names})")
        self.project, self.name = project, name
        self.entry = found[0]
        self.body = found[0]["body"]
        splits = [e for e in book.of("split") if e["body"]["source"] == name]
        self.split = splits[0]["body"] if splits else None
        self._book = book
        path = Path(self.body["path"])
        self.path = path if path.is_absolute() else project.root / path

    # -- the parts and their states

    @property
    def parts(self) -> list[str]:
        if self.split is None:
            return [OPEN]
        held = [f"heldout-{k + 1}" for k in range(self.split["tranches"])]
        return ([OPEN] if self.split["heldout"] < 1 else []) + held

    def state(self, part: str) -> dict:
        """{"state": "open" | "sealed" | "claimed" | "spent", "study": who claimed or spent}."""
        if part not in self.parts:
            raise DataError(f"{self.name} has no part {part!r} (parts: {', '.join(self.parts)})")
        if part == OPEN:
            return {"state": OPEN, "study": None}
        state = {"state": "sealed", "study": None}
        for entry in self._book.entries:
            body = entry["body"]
            if entry["kind"] in ("claim", "spend") and (body["source"], body["part"]) == (
                self.name,
                part,
            ):
                state = {
                    "state": "claimed" if entry["kind"] == "claim" else "spent",
                    "study": body["study"],
                }
        return state

    def _allow(self, part: str | list[str]) -> set[str]:
        wanted = {part} if isinstance(part, str) else set(part)
        for one in sorted(wanted):
            state = self.state(one)
            if state["state"] in ("sealed", "claimed"):
                raise Sealed(
                    f"{self.name}:{one} is {state['state']}: held-out data is read only by "
                    "the registered run that spends it. Looks and sizing use the open part"
                )
        return wanted

    # -- reading

    def _units(self) -> Iterator[tuple[int, object, object]]:
        """(index, the unit's name under this split, the row or the file's path)."""
        fmt, by = self.body["format"], (self.split or {}).get("by")
        if fmt == "directory":
            for index, file in enumerate(_files(self.path)):
                yield index, file.relative_to(self.path).as_posix(), file
            return
        if fmt in ("csv", "tsv"):
            with self.path.open(newline="") as f:
                reader = csv.DictReader(f, delimiter="\t" if fmt == "tsv" else ",")
                for index, row in enumerate(reader):
                    yield index, row[self.split["key"]] if by == "key" else index, row
        elif fmt == "jsonl":
            with self.path.open() as f:
                for index, line in enumerate(line for line in f if line.strip()):
                    row = json.loads(line)
                    yield index, row[self.split["key"]] if by == "key" else index, row
        elif fmt == "lines":
            with self.path.open() as f:
                for index, line in enumerate(f):
                    yield index, index, line.rstrip("\n")
        else:
            raise DataError(
                f"{self.name} is in a format this module does not read: load it yourself and "
                "choose its rows with keep()"
            )

    def _take(self, part: str | list[str]) -> Iterator[object]:
        wanted = self._allow(part)
        for index, unit, payload in self._units():
            if part_of(self.split, unit, index) in wanted:
                yield payload

    def rows(self, part: str | list[str] = OPEN) -> Iterator[object]:
        """The rows of a part: dicts from a CSV, TSV or JSONL file, strings from a text file."""
        if self.body["format"] == "directory":
            raise DataError(f"{self.name} is a directory: use files()")
        return self._take(part)

    def files(self, part: str | list[str] = OPEN) -> list[Path]:
        """The files of a part of a directory source."""
        if self.body["format"] != "directory":
            raise DataError(f"{self.name} is one file: use rows(), or keep() with your own reader")
        return list(self._take(part))

    def keep(self, part: str | list[str] = OPEN) -> Callable[[object], bool]:
        """A test for whether a unit is in a part, for data loaded some other way (pandas,
        numpy, a database). Give it what the split is by: the row's number ("row", "order"),
        the key's value ("key"), or the file's relative path ("file")."""
        wanted = self._allow(part)
        split = self.split
        if split is not None and split["by"] == "order":
            return lambda index: part_of(split, None, int(index)) in wanted
        return lambda unit: part_of(split, unit) in wanted

    def changed(self, hash_contents: bool = True) -> list[str]:
        """Files that are missing or no longer what intake recorded."""
        problems = []
        base = self.path
        for file in self.body["files"]:
            path = base / file["path"] if base.is_dir() else base
            if not path.is_file():
                problems.append(f"{self.name}: {file['path']} is missing")
            elif path.stat().st_size != file["bytes"]:
                problems.append(f"{self.name}: {file['path']} has changed size")
            elif hash_contents and hash_file(path)[1] != file["sha256"]:
                problems.append(f"{self.name}: {file['path']} has changed")
        return problems


def source(name: str, near: str | Path | None = None) -> Source:
    """Source `name` of the project that holds `near` (a study passes `__file__`)."""
    return Source(need(near), name)


def split(
    project: Project,
    name: str,
    by: str,
    heldout: float,
    tranches: int = 1,
    key: str | None = None,
    units: int | None = None,
    salt: str | None = None,
) -> dict:
    """Divide source `name`, once: a share `heldout` of its units sealed in `tranches` equal
    tranches, the rest open. See the module docstring for `by`. `units`: how many rows there
    are, for a file this module cannot read itself."""
    src = Source(project, name)
    if src.split is not None:
        raise DataError(f"{name} is already split: a source is divided once, before any look")
    fmt = src.body["format"]
    if by not in BY:
        raise DataError(f"by must be one of {', '.join(BY)}")
    if not 0 < heldout <= 1 or tranches < 1:
        raise DataError("heldout is a share above 0 and at most 1; tranches is at least 1")
    if (by == "file") != (fmt == "directory") and by != "order":
        raise DataError("a directory is split by file (or order); a file by row, key or order")
    if (by == "key") != (key is not None):
        raise DataError("give key exactly when by is 'key'")
    if by == "key" and fmt not in ("csv", "tsv", "jsonl"):
        raise DataError("a key needs a CSV, TSV or JSONL file: otherwise split by row, with keep()")
    body = {
        "source": name,
        "by": by,
        "key": key,
        "heldout": heldout,
        "tranches": tranches,
        "salt": salt or secrets.token_hex(8),
    }
    src.split = body
    if fmt == "other":
        if by == "order" and units is None:
            raise DataError("splitting an unreadable file by order needs its number of rows")
        if units is not None:
            body["units"] = units
            body["cut"] = units - round(units * heldout)
        return ledger(project).append("split", body)
    listed = list(src._units())
    if by == "order":
        body["units"] = len(listed)
        body["cut"] = len(listed) - round(len(listed) * heldout)
        if body["cut"] >= len(listed):
            raise DataError("that share holds out nothing")
    counts: dict[str, int] = {}
    for index, unit, _ in listed:
        part = part_of(body, unit, index)
        counts[part] = counts.get(part, 0) + 1
    body["units"] = len(listed)
    body["rows_in"] = dict(sorted(counts.items()))
    empty = [p for p in src.parts if not counts.get(p)]
    if empty:
        raise DataError(f"that split leaves {', '.join(empty)} empty: fewer tranches, or more data")
    return ledger(project).append("split", body)


def _use(use: str) -> tuple[str, str]:
    name, _, part = use.partition(":")
    if not part.startswith("heldout-"):
        raise DataError(f"a study uses held-out tranches, written 'source:heldout-1', not {use!r}")
    return name, part


def claim(project: Project, uses: list[str], study: str, question: str) -> list[dict]:
    """A registration names the tranches its run will read. Each must still be sealed."""
    entries = []
    for use in uses:
        name, part = _use(use)
        state = Source(project, name).state(part)
        if state["state"] != "sealed":
            raise DataError(f"{use} is already {state['state']} by {state['study']}")
    book = ledger(project)
    for use in uses:
        name, part = _use(use)
        entries.append(
            book.append(
                "claim", {"source": name, "part": part, "study": study, "question": question}
            )
        )
    return entries


def spend(project: Project, uses: list[str], study: str, run_started: str) -> list[dict]:
    """The registered run starts: its tranches are unsealed, and are never unseen again."""
    for use in uses:
        name, part = _use(use)
        state = Source(project, name).state(part)
        if state != {"state": "claimed", "study": study}:
            raise DataError(
                f"{use} is {state['state']} by {state['study']}, not claimed by {study}"
            )
    book = ledger(project)
    return [
        book.append(
            "spend",
            {
                "source": _use(use)[0],
                "part": _use(use)[1],
                "study": study,
                "run_started": run_started,
            },
        )
        for use in uses
    ]


def claim_seeds(project: Project, count: int, purpose: str) -> dict:
    """The next `count` seed numbers nobody has been given, for a registered run of data that
    is generated. Seeds below 10,001 are open for building, tests and looks."""
    if count < 1:
        raise DataError("count is at least 1")
    book = ledger(project)
    first = max([FIRST_REGISTERED_SEED] + [e["body"]["last"] + 1 for e in book.of("seeds")])
    return book.append(
        "seeds", {"first": first, "last": first + count - 1, "count": count, "purpose": purpose}
    )


def check_uses(
    project: Project, study: str, question: str, run_started: str | None, uses: list[str]
) -> list[str]:
    """For `verify`: each tranche a study used was sealed until this study claimed it, claimed
    under this question, and spent by this run and no other."""
    problems = []
    book = ledger(project)
    for use in uses:
        name, part = _use(use)
        events = [
            e
            for e in book.entries
            if e["kind"] in ("claim", "spend")
            and (e["body"]["source"], e["body"]["part"]) == (name, part)
        ]
        claims = [e for e in events if e["kind"] == "claim"]
        spends = [e for e in events if e["kind"] == "spend"]
        if len(claims) != 1 or claims[0]["body"].get("question") != question:
            problems.append(f"{use}: not claimed once, by this study's registration")
            continue
        if run_started is None:
            if spends:
                problems.append(f"{use}: spent, though this study has not run")
            continue
        if len(spends) != 1 or spends[0]["body"].get("run_started") != run_started:
            problems.append(f"{use}: not spent once, by this study's run")
        elif spends[0]["seq"] < claims[0]["seq"] or spends[0]["body"]["study"] != study:
            problems.append(f"{use}: spent before it was claimed, or by another study")
    return problems
