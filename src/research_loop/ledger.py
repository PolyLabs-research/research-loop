"""The ledger: an append-only, hash-chained record.

One JSON object per line, never rewritten. Each entry is

    {"seq": 7, "kind": "prediction", "time": "...", "prev": "<hash of entry 6>",
     "body": {...}, "hash": "<sha256 of the canonical JSON of seq, kind, time, prev, body>"}

so editing any entry, removing one or reordering them breaks every hash after it: `verify`
finds it. A prediction cannot be quietly edited after the run that tested it.

The format is lattice-lab's, unchanged, so a ledger written there verifies here.

A study's ledger holds these kinds, in the order a study writes them:

    question       the question as asked, the code that answers it (provenance), the files
    prediction     one registered prediction, written before the run that tests it
    run_started    the run is about to start; where the records file ended then
    run_resumed    an interrupted run continues: where the records file ends now
    observations   what the run measured: rows, and the offset and hash of every record used
    verdict        the judgement, citing the predictions, the run and the observations
    finding        an answer written up: what it rests on, and the sha256 of its text

(`plan` is what `lab go` writes before each round, and what lattice-lab's own ledgers hold.) A
project's data ledger (`research_loop.data`) is the same file format with kinds of its own.

Several commands may write to one ledger at a time: each entry is written under a lock, after
reading what the others have added, so the chain stays one chain.

`check_order` is the order check: every verdict's predictions come before the run that tested
them, every record of that run lies past the end the records file had when it started, and no run
that tested a prediction had been fitted before. Every record that any entry used is there as its
hash says, and the values an entry holds are the ones in its records.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    import fcntl
except ImportError:  # not a Unix: one command at a time, then
    fcntl = None

GENESIS = "0" * 64
KINDS = (
    "question", "run_started", "run_resumed", "observations", "plan", "prediction", "verdict",
    "sharing",  # which constants a question's groups share (research_loop.groups)
    "repeated",  # some runs that an answer rests on, made once more (research_loop.findings)
    "finding",  # an answer of `lab go`, written up (research_loop.findings)
)  # fmt: skip


class LedgerError(Exception):
    """A ledger file that cannot be read as a ledger."""


class NumberTaken(LedgerError):
    """Another command wrote an entry first, with the number that this one was to get."""


def clean(obj: Any) -> Any:
    """`obj` as plain JSON: numpy scalars and arrays unwrapped, tuples as lists, non-finite
    floats as None (a ledger never holds NaN or Infinity). numpy is not needed, and is not
    imported: its values are recognised by their `tolist` and `item` methods."""
    if isinstance(obj, dict):
        return {str(k): clean(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [clean(v) for v in obj]
    if obj is None or isinstance(obj, str | bool | int):
        return obj
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if hasattr(obj, "tolist"):  # numpy arrays and scalars, pandas series
        return clean(obj.tolist())
    if hasattr(obj, "item"):
        return clean(obj.item())
    return str(obj)


def canonical(obj: Any) -> str:
    return json.dumps(clean(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str | bytes) -> str:
    data = text.encode() if isinstance(text, str) else text
    return hashlib.sha256(data).hexdigest()


def entry_hash(entry: dict) -> str:
    return sha256_text(canonical({k: entry[k] for k in ("seq", "kind", "time", "prev", "body")}))


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Ledger:
    """The ledger at `path` (None: in memory only, for tests). `kinds` are the entry kinds it
    accepts."""

    def __init__(
        self,
        path: str | Path | None,
        clock: Callable[[], str] | None = None,
        kinds: tuple[str, ...] = KINDS,
    ) -> None:
        self.path = Path(path) if path is not None else None
        self.kinds = kinds
        self._clock = clock or _now
        self._entries: list[dict] = []
        self._by_hash: dict[str, dict] = {}
        self._size = 0  # bytes of the file read or written so far
        self.unended = False  # the last entry is whole, and its newline is missing
        self.truncated = False
        if self.path is not None and self.path.is_file():
            self._load()

    def _load(self) -> None:
        self._read(self.path.read_bytes())

    def _read(self, data: bytes) -> None:
        """Take in the lines of `data`, which follows what was read before."""
        lines = data.split(b"\n")
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                if number == len(lines):  # an interrupted last write: the file's tail only
                    self.truncated = True
                    continue
                raise LedgerError(f"{self.path}: entry {len(self._entries)} is not JSON") from None
            if not isinstance(entry, dict) or not {"seq", "kind", "hash", "body"} <= set(entry):
                raise LedgerError(f"{self.path}: line {number} is not a ledger entry")
            if number == len(lines):  # cut one byte short, or in a number that still reads as one
                self.unended = entry_hash(entry) == entry["hash"]
                if not self.unended:
                    self.truncated = True
                    continue
            self._entries.append(entry)
            self._by_hash[entry["hash"]] = entry
        self._size += len(data)

    def mend(self) -> str | None:
        """Cut off a partial last line, which an interrupted write left: that entry never took
        effect. Says what was done, or None when there was nothing to do."""
        if self.unended:
            with self.path.open("ab") as f:
                f.write(b"\n")
            self._size, self.unended = self._size + 1, False
            return f"put back the newline at the end of {self.path.name}"
        if not self.truncated:
            return None
        with self.path.open("r+b") as f:
            data = f.read()
            self._size = data.rfind(b"\n") + 1
            f.truncate(self._size)
        self.truncated = False
        return f"cut an unfinished entry off the end of {self.path.name}"

    def _catch_up(self, f) -> None:
        """Read the entries that another command has written since we last looked."""
        size = f.seek(0, os.SEEK_END)
        if size == self._size:
            return
        if size < self._size:
            raise LedgerError(f"{self.path} is shorter than it was: something has cut it")
        f.seek(self._size)
        head, known = self.head, len(self._entries)
        self._read(f.read())
        if self.truncated:
            raise LedgerError(f"{self.path} ends in a partial line; ask again to repair it")
        if len(self._entries) > known and self._entries[known].get("prev") != head:
            raise LedgerError(f"{self.path}: what another command wrote does not follow on")

    @property
    def entries(self) -> list[dict]:
        return list(self._entries)

    @property
    def head(self) -> str:
        """The hash of the last entry (GENESIS for an empty ledger)."""
        return self._entries[-1]["hash"] if self._entries else GENESIS

    def __len__(self) -> int:
        return len(self._entries)

    def get(self, digest: str) -> dict:
        try:
            return self._by_hash[digest]
        except KeyError:
            raise LedgerError(f"no entry with hash {digest}") from None

    def of(self, kind: str) -> list[dict]:
        return [e for e in self._entries if e["kind"] == kind]

    def append(
        self, kind: str, body: dict | Callable[[], dict], expect: int | None = None
    ) -> dict:  # fmt: skip
        """Write one entry. `body` may be a function that gives it, called once everything that
        other commands have written is read and none can write. `expect`: the number it must get
        (a question's records file is named after it), or nothing is written."""
        if kind not in self.kinds:
            raise ValueError(f"unknown ledger kind {kind!r}")
        if self.truncated:
            raise LedgerError(f"{self.path} ends in a partial line; repair it before appending")
        if self.unended:
            self.mend()
        if self.path is None:
            return self._write(kind, body, expect, None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a+b") as f:
            if fcntl is not None:
                fcntl.flock(f, fcntl.LOCK_EX)  # let go when the file is closed
            self._catch_up(f)
            return self._write(kind, body, expect, f)

    def _write(self, kind: str, body: dict, expect: int | None, f) -> dict:
        if expect is not None and expect != len(self._entries):
            raise NumberTaken("another command has just written to this ledger: ask again")
        entry = {
            "seq": len(self._entries),
            "kind": kind,
            "time": self._clock(),
            "prev": self.head,
            "body": clean(body() if callable(body) else body),
        }
        entry["hash"] = entry_hash(entry)
        told = canonical(entry)
        entry = json.loads(told)  # as whoever opens the file will have it, its keys in order
        if f is not None:
            line = (told + "\n").encode()
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
            self._size += len(line)
        self._entries.append(entry)
        self._by_hash[entry["hash"]] = entry
        return entry

    def questions(self) -> list[dict]:
        return self.of("question")

    def verify(self) -> list[str]:
        """Problems with the chain itself: numbering, links and hashes. Empty when sound."""
        problems = []
        prev = GENESIS
        for index, entry in enumerate(self._entries):
            if entry.get("seq") != index:
                problems.append(f"entry {index}: numbered {entry.get('seq')}")
            if entry.get("prev") != prev:
                problems.append(f"entry {index}: does not link to the entry before it")
            if entry_hash(entry) != entry.get("hash"):
                problems.append(f"entry {index}: its content does not match its hash")
            prev = entry.get("hash")
        if self.truncated:
            problems.append("the file ends in a partial line (an interrupted write)")
        return problems


def record_lines(path: str | Path) -> list[tuple[int, str, bytes]]:
    """(byte offset, sha256, line bytes) of every complete line of a JSONL records file."""
    path = Path(path)
    if not path.is_file():
        return []
    data = path.read_bytes()
    out = []
    offset = 0
    for line in data.split(b"\n")[:-1]:  # the last piece follows the final newline
        if line.strip():
            out.append((offset, sha256_text(line), line))
        offset += len(line) + 1
    return out


def _group_order(ledger: Ledger, verdict: dict) -> list[str]:
    """A verdict over several groups: it cites each group's final verdict, written before it,
    and its sharing entry, when it has one, was written after them and used only observations
    of those groups' questions."""
    where = f"verdict {verdict['seq']}"
    cites = verdict["body"]["cites"]
    problems = []
    try:
        parts = [ledger.get(h) for h in cites["group_verdicts"]]
        sharing = ledger.get(cites["sharing"]) if cites.get("sharing") else None
        used = [ledger.get(h) for h in ((sharing or {}).get("body", {}).get("cites") or {}).get(
            "observations", [])]  # fmt: skip
    except (KeyError, LedgerError, TypeError) as exc:
        return [f"{where}: cites a missing entry ({exc})"]
    questions = set()
    for part in parts:
        if part["kind"] != "verdict" or not part["body"].get("final"):
            problems.append(f"{where}: cites entry {part['seq']} as a group's final verdict")
        elif part["seq"] >= verdict["seq"]:
            problems.append(f"{where}: a group's verdict (entry {part['seq']}) came after it")
        questions.add(part["body"].get("question"))
    if sharing is not None:
        if sharing["kind"] != "sharing" or not sharing["seq"] < verdict["seq"]:
            problems.append(f"{where}: its sharing entry is of the wrong kind or out of order")
        if any(p["seq"] >= sharing["seq"] for p in parts):
            problems.append(f"{where}: the groups were compared before every group was answered")
        for entry in used:
            if entry["kind"] != "observations" or entry["body"].get("question") not in questions:
                problems.append(
                    f"{where}: the comparison used entry {entry['seq']}, which is not one of "
                    "its groups' observations"
                )
    return problems


def check_order(
    ledger: Ledger, directory: str | Path, about: set[str] | None = None
) -> list[str]:  # fmt: skip
    """The order check: every verdict cites predictions written before the run that tested
    them, that run started before its observations and the verdict, and every record those
    observations used lies past the end the records file had when the run started, with the
    content its hash says. Empty when every verdict passes. `about`: the hashes of the questions to
    look at (all of them, if left out)."""
    directory = Path(directory)
    problems = _records_as_used(ledger, directory, about)
    for verdict in ledger.of("verdict"):
        if about is not None and verdict["body"].get("question") not in about:
            continue
        cites = verdict["body"].get("cites") or {}
        if cites.get("group_verdicts"):
            problems += _group_order(ledger, verdict)
            continue
        if cites.get("runs"):
            problems += _pooled_order(ledger, verdict, directory)
            continue
        if not cites.get("run_started"):
            continue  # nothing was tested: no run to order
        for tested in (cites, *(cites.get("beside") or [])):  # (runs made in two goes)
            problems += _one_order(ledger, verdict, cites, tested, directory)
    return problems


def _one_order(
    ledger: Ledger, verdict: dict, cites: dict, tested: dict, directory: Path
) -> list[str]:  # fmt: skip
    """The order of a verdict's predictions, a run that tested them, and its observations."""
    where, problems = f"verdict {verdict['seq']}", []
    try:
        run = ledger.get(tested["run_started"])
        observed = ledger.get(tested["heldout_observations"])
        predictions = [ledger.get(h) for h in cites.get("predictions", [])]
    except (KeyError, LedgerError) as exc:
        return [f"{where}: cites a missing entry ({exc})"]
    if run["kind"] != "run_started" or observed["kind"] != "observations":
        return [f"{where}: cites entries of the wrong kind"]
    if not predictions:
        problems.append(f"{where}: a run was judged without any prediction")
    for prediction in predictions:
        if prediction["kind"] != "prediction":
            problems.append(f"{where}: cites entry {prediction['seq']} as a prediction")
        elif prediction["seq"] >= run["seq"]:
            problems.append(
                f"{where}: prediction {prediction['seq']} was written after the run it "
                f"was tested by started (entry {run['seq']})"
            )
    if not run["seq"] < observed["seq"] < verdict["seq"]:
        problems.append(f"{where}: run, observations and verdict are out of order")
    problems += _records_order(where, directory, run, observed)
    return problems + _used_once(ledger, where, cites, observed, _gone(ledger, verdict))


def _gone(ledger: Ledger, verdict: dict) -> set[tuple[float, int]]:
    """The rows that a question found taken out of its file. Those after them move up a number, so
    a row made since can have the number of one that was fitted and is there no more."""
    try:
        going = ledger.get(verdict["body"]["question"])["body"].get("going") or {}
    except (KeyError, LedgerError):
        return set()
    return {(float(x), int(seed)) for x, seed in going.get("gone") or []}


def _records_as_used(
    ledger: Ledger, directory: Path, about: set[str] | None = None
) -> list[str]:  # fmt: skip
    """Whether every observations entry's records are there and say what the entry says: their
    hashes, and the (x, seed, y) that the fits used (`taken`)."""
    problems, files = [], {}
    for entry in ledger.of("observations"):
        if about is not None and entry["body"].get("question") not in about:
            continue
        body, refs = entry["body"], entry["body"].get("records") or []
        try:
            name = ledger.get(body["run"])["body"].get("records_file")
        except (KeyError, LedgerError):
            continue  # an entry of another kind of ledger, or a run that is not there
        if not refs or not name:
            continue
        if name not in files:
            files[name] = {
                at: (digest, line) for at, digest, line in record_lines(directory / name)
            }
        where = f"observations {entry['seq']}"
        where += f", group {body['group']}" if body.get("group") else ""
        there = [files[name].get(ref["offset"], (None, b"")) for ref in refs]
        bad = sum(digest != ref["sha256"] for (digest, _), ref in zip(there, refs, strict=True))
        if bad:
            problems.append(
                f"{where}: {bad} of its {len(refs)} records are missing from "
                f"{Path(name).name}, or changed"
            )
        elif body.get("taken") is not None:
            said = [json.loads(line) for _, line in there]
            if [[float(r["x"]), r["seed"], r["y"]] for r in said] != body["taken"]:
                problems.append(f"{where}: the values it holds are not those of its records")
            elif body.get("rows") and not _rows_agree(body["rows"], body["taken"]):
                problems.append(f"{where}: its summary is not that of its runs")
    return problems


def _rows_agree(rows: list[dict], taken: list) -> bool:
    """Whether each setting's count and mean are those of the runs an entry holds."""
    for row in rows:
        y = [v for x, _, v in taken if float(x) == float(row["x"]) and v is not None]
        if row["n"] != len(y):
            return False
        if y and abs(row["y"] - math.fsum(y) / len(y)) > 1e-9 * max(map(abs, y)):
            return False
    return True


def _runs_used(entry: dict) -> set[tuple[float, int]]:
    """(x, seed) of every run an observations entry used, where it says."""
    body = entry["body"]
    if body.get("taken"):
        return {(float(x), int(seed)) for x, seed, _ in body["taken"]}
    refs = body.get("records") or []
    return {(float(r["x"]), int(r["seed"])) for r in refs if {"x", "seed"} <= set(r)}


def _used_once(
    ledger: Ledger, where: str, cites: dict, observed: dict, gone: set = frozenset()
) -> list[str]:  # fmt: skip
    """No run that tested the predictions had already been fitted: a setting may be measured
    again, with runs that nobody had made."""
    tested, fitted = _runs_used(observed), set()
    for digest in cites.get("fit_observations") or []:
        try:
            fitted |= _runs_used(ledger.get(digest))
        except LedgerError as exc:
            return [f"{where}: cites a missing entry ({exc})"]
    both = sorted((tested & fitted) - gone)
    if not both:
        return []
    x, seed = both[0]
    return [
        f"{where}: {len(both)} run(s) that tested its predictions had been fitted before (x = "
        f"{x:g}, seed {seed})"
    ]


def _records_order(where: str, directory: Path, run: dict, observed: dict) -> list[str]:
    """Every record a run's observations used lies past the end the records file had when the
    run started, with the content its hash says."""
    if not run["body"].get("records_file"):
        return []  # an in-memory run leaves no records file to check
    problems = []
    records_file = directory / run["body"]["records_file"]
    start = int(run["body"]["records_offset"])
    lines = {offset: digest for offset, digest, _ in record_lines(records_file)}
    for ref in observed["body"].get("records", []):
        if ref["offset"] < start:
            problems.append(
                f"{where}: a record (offset {ref['offset']}) predates the run's start "
                f"(offset {start})"
            )
        elif lines.get(ref["offset"]) != ref["sha256"]:
            problems.append(
                f"{where}: the record at offset {ref['offset']} of {records_file.name} is "
                "missing or changed"
            )
    return problems


def _pooled_order(ledger: Ledger, verdict: dict, directory: Path) -> list[str]:
    """A verdict over pooled groups: its predictions were written before any group's held-out
    run started, and every group's run, observations and records are in order."""
    where = f"verdict {verdict['seq']}"
    cites = verdict["body"]["cites"]
    problems = []
    try:
        runs = {g: ledger.get(h) for g, h in cites["runs"].items()}
        observed = {g: ledger.get(h) for g, h in cites["heldout"].items()}
        predictions = [ledger.get(h) for h in cites.get("predictions", [])]
    except (KeyError, LedgerError) as exc:
        return [f"{where}: cites a missing entry ({exc})"]
    if set(runs) != set(observed):
        return [f"{where}: its runs and its observations are not of the same groups"]
    if not predictions:
        problems.append(f"{where}: a run was judged without any prediction")
    first = min(run["seq"] for run in runs.values())
    for prediction in predictions:
        if prediction["kind"] != "prediction":
            problems.append(f"{where}: cites entry {prediction['seq']} as a prediction")
        elif prediction["seq"] >= first:
            problems.append(
                f"{where}: prediction {prediction['seq']} was written after a run it was "
                f"tested by started (entry {first})"
            )
    for group, run in runs.items():
        seen = observed[group]
        if run["kind"] != "run_started" or seen["kind"] != "observations":
            problems.append(f"{where}: cites entries of the wrong kind for group {group}")
            continue
        if seen["body"].get("run") != run["hash"]:
            problems.append(f"{where}: group {group}'s observations are not of the run it cites")
        if not run["seq"] < seen["seq"] < verdict["seq"]:
            problems.append(
                f"{where}: group {group}'s run, observations and verdict are out of order"
            )
        problems += _records_order(f"{where}, group {group}", directory, run, seen)
    return problems
