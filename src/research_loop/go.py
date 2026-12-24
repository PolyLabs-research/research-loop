"""A question that goes on by itself: read what there is, decide which data are worth making, make
them, read again.

    go(question, experimenter, ledger, runs=2000)

`lab ask` answers a question with the settings a person chose, and stops when they are used up. Two
questions in three then end without an answer (docs/going-on.md), often with the next measurement
already known. Here a person gives the experiment, a range of settings and what may be spent, and
the loop makes the choices:

1. **Start.** Measure `fit_at`, or take over the runs that earlier questions made of the same
   experiment.
2. **Read.** Fit the question's laws and the curves that stand in for a law nobody listed; see
   which stand, and how well y is known over the range whichever of them is right
   (`research_loop.picture`).
3. **Decide.** The first of these that applies, and that what is left will cover:

       none stands            measure again where the best of them missed: a low draw must not end
                              a question. If none stands after that, "none fits"
       a law can be named, or the check across the range: settings no further apart than a factor
       y is known well        of 1.5, each measured until its own standard error is half the
       enough                 tolerance. Then the last test, at the furthest setting, kept aside
                              until now. Then the question is settled
       a route to a name      the first half of it (`Picture.route`)
       a route to knowing y   the first half of it
       neither                the check and the last test, if they were not made yet; then stop, and
                              say what an answer would cost

4. **Write down** what every standing law predicts at the chosen settings, **measure**, **judge**
   the predictions, and go back to 2 with everything measured so far.

What makes the answer worth having:

- **Every step is a prediction first.** The plan, its reason and the predictions are in the ledger
  before the runs that test them, and a run is only ever used for that once: a setting measured
  again gets seeds nobody has used.
- **A name has to be earned.** The leading law must fit everything measured, have passed its own
  recorded predictions in the last round, be `decisive_bic` points ahead of every other law or
  curve that is as simple (one that failed its own test is still compared), and keep its lead with
  any one setting left out.
- **A claim about the range is checked across the range.** Runs that tell two laws apart best sit
  at the ends of it, where a ripple in the middle does not show.
- **It stops when more runs would not help**, and says what would.

"found": a law is named. "known": no single law, and y is known to within `tolerance` everywhere in
the range, whichever of those still standing is right. "inconclusive": neither, with what it would
take. "none fits": nothing on the list and none of the stand-ins describes y, and how they miss.

Everything is in the ledger, one plan and one verdict a round, so a question that was stopped
carries on when it is asked again, and a person can be the one who measures: the loop then says
what it needs next and waits. The rounds are kept in the same form as `lab ask` keeps its own, and
`lab verify` checks them in the same way.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
from kepler import lack_of_fit, predict, rank
from scipy import stats

from research_loop import curves
from research_loop.analysis import (
    choose_space,
    fit_laws,
    judge_prediction,
    prediction_body,
    runs_of,
    usable,
)  # fmt: skip
from research_loop.experiment import Observation, Pending, observe
from research_loop.ledger import Ledger, LedgerError, clean, record_lines
from research_loop.picture import Menu, Picture, Route
from research_loop.question import Question, xkey

TOLERANCE = 0.10  # how well y is to be known, as a share of it, when the question does not say
CHECK = 2.0  # the check measures a setting until its standard error is the tolerance over this
STEP = 1.5  # and its settings are no further apart than this factor
SPACING = 1.15  # the menu's settings are about this factor apart
SHARE = 0.5  # how much of a route is done before planning again
OUTLOOK = 20  # a route longer than this many times what may be spent gets no price
MOST_ROUNDS = 40
SLACK = 0.2  # the check does not go back for less than this share of what a setting needs
HOPELESS = 0.001  # below this nobody needs to see a misfit twice
FEW = 3  # settings measured again at once, when they are the ones that miss
STANDS_OUT = 2.5  # standard errors from the best law at which a setting is measured again

FOUND, KNOWN, OPEN, NONE, AWAITING = "found", "known", "inconclusive", "none fits", "awaiting"
FIRST, AGAIN, NAME, KNOW, ACROSS, LAST = (
    "first look", "look again", "tell the laws apart", "pin y down", "check the range", "last test",
)  # fmt: skip


@dataclass(frozen=True)
class Limits:
    """What may be spent: runs, minutes of the experiment's own time, or both."""

    runs: float = math.inf
    minutes: float = math.inf

    @property
    def timed(self) -> bool:
        return math.isfinite(self.minutes)


@dataclass
class Step:
    """A round to come: what for, why, and how many runs at each setting."""

    kind: str
    why: str
    batch: dict[float, int]


@dataclass
class End:
    verdict: str
    note: str
    law: str | None = None


@dataclass
class Outcome:
    question: Question
    question_hash: str
    verdict: str
    law: str | None
    note: str
    rounds: int
    runs: int
    verdict_hash: str | None
    body: dict = field(default_factory=dict)


# ---- the settings ------------------------------------------------------------------------------


def whole(values: Sequence[float]) -> bool:
    return all(float(v).is_integer() for v in values)


def menu_for(question: Question) -> Menu:
    """The settings the loop may choose from: those the question names and, between the lowest and
    the highest of them (or over `range`), others about a factor of 1.15 apart (evenly spaced, when
    the range takes in zero). They are whole numbers when every setting named is one, and otherwise
    have three figures, so that a setting is always used exactly as it is written."""
    named = {float(x) for x in (*question.fit_at, *question.heldout_pool, *question.confirm_at)}
    low, high = (question.range or (min(named), max(named)))[:2]
    high = question.snap(high) if question.snap(high) <= high else question.snap(high - 1e-9)
    named = {x for x in named if low <= x <= high} | {float(low), float(high)}
    count = math.ceil(math.log(high / low) / math.log(SPACING)) if low > 0 else 30
    made = np.geomspace(low, high, count + 1) if low > 0 else np.linspace(low, high, count + 1)
    if question.range and len(question.range) == 3:
        made = [question.snap(x) for x in made]
    else:
        made = [float(round(x)) if whole(named) else float(f"{x:.3g}") for x in made]
    near = 0.4 * (math.log(SPACING) if low > 0 else (high - low) / count)
    at = math.log if low > 0 else float
    out = sorted(named)
    for x in made:
        if low < x < high and min(abs(at(x) - at(v)) for v in out) > near:
            out.append(x)
    return Menu.of(out)


def last_setting(question: Question, menu: Menu) -> float:
    """The setting kept aside for the last test: the question's, or the furthest there is."""
    return float(max(question.confirm_at)) if question.confirm_at else menu.settings[-1]


# ---- the runs ----------------------------------------------------------------------------------


class Runs:
    """Every run made so far, by setting and seed, from whichever question: a run is counted once,
    and the next runs at a setting get seeds that nobody has used there."""

    def __init__(self) -> None:
        self.at: dict[float, dict[int, dict]] = {}

    def add(self, x: float, seed: int, record: dict) -> bool:
        mine = self.at.setdefault(float(x), {})
        if seed in mine:
            return False
        mine[seed] = record
        return True

    def next_seed(self, x: float) -> int:
        return max(self.at.get(float(x), {0: None}), default=0) + 1

    def count(self, x: float) -> int:
        return len(self.at.get(float(x), {}))

    def rows(self) -> list[Observation]:
        return [observe(x, list(mine.values())) for x, mine in sorted(self.at.items()) if mine]


def runs_in(ledger: Ledger, entry: dict, directory: Path | None) -> list[tuple[float, int, dict]]:
    """(x, seed, {"y": ...}) of every run an observations entry used: `lab go` keeps them in the
    entry itself; for the other commands they are read from the records file it points at, each
    checked against the hash the entry holds."""
    body = entry["body"]
    if "taken" in body:
        return [(float(x), int(seed), {"y": y}) for x, seed, y in body["taken"]]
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
        out.append((float(record["x"]), int(record["seed"]), {"y": record["y"]}))
    return out


def earlier_observations(ledger: Ledger, question: Question) -> list[dict]:
    """The observations that earlier questions in this ledger made of the same experiment."""
    same = clean(question.to_dict())["experiment"]
    asked = {
        q["hash"] for q in ledger.questions()
        if (q["body"].get("spec") or {}).get("experiment") == same
        and q["body"]["spec"].get("data", "values") == "values"
    }  # fmt: skip
    return [e for e in ledger.of("observations") if e["body"].get("question") in asked]


# ---- the loop ----------------------------------------------------------------------------------


class _Going:
    """One question on its way: the ledger's entries, the runs, and the decisions."""

    def __init__(self, question, experimenter, ledger, limits, tolerance, log):
        self.question, self.experimenter, self.ledger = question, experimenter, ledger
        self.limits, self.tolerance, self.log = limits, tolerance, log
        self.menu = menu_for(question)
        self.unit = max(2, question.repeats)
        self.runs, self.spent, self.seconds, self.timing = Runs(), 0, 0.0, {}
        self.failed: set[float] = set()  # settings where a run failed: left out from then on
        self.why_failed: list[str] = []
        self.fits: list[str] = []  # hashes of the observations that are fitted
        self.rounds = 0
        self.last_done = False  # the last test has been made
        self.looked: dict[float, int] = {}  # how often a setting was measured again on its own
        self.apart: float | None = None  # the one setting left out because it stays odd
        self.repeated = False  # everything was measured again, to see whether a misfit comes back
        self.described = False  # the range was measured although nothing fits
        self.passed: set[str] | None = None  # laws that passed their predictions last round
        self.prices: dict[str, Route] = {}
        self.missing: dict[float, int] = {}
        self.hangs_on: float | None = None

    def take_over(self, hashes: Sequence[str], directory: Path | None) -> None:
        """Runs that earlier questions made of the same experiment, as if made at the start."""
        low, high = self.menu.settings[0], self.menu.settings[-1]
        for digest in hashes:
            entry = self.ledger.get(digest)
            for x, seed, record in runs_in(self.ledger, entry, directory):
                if not low <= x <= high or self.question.snap(x) != x:
                    continue  # a question about some of the settings: their runs only
                self.runs.add(x, seed, record)
                if record["y"] is None:
                    self.failed.add(x)
            self.fits.append(digest)
        self.carried = {x: len(mine) for x, mine in self.runs.at.items()}
        last = last_setting(self.question, self.menu)
        self.menu = Menu.of({*self.menu.settings, *self.carried})
        # the setting kept aside for the last test; none when it was measured before
        self.aside = None if self.runs.count(last) else last

    # -- the ledger

    def mine(self, kind: str, **match) -> list[dict]:
        return [
            e for e in self.ledger.of(kind)
            if e["body"].get("question") == self.hash
            and all(e["body"].get(k) == v for k, v in match.items())
        ]  # fmt: skip

    def record(self, kind: str, body: dict) -> dict:
        return self.ledger.append(kind, {"question": self.hash, **body})

    def measured(self, role: str, batch: dict[float, int]) -> tuple[dict, dict]:
        """The run and observations entries of this round, made if they are not there. The seeds
        are written down before the runs, so that a stopped round goes on with the same ones."""
        found = self.mine("run_started", round=self.rounds, role=role)
        run = found[0] if found else self.record("run_started", {
            "round": self.rounds, "role": role, "labels": sorted(batch),
            "runs": {xkey(x): [self.runs.next_seed(x), n] for x, n in sorted(batch.items())},
            "records_file": self.records_file, "records_offset": self.experimenter.offset(),
        })  # fmt: skip
        body = run["body"]
        seen = self.mine("observations", run=run["hash"])
        if not seen:
            asked = {float(x): tuple(v) for x, v in body["runs"].items()}
            got = self.experimenter.measure(body["labels"], body["records_offset"], runs=asked)
            # the rows a table came with were made before anything was asked
            free = role == "fit" and self.question.kind == "table"
            seen = [self.record("observations", {
                "round": self.rounds, "role": role, "run": run["hash"],
                "rows": [o.to_json() for o in got.observations],
                "taken": [list(t) for t in got.taken], "records": got.records,
                "runs": 0 if free else len(got.taken), "notes": got.notes,
                "seconds": {xkey(x): list(v) for x, v in got.seconds.items()},
            })]  # fmt: skip
        self._absorb(seen[0])
        return run, seen[0]

    def _absorb(self, entry: dict) -> None:
        body = entry["body"]
        for x, seed, record in runs_in(self.ledger, entry, None):
            self.runs.add(x, seed, record)
            if record["y"] is None:
                self.failed.add(x)
        self.why_failed += body.get("notes") or []
        self.spent += body["runs"]
        for x, (seconds, runs) in (body.get("seconds") or {}).items():
            before, n = self.timing.get(float(x), (0.0, 0))
            self.timing[float(x)] = (before + seconds, n + runs)
            self.seconds += seconds
        self.fits.append(entry["hash"])

    # -- what a run costs

    def cost(self, x: float) -> float:
        return float(self.costs[self.menu.index(x)])

    def _costs(self) -> np.ndarray:
        """What one run costs at each setting: 1, or its seconds when minutes are what is limited
        (measured where there are runs, and elsewhere from a power of x through those)."""
        n = len(self.menu.settings)
        timed = {x: s / k for x, (s, k) in self.timing.items() if k and s > 0}
        if not self.limits.timed or not timed:
            return np.ones(n)
        if len(timed) < 2 or not self.menu.logarithmic:
            out = np.full(n, float(np.mean(list(timed.values()))))
        else:
            slope, level = np.polyfit(np.log(list(timed)), np.log(list(timed.values())), 1)
            out = np.exp(level + max(slope, 0.0) * self.menu.where)
        for x, seconds in timed.items():
            if x in self.menu.settings:
                out[self.menu.index(x)] = seconds
        return np.maximum(out, 1e-6)

    def left(self) -> float:
        """What is left, in the unit of `cost`."""
        if self.limits.timed:
            return self.limits.minutes * 60 - self.seconds
        return self.limits.runs - self.spent

    def covers(self, batch: dict[float, int]) -> bool:
        cost = sum(n * self.cost(x) for x, n in batch.items())
        return cost <= self.left() and self.spent + sum(batch.values()) <= self.limits.runs

    # -- reading

    def read(self) -> Picture | None:
        rows = [o for o in self.runs.rows() if o.complete and o.x != self.apart]
        self.space = choose_space(self.question, rows)
        if len(usable(rows, self.space)) < self.question.min_points:
            return None
        named = self.menu.settings
        self.names = (*self.question.laws, *curves.stand_ins(named[0], named[-1], self.space))
        return Picture(
            self.question, self.names, rows, self.space, self.menu, self.tolerance
        )  # fmt: skip

    def allowed(self) -> np.ndarray:
        """The settings a step may choose: not one where a run failed, nor the one kept aside."""
        out = {self.held, self.apart, *self.failed}
        return np.array([x not in out for x in self.menu.settings])

    @property
    def held(self) -> float | None:
        return None if self.last_done else self.aside

    def last_test(self, picture: Picture) -> dict[float, int]:
        """The last test, or nothing when it is done: the setting kept aside; or, when earlier
        questions had measured that one already, the middle of the widest gap."""
        if self.last_done or (self.aside is not None and self.aside in self.failed):
            return {}
        x = self.aside
        if x is None:
            gaps = self.menu.gaps(list(self.runs.at), self.allowed())
            x = gaps[0][1] if gaps else None if picture.exact else self.menu.settings[-1]
        return {} if x is None else {x: self._enough(picture, x)}

    # -- deciding

    def decide(self, picture: Picture | None) -> Step | End:
        """The next step, or the end (module docstring, 3)."""
        if picture is None:
            return End(OPEN, "too few settings were measured completely to fit anything")
        self.costs = self._costs()
        self.unit = 1 if picture.exact else self.unit
        self.prices, self.missing, self.hangs_on = {}, {}, None
        if self.rounds >= MOST_ROUNDS:
            return End(OPEN, f"stopped after {MOST_ROUNDS} rounds")
        if not picture.standing:
            return self._nothing_stands(picture)
        named, leader = None, picture.leader.name
        if not picture.blocking().any() and (self.passed is None or leader in self.passed):
            self.hangs_on = picture.carried_by_one()
            named = leader if self.hangs_on is None else None
        known = picture.width <= self.tolerance
        self.missing = self._unchecked(picture)
        final = self.last_test(picture)
        both = {**self.missing, **final}
        self.plan_routes(picture)
        if named or known:
            what = f"{named} can be named" if named else f"y is known to {picture.width:.1%}"
            if self.missing and self.covers(both):
                return Step(ACROSS, f"{what}; is that so across the range?", self.missing)
            if final and self.covers(both):
                return Step(LAST, f"{what}; does it hold at the setting kept aside?", final)
            if not both and self.passed is not None:
                return End(FOUND, self._found(picture), named) if named else End(
                    KNOWN, self._known(picture))  # fmt: skip
            if both:
                return End(OPEN, f"{what}, but what is left does not cover checking it across the "
                           "range")  # fmt: skip
        keep = sum(n * self.cost(x) for x, n in both.items())
        for goal, kind in (("name", NAME), ("know", KNOW)):
            route = self.prices.get(goal)
            if route and route.arrives and 0 < route.cost <= self.left() - keep:
                least = self.unit * float(np.min(self.costs))
                batch = route.first(SHARE, least, self.cost)
                if self.covers({**both, **batch}):
                    return Step(kind, self._why(picture, route), batch)
        if self.missing and self.covers(both):
            return Step(ACROSS, "no route to an answer is short enough yet; measure across the "
                        "range, which any answer needs", self.missing)  # fmt: skip
        if final and self.covers(final):
            return Step(LAST, "nothing else would settle it; look at the setting kept aside", final)
        return End(OPEN, self._open(picture))

    def plan_routes(self, picture: Picture) -> None:
        most = OUTLOOK * (
            self.limits.minutes * 60 if self.limits.timed else max(self.limits.runs, self.unit)
        )
        most = most if math.isfinite(most) else 1e7
        allowed = self.allowed()
        if picture.exact:  # a run made again says nothing new
            allowed = allowed & np.array([x not in picture.measured for x in self.menu.settings])
        if picture.blocking().any():
            self.prices["name"] = picture.route("name", self.unit, most, allowed, self.costs)
        if picture.width > self.tolerance:
            self.prices["know"] = picture.route("know", self.unit, most, allowed, self.costs)

    def _enough(self, picture: Picture, x: float) -> int:
        """Runs that the check wants at a setting, in whole units."""
        if picture.exact:
            return 1
        need = picture.needed(CHECK, x)
        return max(self.unit, math.ceil(need / self.unit) * self.unit)

    def _unchecked(self, picture: Picture) -> dict[float, int]:
        """The settings across the range that are not measured well enough yet, and by how much."""
        out = {}
        for x in self.menu.across(STEP):
            if x in self.failed or x in (self.held, self.apart):
                continue
            enough = self._enough(picture, x)
            short = enough - self.runs.count(x)
            if short > SLACK * enough:
                out[x] = math.ceil(short / self.unit) * self.unit
        return out

    def _nothing_stands(self, picture: Picture) -> Step | End:
        """No law or curve fits everything measured. A low draw can do that, so the settings that
        miss most are measured again; and, when a law nearly fits, everything is. One setting that
        alone stands in the way is measured again twice, with twice the runs it has had; if it is
        still odd it is set apart, and said to be, and the question goes on without it. That is
        done for one setting at most."""
        if not picture.eligible:
            return End(NONE, "none of the laws and curves could be fitted at all")
        alone = _alone(picture, list(self.looked)) if self.apart is None else None
        if alone is not None and self.looked.get(alone, 0) >= 2:
            self.apart = alone
            self.log(f"setting {alone:g} apart: it stays odd however often it is measured")
            return self.decide(self.read())
        if alone is not None:
            batch = {alone: 2 * self.runs.count(alone)}
            if self.covers(batch):
                return Step(AGAIN, f"without the setting {alone:g} a law would fit; is it a low "
                            "draw there?", batch)  # fmt: skip
        out = sorted(picture.misses(), key=lambda t: -abs(t[1]))
        far = [x for x, z in out if abs(z) >= STANDS_OUT][:FEW] or [x for x, _ in out[:1]]
        batch = {x: max(self.unit, self.runs.count(x)) for x in far if x not in self.failed}
        if not self.looked and batch and not picture.exact and self.covers(batch):
            return Step(AGAIN, "no law or curve fits everything measured; is it a low draw at the "
                        "settings where the best of them misses most?", batch)  # fmt: skip
        nearly = max((p for p in picture.fits_all.values() if p is not None), default=0.0)
        if nearly >= HOPELESS and not self.repeated and not picture.exact:
            usual = 2 * int(np.median(list(picture.measured.values())))
            half = {x: max(self.unit, min(n, usual)) for x, n in picture.measured.items()}
            if self.covers({x: 2 * n for x, n in half.items()}):  # half of what is left, at most
                self.repeated = True
                return Step(AGAIN, f"no law or curve fits everything measured, though one nearly "
                            f"does (p = {nearly:.2g}); does the misfit come back in as many new "
                            "runs?", half)  # fmt: skip
        self.missing = self._unchecked(picture)
        if self.missing and self.covers(self.missing) and not self.described:
            self.described = True
            return Step(ACROSS, "no law or curve fits; measure across the range, to see how y "
                        "goes and where they miss", self.missing)  # fmt: skip
        if self.apart is not None:  # setting it apart did not help: it is one miss among others
            self.apart = None
            picture = self.read()
        return End(NONE, self._misses(picture))

    # -- in words

    def _why(self, picture: Picture, route: Route) -> str:
        price = self._price(route)
        if route.goal == "name":
            block = [e.name for e, b in zip(picture.standing, picture.blocking(), strict=True) if b]
            return f"{picture.leader.name} leads; ruling out {_list(block)} should take {price}"
        return (
            f"y is known to {picture.width:.1%} over the range; {self.tolerance:.0%} should take "
            f"{price}"
        )

    def _price(self, route: Route | None) -> str:
        if route is None or not route.arrives:
            return "more than can be planned"
        if self.limits.timed:
            return f"about {route.cost / 60:.3g} minutes ({route.runs:,} runs)"
        return f"about {route.runs:,} runs"

    def _but(self, picture: Picture) -> str:
        """The setting set apart, for the end of an answer."""
        if self.apart is None:
            return ""
        told = self.set_apart(picture)
        return (
            f"; the setting {self.apart:g} is left out: over {told['runs']} runs it lies "
            f"{abs(told['off']):.0%} {'above' if told['off'] > 0 else 'below'} what the rest says"
        )

    def set_apart(self, picture: Picture) -> dict:
        """The setting left out: its own mean, and what the leading law says there."""
        o = observe(self.apart, list(self.runs.at[self.apart].values()))
        told, _, _ = predict(picture.leader.fit, [self.apart])
        mean = math.exp(o.log_mean) if self.space == "log" and o.log_mean is not None else o.y
        return {"x": self.apart, "y": mean, "runs": o.n, "law_says": float(told[0]),
                "off": mean / float(told[0]) - 1}  # fmt: skip

    def _found(self, picture: Picture) -> str:
        low, high = picture.band(picture.lead)
        name = picture.leader.name
        kind = "" if name in self.question.laws else (
            " (a stand-in curve, not a law on the question's list: a description, with no reason "
            "behind it)")  # fmt: skip
        return (
            f"{name}{kind} passed every test and no law or curve as simple comes near it; it was "
            f"checked to {self.tolerance:.0%} at {len(self.menu.across(STEP))} settings across the "
            f"range, and in a last test; if it is exactly right it gives y to "
            f"{picture.share(low, high):.1%} anywhere in the range" + self._but(picture)
        )

    def _known(self, picture: Picture) -> str:
        names = [e.name for e in picture.standing]
        many = f"{len(names)} laws and curves still stand" if len(names) > 1 else "one still stands"
        return (
            f"{many} ({_list(names)}) and y is known to {picture.width:.1%} everywhere in the "
            f"range whichever of them is right" + self._but(picture)
        )

    def _open(self, picture: Picture) -> str:
        text = f"y is known to {picture.width:.1%} over the range"
        ways = []
        if picture.width > self.tolerance:
            ways.append(f"{self.tolerance:.0%} would take {self._price(self.prices.get('know'))}")
        if picture.blocking().any():
            ways.append(f"naming a law would take {self._price(self.prices.get('name'))}")
        elif self.hangs_on is not None:
            ways.append(
                f"{picture.leader.name} leads only because of the setting {self.hangs_on:g}"
            )
        return text + "; " + "; ".join(ways) if ways else text

    def _misses(self, picture: Picture) -> str:
        text = "no law on the list and none of the stand-in curves fits everything measured"
        if self.looked:
            text += ", also after measuring again where they missed"
        return text + "; " + how_they_miss(picture)["note"]

    # -- the rounds

    def first_look(self) -> Step:
        """The first settings the fitted ones predict: three beyond them, evenly spread up to the
        setting kept aside, or, when they reach that far already, in the widest gaps."""
        measured = [x for x in self.menu.settings if self.runs.count(x)]
        self.costs = self._costs()  # and the three together to a third of what is left
        allowed = self.allowed() & (self.unit * self.costs <= self.left() / 9)
        top = max(measured)
        beyond = [x for i, x in enumerate(self.menu.settings) if x > top and allowed[i]]
        chosen: list[float] = []
        if len(beyond) >= 3:
            at = {x: self.menu.where[self.menu.index(x)] for x in (top, *beyond)}
            for part in (1 / 3, 2 / 3, 1.0):
                want = at[top] + part * (at[beyond[-1]] - at[top])
                left = [x for x in beyond if x not in chosen]
                chosen.append(min(left, key=lambda x: abs(at[x] - want)))
        else:
            seen = list(measured)
            for _ in range(3):
                gaps = self.menu.gaps(seen, allowed)
                if gaps:
                    chosen.append(gaps[0][1])
                    seen.append(gaps[0][1])
        return Step(FIRST, "what do the fitted settings say of the rest of the range?",
                    {x: self.unit for x in chosen})  # fmt: skip

    def told(self, picture: Picture | None) -> dict:
        """What a plan or a verdict records of the picture."""
        if picture is None:
            return {}
        out = {
            "space": self.space, "ranking": _brief(picture), "tolerance": self.tolerance,
            "exact": picture.exact,
        }  # fmt: skip
        if picture.standing:
            block = picture.blocking()
            out |= {
                "standing": [e.name for e in picture.standing],
                "leader": picture.leader.name,
                "blocking": [e.name for e, b in zip(picture.standing, block, strict=True) if b],
                "width": picture.width,
            }
        return out

    def said(self) -> dict:
        """The prices, as a plan or a verdict records them."""
        routes = {
            goal: {"runs": r.runs, "cost": r.cost, "arrives": r.arrives,
                   "at": {xkey(x): n for x, n in r.whole().items()}}
            for goal, r in getattr(self, "prices", {}).items()
        }  # fmt: skip
        return {
            "prices": routes, "spent": self.spent, "left": self.left(),
            "unchecked": {xkey(x): n for x, n in getattr(self, "missing", {}).items()},
        }  # fmt: skip

    def outcome(self, entry: dict) -> Outcome:
        body = entry["body"]
        return Outcome(
            self.question, self.hash, body["verdict"], body.get("law"), body["note"],
            body["round"], self.spent, entry["hash"], body,
        )  # fmt: skip

    def awaiting(self, pending: Pending) -> Outcome:
        self.log("waiting for measurements")
        return Outcome(
            self.question, self.hash, AWAITING, None, pending.request, self.rounds, self.spent, None
        )

    def finish(self, end: End, picture: Picture | None, **body) -> Outcome:
        """The last verdict: with it, what y is over the range, what it would take to know more,
        and where the laws that stand part company."""
        entry = self.record("verdict", {
            "round": self.rounds, "verdict": end.verdict, "note": end.note, "law": end.law,
            "final": True, "runs": self.spent, "seconds": self.seconds,
            **self.told(picture), **self.said(), **self.statement(picture, end), **body,
        })  # fmt: skip
        self.log(f"{end.verdict}" + (f" ({end.law})" if end.law else "") + f": {end.note}")
        return self.outcome(entry)

    def statement(self, picture: Picture | None, end: End) -> dict:
        if picture is None:
            return {}
        if not picture.standing:
            if not picture.eligible:
                return {}
            y, _, _ = predict(picture.eligible[0].fit, list(self.menu.settings))
            nearest = [[x, float(v)] for x, v in zip(self.menu.settings, y, strict=True)]
            return {"misses": how_they_miss(picture), "nearest": nearest}
        i = picture.lead
        low, high = picture.band(i) if end.law else picture.envelope()
        y = np.exp if self.space == "log" else (lambda v: v)
        return {
            "over_the_range": [
                {"x": x, "y": m, "low": lo, "high": hi, "runs": self.runs.count(x)}
                for x, m, lo, hi in zip(
                    self.menu.settings, y(picture.centre[i]), y(low), y(high), strict=True)
            ],
            "constants": _constants(picture.leader.fit),
            "set_apart": None if self.apart is None else self.set_apart(picture),
            "beyond_the_range": self.beyond(picture.leader.fit),
            "next": self.next_steps(picture),
        }  # fmt: skip

    def next_steps(self, picture: Picture) -> list[dict]:
        """What further testing would be worth, the cheapest first, whether or not it can be paid
        for here."""
        out = []
        block = [e.name for e, b in zip(picture.standing, picture.blocking(), strict=True) if b]
        for goal, what in (
            ("name", f"tell {picture.leader.name} from {_list(block)}"),
            ("know", f"know y to {self.tolerance:.0%} everywhere in the range"),
        ):
            route = self.prices.get(goal)
            if route is not None:
                out.append({
                    "what": what, "arrives": route.arrives, "runs": route.runs, "cost": route.cost,
                    "at": {xkey(x): n for x, n in route.whole().items()} if route.arrives else {},
                })  # fmt: skip
        out.sort(key=lambda s: (not s["arrives"], s["cost"]))
        far = self.part_company(picture)
        return out + ([far] if far else [])

    def part_company(self, picture: Picture) -> dict | None:
        """Where, outside the range, the laws that still stand part company."""
        told = [self.beyond(e.fit) for e in picture.standing]
        told = [t for t in told if t]
        if len(told) < 2:
            return None
        at = [
            {"x": t[0]["x"], "low": min(v["y"] for v in t), "high": max(v["y"] for v in t)}
            for t in zip(*told, strict=True)
        ]
        return {"what": "outside the range, where the laws that stand part company", "beyond": at}

    def beyond(self, fit) -> list[dict]:
        """What a law says at two and four times the furthest setting, where nothing was measured,
        with its own 95% band; empty when it says nothing finite there."""
        top = self.menu.settings[-1]
        if top <= 0:
            return []
        xs = [2.0 * top, 4.0 * top]
        told = np.array(predict(fit, xs), dtype=float)
        if not np.all(np.isfinite(told)):
            return []
        return [{"x": x, "y": y, "low": low, "high": high}
                for x, y, low, high in zip(xs, *told, strict=True)]  # fmt: skip

    def run(self, resume: dict) -> Outcome:
        self.hash = resume["hash"]
        self.records_file = resume["body"].get("records_file")
        for verdict in self.mine("verdict", final=True):
            for entry in self.mine("observations"):
                self._absorb(entry)
            return self.outcome(verdict)
        # 1. the first settings; of a table, everything that is in it
        table = self.question.kind == "table"
        fresh = {float(x): self.unit for x in self.question.fit_at if not self.runs.count(x)}
        if table:
            low, high = self.menu.settings[0], self.menu.settings[-1]
            there = self.experimenter.counts().items()
            fresh = {x: n for x, n in there if low <= x <= high and not self.runs.count(x)}
            self.menu = Menu.of({*self.menu.settings, *fresh})
        if fresh:
            if not table and self.spent + sum(fresh.values()) > self.limits.runs:
                return self.finish(End(OPEN, "the runs allowed do not cover one measurement of "
                                       "the first settings"), None)  # fmt: skip
            self.log(f"measuring {len(fresh)} settings, {sum(fresh.values())} runs")
            try:
                self.measured("fit", fresh)
            except Pending as pending:
                return self.awaiting(pending)
        if self.runs.at and all(not any(r["y"] is not None for r in mine.values())
                                for mine in self.runs.at.values()):  # fmt: skip
            why = "; ".join(self.why_failed[:3])
            return self.finish(End(OPEN, f"every run failed ({why})"), None)
        picture = self.read()
        step = self.first_look() if fresh and picture is not None and not table else None
        if step is None or not step.batch:
            step = self.decide(picture)
        if isinstance(step, End):
            return self.finish(step, picture)
        while True:
            self.rounds += 1
            step, picture_next, outcome = self.one_round(step, picture)
            if outcome is not None:
                return outcome
            picture = picture_next

    def one_round(self, step: Step, picture: Picture):
        """Plan, predict, measure, judge, and what comes next: (step, picture, outcome or None)."""
        plans = self.mine("plan", round=self.rounds)
        if not plans:
            plans = [self.record("plan", {
                "round": self.rounds, "step": step.kind, "why": step.why,
                "chosen": sorted(step.batch),
                "runs": {xkey(x): n for x, n in sorted(step.batch.items())},
                "fit_labels": [o.x for o in picture.rows], **self.told(picture), **self.said(),
            })]  # fmt: skip
        plan = plans[0]["body"]
        batch = {float(x): int(n) for x, n in plan["runs"].items()}
        self.log(
            f"round {self.rounds}: {plan['step']} ({plan['why']}): "
            + ", ".join(f"{x:g} x {n}" for x, n in batch.items())
        )
        if not self.mine("run_started", round=self.rounds, role="heldout"):
            written = {e["body"]["law"] for e in self.mine("prediction", round=self.rounds)}
            for e in self.worth_testing(picture):
                if e.name not in written:
                    self.record("prediction", {
                        "round": self.rounds, "plan": plans[0]["hash"],
                        **prediction_body(e.fit, sorted(batch), picture.rows, self.space),
                    })  # fmt: skip
        registered = self.mine("prediction", round=self.rounds)
        space = self.space
        before = list(self.fits)
        try:
            run, seen = self.measured("heldout", batch)
        except Pending as pending:
            return step, picture, self.awaiting(pending)
        if plan["step"] == LAST:
            self.last_done = True
        if plan["step"] == AGAIN:
            if len(batch) <= FEW:
                self.looked.update({x: self.looked.get(x, 0) + 1 for x in batch})
        # judge the predictions on the new runs alone
        heldout = [Observation.from_json(r) for r in seen["body"]["rows"]]
        tests = [_short(judge_prediction(self.question, p["body"], heldout, space))
                 for p in registered]  # fmt: skip
        self.passed = {t["law"] for t in tests if t["status"] == "consistent"}
        picture = self.read()
        ahead = self.decide(picture)
        cites = {
            "predictions": [e["hash"] for e in registered], "run_started": run["hash"],
            "heldout_observations": seen["hash"], "fit_observations": before,
            "plan": plans[0]["hash"],
        }  # fmt: skip
        ended = self.mine("verdict", round=self.rounds)
        if isinstance(ahead, End):
            return ahead, picture, self.finish(ahead, picture, tests=tests, cites=cites)
        if not ended:
            self.record("verdict", {
                "round": self.rounds, "verdict": OPEN, "note": f"next: {ahead.why}", "law": None,
                "final": False, "runs": self.spent, "seconds": self.seconds, "tests": tests,
                "cites": cites, **self.told(picture), **self.said(),
            })  # fmt: skip
        return ahead, picture, None

    def worth_testing(self, picture: Picture) -> list:
        """The laws whose predictions are written down: the question's own, every one that stands,
        and the few best when none does."""
        own = set(self.question.laws) | {e.name for e in picture.standing}
        own |= {e.name for e in picture.eligible[:3]}
        return [e for e in picture.eligible if e.name in own]


def go(
    question: Question,
    experimenter,
    ledger: Ledger,
    *,
    runs: float = math.inf,
    minutes: float = math.inf,
    tolerance: float | None = None,
    takes_over: Sequence[str] = (),
    directory: Path | None = None,
    follows: dict | None = None,
    provenance: dict | None = None,
    records_file: str | None = None,
    log: Callable[[str], None] | None = None,
    resume: dict | None = None,
) -> Outcome:
    """See the module docstring. `experimenter.measure(labels, since, runs={x: (first seed, how
    many)})` makes the runs. `takes_over`: the hashes of observations that earlier questions made of
    the same experiment (`earlier_observations`), whose records are under `directory`. `follows`:
    what question this one comes from, and why (`follow_ups`). `resume`: the question entry of an
    earlier call to carry on from, which then says all of this."""
    wrong = problems(question)
    if wrong:
        raise ValueError("lab go: " + "; ".join(wrong))
    if resume is not None:
        given = resume["body"]["going"]
        runs, minutes = (math.inf if given[k] is None else given[k] for k in ("runs", "minutes"))
        tolerance, takes_over = given["tolerance"], given["takes_over"]
    if not (math.isfinite(runs) or math.isfinite(minutes)):
        raise ValueError("lab go needs to know what it may spend: runs, minutes or both")
    tolerance = tolerance if tolerance is not None else question.tolerance or TOLERANCE
    limits = Limits(float(runs), float(minutes))
    going = _Going(question, experimenter, ledger, limits, tolerance, log or (lambda _: None))
    going.take_over(takes_over, directory)
    if resume is None:
        resume = ledger.append("question", {
            "id": question.id, "title": question.heading(), "spec": question.to_dict(),
            "going": {
                "runs": runs, "minutes": minutes, "tolerance": tolerance,
                "menu": list(going.menu.settings), "aside": going.aside,
                "across": list(going.menu.across(STEP)), "takes_over": list(takes_over),
                "carried": {xkey(x): n for x, n in going.carried.items()},
            },
            "provenance": provenance or {}, "records_file": records_file,
            "questions_asked_before": len(ledger.questions()),
            **({"follows": follows} if follows else {}),
        })  # fmt: skip
    with np.errstate(all="ignore"):  # a curve may overflow far out: it is then left out, or cut off
        return going.run(resume)


def problems(question: Question) -> list[str]:
    """Why a question cannot go on by itself; empty when it can."""
    out = []
    if question.data != "values" or question.robust or question.summary != "mean":
        out.append("it reads plain means of values: no counts, successes, medians or robust = true")
    if question.groups:
        out.append("one group at a time: take `groups` out, or ask each group's own question")
    return out


# ---- the questions an answer raises --------------------------------------------------------------


@dataclass(frozen=True)
class FollowUp:
    """A question that an answer raises: `kind` is the command that asks it, "go" or "relate"."""

    kind: str
    question: Question
    why: str
    targets: tuple[float, ...] = ()


def follow_ups(question: Question, outcome: Outcome, left: float) -> list[FollowUp]:
    """What to ask next when no law fits, with `left` runs still to spend.

    When the misses go with x modulo m, each class of settings is asked on its own. The class was
    suggested by the runs already made, so the new question can only settle on runs still to come,
    which is how `go` settles anything. When the outcome repeats exactly and settings next to each
    other disagree, the question is which setting tells about which other (`lab relate`): it takes
    small whole numbers, one run each, and tests what it finds on larger ones."""
    body = outcome.body
    misses = body.get("misses") or {}
    if outcome.verdict != NONE or not misses:
        return []
    menu = menu_for(question)
    low, high = menu.settings[0], menu.settings[-1]
    if misses["kind"] == "classes" and not (question.range and len(question.range) == 3):
        m, out = misses["modulus"], []
        for r in range(m):
            first = low + (r - low) % m
            named = {0: "even", 1: "odd"}[r] if m == 2 else f"{r}-mod-{m}"
            if high - first < 6 * m:
                continue
            out.append(FollowUp("go", _narrowed(
                question, f"{question.id}.{named}", (first, high, float(m)),
                f"{question.heading()} ({named.replace('-', ' ')} settings)",
            ), f"the misses go with x modulo {m}"))  # fmt: skip
        return out
    if body.get("exact") and misses["kind"] == "jumpy" and whole(menu.settings) and low >= 1:
        fit = [low + i for i in range(int(min(46, left // 3, (high - low) // 2)))]
        pool = [fit[-1] + 1 + i for i in range(int(min(82, left // 2, high - fit[-1])))]
        if len(fit) < 12 or len(pool) < 8:
            return []
        targets = tuple(x for x in menu.settings if x > pool[-1])[-4:]
        asked = replace(
            question, id=f"{question.id}.relations", fit_at=tuple(fit), heldout_pool=tuple(pool),
            confirm_at=(), range=None, repeats=1, max_runs=left,
        )  # fmt: skip
        why = "it repeats exactly, and settings next to each other disagree"
        return [FollowUp("relate", asked, why, targets)]
    return []


def _narrowed(question: Question, name: str, span: tuple, title: str) -> Question:
    """The question asked of the settings in `span` only (lowest, highest, step)."""
    spec = {k: v for k, v in question.to_dict().items()
            if k not in ("fit_at", "heldout_pool", "confirm_at")}  # fmt: skip
    return Question.from_dict({**spec, "id": name, "title": title, "range": list(span)})


# ---- what is said of the misses ------------------------------------------------------------------


def how_they_miss(picture: Picture) -> dict:
    """The pattern in which the best law or curve misses, which says what to look at next: one
    setting on its own, neighbours that miss together, or neighbours that disagree."""
    best = picture.eligible[0].name
    misses = picture.misses()
    z = np.array([v for _, v in misses])
    worst = [x for x, v in sorted(misses, key=lambda t: -abs(t[1])) if abs(v) >= STANDS_OUT][:4]
    out = {"best": best, "points": [[x, v] for x, v in misses], "worst": sorted(worst)}
    alike = float(np.sum(z[1:] * z[:-1]) / np.sum(z**2)) if len(z) > 2 and np.any(z) else 0.0
    out["neighbours"] = alike
    alone, split = _alone(picture), _classes(misses)
    if split is not None:
        m, p = split
        out |= {"kind": "classes", "modulus": m, "p": p}
        which = "whether x is odd or even" if m == 2 else f"what is left when x is divided by {m}"
        out["note"] = (
            f"{best} comes nearest, and its misses go with {which} (p = {p:.2g}): each of those "
            "classes of settings needs a law of its own"
        )
    elif alone is not None:
        out["kind"] = "one setting"
        out["note"] = (
            f"without the setting {alone:g} a law would fit: that setting is special, or something "
            "went wrong there"
        )
    elif alike > 0.25:
        out["kind"] = "smooth"
        out["note"] = (
            f"{best} comes nearest, and settings next to each other miss on the same side: y bends "
            "in a way that no curve here does"
        )
    else:
        out["kind"] = "jumpy"
        out["note"] = (
            f"{best} comes nearest, and settings next to each other miss on opposite sides: y "
            "depends on more than how large x is (`lab relate` looks for ties between settings)"
        )
    return out


def _classes(misses: Sequence[tuple[float, float]], shuffles: int = 4000) -> tuple | None:
    """(m, p) when the misses at whole-number settings go with x modulo m, for the m from 2 to 6
    where that shows best: how much of their spread lies between the classes, against the same
    misses dealt out to the settings at random, with the level shared out over the m tried. Each of
    two classes at least has to have three settings."""
    if len(misses) < 8 or not whole([x for x, _ in misses]):
        return None
    x = np.array([int(v) for v, _ in misses])
    z = np.array([v for _, v in misses])
    # far misses are ranked, so that one setting cannot make a class
    z = stats.rankdata(z) - (len(z) + 1) / 2
    dealt = np.random.default_rng([len(z), 7]).permuted(np.tile(z, (shuffles, 1)), axis=1)
    found = []
    for m in range(2, 7):
        members = [np.flatnonzero(x % m == r) for r in range(m)]
        members = [i for i in members if len(i)]
        if sum(len(i) >= 3 for i in members) < 2:
            continue
        between = sum(float(np.sum(z[i])) ** 2 / len(i) for i in members)
        by_luck = sum(np.sum(dealt[:, i], axis=1) ** 2 / len(i) for i in members)
        p = (1 + int(np.sum(by_luck >= between * (1 - 1e-12)))) / (shuffles + 1)
        found.append((min(1.0, 5 * p), m))
    best = min(found, default=None)
    return (best[1], best[0]) if best and best[0] < 0.01 else None


def _alone(picture: Picture, looked: Sequence[float] = ()) -> float | None:
    """The one setting without which some law fits everything else, if there is one. Each setting
    is left out in turn, since the odd one can pull the fit to itself and make the others miss.
    One that was measured again before (`looked`) comes first; then the one without which the best
    fit is best."""
    if picture.exact or len(picture.rows) < 7:
        return None
    names = list(dict.fromkeys((*picture.question.laws, *(e.name for e in picture.eligible[:4]))))
    found = []
    for o in picture.rows:
        rest = [row for row in picture.rows if row is not o]
        runs = runs_of(rest, picture.space)
        ranked = rank(fit_laws(picture.question, names, rest, picture.space)).entries
        best = min((e for e in ranked if e.eligible), key=lambda e: e.bic, default=None)
        test = None if best is None else lack_of_fit(best.fit, runs)
        if test is not None and test.p >= 0.05:
            found.append((o.x not in looked, -test.p, o.x))
    return min(found)[2] if found else None


# ---- small things --------------------------------------------------------------------------------


def _list(names: Sequence[str], most: int = 4) -> str:
    names = list(names)
    if len(names) > most:
        return ", ".join(names[:most]) + f" and {len(names) - most} more"
    return " and ".join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else "".join(names)


def _brief(picture: Picture) -> list[dict]:
    """Every law fitted, for the record: how far behind in BIC, and how it fits everything."""
    low = min(picture.bics.values(), default=0.0)
    return [
        {"law": e.name, "behind": picture.bics[e.name] - low, "constants": e.n_constants,
         "fits_all": picture.fits_all.get(e.name)}
        for e in picture.eligible
    ]  # fmt: skip


def _constants(fit) -> dict:
    return {
        "law": fit.name, "formula": fit.formula,
        "params": dict(zip(fit.param_names, fit.params, strict=True)),
        "stderr": dict(zip(fit.param_names, fit.stderr, strict=True)),
    }  # fmt: skip


def _short(test: dict) -> dict:
    """A held-out test without its points, which the predictions and the observations hold."""
    return {k: v for k, v in test.items() if k != "points"}
