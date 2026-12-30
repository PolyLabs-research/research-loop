"""Running an experiment and turning its records into observations.

The loop asks an experimenter to `measure` some settings x and gets back one `Observation` per
setting: how many runs gave a number, and their mean and sum of squares on the linear and the
log scale, which is all a fit with Kepler's pooled scatter needs; and whether every run gave a
number. A setting where a run failed is reported as incomplete and never counts for or against a
law: a run that fails is often a run that would have been extreme, and leaving it out quietly
would tilt the rest.

Every run is one line of the question's records file, `{"x", "seed", "y", ...}`, appended as it
finishes, so an interrupted measurement carries on where it stopped and the ledger can point at
each record by its offset and hash.

What the loop needs from an experimenter is small (`offset`, `measure`), so anything that can
produce numbers can be one. Four come with the package, chosen by a question's
`[experiment] kind`:

    FunctionExperimenter   run(x, seed) in a Python file
    CommandExperimenter    any program that prints its result
    TableExperimenter      measurements already made, in a CSV
    ManualExperimenter     a person: the loop says what to measure and waits (`Pending`)

An experiment's result is a number, None (the run failed), a pair (y, its standard error), or a
dict with "y" and anything else worth keeping in the record.

`measure` makes the question's `repeats` runs at each setting, seeds 1 up. `lab go` asks for runs
setting by setting instead (`runs`: the first seed and how many, so that a setting can be measured
again with runs nobody has made). Rows of a file are numbered in the order they stand at their
setting, and count as the seeds do.

`lab go` also sets `forgiving`. A run that raises is then a run that failed; functions run in child
processes, so that a run which takes its process with it (out of memory, a crash in compiled code)
is one failed run and not the end of the question; and each record says how many `seconds` its run
took, so that a stop loses no count of the time. A record made again has to agree in y, not in
its seconds nor in the words of an error (`same_outcome`).

The keys `x`, `seed` and `seconds` of a record are the loop's own. An experiment that returns a
dict with one of them finds it kept as `x_reported`, `seed_reported`, `seconds_reported`.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import os
import random
import shlex
import signal
import subprocess
import sys
import threading
import time
from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, ThreadPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np
from kepler import tally

from research_loop.ledger import LedgerError, canonical, clean, record_lines
from research_loop.question import (
    Question,
    QuestionError,
    table_rows,
    tidy,
    unreadable,
    xkey,
)


@dataclass(frozen=True)
class Observation:
    """What was measured at one setting: how many runs gave a number, and their count, mean and
    sum of squares about the mean, on the linear scale and (when every run is positive) on the
    log scale. Those are all that a fit with Kepler's pooled scatter needs (kepler.runs)."""

    label: float  # the setting, as the question names it
    x: float
    y: float | None  # the mean of the runs that gave a number
    n: int  # runs that gave a number
    failed: int  # runs that did not
    complete: bool  # every run gave a number
    within: float | None = None  # their sum of squares about the mean
    log_mean: float | None = None  # the mean of log y, when every run is positive
    log_within: float | None = None  # the sum of squares of log y about it
    se: float | None = None  # the standard error the experiment itself reported (one run)
    x_se: float | None = None  # the error of x it reported, if any
    note: str = ""
    values: list[float] | None = None  # every run's y, for robust summaries
    # counts and successes (kepler.tallies): the setting's total, its trials or exposure, and the
    # Pearson chi-square of its runs about its pooled proportion, where that tells anything
    total: float | None = None
    size: float | None = None
    pearson: float | None = None
    informative: bool | None = None

    def centre(self, space: str) -> float | None:
        """The mean on a fit scale: of y, or of log y."""
        return self.log_mean if space == "log" else self.y

    def scatter(self, space: str) -> float | None:
        """The standard deviation of the runs on a fit scale, from two runs up."""
        within = self.log_within if space == "log" else self.within
        if within is None or self.n < 2:
            return None
        return math.sqrt(within / (self.n - 1))

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict) -> Observation:
        return cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})


EQUAL = 1e-12  # runs that differ by no more than this share of their value repeat exactly


def _mean_and_squares(values: np.ndarray, reach: float) -> tuple[float, float]:
    """The mean of some runs and their sum of squares about it. That is 0 for runs that are all
    equal, to within `reach`: the arithmetic alone leaves a sum of some 1e-32, which a fit then
    takes for a tiny error bar, and a law that is exactly right fails."""
    first = float(values[0])
    mean = first if np.all(values == first) else float(np.mean(values))
    if np.all(np.abs(values - first) <= reach):
        return mean, 0.0
    return mean, float(np.sum((values - mean) ** 2))


def observe(label: float, records: list[dict], data: str = "values") -> Observation:
    """One setting's records as an observation. For counts and successes, the setting's
    tally: its total over its trials (exposure), and the scatter of its runs about it."""
    values = np.array([r["y"] for r in records if r.get("y") is not None], dtype=float)
    failed = len(records) - values.size
    note = f"{failed} of {len(records)} runs gave no number" if failed else ""
    if values.size == 0:
        return Observation(label, float(label), None, 0, failed, False, note=note)
    if data in ("successes", "counts"):
        key = "trials" if data == "successes" else "exposure"
        sizes = [r[key] if r.get(key) is not None else 1.0
                 for r in records if r.get("y") is not None]  # fmt: skip
        try:
            one = tally([label] * len(values), values, data, **{key: sizes})
        except ValueError as exc:
            raise QuestionError(f"x = {label:g}: {exc}") from None
        return Observation(
            label=label, x=float(label), y=float(one.proportion[0]), n=int(values.size),
            failed=failed, complete=failed == 0, note=note, values=[float(v) for v in values],
            total=float(one.total[0]), size=float(one.size[0]), pearson=float(one.pearson[0]),
            informative=bool(one.informative[0]),
        )  # fmt: skip
    mean, within = _mean_and_squares(values, EQUAL * abs(float(values[0])))
    log_mean = log_within = None
    if np.all(values > 0):
        log_mean, log_within = _mean_and_squares(np.log(values), EQUAL)
    se = x_se = None
    if values.size == 1:
        se = next((r.get("y_err") for r in records if r.get("y") is not None), None)
        x_se = next((r.get("x_err") for r in records if r.get("y") is not None), None)
    return Observation(
        label=label,
        x=float(label),
        y=mean,
        n=int(values.size),
        failed=failed,
        complete=failed == 0,
        within=within,
        log_mean=log_mean,
        log_within=log_within,
        se=se,
        x_se=x_se,
        note=note,
        values=[float(v) for v in values],
    )


def _sized(records: list[dict], data: str) -> None:
    """Refuse counts of which some say what they were counted in and others do not: what is not
    said is taken as 1, and that is 1 of whatever unit the others are in."""
    key = {"successes": "trials", "counts": "exposure"}.get(data)
    good = [r for r in records if r.get("y") is not None] if key else []
    for r in good:
        size, others = r.get(key), any(v.get(key) is not None for v in good)
        if size is not None and not size > 0:
            wrong = f"{r['y']:g} counted in {key} {size:g}"
        elif size is None and others:
            wrong = f"a count with no {key}, where others have one"
        else:
            continue
        raise QuestionError(
            f"x = {r['x']:g}, run {r['seed']}: {wrong}. A run with nothing to count in has failed: "
            'let the experiment return None (or {"y": None, "note": "why"}) for it'
        )


@dataclass
class Measurement:
    observations: list[Observation]
    records: list[dict] = field(default_factory=list)  # {"offset", "sha256", "x", "seed"}
    runs: int = 0  # runs of the experiment this measurement took
    notes: list[str] = field(default_factory=list)
    # what each run at a setting took: seconds, or its cost where runs are paid for
    seconds: dict[float, list[float]] = field(default_factory=dict)
    # every run of this measurement as (x, seed, y), with None for a run that failed, in the order
    # that they were made in
    taken: list[tuple[float, int, float | None]] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)  # what the failed runs said, each once
    own_errors: bool = False  # whether the experiment gave errors with its values


class Pending(Exception):
    """The measurements are not in yet: somebody has to make them. `request` says which in words,
    `wanted` as {setting: rows}, and `file` where they go."""

    def __init__(self, request: str, wanted: dict | None = None, file: str = "") -> None:
        super().__init__(request)
        self.request, self.wanted, self.file = request, wanted or {}, file


class Experimenter(Protocol):
    def offset(self) -> int: ...

    def measure(self, labels: list[float], since: int) -> Measurement: ...


def result(value) -> dict:
    """An experiment's return value as the fields of a record (see the module docstring)."""
    if isinstance(value, dict):
        if "y" not in value:
            raise QuestionError("an experiment that returns a dict must give it a 'y'")
        out = clean(value)
    elif isinstance(value, tuple | list) and len(value) == 2:
        out = {"y": clean(value[0]), "y_err": clean(value[1])}
    else:
        out = {"y": clean(value)}
    y = out["y"]
    if isinstance(y, bool):  # a yes/no outcome: one trial
        y = out["y"] = float(y)
    if not (y is None or isinstance(y, int | float)):
        raise QuestionError(f"an experiment's y is a number or None, not {y!r}")
    if y is None:
        out.setdefault("note", "it gave no number (a function has to return it, not print it)")
        return out
    try:
        y = float(y)
    except OverflowError:
        return {**out, "y": None, "note": "a number too large to calculate with"}
    out["y"] = y if math.isfinite(y) else None
    return out if math.isfinite(y) else {**out, "note": f"it gave {y}"}


OWN = ("x", "seed", "seconds")  # the keys of a record that are the loop's


def record_of(x: float, seed: int, fields: dict) -> dict:
    """A run's record: what the experiment gave, and the loop's own x and seed."""
    kept = {f"{k}_reported" if k in OWN else k: v for k, v in fields.items()}
    return {**kept, "x": x, "seed": seed}


COUNTS = ("y", "y_err", "x_err", "trials", "exposure")  # what an analysis reads of a record


LAST_DIGITS = 1e-9  # numbers no further apart than this share of them are the same


def alike_numbers(one: float | None, other: float | None) -> bool:
    """Whether two outcomes are the same but for the last digits, which can hang on the order in
    which several threads add up."""
    if one is None or other is None:
        return one is other
    return one == other or abs(one - other) <= LAST_DIGITS * max(abs(one), abs(other))


def same_outcome(record: dict, again: dict) -> bool:
    """Whether a run made again gave what its record says, in everything that an analysis reads.
    What else the experiment reports may vary (how long it took), and so may the words of an
    error, which can name a file or a time."""
    was, now = clean(record), clean(again)
    return all(alike_numbers(was.get(k), now.get(k)) for k in COUNTS)


class RecordsExperimenter:
    """An experimenter whose runs are records in a file. A subclass says how one run is made
    (`run_one`), or overrides `tasks` and `produce` when runs do not come one at a time."""

    costs_runs = True  # a record made here is a run of the experiment
    asked: dict[str, tuple[int, int]] | None = None  # {setting: (first seed, runs)}, or `repeats`
    forgiving = False  # see the module docstring

    def __init__(
        self,
        question: Question,
        records_path: str | Path,
        workers: int = 1,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        self.question = question
        self.records_path = Path(records_path)
        self.workers = max(1, workers)
        self.progress = progress or (lambda message: None)

    def offset(self) -> int:
        """Where the records file ends now: records written later lie past this byte."""
        self._mend(0)
        return self.records_path.stat().st_size if self.records_path.is_file() else 0

    def _mend(self, since: int) -> None:
        """What a power cut or a full disk can leave behind: half a line at the end, which is cut
        off (that run was never finished), and a file shorter than the ledger says it was, which is
        made as long again with an empty line, so that new records do not pass for older ones.
        (`lab verify` still finds the records that are gone.)"""
        size = self.records_path.stat().st_size if self.records_path.is_file() else 0
        if size:
            with self.records_path.open("r+b") as f:
                f.seek(size - 1)
                if f.read(1) != b"\n":
                    f.seek(0)
                    size = f.read().rfind(b"\n") + 1
                    f.truncate(size)
                    self.progress(f"cut an unfinished line off the end of {self.records_path.name}")
        if size < since:
            self.records_path.parent.mkdir(parents=True, exist_ok=True)
            with self.records_path.open("ab") as f:
                f.write(b" " * (since - size - 1) + b"\n")
            self.progress(f"the last {since - size} bytes of {self.records_path.name} are gone")

    def _since(self, since: int) -> list[tuple[int, str, dict]]:
        out = []
        for offset, digest, line in record_lines(self.records_path):
            if offset >= since:
                try:
                    out.append((offset, digest, json.loads(line)))
                except json.JSONDecodeError:
                    raise LedgerError(
                        f"{self.records_path}: the line at byte {offset} is not a record"
                    ) from None
        return out

    def order(self, labels: list[float]) -> list[tuple[float, int]]:
        """The runs asked for, as (x, seed), in the order they are made in: setting by setting,
        seeds 1 to `repeats` at each; or for `lab go`, which says how many it wants at each, all
        settings mixed."""
        runs = [(x, s) for x in labels for s in self.seeds(x)]
        return runs if self.asked is None else mixed(runs)

    def tasks(self, labels: list[float], done: set[tuple[str, int]]) -> list[tuple[float, int]]:
        """The runs still to make."""
        return [(x, s) for x, s in self.order(labels) if (xkey(x), s) not in done]

    def seeds(self, x: float) -> range:
        first, count = (self.asked or {}).get(xkey(x), (1, self.question.repeats))
        return range(first, first + count)

    def run_one(self, x: float, seed: int) -> dict:
        raise NotImplementedError

    def produce(self, tasks: list[tuple[float, int]]) -> Iterator[dict]:
        """The records of these runs, each as it is finished."""
        for x, seed in tasks:
            yield record_of(x, seed, self.run_one(x, seed))

    def _timed(self, x: float, seed: int, fields: dict, seconds: float) -> dict:
        record = record_of(x, seed, fields)
        return {**record, "seconds": round(seconds, 6)} if self.forgiving else record

    def measure(
        self, labels: list[float], since: int, runs: dict[float, tuple[int, int]] | None = None,
        stop_after: float = math.inf, check: Callable[[], None] = lambda: None,
        most: float = math.inf,
    ) -> Measurement:  # fmt: skip
        """Make the runs that are not there yet, and read them all. `stop_after`: seconds of the
        experiment's own time, or what its runs may cost together, after which no further run is
        begun; `most`: how many this measurement may come to. `check` is called as each run ends,
        before it is written down, and may raise to refuse it and all that would follow."""
        labels = [float(v) for v in labels]
        self.asked = None if runs is None else {xkey(x): tuple(v) for x, v in runs.items()}
        wanted = {xkey(v) for v in labels}
        self._mend(since)
        before = self._since(since)
        done = {(xkey(r["x"]), r["seed"]) for _, _, r in before}
        spent = math.fsum(self.weight(r) for _, _, r in before)
        todo = self.tasks(labels, done)
        todo = todo[: max(0, int(min(most - len(before), len(todo))))]
        if todo and spent < stop_after:
            at = [_plain(x) for x in sorted({x for x, _ in todo})]
            self.progress(f"{len(todo)} runs at x = {at}")
            self.records_path.parent.mkdir(parents=True, exist_ok=True)
            made = self.produce(todo)
            with self.records_path.open("a") as out:
                try:
                    for record in made:
                        check()
                        _sized([record], self.question.data)  # before it is on record for good
                        out.write(canonical(record) + "\n")
                        out.flush()
                        spent += self.weight(record)
                        if spent >= stop_after:
                            break
                finally:
                    made.close()
                    os.fsync(out.fileno())  # the ledger is about to point at these
        found = [f for f in self._since(since) if xkey(f[2]["x"]) in wanted]
        if self.asked is not None or not isinstance(self, RowsExperimenter):
            # in the order they were asked for, whichever finished first
            place = {(xkey(x), s): i for i, (x, s) in enumerate(self.order(labels))}
            found.sort(key=lambda f: place.get((xkey(f[2]["x"]), f[2]["seed"]), len(place)))
        by_x: dict[str, list[dict]] = {}
        took: dict[float, list[float]] = {}
        refs, taken = [], []
        for offset, digest, record in found:
            by_x.setdefault(xkey(record["x"]), []).append(record)
            taken.append((float(record["x"]), record["seed"], record["y"]))
            refs.append(
                {"offset": offset, "sha256": digest, "x": record["x"], "seed": record["seed"]}
            )
            if record.get(self.question.meter) is not None:
                took.setdefault(float(record["x"]), []).append(self.weight(record))
        _sized([r for _, _, r in found], self.question.data)
        observations = [
            observe(x, by_x.get(xkey(x), []), self.question.data) for x in sorted(labels)
        ]
        notes = [f"x = {o.label:g}: {o.note}" for o in observations if o.note]
        said = dict.fromkeys(  # (in one line each, whatever the experiment wrote)
            " ".join(str(r["note"]).split())
            for _, _, r in found if r["y"] is None and r.get("note")
        )  # fmt: skip
        # every record of this measurement is a run it took, also those made before a stop
        n = len(refs) if self.costs_runs else 0
        own = any(r.get("y_err") is not None or r.get("x_err") is not None for _, _, r in found)
        return Measurement(observations, refs, n, notes, took, taken, list(said)[:5], own)

    def weight(self, record: dict) -> float:
        """What a run took: seconds, or what it says it cost where runs are paid for."""
        amount = record.get(self.question.meter)
        if self.question.money is None:
            return amount or 0.0
        if amount is None and record.get("y") is None:
            return 0.0  # it failed before it could say
        if isinstance(amount, bool) or not isinstance(amount, int | float) or not amount >= 0:
            raise QuestionError(
                f"runs are paid in {self.question.money}, and the one at x = {record['x']:g} with "
                f"seed {record['seed']} does not say what it cost: return "
                '{"y": ..., "cost": ...}'
            )
        return float(amount)

    def again(
        self, runs: list[tuple[float, int]], stop_after: float = math.inf
    ) -> list[tuple[float, int, float | None, float]]:  # fmt: skip
        """These runs made once more, not recorded: (x, seed, y, seconds or cost), in the order
        given, as many of them as `stop_after` of that allows."""
        made, spent, coming = {}, 0.0, self.produce(list(runs))
        for r in coming:
            made[xkey(r["x"]), r["seed"]] = r
            spent += self.weight(r)
            if spent >= stop_after:
                break
        coming.close()
        found = [made[xkey(x), seed] for x, seed in runs if (xkey(x), seed) in made]
        return [(float(r["x"]), r["seed"], clean(r["y"]), self.weight(r)) for r in found]

    def rerun(self, record: dict) -> dict | None:
        """One stored record made again, or None when this kind of experiment cannot."""
        return None


def mixed(runs: list[tuple[float, int]]) -> list[tuple[float, int]]:
    """Runs (x, seed) of several settings in one mixed order: each setting's runs spread evenly
    over the whole, at places drawn by chance, and the same ones whenever the same runs are asked
    for. Whatever changes while they are made then touches all settings alike, and a stop half-way
    leaves each with its share."""
    if not runs:
        return []
    many = Counter(x for x, _ in runs)
    draw = random.Random(repr((len(runs), len(many), min(runs)[1], max(runs)[1])))
    nth: Counter = Counter()
    placed = []
    for x, seed in runs:
        placed.append(((nth[x] + draw.random()) / many[x], x, seed))
        nth[x] += 1
    return [(x, seed) for _, x, seed in sorted(placed)]


_LOOP = frozenset(n.partition(".")[0] for n in sys.modules)  # what is here before an experiment
_THEIRS: dict[str, dict] = {}  # {an experiment's folder: the modules that it imported from there}
_THERE = [""]  # the folder whose modules Python knows at present


def _imported_from(folder: str) -> dict:
    """The modules that lie in this very folder, among those that Python knows by now."""

    def lies_there(module) -> bool:
        file = str(getattr(module, "__file__", None) or "")
        at = os.path.dirname(file)
        return folder == (os.path.dirname(at) if os.path.basename(file) == "__init__.py" else at)

    known = list(sys.modules.items())
    tops = {n for n, m in known if "." not in n and n not in _LOOP and lies_there(m)}
    return {n: m for n, m in known if n.partition(".")[0] in tops}


@contextmanager
def _beside(folder: str):
    """While an experiment is read and run, its own folder is where Python looks first, as it is for
    a script: it can import what lies beside it, wherever `lab` was started. What it imports is
    kept from one run to the next. Two experiments may each have a `helper.py` of their own: Python
    knows only the modules of the folder at hand."""
    if folder != _THERE[0]:
        if _THERE[0]:
            _THEIRS[_THERE[0]] = left = _imported_from(_THERE[0])
            for name in left:
                del sys.modules[name]
        sys.modules.update(_THEIRS.get(folder, {}))
        _THERE[0] = folder
    sys.path.insert(0, folder)
    try:
        yield
    finally:
        if folder in sys.path:
            sys.path.remove(folder)


def load_function(spec: str) -> Callable:
    """The function a question names as 'path/to/file.py:name', as the file is now. Python keeps
    compiled code and knows it by the second a file was written in and its length, so an edit that
    follows a run at once can go unseen: the file is therefore compiled here, and nothing that it
    imports is put into that store."""
    file, _, name = spec.rpartition(":")
    path = Path(file)
    if not path.is_file():
        raise QuestionError(f"no experiment at {path}")
    key = "research_loop_experiment_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]
    module_spec = importlib.util.spec_from_file_location(key, path)
    module = importlib.util.module_from_spec(module_spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    finally:
        sys.dont_write_bytecode = before
    function = getattr(module, name, None)
    if not callable(function):
        raise QuestionError(f"{path.name} defines no function {name}")
    return function


class _OutOfTime(BaseException):
    """A run went on past its `timeout` (no `except Exception` in an experiment catches this)."""


@contextmanager
def _within(seconds: float | None):
    """At most this long for what is inside, where a signal can end it (a main thread; not while
    compiled code holds on)."""
    if not seconds or threading.current_thread() is not threading.main_thread():
        yield
        return

    def out(signum, frame):
        raise _OutOfTime

    before = signal.signal(signal.SIGALRM, out)
    signal.setitimer(signal.ITIMER_REAL, float(seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, before)


def _call(spec: str, x: float, seed: int, group: str | None = None) -> dict:
    """One run, in whichever process: the function is loaded there by its file. A question asked
    of several groups hands the function its group as a third argument."""
    more = () if group is None else (group,)
    with _beside(os.path.dirname(os.path.abspath(spec.rpartition(":")[0]))):
        return result(load_function(spec)(_plain(x), seed, *more))


def _timed_call(
    spec: str, x: float, seed: int, group: str | None = None, forgiving: bool = False,
    timeout: float | None = None,
) -> tuple[dict, float]:  # fmt: skip
    """One run and the seconds it took. `forgiving`: an error the function raises makes it a run
    that failed, with the error in its note."""
    began = time.perf_counter()
    try:
        with _within(timeout):
            fields = _call(spec, x, seed, group)
    except _OutOfTime:
        fields = {"y": None, "note": f"ran past {timeout:g} s"}
    except QuestionError:
        raise
    except (Exception, SystemExit) as exc:  # whatever the experiment's own code raises
        if not forgiving:
            raise
        fields = {"y": None, "note": f"raised {type(exc).__name__}: {exc}"[:200]}
    return fields, time.perf_counter() - began


def _plain(x: float) -> int | float:
    """40.0 as 40: a setting is handed to the experiment the way a person would write it. (numpy
    wraps whole numbers round in silence beyond 9.2e18, a cube from some 2 million up: an experiment
    that takes powers of large settings with it should begin with x = float(x).)"""
    return int(x) if float(x).is_integer() else float(x)


def _leave_with(parent: int) -> None:
    """What a child process does first: Ctrl-C is for its parent, which ends it; and when the
    parent is gone it goes as well, and makes no more runs that nobody records."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    def watch() -> None:
        while os.getppid() == parent:
            time.sleep(1.0)
        os._exit(1)

    threading.Thread(target=watch, daemon=True).start()


def _end(pool: ProcessPoolExecutor) -> None:
    """End a pool now, with the runs it is at work on."""
    children = list((getattr(pool, "_processes", None) or {}).values())
    pool.shutdown(wait=False, cancel_futures=True)
    for child in children:
        child.terminate()


def in_children(call: Callable, tasks: Iterable[tuple], workers: int) -> Iterator[tuple]:
    """(task, call(*task)) for every task, made in child processes and given as each is finished.
    A task whose process dies gives (task, None). When several were under way as one process
    died, each of them is made again on its own, so that only the one that does it is blamed."""
    waiting, alone, under = deque(tasks), deque(), {}
    pool = None
    try:
        while waiting or alone or under:
            if pool is None:
                pool = ProcessPoolExecutor(
                    workers, initializer=_leave_with, initargs=(os.getpid(),)
                )  # fmt: skip
            queue, most = (alone, 1) if alone else (waiting, workers)
            lost = []
            while queue and len(under) < most:
                task = queue.popleft()
                try:
                    under[pool.submit(call, *task)] = task
                except BrokenProcessPool:  # one under way has just died, and not by this task
                    queue.appendleft(task)
                    break
            finished, _ = wait(under, return_when=FIRST_COMPLETED)
            for future in finished:
                task = under.pop(future)
                try:
                    yield task, future.result()
                except BrokenProcessPool:
                    lost.append(task)
            if lost:
                lost += under.values()
                under.clear()
                _end(pool)
                pool = None
                if len(lost) == 1:
                    yield lost[0], None
                else:
                    alone.extend(lost)
        if pool is not None:
            pool.shutdown()
            pool = None
    finally:
        if pool is not None:
            _end(pool)


DIED = "its process ended before it gave a result (out of memory, or a crash in compiled code?)"


class FunctionExperimenter(RecordsExperimenter):
    """`run(x, seed)` in a Python file. With several workers, and always when `forgiving`, the runs
    are made in child processes. A run that goes on past `timeout` seconds is one that failed."""

    def run_one(self, x: float, seed: int) -> dict:
        return self._made(x, seed)[0]

    def _made(self, x: float, seed: int, forgiving: bool = False) -> tuple[dict, float]:
        spec = self.question.experiment
        return _timed_call(
            spec["function"], x, seed, self.question.group, forgiving, spec.get("timeout")
        )

    def produce(self, tasks):
        if not self.forgiving and (self.workers == 1 or len(tasks) < 2):
            yield from super().produce(tasks)
            return
        spec, group = self.question.experiment, self.question.group
        more = (group, self.forgiving, spec.get("timeout"))
        whole = [(spec["function"], x, seed, *more) for x, seed in tasks]
        made = in_children(_timed_call, whole, self.workers)
        try:
            for (_, x, seed, *_), told in made:
                if told is None and not self.forgiving:
                    raise RuntimeError(f"the run at x = {x:g}, seed {seed}: {DIED}")
                yield self._timed(x, seed, *(told or ({"y": None, "note": DIED}, 0.0)))
        finally:
            made.close()

    def rerun(self, record: dict) -> dict:
        x, seed = record["x"], record["seed"]
        return record_of(x, seed, self._made(x, seed, forgiving=True)[0])


def _end_all(program: subprocess.Popen) -> None:
    """End a program and everything it started."""
    try:
        os.killpg(program.pid, signal.SIGKILL)
    except (OSError, AttributeError):  # gone already, or no such thing as a group here
        program.kill()
    program.communicate()


class CommandExperimenter(RecordsExperimenter):
    """Any program. `command` is a line with {x} and {seed} in it; the program prints its
    result as the last line of its output: a number, or a JSON object with "y". A program that
    exits with an error, or runs past `timeout` seconds, is a run that failed. The line is not
    read by a shell: for a pipe, write `sh -c '... {x} | ...'`."""

    def run_one(self, x: float, seed: int) -> dict:
        spec = self.question.experiment
        try:
            line = spec["command"].format(x=_plain(x), seed=seed, group=self.question.group or "")
        except (KeyError, IndexError) as exc:
            raise QuestionError(f"the command has a field the loop does not fill: {exc}") from None
        argv = shlex.split(line)
        try:  # in a session of its own, so that what it starts can be ended with it
            program = subprocess.Popen(
                argv, cwd=spec.get("cwd"), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, errors="replace", start_new_session=True,
            )  # fmt: skip
        except OSError as exc:
            raise QuestionError(f"the command could not be run: {exc}") from None
        try:
            told, wrong = program.communicate(timeout=spec.get("timeout"))
        except subprocess.TimeoutExpired:
            return {"y": None, "note": f"ran past {spec.get('timeout')} s"}
        finally:
            if program.poll() is None:
                _end_all(program)
        lines = [line for line in told.splitlines() if line.strip()]
        if program.returncode != 0 or not lines:
            tail = (wrong.strip().splitlines() or ["no output"])[-1]
            return {"y": None, "note": f"exit {program.returncode}: {tail}"[:200]}
        try:
            return result(json.loads(lines[-1]))
        except (ValueError, OverflowError):  # JSON errors and QuestionError among them
            return {"y": None, "note": f"its last line was not a number: {lines[-1]}"[:200]}

    def produce(self, tasks):
        def one(x, seed):
            began = time.perf_counter()
            return x, seed, self.run_one(x, seed), time.perf_counter() - began

        waiting, under = deque(tasks), set()
        with ThreadPoolExecutor(self.workers) as pool:
            while waiting or under:
                while waiting and len(under) < self.workers:
                    under.add(pool.submit(one, *waiting.popleft()))
                finished, under = wait(under, return_when=FIRST_COMPLETED)
                for future in finished:
                    yield self._timed(*future.result())

    def rerun(self, record: dict) -> dict:
        x, seed = record["x"], record["seed"]
        return record_of(x, seed, self.run_one(x, seed))


class RowsExperimenter(RecordsExperimenter):
    """Measurements that come as rows of a file: every row at a setting is one run, known by its
    number there (its first row is run 1)."""

    known: frozenset[float] = frozenset()  # settings the loop may have asked for (`lab go` says)
    in_time = False  # whether the file's rows stand in the order that they were made in

    def rows(self) -> list[dict]:
        raise NotImplementedError

    def order(self, labels):
        runs = [(x, s) for x in labels for s in self.seeds(x)]
        if self.asked is None or not self.in_time:
            return runs
        place = {key: i for i, key in enumerate(self.numbered())}
        return sorted(runs, key=lambda r: place.get((xkey(r[0]), r[1]), len(place)))

    def tasks(self, labels, done):
        if self.asked is not None:
            todo = super().tasks(labels, done)
            there = self.numbered()
            missing = [(x, seed) for x, seed in todo if (xkey(x), seed) not in there]
            if missing:
                wanted = dict(Counter(x for x, _ in sorted(missing)))
                raise Pending(self.request(missing), wanted, self.file().partition(" (")[0])
            return todo
        have = {key for key, _ in done}
        return [(x, 0) for x in labels if xkey(x) not in have]

    def numbered(self) -> dict[tuple[str, int], dict]:
        """The file's rows by setting and by their number at that setting, from 1."""
        out, last = {}, {}
        for row in self.rows():
            key = xkey(row["x"])
            last[key] = last.get(key, 0) + 1
            out[key, last[key]] = row
        return out

    def counts(self) -> dict[float, int]:
        """How many rows the file has at each setting."""
        out: dict[float, int] = {}
        for row in self.rows():
            out[tidy(row["x"])] = out.get(tidy(row["x"]), 0) + 1
        return dict(sorted(out.items()))

    def changed(self, taken: Iterable[tuple[float, int, float | None]]) -> list[tuple]:
        """The rows read before that are not there any more, or read differently: (x, its number
        there, what it said, whether it is gone, what it says now)."""
        there, out = self.numbered(), []
        for x, seed, y in taken:
            row = there.get((xkey(x), seed))
            if row is None or clean(row["y"]) != y:
                out.append((x, seed, y, row is None, None if row is None else clean(row["y"])))
        return out

    def moved(self, taken: Iterable[tuple[float, int, float | None]]) -> list[str]:
        """The same in words."""
        return [
            f"row {seed} at {_plain(x)}, which said {was}, "
            + ("is gone" if gone else f"now says {now}")
            for x, seed, was, gone, now in self.changed(taken)
        ]

    def request(self, missing: list[tuple[float, int]]) -> str:
        """What to say when rows asked for are not in the file yet."""
        short: dict[float, int] = {}
        for x, _ in missing:
            short[x] = short.get(x, 0) + 1
        q = self.question
        whose = f" for group {q.group}" if q.group else ""
        needed = "\n".join(f"    {q.x} = {_plain(x)!r}: {n} more" for x, n in short.items())
        strange = [x for x in self.counts() if self.known and x not in self.known]
        also = "" if not strange else (
            f"\n(The file also has rows at {', '.join(f'{_plain(x)!r}' for x in strange[:5])}, "
            "which nobody asked for. A slip of the pen?)")  # fmt: skip
        return (
            f"Measure {q.y}{whose} at these settings, one row per run (leave y empty for a run "
            f"that failed):\n{needed}\nAdd the rows at the end of {self.file()}, then ask again."
            f"{also}"
        )

    def file(self) -> str:
        raise NotImplementedError

    def _fields(self, row: dict) -> dict:
        keys = ("y_err", "x_err", "trials", "exposure")
        return {"y": row["y"], **{k: row[k] for k in keys if row.get(k) is not None}}

    def produce(self, tasks):
        if self.asked is not None:
            there = self.numbered()
            for x, seed in tasks:
                yield {"x": x, "seed": seed, **self._fields(there[xkey(x), seed])}
            return
        wanted = [xkey(x) for x, _ in tasks]
        seeds = dict.fromkeys(wanted, 0)
        for row in self.rows():
            key = xkey(row["x"])
            if key in seeds:
                seeds[key] += 1
                yield {"x": row["x"], "seed": seeds[key], **self._fields(row)}


class TableExperimenter(RowsExperimenter):
    """Measurements already made. "Measuring" a setting reads its rows, and the loop reads a
    held-out setting's rows only after its predictions are in the ledger. The table itself was
    on the disk throughout: the ledger shows the order the loop kept, and cannot show that
    nobody had looked."""

    costs_runs = False  # its measurements were made before the question was asked

    def file(self) -> str:
        spec = self.question.experiment
        return f"{spec['table']} (columns {spec['x_column']}, {spec['y_column']})"

    def unreadable(self) -> list[str]:
        spec = self.question.experiment
        return unreadable(Path(spec["table"]), spec["x_column"], spec["y_column"])

    def rows(self) -> list[dict]:
        spec = self.question.experiment
        return table_rows(
            Path(spec["table"]),
            spec["x_column"],
            spec["y_column"],
            spec.get("y_err_column"),
            spec.get("x_err_column"),
            spec.get("trials_column"),
            spec.get("exposure_column"),
            spec.get("group_column"),
            self.question.group,
        )


class ManualExperimenter(RowsExperimenter):
    """A person runs the experiment. Results go into a CSV with columns x and y, one row per
    run; until every setting asked for has `repeats` rows, `measure` raises `Pending` with what
    is still needed."""

    in_time = True

    def __init__(self, question, records_path, workers=1, progress=None, results=None) -> None:
        super().__init__(question, records_path, workers, progress)
        self.results = Path(question.experiment.get("results") or results)
        if question.group and question.experiment.get("results"):
            # one file a group: results.csv becomes results.<group>.csv
            self.results = self.results.with_name(
                f"{self.results.stem}.{question.group}{self.results.suffix}"
            )

    def file(self) -> str:
        return f"{self.results} (columns x, y)"

    def rows(self) -> list[dict]:
        if not self.results.is_file():
            return []
        return table_rows(self.results, "x", "y", None)

    def unreadable(self) -> list[str]:
        return unreadable(self.results, "x", "y") if self.results.is_file() else []

    def _begin(self) -> None:
        """An empty results file for the person to fill, when there is none."""
        if not self.results.is_file():
            self.results.parent.mkdir(parents=True, exist_ok=True)
            with self.results.open("w", newline="") as f:
                csv.writer(f).writerow(["x", "y"])

    def tasks(self, labels, done):
        if self.asked is not None:
            self._begin()
            return super().tasks(labels, done)
        todo = super().tasks(labels, done)
        counts: dict[str, int] = {}
        for row in self.rows():
            counts[xkey(row["x"])] = counts.get(xkey(row["x"]), 0) + 1
        short = [
            (x, self.question.repeats - counts.get(xkey(x), 0))
            for x, _ in todo
            if counts.get(xkey(x), 0) < self.question.repeats
        ]
        if short:
            self._begin()
            q = self.question
            needed = "\n".join(f"    {q.x} = {_plain(x)!r}: {n} more" for x, n in short)
            whose = f" for group {q.group}" if q.group else ""
            raise Pending(
                f"Measure {q.y}{whose} at these settings, one row per run (leave y empty for a "
                f"run that failed):\n{needed}\nAdd the rows to {self.results} (columns x, y), "
                "then ask again."
            )
        return todo


EXPERIMENTERS = {
    "function": FunctionExperimenter,
    "command": CommandExperimenter,
    "table": TableExperimenter,
    "manual": ManualExperimenter,
}


def experimenter_for(
    question: Question,
    records_path: Path,
    workers: int = 1,
    progress: Callable[[str], None] | None = None,
    results: Path | None = None,
) -> RecordsExperimenter:
    """The experimenter a question's `[experiment]` names. `results`: where a manual
    experiment's CSV goes when the question does not say."""
    if question.kind == "manual":
        return ManualExperimenter(question, records_path, workers, progress, results)
    return EXPERIMENTERS[question.kind](question, records_path, workers, progress)


def sample(lines: Iterable, count: int, seed: str) -> list:
    """A fixed sample of a question's records, for making again."""
    lines = list(lines)
    return random.Random(seed).sample(lines, min(count, len(lines)))
