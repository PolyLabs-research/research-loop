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
again with runs nobody has made), and reads how long they took from `Measurement.seconds`. Rows of
a file are numbered in the order they stand at their setting, and count as the seeds do.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
import shlex
import subprocess
import time
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np
from kepler import tally

from research_loop.ledger import canonical, clean, record_lines
from research_loop.question import Question, QuestionError, table_rows, xkey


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
    """The mean of some runs and their sum of squares about it. Runs that are all equal, to
    within `reach`, have exactly their own value and 0: the arithmetic alone leaves a sum of some
    1e-32, which a fit then takes for a tiny error bar, and a law that is exactly right fails."""
    first = float(values[0])
    if np.all(np.abs(values - first) <= reach):
        return first, 0.0
    mean = float(np.mean(values))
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
        sizes = [r.get(key) or 1.0 for r in records if r.get("y") is not None]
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


@dataclass
class Measurement:
    observations: list[Observation]
    records: list[dict] = field(default_factory=list)  # {"offset", "sha256", "x", "seed"}
    runs: int = 0  # runs of the experiment this measurement took
    notes: list[str] = field(default_factory=list)
    # {x: (seconds, runs)} for the runs made and timed here; not part of a record, which has to
    # come out the same when its run is made again
    seconds: dict[float, tuple[float, int]] = field(default_factory=dict)
    # every run of this measurement as (x, seed, y), with None for a run that failed
    taken: list[tuple[float, int, float | None]] = field(default_factory=list)


class Pending(Exception):
    """The measurements are not in yet: somebody has to make them. `request` says which."""

    def __init__(self, request: str) -> None:
        super().__init__(request)
        self.request = request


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
    out["y"] = None if y is None or not math.isfinite(y) else float(y)
    return out


class RecordsExperimenter:
    """An experimenter whose runs are records in a file. A subclass says how one run is made
    (`run_one`), or overrides `tasks` and `produce` when runs do not come one at a time."""

    costs_runs = True  # a record made here is a run of the experiment
    asked: dict[str, tuple[int, int]] | None = None  # {setting: (first seed, runs)}, or `repeats`
    forgiving = False  # a run that raises is a run that failed, and does not end the question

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
        return self.records_path.stat().st_size if self.records_path.is_file() else 0

    def _since(self, since: int) -> list[tuple[int, str, dict]]:
        return [
            (offset, digest, json.loads(line))
            for offset, digest, line in record_lines(self.records_path)
            if offset >= since
        ]

    def tasks(self, labels: list[float], done: set[tuple[str, int]]) -> list[tuple[float, int]]:
        """The runs still to make: (x, seed), seeds 1 to `repeats` at each setting, or those asked
        for (`asked`)."""
        return [(x, s) for x in labels for s in self.seeds(x) if (xkey(x), s) not in done]

    def seeds(self, x: float) -> range:
        first, count = (self.asked or {}).get(xkey(x), (1, self.question.repeats))
        return range(first, first + count)

    def run_one(self, x: float, seed: int) -> dict:
        raise NotImplementedError

    def produce(self, tasks: list[tuple[float, int]]) -> Iterator[dict]:
        for x, seed in tasks:
            yield {"x": x, "seed": seed, **self.run_one(x, seed)}

    def measure(
        self, labels: list[float], since: int, runs: dict[float, tuple[int, int]] | None = None
    ) -> Measurement:
        labels = [float(v) for v in labels]
        self.asked = None if runs is None else {xkey(x): tuple(v) for x, v in runs.items()}
        self.timed: dict[float, tuple[float, int]] = {}
        wanted = {xkey(v) for v in labels}
        done = {(xkey(r["x"]), r["seed"]) for _, _, r in self._since(since)}
        todo = self.tasks(labels, done)
        if todo:
            self.progress(f"{len(todo)} runs at x = {sorted({x for x, _ in todo})}")
            self.records_path.parent.mkdir(parents=True, exist_ok=True)
            with self.records_path.open("a") as out:
                for record in self.produce(todo):
                    out.write(canonical(record) + "\n")
                    out.flush()
        by_x: dict[str, list[dict]] = {}
        refs, taken = [], []
        for offset, digest, record in self._since(since):
            key = xkey(record["x"])
            if key in wanted:
                by_x.setdefault(key, []).append(record)
                taken.append((float(record["x"]), record["seed"], record["y"]))
                refs.append(
                    {"offset": offset, "sha256": digest, "x": record["x"], "seed": record["seed"]}
                )
        observations = [
            observe(x, by_x.get(xkey(x), []), self.question.data) for x in sorted(labels)
        ]
        notes = [f"x = {o.label:g}: {o.note}" for o in observations if o.note]
        # every record of this measurement is a run it took, also those made before a stop
        made = len(refs) if self.costs_runs else 0
        return Measurement(observations, refs, made, notes, dict(self.timed), taken)

    def _time(self, x: float, seconds: float) -> None:
        before, runs = self.timed.get(float(x), (0.0, 0))
        self.timed[float(x)] = (before + seconds, runs + 1)

    def rerun(self, record: dict) -> dict | None:
        """One stored record made again, or None when this kind of experiment cannot."""
        return None


def load_function(spec: str) -> Callable:
    """The function a question names as 'path/to/file.py:name'."""
    file, _, name = spec.rpartition(":")
    path = Path(file)
    if not path.is_file():
        raise QuestionError(f"no experiment at {path}")
    key = "research_loop_experiment_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]
    module_spec = importlib.util.spec_from_file_location(key, path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    function = getattr(module, name, None)
    if not callable(function):
        raise QuestionError(f"{path.name} defines no function {name}")
    return function


def _call(spec: str, x: float, seed: int, group: str | None = None) -> dict:
    """One run, in whichever process: the function is loaded there by its file. A question asked
    of several groups hands the function its group as a third argument."""
    function = load_function(spec)
    return result(function(_plain(x), seed) if group is None else function(_plain(x), seed, group))


def _timed_call(
    spec: str, x: float, seed: int, group: str | None = None, forgiving: bool = False
) -> tuple[dict, float]:
    """One run and the seconds it took. `forgiving`: an error the function raises makes it a run
    that failed, with the error in its note."""
    began = time.perf_counter()
    try:
        fields = _call(spec, x, seed, group)
    except QuestionError:
        raise
    except Exception as exc:  # whatever the experiment's own code raises
        if not forgiving:
            raise
        fields = {"y": None, "note": f"raised {type(exc).__name__}: {exc}"[:200]}
    return fields, time.perf_counter() - began


def _plain(x: float) -> int | float:
    """40.0 as 40: a setting is handed to the experiment the way a person would write it."""
    return int(x) if float(x).is_integer() else float(x)


class FunctionExperimenter(RecordsExperimenter):
    """`run(x, seed)` in a Python file. With several workers the runs are made in separate
    processes; their records are written in the same order either way."""

    def run_one(self, x: float, seed: int) -> dict:
        return _call(self.question.experiment["function"], x, seed, self.question.group)

    def produce(self, tasks):
        spec, group = self.question.experiment["function"], self.question.group
        if self.workers == 1 or len(tasks) < 2:
            for x, seed in tasks:
                fields, seconds = _timed_call(spec, x, seed, group, self.forgiving)
                self._time(x, seconds)
                yield {"x": x, "seed": seed, **fields}
            return
        with ProcessPoolExecutor(self.workers) as pool:
            xs, seeds = zip(*tasks, strict=True)
            n = len(tasks)
            made = pool.map(_timed_call, [spec] * n, xs, seeds, [group] * n, [self.forgiving] * n)
            for (x, seed), (fields, seconds) in zip(tasks, made, strict=True):
                self._time(x, seconds)
                yield {"x": x, "seed": seed, **fields}

    def rerun(self, record: dict) -> dict:
        x, seed = record["x"], record["seed"]
        raised = str(record.get("note", "")).startswith("raised ")
        spec, group = self.question.experiment["function"], self.question.group
        return {"x": x, "seed": seed, **_timed_call(spec, x, seed, group, forgiving=raised)[0]}


class CommandExperimenter(RecordsExperimenter):
    """Any program. `command` is a line with {x} and {seed} in it; the program prints its
    result as the last line of its output: a number, or a JSON object with "y". A program that
    exits with an error, or runs past `timeout` seconds, is a run that failed."""

    def run_one(self, x: float, seed: int) -> dict:
        spec = self.question.experiment
        try:
            line = spec["command"].format(x=_plain(x), seed=seed, group=self.question.group or "")
        except (KeyError, IndexError) as exc:
            raise QuestionError(f"the command has a field the loop does not fill: {exc}") from None
        argv = shlex.split(line)
        try:
            done = subprocess.run(
                argv,
                cwd=spec.get("cwd"),
                capture_output=True,
                text=True,
                timeout=spec.get("timeout"),
            )
        except subprocess.TimeoutExpired:
            return {"y": None, "note": f"ran past {spec.get('timeout')} s"}
        except OSError as exc:
            raise QuestionError(f"the command could not be run: {exc}") from None
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        if done.returncode != 0 or not lines:
            tail = (done.stderr.strip().splitlines() or ["no output"])[-1]
            return {"y": None, "note": f"exit {done.returncode}: {tail}"[:200]}
        try:
            return result(json.loads(lines[-1]))
        except (json.JSONDecodeError, QuestionError):
            return {"y": None, "note": f"its last line was not a number: {lines[-1]}"[:200]}

    def produce(self, tasks):
        def one(task):
            began = time.perf_counter()
            return self.run_one(*task), time.perf_counter() - began

        with ThreadPoolExecutor(self.workers) as pool:
            for (x, seed), (fields, seconds) in zip(tasks, pool.map(one, tasks), strict=True):
                self._time(x, seconds)
                yield {"x": x, "seed": seed, **fields}

    def rerun(self, record: dict) -> dict:
        return {
            "x": record["x"],
            "seed": record["seed"],
            **self.run_one(record["x"], record["seed"]),
        }


class RowsExperimenter(RecordsExperimenter):
    """Measurements that come as rows of a file: every row at a setting is one run."""

    def rows(self) -> list[dict]:
        raise NotImplementedError

    def tasks(self, labels, done):
        if self.asked is not None:
            todo = super().tasks(labels, done)
            there = self._numbered()
            missing = [(x, seed) for x, seed in todo if (xkey(x), seed) not in there]
            if missing:
                raise Pending(self.request(missing))
            return todo
        have = {key for key, _ in done}
        return [(x, 0) for x in labels if xkey(x) not in have]

    def _numbered(self) -> dict[tuple[str, int], dict]:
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
            out[float(row["x"])] = out.get(float(row["x"]), 0) + 1
        return dict(sorted(out.items()))

    def request(self, missing: list[tuple[float, int]]) -> str:
        """What to say when rows asked for are not in the file yet."""
        short: dict[float, int] = {}
        for x, _ in missing:
            short[x] = short.get(x, 0) + 1
        q = self.question
        needed = "\n".join(f"    {q.x} = {_plain(x)!r}: {n} more" for x, n in short.items())
        return (
            f"Measure {q.y} at these settings, one row per run (leave y empty for a run that "
            f"failed):\n{needed}\nAdd the rows to {self.file()}, then ask again."
        )

    def file(self) -> str:
        raise NotImplementedError

    def _fields(self, row: dict) -> dict:
        keys = ("y_err", "x_err", "trials", "exposure")
        return {"y": row["y"], **{k: row[k] for k in keys if row.get(k) is not None}}

    def produce(self, tasks):
        if self.asked is not None:
            there = self._numbered()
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
            needed = "\n".join(f"    {q.x} = {x:g}: {n} more" for x, n in short)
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
    import random

    lines = list(lines)
    return random.Random(seed).sample(lines, min(count, len(lines)))
