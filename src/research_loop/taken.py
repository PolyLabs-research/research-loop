"""The runs that `lab go` has to go on: which were made, by whom, and what they gave.

A run is known by its setting and its seed. Runs from earlier questions about the same experiment
are taken over, and none is ever made twice or used twice."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from scipy import stats

from research_loop.experiment import Observation, observe
from research_loop.ledger import Ledger, LedgerError, clean, record_lines
from research_loop.question import Question

LOST = 0.2  # a setting is left out when clearly more than this share of its runs failed
CLEARLY = 0.05  # which is to say that it would be by chance in fewer cases than this


class Taken:
    """Every run so far, by setting and seed. A run that failed has y None.

    A failed run does not cost a setting its others: they are used, and the failures are counted
    and told. But where clearly more than a fifth of the runs failed, and more than is usual at the
    other settings, the setting is left out (`lost`): the runs that did finish there are hardly a
    fair sample of what would have come out."""

    def __init__(self, own_numbers: bool = False) -> None:
        self.at: dict[float, dict[int, float | None]] = {}
        self.visit: dict[tuple[float, int], object] = {}  # which measurement made each run
        self.made_at: dict[tuple[float, int], int] = {}  # its place in the order they were made in
        self._usual: float | None = None  # the share of runs that fails at the middle setting
        self._visits: dict | None = None
        # rows of a file are numbered setting by setting; every other run gets a number of its own,
        # so that no two settings share the luck of one seed
        self.own_numbers = own_numbers
        self.highest = 0  # the highest number that any run has had

    def add(self, x: float, seed: int, y: float | None, visit: object = None) -> None:
        x, seed = float(x), int(seed)
        self.highest = max(self.highest, seed)
        if seed not in self.at.setdefault(x, {}):
            self.at[x][seed] = y
            self.visit[x, seed] = visit
            self.made_at[x, seed] = len(self.made_at) + 1
            self._usual = self._visits = None

    def next_seeds(self, batch: dict[float, int]) -> dict[float, tuple[int, int]]:
        """{setting: (first seed, how many)} for runs that nobody has made."""
        last, out = self.highest, {}
        for x, n in sorted(batch.items()):
            if self.own_numbers:
                out[x] = (max(self.at.get(x, {}), default=0) + 1, n)
            else:
                out[x] = (last + 1, n)
                last += n
        return out

    def good(self, x: float) -> list[float]:
        return [y for y in self.at.get(float(x), {}).values() if y is not None]

    def made(self, x: float) -> int:
        """Every run at a setting, those that failed among them."""
        return len(self.at.get(float(x), {}))

    def failures(self, x: float) -> int:
        return sum(y is None for y in self.at.get(float(x), {}).values())

    def lost(self, x: float) -> bool:
        bad = self.failures(x)
        if not bad:
            return False
        good = len(self.good(x))
        if self._usual is None:
            shares = sorted(self.failures(v) / len(mine) for v, mine in self.at.items() if mine)
            self._usual = shares[len(shares) // 2]
        often = max(LOST, self._usual)
        return good == 0 or bool(stats.binom.sf(bad - 1, bad + good, often) < CLEARLY)

    def dead(self, x: float) -> bool:
        """Whether not one run at a setting gave a number."""
        return self.failures(x) > 0 and not self.good(x)

    def count(self, x: float) -> int:
        """Runs at a setting that are used: those that gave a number, where it is not lost."""
        return 0 if self.lost(x) else len(self.good(x))

    def settings(self) -> list[float]:
        """The settings with runs that are used."""
        return [x for x in sorted(self.at) if self.count(x)]

    def rows(self, without: Sequence[float] = ()) -> list[Observation]:
        skip = set(without)
        return [
            observe(x, [{"y": y} for y in self.good(x)]) for x in self.settings() if x not in skip
        ]

    def repeats(self) -> bool:
        """Whether the runs here show that the same setting gives the same every time: three
        settings measured twice or more, each with one value, and three values among them."""
        many = [y for x in self.at if len(y := self.good(x)) > 1]
        same = all(max(y) - min(y) <= 1e-12 * abs(y[0]) for y in many)
        return same and len(many) >= 3 and len({float(f"{y[0]:.9g}") for y in many}) >= 3

    def visits(self) -> dict[float, list[list[tuple[int, float]]]]:
        """Each setting's runs, a list for every measurement that made some of them; each run as
        (its place in the order that all were made in, y)."""
        if self._visits is not None:
            return self._visits
        out: dict[float, dict] = {}
        for (x, seed), visit in self.visit.items():
            if (y := self.at[x][seed]) is not None:
                run = (self.made_at[x, seed], y)
                out.setdefault(x, {}).setdefault(visit, []).append(run)
        self._visits = {x: list(many.values()) for x, many in out.items()}
        return self._visits

    def first(self, among: Sequence[float]) -> list[float]:
        """Those of some settings that the earliest measurement of any of them made runs at."""
        mine = {run: visit for run, visit in self.visit.items() if run[0] in among}
        begun = next(iter(mine.values()), None)
        return sorted({x for (x, _), visit in mine.items() if visit == begun})

    def seen_again(self, x: float) -> bool:
        """Whether a setting was measured at two times at least, the last of them in the later half
        of all that was made."""
        many = self.visits().get(float(x), [])
        return len(many) > 1 and max(t for t, _ in many[-1]) > len(self.made_at) / 2

    def told(self) -> dict | None:
        """What failed: how many runs of how many, and the settings left out for it."""
        bad = {x: self.failures(x) for x in sorted(self.at) if self.failures(x)}
        if not bad:
            return None
        return {
            "failed": sum(bad.values()),
            "of": sum(len(mine) for mine in self.at.values()),
            "at": [[x, n, len(self.at[x])] for x, n in bad.items()],
            "left_out": [x for x in bad if self.lost(x)],
        }


def runs_in(ledger: Ledger, entry: dict, directory: Path | None) -> list[tuple[float, int, float]]:
    """(x, seed, y) of every run an observations entry used: `lab go` keeps them in the entry
    itself; for the other commands they are read from the records file it points at, each checked
    against the hash the entry holds."""
    body = entry["body"]
    if "taken" in body:
        return [(float(x), int(seed), y) for x, seed, y in body["taken"]]
    file = ledger.get(body["run"])["body"].get("records_file")
    if directory is None or not file:
        return []
    lines = {offset: (digest, line) for offset, digest, line in record_lines(directory / file)}
    out = []
    for ref in body.get("records", []):
        digest, line = lines.get(ref["offset"], (None, b""))
        if digest != ref["sha256"]:
            raise LedgerError(f"a record of entry {entry['seq']} is missing or changed in {file}")
        record = json.loads(line)
        out.append((float(record["x"]), int(record["seed"]), record["y"]))
    return out


def same_experiment(spec: dict, digest: str | None, question: Question, mine: str | None) -> bool:
    """Whether an earlier question's experiment is this one's: the same table in the question file,
    or, when the folder was moved, the same file (`digest`) and the same function in it."""
    theirs, ours = spec.get("experiment") or {}, clean(question.to_dict())["experiment"]
    if theirs == ours:
        return True
    if not digest or digest != mine or theirs.get("kind") != "function":
        return False
    name = lambda e: str(e.get("function")).rpartition(":")[2]  # noqa: E731
    return name(theirs) == name(ours) and theirs.get("group") == ours.get("group")


def earlier_observations(
    ledger: Ledger, question: Question, digest: str | None = None, kind: str = "observations"
) -> list[dict]:
    """The observations that earlier questions in this ledger made of the same experiment (or
    their entries of another `kind`)."""
    asked = set()
    for q in ledger.questions():
        spec = q["body"].get("spec") or {}
        theirs = (q["body"].get("provenance") or {}).get("experiment_sha256")
        if spec.get("data", "values") == "values" and same_experiment(
            spec, theirs, question, digest
        ):
            asked.add(q["hash"])
    return [e for e in ledger.of(kind) if e["body"].get("question") in asked]
