"""A question that goes on by itself: read what there is, decide which data are worth making, make
them, read again.

    go(question, experimenter, ledger, runs=2000)

`lab ask` answers a question with the settings a person chose, and stops when they are used up. Two
questions in three then end without an answer (docs/going-on.md), often with the next measurement
already known. Here a person gives the experiment, a range of settings and what may be spent, and
the loop makes the choices:

1. **Start.** Measure `fit_at`, or take over the runs that earlier questions made of the same
   experiment. The furthest setting of the range (or `confirm_at`) is kept aside.
2. **Read.** Fit the question's laws and the curves that stand in for a law nobody listed; see
   which stand, and how well y is known over the range whichever of them is right
   (`research_loop.picture`).
3. **Decide.** There are two ways to settle a question, and each has a price in three parts:

       a route      the runs that rule out every rival of the leading law, so that it can be named;
                    or those that narrow what is said of y to the tolerance, whichever law is right
       a check      settings across the whole range, no further apart than a factor of 1.5 or so,
                    each measured until its own standard error is half the tolerance
       a last test  the setting kept aside, measured once the rest is done

   The loop takes the first way that what is left will pay for in full: a name; else y to the
   tolerance; else y to 1.5, 2, 3, 5 or more times the tolerance. It does half of a route, then
   looks again; then the check; then the last test. When it can pay for none of them it first
   measures where it knows least (one disturbed run can make every price look hopeless), and if
   that does not help it stops, and says what they would cost. Where y is about zero a share of it
   means nothing: there it spreads its runs evenly, for the best bound they can give.
4. **Write down** what the laws predict at the chosen settings, **measure**, **judge** the
   predictions, and go back to 2 with everything measured so far.

What makes the answer worth having:

- **Every step is a prediction first.** The plan, its reason and the predictions are in the ledger
  before the runs that test them, and a run is only ever used for that once: every run has a seed
  number that no other run has had.
- **Nothing is claimed without a passed last test.** A named law must have predicted the setting
  kept aside; and when y is only said to be known, one of the laws that say so must have. When the
  test fails, what the furthest setting showed is believed: the laws are fitted again with it, and
  a new setting beside it is kept for the next last test. After three failures the loop stops.
- **A name has to be earned.** The leading law must fit everything measured, be `decisive_bic`
  points ahead of every law or curve that is as simple, and keep its lead with any one setting left
  out.
- **It tries to break its own answer first.** Where the runs made at a setting speak against the
  law, and leave room for y to lie further from it than the tolerance, as many are made again.
- **When nothing fits, that has to be seen twice.** A low draw can make a true law miss, so the
  settings that miss most are measured again first. One setting on its own that stays odd, by more
  than the tolerance and with the settings on either side of it in order, is set apart and said to
  be; never the first or the last of the range, and never one that was a last test.
- **A last test counts until it is contradicted.** When a law's later predictions fail, it has to
  pass another.
- **The experiment has to stay the same.** The settings of a step are measured in mixed order, and
  the check goes back to two of the first settings. When what a setting gives goes with when it was
  measured, nothing is claimed.
- **That it repeats exactly has to be seen across the range.** What always gives the same at small
  settings may not at large ones, so no setting is further than a step of the check from one that
  was measured twice; and since such an outcome can do anything between two settings, the lowest
  few are measured one after another, and some others that chance picks.
- **Deciding changes nothing** but the plan: what a step rests on (the setting set apart, the one
  kept aside, how well y is wanted) is written in it.

"found": a law is named. "known": no law is named, and y is known to within `tolerance` everywhere
in the range: whichever law still standing is right; or because one law, though it does not fit
exactly, is shown to be that close at every setting measured. "inconclusive": neither, with how well
y is known and what more would take. "none fits": nothing on the list and none of the stand-ins
describes y, and how they miss (`research_loop.misses`).

Everything is in the ledger, one plan and one verdict a round, so a question that was stopped
carries on when it is asked again, and a person can be the one who measures: the loop then says
what it needs next and waits. The rounds are kept in the same form as `lab ask` keeps its own, and
`lab verify` checks them in the same way.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from research_loop import answer, curves
from research_loop.analysis import (
    choose_space,
    closeness,
    judge_prediction,
    prediction_body,
    runs_of,
    usable,
)
from research_loop.experiment import Observation, Pending
from research_loop.ledger import Ledger, LedgerError
from research_loop.menu import Menu, half_way, menu_for, right_beside
from research_loop.misses import how_they_miss, odd_one
from research_loop.picture import FLOOR, SCAN, Picture
from research_loop.question import Question, tidy, xkey
from research_loop.scatter import judge as judge_with
from research_loop.taken import Taken, earlier_observations, runs_in

TOLERANCE = 0.10  # how well y is to be known, as a share of it, when the question does not say
# times the tolerance: the aim when it costs too much
LEVELS = (1, 1.5, 2, 3, 5, 7.5, 10, 15, 20)
ROUGHEST = 2.0  # and no rougher than this: a factor of three
STEP = 1.5  # the check's settings are no further apart than this factor
SHARE = 0.5  # how much of a route is done before planning again
OUTLOOK = 20  # a route longer than this many times what may be spent gets no price
MOST_ROUNDS = 60
TRIES = 10  # rounds on the way to one goal, after which it is taken to be further than it looks
GROWTH = 4  # the most by which one step may multiply the runs at a setting
CLOSER = 3  # looks between the settings where laws miss, when nothing fits
SLACK = 0.2  # no going back for less than this share of what a setting needs
STEEP = 0.25  # of all that y does over the range: no more than this between two neighbours
CLOSE_BY = 0.125  # of a check's step: neighbours nearer than this are not divided further
MORE = 24  # settings between those of the check at which an exact outcome is measured
PLAIN = 3  # times that it measures where it knows least, before it gives up
DOUBT = 0.1  # the chance of too large a miss at a setting at which it is measured once more,
AT_ODDS = 1.5  # when its mean lies so many standard errors off the law
DOUBTS = 2  # and how often the loop does that before it gives an answer
ALONE = 1 / 3  # an odd setting's neighbours miss with it when they do by this share of its miss
STRETCH = 1.5  # a better answer is tried for when it costs at most this many times what is left
HOPELESS = 0.001  # below this nobody needs to see a misfit twice
FEW = 3  # settings measured again at once, when they are the ones that miss
STANDS_OUT = 2.5  # standard errors from the best law at which a setting is measured again
LASTS = 3  # last tests that may fail before the loop gives up

FOUND, KNOWN, OPEN, NONE, AWAITING = "found", "known", "inconclusive", "none fits", "awaiting"
FIRST, EVERY, AGAIN, REPEAT, BESIDE, ROW, NEARER, LATER, NAME, KNOW, ACROSS, LAST, BREAK = (
    "first look", "measure every setting", "look again", "everything again", "look beside it",
    "a row of settings", "look closer", "the same again, later", "tell the laws apart",
    "pin y down", "check the range", "last test", "try to break it",
)  # fmt: skip
FILL, KIND = "measure where least is known", "more of the same kind"


class Changed(LedgerError):
    """The experiment is not the one that the runs so far came from."""


CHANGED = (
    "the experiment's files were changed while the loop was at work. Ask again: it then makes one "
    "run anew at every setting, and goes on if they come out the same"
)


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
    """A round to come: what for, why, and how many runs at each setting. `about`: the setting it
    is there to look into; `law`: the law it is there to test, when none stands. `level`: how well
    y is wanted."""

    kind: str
    why: str
    batch: dict[float, int]
    about: float | None = None
    level: float | None = None
    law: str | None = None


@dataclass
class End:
    verdict: str
    note: str
    law: str | None = None


@dataclass
class Bill:
    """What it takes to settle a question one way (module docstring, 3): runs at each setting."""

    goal: str
    level: float
    arrives: bool  # whether there is a route at all, of a length worth planning
    route: dict[float, int] = field(default_factory=dict)  # all of it
    begin: dict[float, int] = field(default_factory=dict)  # the part to do first
    check: dict[float, int] = field(default_factory=dict)  # what the check lacks after the route
    last: dict[float, int] = field(default_factory=dict)

    def whole(self) -> dict[float, int]:
        out: dict[float, int] = {}
        for part in (self.route, self.check, self.last):
            for x, n in part.items():
                out[x] = out.get(x, 0) + n
        return dict(sorted(out.items()))

    @property
    def runs(self) -> int:
        return sum(self.whole().values())


@dataclass
class Decision:
    """What comes next, and the reading it rests on."""

    ahead: Step | End
    picture: Picture | None
    apart: float | None = None  # the setting left out of that reading
    aside: tuple[float, ...] = ()  # what the last test will measure
    bills: list[Bill] = field(default_factory=list)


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


class Going:
    """One question on its way: the ledger's entries, the runs, and the decisions."""

    def __init__(
        self, question: Question, experimenter, ledger: Ledger, limits: Limits, tolerance: float,
        log: Callable[[str], None] = lambda message: None,
        fingerprint: Callable[[], str | None] = lambda: None,
    ) -> None:  # fmt: skip
        self.question, self.experimenter, self.ledger = question, experimenter, ledger
        self.limits, self.tolerance, self.log = limits, tolerance, log
        self.fingerprint = fingerprint
        self.files: str | None = None  # the hash of the experiment's files that made the runs
        self.rows = question.kind in ("table", "manual")  # its runs are rows of a file
        self.menu = menu_for(question)
        self.there: dict[float, int] = {}  # rows a table had when it was asked about
        self.closed = question.kind == "table" and question.range is None  # and can get no more
        self.taken = Taken(own_numbers=self.rows)
        self.carried: dict[float, int] = {}  # runs taken over, at each setting
        self.spent, self.seconds = 0, 0.0
        self.took: dict[float, list[float]] = {}  # the middle run's seconds, each measurement
        self.fits: list[str] = []  # hashes of the observations that are fitted
        self.aside: tuple[float, ...] = ()
        self.lasts: list[dict] = []  # the last tests made: where, and which laws passed
        self.rejected: dict[str, list[int]] = {}  # rounds in which a law's predictions failed
        self.rounds = 0
        self.looked: dict[float, int] = {}  # how often a setting was looked into on its own
        self.apart: float | None = None  # the one setting left out because it stays odd
        self.repeated = self.described = self.rowed = self.waited = self.kinds = False
        self.sides: list[float] = []  # settings that were looked right beside
        self.closer = 0  # looks taken between the settings where laws miss
        self.doubted = 0  # times that an answer was tried where it seemed weakest
        self.filled = 0  # and that it measured where least was known
        self.tries: dict[tuple[str, float], int] = {}  # rounds on the way to each goal
        self.left_behind: list[list] = []  # earlier runs that could not be taken over: whose, why
        self.own_errors = False  # whether the experiment gives errors with its values
        self.before = Taken()  # every run taken over, from outside the range as well
        self.dead_before: list[float] = []  # settings that never gave a number, in those
        self.reasons: list[str] = []  # what failed runs said
        self.hash = self.records_file = self.salt = ""
        self.raised_by: str | None = None  # the law that seemed to fit, for a follow-up on that
        self._how: tuple[Picture, dict] | None = None  # how the laws miss, worked out once

    # ---- the settings and the runs ---------------------------------------------------------------

    def begin(self, given: dict, directory: Path | None) -> None:
        """What is there before the question's own first run: a table's rows, the runs that earlier
        questions made, and the setting to keep aside. `given`: the entry's `going`."""
        if self.question.kind == "table":
            low, high = (self.question.range or (-math.inf, math.inf))[:2]
            self.there = {tidy(x): n for x, n in (given.get("rows_there") or [])} or {
                x: n for x, n in self.experimenter.counts().items() if low <= x <= high
            }
            more = () if self.closed else self.menu.settings
            self.menu = Menu.of(
                {*more, *self.there}, self.closed or self.menu.complete, self.question.step
            )
        self.taken.highest = int(given.get("seeds_after") or 0)
        # rows of a file that were corrected, or taken out, since an earlier question read them
        now = {(float(x), int(seed)): y for x, seed, y in given.get("corrected") or []}
        gone = {(float(x), int(seed)) for x, seed in given.get("gone") or []}
        for digest in given["takes_over"]:
            entry = self.ledger.get(digest)
            times = entry["body"].get("seconds")
            for x, told in times.items() if isinstance(times, dict) else ():
                self.took.setdefault(float(x), []).append(told[2])  # what a run takes there
            for x, seed, y in runs_in(self.ledger, entry, directory):
                if (x, seed) in gone:
                    continue
                y = now.get((x, seed), y)
                self.before.add(x, seed, y)
                if y is None and not self.rows:  # what failed then may work now: `probes`
                    self.taken.highest = max(self.taken.highest, seed)
                elif self.menu.low <= x <= self.menu.high and self.question.snap(x) == x:
                    self.taken.add(x, seed, y, digest)
            self.fits.append(digest)
        self.carried = {x: len(mine) for x, mine in self.taken.at.items() if mine}
        self.left_behind = given.get("left_behind") or []
        asked = {self.ledger.get(digest)["body"].get("question") for digest in given["takes_over"]}
        for e in self.ledger.of("verdict"):  # a setting found odd before need not be found again
            x = e["body"].get("apart") if e["body"].get("final") else None
            if x is not None and e["body"].get("question") in asked and self.taken.count(x):
                self.looked[float(x)] = 2
        self.dead_before = [x for x in self.before.at if self.before.dead(x) and x in self.menu]
        again = given.get("made_again") or {}
        self.spent += int(again.get("runs") or 0)
        self.seconds += float(again.get("seconds") or 0.0)
        wanted = self.question.confirm_at or (self.menu.high,)
        self.aside = tuple(x for x in wanted if not self.taken.count(x))
        self.widen()
        self.shorten()

    def widen(self) -> None:
        """Settings measured but not on the menu (beside another) join it."""
        more = {x for x in self.taken.at if x not in self.menu}
        if more:
            self.menu = Menu.of(
                {*self.menu.settings, *more}, self.menu.complete, self.question.step
            )

    def shorten(self) -> None:
        """Leave out an end of the range where every run fails. Nothing is said of what lies
        beyond. At the upper end the setting half-way to the first that failed is kept for the
        last test. (Where only some fail, one setting is lost and not what lies beyond it.)"""
        good = self.taken.settings()
        lost = [x for x in self.taken.at if self.taken.dead(x)]
        if not good or not lost:
            return
        low = good[0] if min(lost) < good[0] else self.menu.low
        high = self.menu.high
        if max(lost) > good[-1]:
            fails = min(x for x in lost if x > good[-1])
            free = np.array([x not in self.taken.at for x in self.menu.settings])
            high = self.menu.between(good[-1], fails, free) or good[-1]
        kept = [x for x in self.menu.settings if low <= x <= high]
        if len(kept) == len(self.menu.settings):
            return
        self.menu = Menu.of(kept, self.menu.complete, self.question.step)
        self.aside = tuple(x for x in self.aside if x in self.menu)
        if not self.aside and not self.taken.count(high):
            self.aside = (high,)
        self.log(f"nothing can be measured at {answer.settings(lost)}: the range is now "
                 f"{low:.12g} to {high:.12g}")  # fmt: skip

    def absorb(self, entry: dict) -> None:
        """Take in the runs of an observations entry of this question."""
        body = entry["body"]
        for x, seed, y in runs_in(self.ledger, entry, None):
            self.taken.add(x, seed, y, entry["hash"])
        self.spent += body["runs"]
        for x, (seconds, _, middle) in (body.get("seconds") or {}).items():
            self.seconds += seconds
            self.took.setdefault(float(x), []).append(middle)
        self.reasons += [r for r in body.get("reasons") or [] if r not in self.reasons]
        self.own_errors |= bool(body.get("own_errors"))
        self.fits.append(entry["hash"])
        self.widen()
        self.shorten()

    # ---- the ledger ------------------------------------------------------------------------------

    def mine(self, kind: str, **match) -> list[dict]:
        return [
            e for e in self.ledger.of(kind)
            if e["body"].get("question") == self.hash
            and all(e["body"].get(k) == v for k, v in match.items())
        ]  # fmt: skip

    def record(self, kind: str, body: dict) -> dict:
        return self.ledger.append(kind, {"question": self.hash, **body})

    def measured(self, role: str, batch: dict[float, int], part: int = 1) -> tuple[dict, dict]:
        """The run and observations entries of this round, made if they are not there. The seeds
        are written down before the runs, so that a stopped round goes on with the same ones."""
        match = {"round": self.rounds, "role": role, "part": part}
        found = self.mine("run_started", **match)
        files = self.fingerprint()
        if self.files and files != self.files:
            raise Changed(CHANGED)
        run = found[0] if found else self.ledger.append("run_started", lambda: {
            "question": self.hash, **match, "labels": sorted(batch),
            "runs": {xkey(x): v for x, v in self.numbers(batch, files).items()},
            "records_file": self.records_file, "records_offset": self.experimenter.offset(),
            "experiment_sha256": files,
        })  # fmt: skip
        seen = self.mine("observations", run=run["hash"])
        if not seen:
            body = run["body"]
            asked = {float(x): tuple(v) for x, v in body["runs"].items()}
            # a person or a table takes its time where nobody can see it
            most = math.inf if self.rows else max(self.left_seconds(), 0.0)
            watched = {} if files is None else {"check": lambda: self.unchanged(files)}
            if hasattr(self.experimenter, "known"):
                self.experimenter.known = self.asked_for(files) | set(asked)
            elif sum(n for _, n in asked.values()) > self.left_runs():
                watched["most"] = max(self.left_runs(), 0)  # it was planned when more was allowed
            got = self.experimenter.measure(
                body["labels"], body["records_offset"], runs=asked, stop_after=most, **watched
            )
            self.unchanged(files)
            free = sum(seed <= self.there.get(x, 0) for x, seed, _ in got.taken)
            took = {
                xkey(x): [math.fsum(s), len(s), float(np.median(s))]
                for x, s in got.seconds.items() if s
            }  # fmt: skip
            seen = [self.record("observations", {
                **match, "run": run["hash"],
                "rows": [{**o.to_json(), "values": None} for o in got.observations],
                "taken": [list(t) for t in got.taken], "records": got.records,
                "runs": len(got.taken) - free, "notes": got.notes, "reasons": got.reasons,
                "seconds": took, **({"own_errors": True} if got.own_errors else {}),
            })]  # fmt: skip
        return run, seen[0]

    def numbers(self, batch: dict[float, int], files: str | None) -> dict:
        """The seeds for some runs: numbers that no run of this experiment has had, nor been
        promised by another command at work on it."""
        if not self.rows:
            for e in earlier_observations(self.ledger, self.question, files, "run_started"):
                for first, n in (e["body"].get("runs") or {}).values():
                    self.taken.highest = max(self.taken.highest, first + n - 1)
        return self.taken.next_seeds(batch)

    def asked_for(self, files: str | None) -> frozenset[float]:
        """Every setting at which somebody who measures by hand may have been asked for a run: by
        this question, or by another about the same experiment."""
        others = earlier_observations(self.ledger, self.question, files, "run_started")
        theirs = {float(x) for e in others for x in e["body"].get("labels") or []}
        return frozenset({*self.menu.settings, *self.taken.at, *self.before.at, *theirs})

    def unchanged(self, files: str | None) -> None:
        """Refuses the run just made, and all that would follow, when the experiment's files are
        not those that the measurement began with."""
        if self.fingerprint() != files:
            raise Changed(CHANGED)

    def replay(self) -> dict | None:
        """Take up what the ledger has of this question, entry by entry, without deciding anything
        again. Gives the plan of a round that is not finished, if there is one."""
        plan = seen = None
        for e in self.ledger.entries:
            kind, body = e["kind"], e["body"]
            if body.get("question") != self.hash:
                continue
            if kind == "run_resumed" and body.get("going"):
                given = body["going"]
                self.limits = limits_of(given)
                self.tolerance = given["tolerance"]
                self.files = given.get("files") or self.files
                again = given.get("made_again") or {}
                self.spent += int(again.get("runs") or 0)
                self.seconds += float(again.get("seconds") or 0.0)
            elif kind == "observations" and body["role"] == "fit":
                self.absorb(e)
            elif kind == "observations" and body["role"] == "heldout":
                seen = e
            elif kind == "plan":
                plan = e
                self.rounds, self.apart = body["round"], body["apart"]
                self.aside = tuple(body["aside"])
            elif kind == "verdict" and not body.get("final"):
                self.absorb(seen)
                self.close(plan["body"], seen["body"], body["tests"])
                plan = None
        return plan

    # ---- what a run costs, and what is left ------------------------------------------------------

    def cost(self, x: float) -> float:
        """What one run costs at a setting: 1, or its seconds when minutes are what is limited. For
        a setting not measured yet, on a line through its neighbours (log seconds against log x);
        beyond them, on the line through all of them, and never less than further in."""
        if not self.limits.timed:
            return 1.0
        known = {v: float(np.median(s)) for v, s in self.took.items() if s}
        known = {v: max(s, 1e-6) for v, s in known.items()}
        if x in known:
            return known[x]
        if not known:
            return 1e-6
        at = np.array([self.menu.at(v) if v > 0 or not self.menu.logarithmic else -math.inf
                       for v in sorted(known)])  # fmt: skip
        logs = np.log([known[v] for v in sorted(known)])
        here = self.menu.at(x)
        if len(known) > 1 and here > at[-1]:
            slope = max(float(np.polyfit(at, logs, 1)[0]), 0.0)
            return math.exp(min(logs[-1] + slope * (here - at[-1]), 700.0))
        return math.exp(float(np.interp(here, at, logs)))

    def left_runs(self) -> float:
        return self.limits.runs - self.spent

    def left_seconds(self) -> float:
        return self.limits.minutes * 60 - self.seconds

    def price(self, batch: dict[float, int]) -> float:
        return math.fsum(n * self.cost(x) for x, n in batch.items())

    def covers(self, batch: dict[float, int]) -> bool:
        """Whether what is left pays for all of these runs. Rows that a table has already cost
        nothing, and a table without a `range` can get no others."""
        new = {x: max(0, self.taken.made(x) + n - self.there.get(x, 0)) for x, n in batch.items()}
        if self.there:
            batch = {x: min(n, new[x]) for x, n in batch.items() if new[x]}
        if self.closed and batch:
            return False
        if sum(batch.values()) > self.left_runs():
            return False
        return not self.limits.timed or self.price(batch) <= self.left_seconds()

    # ---- reading ---------------------------------------------------------------------------------

    def read(self, apart: float | None) -> Picture | None:
        """Everything measured, read once more without the setting `apart`; None while there is
        too little to fit."""
        rows = self.taken.rows([] if apart is None else [apart])
        if not rows:
            return None
        space = choose_space(self.question, rows)
        if len(usable(rows, space)) < self.question.min_points:
            return None
        names = (*self.question.laws, *curves.stand_ins(self.menu.low, self.menu.high, space))
        return Picture(
            self.question, names, rows, space, self.menu, self.tolerance, self.taken.visits(),
            self.before.repeats(),
        )  # fmt: skip

    def unit(self, picture: Picture) -> int:
        """Runs a setting gets at a time: one, when they repeat exactly; the question's `repeats`
        otherwise, but fewer when little may be spent, and never one (but for a table that has one
        reading a setting, where the scatter about a law has to say how sure they are)."""
        if picture.repeats:
            return 1
        if self.question.kind == "table" and picture.scatter is None and not picture.exact:
            return 1
        return max(2, min(self.question.repeats, self.most_at_once()))

    def most_at_once(self) -> int:
        """A fortieth of all the runs there can be, by the count or by the clock."""
        most = self.limits.runs
        if self.limits.timed and self.took:
            each = float(np.median([np.median(s) for s in self.took.values()]))
            most = min(most, self.limits.minutes * 60 / max(each, 1e-6))
        return int(most // 40) if math.isfinite(most) else 10**9

    def free(self, apart: float | None) -> np.ndarray:
        """The settings of the menu that a step may choose: not the one set apart, nor one where
        runs fail, nor one kept aside."""
        return np.array([
            x != apart and x not in self.aside and not self.taken.lost(x)
            for x in self.menu.settings
        ])  # fmt: skip

    # ---- what it takes to settle -----------------------------------------------------------------

    def enough(self, picture: Picture, x: float, level: float) -> int:
        """Runs that a setting needs for its own standard error to be half of `level`."""
        unit = self.unit(picture)
        return unit if picture.exact else math.ceil(picture.needed(x, level) / unit) * unit

    def short(self, picture: Picture, x: float, need: float, have: int) -> int:
        """How many runs are still to make at a setting, in whole units: none for a small rest."""
        unit = self.unit(picture)
        return math.ceil((need - have) / unit) * unit if need - have > SLACK * need else 0

    def lacks(self, picture: Picture, x: float, level: float, more: int = 0) -> int:
        """The runs that a setting still lacks for a check to `level`, once `more` are made. When
        every visit has an error of its own, enough of them to come back as often as it takes."""
        have = self.taken.count(x) + more
        lack = self.short(picture, x, self.enough(picture, x, level), have)
        if not picture.visit or (x in picture.xs and not more and picture.good_to(x, level)):
            return lack if not picture.visit else 0
        times = picture.visits_needed(level) - len(self.taken.visits().get(float(x), []))
        return max(lack, self.unit(picture) * max(times, 1))

    def check(
        self, picture: Picture, level: float, apart: float | None,
        more: dict[float, int] | None = None,
    ) -> dict[float, int]:  # fmt: skip
        """What the check across the range still lacks once the runs in `more` are made: the
        cheapest settings that cover it, each measured to half of `level`. Which of several as
        cheap is left to chance (drawn once for the question), so that two questions do not both
        miss the same places; but of whole numbers the kind, odd or even, that was measured well
        less often comes first, among the small ones and among the rest. To these come settings
        half-way between neighbours where y goes a long way (`steep`), and for an outcome that
        repeats exactly some others in between (`scattered`), with a second run where one is
        needed (`unproved`)."""
        lack, cost = {}, np.full(len(self.menu.settings), math.inf)
        kind = lambda x: (x < 4 * self.menu.low, x % 2 == 1)  # noqa: E731
        well = {kind(x): 0 for x in self.menu.settings}
        for x in self.menu.settings:
            if x != apart and x not in self.aside and not self.taken.lost(x):
                then = (more or {}).get(x, 0)
                lack[x] = self.lacks(picture, x, level, then)
                well[kind(x)] += self.taken.count(x) + then > 0 and not lack[x]
        for i, x in enumerate(self.menu.settings):
            if x in self.aside:  # the last test measures it
                cost[i] = 0.0
            elif x in lack:
                small, odd = kind(x)
                often = self.question.step == 1.0 and well[small, odd] > well.get(
                    (small, not odd), 0
                )
                dearer = 1 + 0.2 * self.luck(x) + 0.6 * often
                cost[i] = lack[x] * self.cost(x) * dearer + 1e-9
        out = {x: n for x in self.menu.path(cost, STEP) if (n := lack.get(x))}
        for x in self.steep(picture, apart):
            out[x] = max(out.get(x, 0), self.enough(picture, x, level))
        if picture.repeats:
            out |= {x: 1 for x in self.scattered() if x not in self.taken.at and x != apart}
            out = self.twice(out)
        return out

    def steep(self, picture: Picture, apart: float | None) -> list[float]:
        """The settings half-way between two neighbours, both measured, between which y changes by
        more than a quarter of all that it does over the range: what it does on the way there
        nobody has seen, and a law that comes near at both may be far off between them."""
        seen, xs = picture.seen, picture.xs
        if self.question.range is None or len(xs) < 3:
            return []
        se, whole = 2 * picture._errors(picture.eligible[0].fit), float(np.ptp(seen))
        out = []
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            far = abs(float(seen[i + 1] - seen[i])) - math.hypot(se[i], se[i + 1])
            near = self.menu.at(b) - self.menu.at(a) <= CLOSE_BY * self.menu.step(STEP)
            if far <= STEEP * whole or near or (apart is not None and a < apart < b):
                continue
            x = half_way(self.question, a, b)
            if x is not None and x not in self.aside and not self.taken.made(x):
                out.append(x)
        return out

    def come_back(self, picture: Picture, level: float) -> dict[float, int]:
        """Two of the first settings, the lowest and the highest of them, once more: they are
        measured together with the last test. An experiment may change while it goes on, and since
        the first settings are the low ones, that would look like something that x does; or it
        may be in another state in the very round that the answer rests on. A few runs at each,
        and enough for a change of three times `level` to stand out when they were not measured of
        late."""
        if picture.scatter is None or self.question.kind == "table":
            return {}
        first = [x for x in self.taken.first(self.menu.settings) if self.taken.count(x)]
        unit = self.unit(picture)
        return {
            x: unit if self.taken.seen_again(x) else max(
                unit, math.ceil(self.enough(picture, x, level) / 2 / unit) * unit)
            for x in dict.fromkeys([*first[:1], *first[-1:]])
        }  # fmt: skip

    def scattered(self) -> list[float]:
        """Settings besides those of the check for an outcome that repeats exactly, the same ones
        each time and no more than a quarter of what may be spent: half of them the lowest there
        are, one after another, since such an outcome is mostly roughest there; the others drawn
        by chance over the range, evenly on the menu's scale."""
        if self.question.range is None or self.menu.complete:
            return []
        n, low, high = int(min(MORE, self.most_at_once() * 10)), self.menu.low, self.menu.high
        step = self.question.step
        out = [tidy(low + i * step) for i in range(n // 2)] if step else []
        ends = (self.menu.at(low), self.menu.at(high))
        seed = int.from_bytes(hashlib.sha256(f"{self.salt}:scattered".encode()).digest()[:8], "big")
        for at in np.random.default_rng(seed).uniform(*ends, 4 * n):
            x = self.question.snap(self.menu.back(float(at)))
            if self.question.step is None:
                x = tidy(float(f"{x:.4g}"))
            if x not in out:
                out.append(x)
        return [x for x in out[:n] if low <= x <= high and x not in self.aside]

    def unproved(self, among: Iterable[float]) -> list[float]:
        """Those of some settings to measure twice: the highest, and each that is further than a
        step of the check from any setting that gave the same twice."""
        if self.closed:
            return []
        proved = [self.menu.at(x) for x in self.taken.at if len(self.taken.good(x)) > 1]
        out, step = [], self.menu.step(STEP) + 1e-9
        for x in sorted(among, reverse=True):
            if all(abs(self.menu.at(x) - v) > step for v in proved):
                out.append(x)
                proved.append(self.menu.at(x))
        return out

    def twice(self, batch: dict[float, int]) -> dict[float, int]:
        """What to measure of an outcome that repeats exactly, with second runs (`unproved`)."""
        more = self.unproved(batch)
        return {x: n + (x in more) for x, n in batch.items()}

    def luck(self, x: float) -> float:
        told = hashlib.sha256(f"{self.salt}:{x!r}".encode()).digest()
        return int.from_bytes(told[:4], "big") / 2**32

    def passed(self, names: Sequence[str]) -> bool:
        """Whether one of these laws passed the latest last test."""
        return bool(self.lasts and set(self.lasts[-1]["passed"]) & set(names))

    def failed_lasts(self) -> int:
        """How many last tests in a row, up to the latest, were passed by none of the laws that
        stood when they were made."""
        passed = [i for i, t in enumerate(self.lasts) if t["stood_it"]]
        return len(self.lasts) - (passed[-1] + 1 if passed else 0)

    def last(
        self, picture: Picture, level: float, aside: Sequence[float], who: Sequence[str]
    ) -> dict[float, int]:  # fmt: skip
        """The last test, or nothing when one of the laws `who` has passed it (or what it lacks
        when `level` wants more of it than it got)."""
        if self.passed(who):
            at = [x for x in self.lasts[-1]["at"] if not self.taken.lost(x)]
            if picture.exact or self.closed:
                return {}
            return {x: n for x in at if (n := self.short(
                picture, x, self.enough(picture, x, level), self.taken.count(x)))}  # fmt: skip
        if self.closed:  # a table's rows at a setting are read together
            return {x: self.there[x] - self.taken.made(x) for x in aside if x in self.there}
        out = {x: self.enough(picture, x, level) for x in aside}
        if picture.repeats:
            return self.twice(out)
        return {**self.come_back(picture, level), **out} if out else {}

    def next_aside(self, picture: Picture, apart: float | None) -> tuple[float, ...]:
        """The setting that the next last test measures: the one kept aside. When that is used up:
        beside the last failure, on the side of the settings that were measured; or in the middle
        of the widest gap; or, with nothing left to look at, the furthest that was not one yet."""
        if self.aside:
            return self.aside
        free = self.free(apart)
        measured = [x for x in self.taken.settings() if x != apart]
        if self.lasts and not self.passed(picture.names()):
            failed = self.lasts[-1]["at"][-1]
            inside = [x for x in measured if x < failed] or [x for x in measured if x > failed]
            new = np.array([a and x not in measured for x, a in zip(
                self.menu.settings, free, strict=True)])  # fmt: skip
            if inside:
                near = min(inside, key=lambda x: abs(x - failed))
                middle = self.menu.between(near, failed, new) or half_way(
                    self.question, near, failed)  # fmt: skip
                if middle is not None and middle not in measured and self.may(middle):
                    return (middle,)
        gaps = [x for x in self.menu.gaps(measured, free) if self.may(x)]
        if gaps:
            return (gaps[0],)
        again = [x for x, a in zip(self.menu.settings, free, strict=True) if a]
        if picture.exact or self.closed or not again:
            return ()
        used = [x for t in self.lasts for x in t["at"]]
        return (min(again, key=lambda x: (used.count(x), -x)),)

    def may(self, x: float) -> bool:
        """Whether there is anything to be had at a setting: a table without a `range` has only its
        own rows."""
        return not self.closed or self.there.get(x, 0) > self.taken.made(x)

    def covered(self, picture: Picture) -> bool:
        """Whether the settings that were measured reach across the whole range, in steps not much
        longer than those of a check."""
        gap = self.gap(picture, ends=True)
        return gap is None or self.menu.at(gap[1]) - self.menu.at(gap[0]) < 1.3 * (
            self.menu.step(STEP))  # fmt: skip

    def gap(self, picture: Picture, ends: bool = False) -> tuple[float, float] | None:
        """The two neighbours among the measured settings that are furthest apart, with something
        between them that was not measured. A question without a `range` knows no others than its
        own settings, but y goes on between them all the same. `ends`: as if the ends of the range
        had been measured."""
        xs = [x for x in picture.xs if x in self.menu]
        if ends:
            xs = sorted({self.menu.low, *xs, self.menu.high})
        if self.question.range is not None:
            return self.menu.widest(xs)
        return max(zip(xs, xs[1:], strict=False), default=None,
                   key=lambda p: self.menu.at(p[1]) - self.menu.at(p[0]))  # fmt: skip

    def anew(self, bill: Bill, picture: Picture, apart: float | None) -> Bill:
        """A bill as it is for whoever asks again: that question has to pass a last test of its
        own."""
        if self.closed or not bill.arrives:
            return bill
        return replace(
            bill, last=self.last(picture, bill.level, self.next_aside(picture, apart), [])
        )

    def outlook(self) -> float:
        most = self.limits.minutes * 60 if self.limits.timed else max(self.limits.runs, 50)
        return OUTLOOK * most if math.isfinite(most) else 1e6

    def bill(
        self, goal: str, level: float, picture: Picture, apart: float | None, aside: tuple
    ) -> Bill:  # fmt: skip
        """The three parts of settling the question by a name (`goal` is NAME) or by knowing y to
        `level` (KNOW)."""
        out = Bill(goal, level, arrives=True)
        about, free = picture, self.free(apart)
        if goal == NAME and picture.exact and not picture.right(picture.leader.name):
            return Bill(goal, level, arrives=False)  # an exact outcome does not follow this law
        if goal == KNOW and picture.least > level:
            return Bill(goal, level, arrives=False)
        if goal == NAME and not picture.blocking().any():
            hangs = picture.carried_by_one()
            if hangs is not None:  # what would name a law without that setting?
                about = self.read(hangs)
                if about is None or not about.standing or not about.blocking().any():
                    return Bill(goal, level, arrives=False)
                free = free & np.array([x != hangs for x in self.menu.settings])
        if goal == NAME and about.blocking().any() or goal == KNOW and picture.width > level:
            if self.closed:
                return Bill(goal, level, arrives=False)
            if picture.repeats:
                free = free & np.array([not self.taken.count(x) for x in self.menu.settings])
            cost = np.array([self.cost(x) for x in self.menu.settings])
            unit = self.unit(picture)
            route = about.route(
                {NAME: "name", KNOW: "know"}[goal], unit, self.outlook(), free, cost, level
            )
            out.arrives, out.route = route.arrives, route.whole()
            out.begin = route.first(SHARE, unit * float(np.min(cost)), self.cost)
        out.check = self.check(picture, level, apart, out.route)
        who = [picture.leader.name] if goal == NAME else picture.names()
        out.last = self.last(picture, level, aside, who)
        if not (self.passed(who) or out.last or (picture.repeats and self.seen_all())):
            out.arrives = False  # nothing is left to test it on
        return out

    def levels(self) -> list[float]:
        """The tolerance, and what to aim for when that costs too much."""
        rougher = [round(t, 9) for m in LEVELS[1:] if (t := self.tolerance * m) <= ROUGHEST]
        return [self.tolerance, *rougher]

    # ---- deciding --------------------------------------------------------------------------------

    def decide(self, apart: float | None = None, put_back: bool = False) -> Decision:
        """What comes next (module docstring, 3), from the runs so far without the setting `apart`.
        Changes nothing."""
        picture = self.read(apart)
        if picture is None:
            return Decision(End(OPEN, answer.too_little(self)), None, apart)
        if picture.drifts:
            usual = 2 * int(np.median(list(picture.counts.values())))
            later = {x: max(self.unit(picture), min(n, usual)) for x, n in picture.counts.items()}
            if not self.waited and self.covers({x: 2 * n for x, n in later.items()}):
                why = "what a setting gives goes with when it was measured; does that go on?"
                return Decision(Step(LATER, why, later), picture, apart, self.aside)
            return Decision(End(OPEN, answer.drifts(self, picture)), picture, apart)
        if picture.repeats and self.seen_all():  # nothing is left to be surprised by
            once = {x: 1 for x in self.unproved(self.menu.settings)}
            if once and self.covers(once):
                why = "does it repeat at the settings that were measured once?"
                return Decision(Step(EVERY, why, once), picture, apart)
            end = End(KNOWN, answer.every(self, picture))
            if picture.standing and picture.right(picture.leader.name):
                end = End(FOUND, answer.found(self, picture, apart), picture.leader.name)
            return Decision(end, picture, apart)
        if self.rounds >= MOST_ROUNDS:
            return self.stop(picture, apart, f"stopped after {MOST_ROUNDS} rounds; ")
        if not picture.standing:
            if apart is not None:  # leaving it out did not help: it is one miss among others
                return self.decide(None, put_back=True)
            return self.nothing_stands(picture, put_back)
        if self.failed_lasts() >= LASTS:
            return self.stop(picture, apart, f"{answer.failed_lasts(self)}; ")
        aside = self.next_aside(picture, apart)
        if picture.about_zero and not self.closed:
            return self.bound(picture, apart, aside)
        every = self.every(picture, apart)
        if every:
            return Decision(Step(EVERY, "it repeats exactly, so one run a setting tells y at every "
                                 "setting there is", every), picture, apart, aside)  # fmt: skip
        bills = []
        for goal, level in ((NAME, self.tolerance), *((KNOW, t) for t in self.levels())):
            bill = self.bill(goal, level, picture, apart, aside)
            if bill.route and self.tries.get((goal, level), 0) >= TRIES:
                bill.arrives = False  # each round promised to get there, and none did
            bills.append(bill)
            if bill.arrives and self.covers(bill.whole()):
                ahead = self.along(bill, picture, apart, aside, bills)
                if isinstance(ahead, End) and ahead.verdict == OPEN:  # there is a better answer
                    ahead = self.further(bills[:-1], picture) or ahead
                return Decision(ahead, picture, apart, aside, bills)
        if self.closed and (rest := self.last(picture, self.tolerance, aside, [])):
            return Decision(Step(LAST, "what do the rows say that were kept aside?", rest),
                            picture, apart, aside, bills)  # fmt: skip
        least = self.least_known(picture, apart)
        if least:
            why = ("nothing that would settle it is within reach by what the runs show so far; "
                   "more where there are few of them, or none")  # fmt: skip
            return Decision(Step(FILL, why, least), picture, apart, aside, bills)
        return Decision(End(OPEN, answer.unsettled(self, picture, bills, apart)), picture, apart,
                        aside, bills)  # fmt: skip

    def least_known(self, picture: Picture, apart: float | None) -> dict[float, int]:
        """Where to measure when nothing would settle the question by what the runs show: settings
        that got fewer than `repeats` at first are brought up to it, and the widest gap gets one
        in its middle. A setting where a single run went wrong looks hopelessly noisy until there
        are more; the prices then come down, or it can be seen what it was."""
        if self.closed or picture.exact or self.filled >= PLAIN:
            return {}
        many, free = self.question.repeats, self.free(apart)
        few = {x: many - n for x in picture.xs if (n := self.taken.count(x)) < many}
        gaps = self.menu.gaps(picture.xs, free)[:1] if not self.covered(picture) else []
        batch = {**few, **dict.fromkeys(gaps, many)}
        for x in sorted(batch, key=lambda x: (x not in gaps, -batch[x], x), reverse=True):
            if self.covers(batch):
                break
            del batch[x]  # those that have the most already go first
        return batch

    def bound(self, picture: Picture, apart: float | None, aside: tuple) -> Decision:
        """What to do where y is about zero: the same number of runs at every setting of a check,
        for half of what is left; the last test; and then the rest, spread in the same way."""

        def take(step: Step | End) -> Decision:
            return Decision(step, picture, apart, aside)

        why, unit = f"{answer.near_zero(self)}; ", self.unit(picture)
        tested = self.passed(picture.names())
        if not tested and not self.filled:
            batch = self.evenly(picture, apart, 0.5)
            if batch:
                return take(Step(FILL, why + "the same number of runs across the range, for the "
                                 "best bound that they can give", batch))  # fmt: skip
        typical = int(np.median([self.taken.count(x) for x in picture.xs]))
        last = {x: max(unit, typical) for x in aside}
        if last:
            last = {**dict.fromkeys(self.come_back(picture, 1 / FLOOR), unit), **last}
        if not tested and last and self.failed_lasts() < LASTS and self.covers(last):
            told = f"does it hold at {answer.settings(aside)}?"
            return take(Step(LAST, why + told, last, level=1 / FLOOR))
        batch = self.evenly(picture, apart, 1.0)
        if tested and batch and self.filled < PLAIN:
            return take(Step(FILL, why + "what is left, spread evenly", batch))
        if tested:
            told = answer.roughly(self, picture, apart, Bill(KNOW, 1 / FLOOR, True), [])
        else:
            told = answer.unsettled(self, picture, [], apart)
        return take(End(OPEN, told))

    def evenly(self, picture: Picture, apart: float | None, part: float) -> dict[float, int]:
        """The runs that bring the settings of a check to one level, the highest that this part of
        what is left will pay for."""
        cost = np.array([
            self.cost(x) * (1 + 0.2 * self.luck(x) - 0.5 * (self.taken.count(x) > 0))
            if free else math.inf
            for x, free in zip(self.menu.settings, self.free(apart), strict=True)
        ])  # fmt: skip
        have = {x: self.taken.count(x) for x in self.menu.path(cost, STEP) if x not in self.aside}
        unit, out = self.unit(picture), {}
        for level in range(unit, 1_000_000, unit):
            batch = {x: level - n for x, n in have.items() if level - n >= unit}
            if not self.covers({x: math.ceil(n / part) for x, n in batch.items()}):
                break
            out = batch
        return out

    def further(self, better: list[Bill], picture: Picture) -> Step | None:
        """With a rough answer in hand and something left: the next part of the cheapest better
        one that costs not much more than that. Such a price is an estimate, and the rough answer
        is not lost by trying."""
        near = [
            b for b in better if b.arrives and (b.begin or b.check)
            and self.covers({x: math.ceil(n / STRETCH) for x, n in b.whole().items()})
        ]  # fmt: skip
        for bill in sorted(near, key=lambda b: self.price(b.whole())):
            step = self.along(bill, picture, None, (), [])
            if isinstance(step, Step) and self.covers(step.batch):
                return step
        return None

    def every(self, picture: Picture, apart: float | None) -> dict[float, int]:
        """For an outcome that repeats exactly over a range of few settings: one run at each that
        was not measured (but the last test's, while a law stands to be tested), if that can be
        paid for."""
        if not (picture.repeats and self.menu.complete):
            return {}
        rest = {x: 1 for x in self.menu.settings
                if not (x in self.taken.at or x == apart) and self.may(x)}  # fmt: skip
        rest = self.twice(rest)
        if not self.covers(rest):
            return {}
        return {x: n for x, n in rest.items() if not (picture.standing and x in self.aside)}

    def seen_all(self) -> bool:
        return self.menu.complete and all(self.taken.count(x) for x in self.menu.settings)

    def along(self, bill: Bill, picture, apart, aside, bills) -> Step | End:
        """The next part of what a bill lists; the end when there is nothing left on it."""
        if bill.begin:
            why = answer.why_route(self, picture, bill)
            return Step(bill.goal, why, self.steady(picture, bill.begin), level=bill.level)
        if bill.check:
            why = answer.why_check(picture, bill, self.tolerance)
            batch = self.one_visit(picture, bill.check, bill.level)
            return Step(ACROSS, why, self.steady(picture, batch), level=bill.level)
        if bill.last:
            why = answer.why_last(self, picture, bill, aside)
            return Step(LAST, why, bill.last, level=bill.level)
        weak = self.weakest(picture, bill.level)
        if weak:
            return Step(BREAK, answer.why_break(picture, bill, weak), weak, level=bill.level)
        if bill.goal == NAME:
            return End(FOUND, answer.found(self, picture, apart), picture.leader.name)
        if bill.level <= self.tolerance:
            return End(KNOWN, answer.known(self, picture, apart))
        return End(OPEN, answer.roughly(self, picture, apart, bill, bills))

    def weakest(self, picture: Picture, level: float) -> dict[float, int]:
        """What to measure again before an answer is given: the few settings where the runs made
        there speak against the law and leave the most room for a miss of more than `level`, if
        that can be paid for."""
        if self.closed or self.doubted >= DOUBTS:
            return {}
        if picture.exact:  # one run in many that differs would not have been seen yet
            once = {x: 1 for x in picture.xs if self.taken.count(x) == 1}
            return once if once and self.covers({x: 2 for x in once}) else {}
        far = [x for x, p, z in picture.doubtful(level) if p > DOUBT and z > AT_ODDS][:FEW]
        batch = {x: max(self.unit(picture), self.taken.count(x)) for x in far if self.may(x)}
        return batch if batch and self.covers(batch) else {}

    def steady(self, picture: Picture, batch: dict[float, int]) -> dict[float, int]:
        """No more runs at a setting in one step than four times those it has, for few runs say
        little about how many it takes. (A person or a table is asked for all of them at once.)"""
        if picture.exact or self.rows:
            return batch
        unit = self.unit(picture)
        most = {x: max(2 * unit, (GROWTH - 1) * self.taken.count(x)) for x in batch}
        return {x: min(n, math.ceil(most[x] / unit) * unit) for x, n in batch.items()}

    def one_visit(
        self, picture: Picture, batch: dict[float, int], level: float
    ) -> dict[float, int]:  # fmt: skip
        """What one round does of a check when visits differ: an equal part for each visit that
        is still to come."""
        if not picture.visit:
            return batch
        unit, seen = self.unit(picture), self.taken.visits()
        times = {x: picture.visits_needed(level) - len(seen.get(float(x), [])) for x in batch}
        return {x: math.ceil(n / max(times[x], 1) / unit) * unit for x, n in batch.items()}

    def stop(self, picture: Picture, apart: float | None, why: str) -> Decision:
        aside, bills = self.next_aside(picture, apart), []
        if picture.standing:
            bills = [
                self.bill(g, self.tolerance, picture, apart, aside) for g in (NAME, KNOW)
            ]  # fmt: skip
            told = answer.unsettled(self, picture, bills, apart)
        else:
            told = self.how(picture)["note"]
        return Decision(End(OPEN, why + told), picture, apart, aside, bills)

    # ---- when nothing stands ---------------------------------------------------------------------

    def nothing_stands(self, picture: Picture, put_back: bool) -> Decision:
        """No law or curve fits everything measured. A low draw can do that, so look again before
        saying so; then find out how they miss, which is what the next question needs."""

        def next_step(
            kind: str, why: str, batch: dict, about: float | None = None
        ) -> Decision | None:
            batch = {x: int(n) for x, n in batch.items() if n and self.may(x)}
            if not batch or not self.covers(batch):
                return None
            return Decision(Step(kind, why, batch, about), picture, None, self.aside)

        if not picture.eligible:
            return Decision(
                End(NONE, "none of the laws and curves could be fitted at all"), picture
            )
        ahead = next_step(EVERY, "it repeats exactly, and no law fits: one run at every setting "
                          "there is tells y all the same", self.every(picture, None))  # fmt: skip
        if ahead is not None:
            return ahead
        steps = self.looks(picture, put_back)
        for step in steps:
            if isinstance(step, float):  # it stays odd, and what is beside it does not
                return self.decide(step)
            ahead = next_step(*step)
            if ahead is not None:
                return ahead
        close = self.close_enough(picture)
        if close is not None:
            return close
        how = self.how(picture)
        if how["kind"] == "unclear" and len(self.sides) < FEW:
            x, off = how["largest"]
            ahead = next_step(BESIDE, f"do the settings right beside {x:.12g} miss with it?",
                              self.right_beside(picture, x, off)[1], x)  # fmt: skip
            if ahead is not None:
                return ahead
        unsure = how["kind"] == "jumpy" or how["kind"] == "classes" and (
            how["p"] > 0.001 or how["modulus"] > 2)  # fmt: skip
        if unsure and self.question.step == 1.0 and not self.rowed:
            x = how["near"][0] if how.get("near") else how["largest"][0]
            row = self.row(picture, x, how["largest"][1] or self.tolerance)
            ahead = next_step(ROW, f"what is it that makes {x:.12g} miss and not its neighbours? "
                              "Settings one after another show whether it comes back in steps",
                              row, x)  # fmt: skip
            if ahead is not None:
                return ahead
        if how["kind"] == "classes" and how["modulus"] > 2 and not self.kinds:
            m, r = how["modulus"], how["class"]
            low, high = int(self.menu.low), int(self.menu.high)
            others = [float(x) for x in range(low, high + 1) if x % m == r
                      and not self.taken.made(x) and x not in self.aside][:2]  # fmt: skip
            why = (f"settings that leave {r} when divided by {m} seem to miss; do others of them, "
                   "not seen yet?")  # fmt: skip
            off = how["largest"][1] or self.tolerance
            ahead = next_step(KIND, why, self.to_see(picture, others, off))
            if ahead is not None:
                return ahead
        if not self.described:
            for level in self.levels():
                ahead = next_step(ACROSS, "no law or curve fits; measure across the range, to see "
                                  "how y goes and where they miss",
                                  self.check(picture, level, None))  # fmt: skip
                if ahead is not None:
                    ahead.ahead.level = level
                    return ahead
        if self.closer < CLOSER:
            batch = self.between(picture, how)
            if self.covers({x: 3 * n for x, n in batch.items()}):  # a third of the rest, at most
                ahead = next_step(NEARER, f"no law fits; where exactly does {how['best']} miss?",
                                  batch)  # fmt: skip
                if ahead is not None:
                    return ahead
        return Decision(End(NONE, answer.none(self, picture, how)), picture, None, self.aside)

    def between(self, picture: Picture, how: dict) -> dict[float, int]:
        """Settings half-way between those where the best law misses most and their neighbours; or
        between the last setting that a law fits and the first that it does not."""
        xs, pairs = picture.xs, []
        if how["kind"] == "end":
            left, kept = how["left_out"], how["kept"]
            pairs = [(kept[1], left[0]) if left[0] > kept[1] else (left[-1], kept[0])]
        elif how["kind"] == "two parts":
            pairs = [(how["kept"][1], how["beyond"][0])]
        elif how["kind"] not in ("classes", "one setting", "some settings", "jumpy"):
            for x in how["worst"][:FEW]:
                i = xs.index(x)
                pairs += [(xs[j], xs[j + 1]) for j in (i - 1, i) if 0 <= j < len(xs) - 1]
        out = {}
        for a, b in pairs:
            x = half_way(self.question, a, b)
            if x is not None and x not in self.aside and not self.taken.made(x):
                off = how["largest"][1] or self.tolerance
                out |= self.to_see(picture, [x], off)
        return out

    def looks(self, picture: Picture, put_back: bool) -> Iterable:
        """What to measure again before believing that nothing fits, one at a time: (kind, why,
        batch, about); or a setting, as a number, that is to be set apart. That takes a miss of
        more than the tolerance (a law that misses by less is an answer: `close_enough`), seen
        again; neighbours that are measured well enough to show such a miss, and do not; and in a
        range of whole numbers a row of them, to see that it does not come back in steps."""
        odd = None if put_back else odd_one(picture, list(self.looked))
        tested = {x for t in self.lasts for x in t["at"]}
        if odd and odd[0] not in tested and abs(odd[2]) > self.tolerance:
            x, law, off, shared = odd
            n, times = self.taken.count(x), self.looked.get(x, 0)
            if times < 1 and (n < 2 or not picture.exact):
                yield AGAIN, (f"without the setting {x:.12g} {law} fits; is it a low draw "
                              "there?"), {x: 1 if picture.exact else 2 * n}, x  # fmt: skip
            batch = self.to_see(picture, self.either_side(x), off)
            if times < 4 and (batch or (times < 2 and not picture.exact)):
                more = {} if picture.exact or times >= 2 else {x: 2 * n}
                yield BESIDE, (f"the setting {x:.12g} stays odd; are those on either side of it as "
                               f"{law} says?"), {**batch, **more}, x  # fmt: skip
            if not batch and shared < ALONE and (times >= 2 or picture.exact):
                row = {}
                if not self.rowed and self.question.step == 1.0:
                    row = self.row(picture, x, off)
                    yield ROW, (f"only {x:.12g} is odd so far; does that come back in steps? "
                                "Settings one after another would show it"), row, x  # fmt: skip
                if not row:  # (one that cannot be paid for is not taken as seen)
                    yield float(x)
        if picture.exact:
            once = [x for x, _ in sorted(picture.misses(), key=lambda t: -abs(t[1]))
                    if self.taken.count(x) < 2][:FEW]  # fmt: skip
            if not self.looked and once:
                yield AGAIN, ("no law gives it exactly; does it repeat at the settings where the "
                              "best of them misses most?"), {x: 1 for x in once}  # fmt: skip
            return
        far = [x for x, z in sorted(picture.misses(), key=lambda t: -abs(t[1])) if
               abs(z) >= STANDS_OUT][:FEW]  # fmt: skip
        if not self.looked and far:
            yield AGAIN, ("no law or curve fits everything measured; is it a low draw at the "
                          "settings where the best of them misses most?"), {
                x: max(self.unit(picture), self.taken.count(x)) for x in far}  # fmt: skip
        nearly = max((p for p in picture.p.values() if p is not None), default=0.0)
        if nearly >= HOPELESS and not self.repeated:
            usual = 2 * int(np.median(list(picture.counts.values())))
            half = {x: max(self.unit(picture), min(n, usual)) for x, n in picture.counts.items()}
            if self.covers({x: 2 * n for x, n in half.items()}):  # half of what is left, at most
                yield REPEAT, ("no law or curve fits everything measured, though one nearly does "
                               f"(p = {nearly:.2g}); does the misfit come back in as many new "
                               "runs?"), half  # fmt: skip

    def either_side(self, x: float) -> list[float]:
        """The settings on either side of an odd one: half-way to the nearest that was measured, or
        that one itself when there is nothing in between."""
        measured = [v for v in self.taken.settings() if v != x]
        out = []
        for side in ([v for v in measured if v < x][-1:], [v for v in measured if v > x][:1]):
            if side:
                middle = half_way(self.question, x, side[0])
                usable = middle is not None and middle not in self.aside and self.may(middle)
                out.append(middle if usable else side[0])
        return out

    def right_beside(
        self, picture: Picture, x: float, off: float
    ) -> tuple[list[float], dict[float, int]]:  # fmt: skip
        """(the settings right beside one that misses by `off`, once each is measured well enough
        to show whether it misses as well; what they still lack for that)."""
        near = [v for v in right_beside(self.question, x) if v not in self.aside]
        lack = self.to_see(picture, near, off or self.tolerance)
        return ([] if lack else near), lack

    def row(self, picture: Picture, x: float, off: float) -> dict[float, int]:
        """Whole numbers one after another around a setting that misses by `off`, each measured
        well enough to show whether it does as well: twelve on either side, or six when twelve
        would take more than a quarter of what is left."""
        batch: dict[float, int] = {}
        for reach in (12, 6):
            near = [x + i for i in range(-reach, reach + 1) if i]
            near = [v for v in near if self.menu.low <= v <= self.menu.high]
            batch = self.to_see(picture, [v for v in near if v not in self.aside], off)
            if self.covers({v: 4 * n for v, n in batch.items()}):
                break
        return batch

    def to_see(self, picture: Picture, settings: Sequence[float], off: float) -> dict[float, int]:
        """The runs that these settings lack for a miss of `off` (a share of y) to stand out there:
        for a standard error of a third of it."""
        size, out = abs(math.log1p(max(off, -0.9))) if picture.space == "log" else abs(off), {}
        unit = self.unit(picture)
        for x in settings:
            need = 1 if picture.exact else picture.one_run(x) * (3 / max(size, 1e-9)) ** 2
            lack = math.ceil((need - self.taken.count(x)) / unit) * unit
            if lack > 0:
                out[x] = lack
        return out

    def close_enough(self, picture: Picture) -> Decision | None:
        """A law that does not fit, and may be shown to be within the tolerance all the same: at
        every setting measured, by that setting's own runs, and in a last test. Real laws are
        seldom exact, and with runs enough each of them fails."""
        near = None if picture.exact else picture.closest()
        need = near and picture.needed_close(near[0], 0.95 * self.tolerance)
        if not need:
            return None
        law, unit, level = near[0].name, self.unit(picture), self.tolerance
        if sum(law not in t["within"] for t in self.lasts) >= LASTS:
            return None
        check = self.check(picture, level, None)
        for x, n in need.items():
            lacks = math.ceil((n - self.taken.count(x)) / unit) * unit
            check[x] = max(check.get(x, 0), lacks)
        for x, _, most in near[1]:
            if most > level:  # the claim is made of what was measured, not of what was planned
                check[x] = max(check.get(x, 0), math.ceil(self.taken.count(x) / 4 / unit) * unit)
        check = {x: n for x, n in check.items() if n}
        last = {}
        if not (self.lasts and law in self.lasts[-1]["within"]):
            each = math.ceil(max(need.values()) / unit) * unit
            aside = {x: each for x in self.next_aside(picture, None)}
            if not aside:
                return None
            last = {**self.come_back(picture, level), **aside}
        if not self.covers({x: check.get(x, 0) + last.get(x, 0) for x in {**check, **last}}):
            return None
        bills = [Bill(KNOW, level, True, check=check, last=last)]
        if check:
            why = f"no law fits exactly, but {law} comes near; is it within {level:.0%} everywhere?"
            step = Step(ACROSS, why, check, level=level, law=law)
        elif last:
            why = (f"{law} is within {level:.0%} of every setting measured, though it does not fit "
                   "exactly; does it come as close at one that was not?")  # fmt: skip
            step = Step(LAST, why, last, level=level, law=law)
        else:
            step = End(KNOWN, answer.close(self, picture, *near))
        kept = self.next_aside(picture, None) if last else self.aside
        return Decision(step, picture, None, kept, bills)

    def how(self, picture: Picture) -> dict:
        if self._how is None or self._how[0] is not picture:
            near = lambda x, off: self.right_beside(picture, x, off)[0]  # noqa: E731
            self._how = (picture, how_they_miss(picture, near))
        return self._how[1]

    # ---- the rounds ------------------------------------------------------------------------------

    def first_settings(self) -> Outcome | None:
        """Measure what the fits start from. For an experiment that the loop runs itself, two runs
        a setting come first: when they repeat exactly, there is no need of more."""
        have = self.mine("observations", role="fit")
        if self.question.kind == "table":
            fresh = {x: n - self.taken.made(x) for x, n in self.there.items()
                     if x not in self.aside and n > self.taken.made(x)}  # fmt: skip
            return None if have or not fresh else self.first_part(fresh, 1)
        fresh = {float(x): 0 for x in (*self.question.fit_at, *self.probes())
                 if not self.taken.count(x) and x in self.menu
                 and not any(x > d for d in self.probes())}  # fmt: skip
        if not have:
            if not fresh:
                return None
            n = max(2, self.question.repeats) if self.rows else 2
            if (ended := self.first_part({x: n for x in fresh}, 1)) is not None:
                return ended
        else:
            fresh = {float(t[0]): 0 for t in have[0]["body"]["taken"]}
        if self.rows or len(have) > 1:
            return None
        picture = self.read(None)
        if picture is not None and picture.repeats:
            return None
        each = max(2, min(self.question.repeats, self.most_at_once())) - 2
        fresh = [x for x in fresh if not self.taken.lost(x)]
        while each > 0 and fresh:  # as many as a third of what is left pays for
            rest = {x: each for x in fresh}
            if self.covers({x: 3 * n for x, n in rest.items()}):
                return self.first_part(rest, 2)
            each -= 1
        return None

    def probes(self) -> list[float]:
        """The lowest setting above all that gave numbers where an earlier question had no run that
        did: two runs there come first, to see whether that is still so."""
        good = self.taken.settings()
        return [min(d)] if (d := [x for x in self.dead_before if good and x > good[-1]]) else []

    def first_part(self, batch: dict[float, int], part: int) -> Outcome | None:
        if part == 1 and not self.covers(batch):
            each = max(batch.values())
            twice = (
                ""
                if each != 2
                else ", twice each, since one run does not show how much runs scatter"
            )
            return self.finish(Decision(End(OPEN, (
                f"it takes at least {sum(batch.values()):,} runs to begin ({len(batch)} settings"
                f"{twice}), and {answer.budget(self.limits)} may be spent")), None))  # fmt: skip
        self.log(f"measuring the first {len(batch)} settings, {sum(batch.values()):,} "
                 f"{'rows' if self.rows else 'runs'}")  # fmt: skip
        try:
            _, seen = self.measured("fit", batch, part)
        except Pending as pending:
            return self.awaiting(pending)
        self.absorb(seen)
        if not self.taken.settings():
            return self.finish(Decision(End(OPEN, answer.all_failed(self)), None))
        return None

    def first_look(self) -> Decision | None:
        """The first settings the fitted ones predict: three beyond them, evenly spread up to the
        setting kept aside, or, when they reach that far already, in the widest gaps."""
        picture = self.read(None)
        if picture is None or self.closed:
            return None
        measured, free = self.taken.settings(), self.free(None)
        unit = self.unit(picture)
        for i, x in enumerate(self.menu.settings):  # each at most a ninth of what is left
            free[i] = free[i] and self.covers({x: 9 * unit})
        top = max(measured)
        beyond = [x for i, x in enumerate(self.menu.settings) if x > top and free[i]]
        chosen: list[float] = []
        if len(beyond) >= 3:
            at = {x: self.menu.at(x) for x in (top, *beyond)}
            for part in (1 / 3, 2 / 3, 1.0):
                want = at[top] + part * (at[beyond[-1]] - at[top])
                rest = [x for x in beyond if x not in chosen]
                chosen.append(min(rest, key=lambda x: abs(at[x] - want)))
        else:
            for _ in range(3):
                chosen += self.menu.gaps([*measured, *chosen], free)[:1]
        batch = {x: unit for x in chosen}
        batch = self.twice(batch) if picture.repeats else batch
        if not batch or not self.covers(batch):
            return None
        why = "what do the fitted settings say of the rest of the range?"
        return Decision(Step(FIRST, why, batch), picture, None, self.aside)

    def early(self, batch: dict[float, int]) -> int:
        """How many of the rows that a step asks for are in the file already, before anything was
        predicted for them."""
        if not self.rows:
            return 0
        there = self.experimenter.counts()
        return sum(min(n, max(0, there.get(x, 0) - self.taken.made(x))) for x, n in batch.items())

    def run(self, entry: dict) -> Outcome:
        """Carry the question on from where its ledger entries leave it, to the end."""
        self.hash, self.records_file = entry["hash"], entry["body"].get("records_file")
        self.raised_by = (entry["body"].get("follows") or {}).get("law")
        self.files = (entry["body"].get("provenance") or {}).get("experiment_sha256")
        self.salt = self.question.id  # asked again, it goes on along the same settings
        plan = self.replay()
        for final in self.mine("verdict", final=True):
            return self.outcome(final)
        if self.rounds == 0 and plan is None:
            if (ended := self.first_settings()) is not None:
                return ended
        if plan is None:
            fresh = self.mine("observations", role="fit") and self.question.kind != "table"
            ahead = self.first_look() if self.rounds == 0 and fresh else None
            ahead = ahead or self.decide(self.apart)
        else:
            ahead = None
        while True:
            if ahead is not None:
                if isinstance(ahead.ahead, End):
                    return self.finish(ahead)
                plan = self.plan(ahead)
            ahead = self.one_round(plan, ahead)
            if isinstance(ahead, Outcome):
                return ahead

    def plan(self, ahead: Decision) -> dict:
        self.rounds += 1
        self.apart, self.aside = ahead.apart, ahead.aside
        step, picture = ahead.ahead, ahead.picture
        return self.record("plan", {
            "round": self.rounds, "step": step.kind, "why": step.why, "about": step.about,
            "level": step.level, "law": step.law, "chosen": sorted(step.batch),
            "runs": {xkey(x): n for x, n in sorted(step.batch.items())},
            "fit_labels": picture.xs, "apart": ahead.apart, "aside": list(ahead.aside),
            **({"there_before": self.early(step.batch)} if self.rows else {}),
            **answer.reading(self, picture), **answer.accounts(self, ahead.bills),
        })  # fmt: skip

    def one_round(self, plan: dict, ahead: Decision | None) -> Decision | Outcome:
        """Predict, measure and judge what a plan asks for: what comes next."""
        body = plan["body"]
        batch = {float(x): int(n) for x, n in body["runs"].items()}
        self.log(f"round {self.rounds}: {body['step']} ({body['why']}): "
                 + ", ".join(f"{x:.12g} x {n}" for x, n in sorted(batch.items())))  # fmt: skip
        if not self.mine("run_started", round=self.rounds, role="heldout"):
            picture = ahead.picture if ahead is not None else self.read(self.apart)
            written = {e["body"]["law"] for e in self.mine("prediction", round=self.rounds)}
            for e in self.worth_testing(picture, body.get("law")):
                if e.name not in written:
                    self.record("prediction", {
                        "round": self.rounds, "plan": plan["hash"],
                        **prediction_body(e.fit, sorted(batch), picture.rows, picture.space),
                    })  # fmt: skip
        registered = self.mine("prediction", round=self.rounds)
        before = list(self.fits)
        try:
            run, seen = self.measured("heldout", batch)
        except Pending as pending:
            return self.awaiting(pending)
        tests = self.judge(body, registered, seen["body"])
        self.absorb(seen)
        self.close(body, seen["body"], tests)
        after = self.decide(self.apart)
        told = {"tests": tests, "cites": {
            "predictions": [e["hash"] for e in registered], "run_started": run["hash"],
            "heldout_observations": seen["hash"], "fit_observations": before,
            "plan": plan["hash"],
        }}  # fmt: skip
        if isinstance(after.ahead, End):
            return self.finish(after, **told)
        self.record("verdict", {
            "round": self.rounds, "verdict": OPEN, "note": f"next: {after.ahead.why}", "law": None,
            "final": False, "runs": self.spent, "seconds": self.seconds, **told,
            **answer.reading(self, after.picture), **answer.accounts(self, after.bills),
        })  # fmt: skip
        return after

    def judge(self, plan: dict, registered: list[dict], seen: dict) -> list[dict]:
        """Each law's recorded predictions against the new runs alone: whether they agree, and the
        most that y can be from them there, as a share of it (`within`). An outcome that repeats
        exactly agrees with a law that comes within the tolerance of it."""
        rows = [Observation.from_json(r) for r in seen["rows"]]
        rows = [o for o in rows if o.n]  # a failed run does not cost a setting its others
        rows = [Observation(**{**o.to_json(), "complete": True}) for o in rows]
        space = plan["space"]
        close = closeness(
            self.question, {p["body"]["law"]: p["body"] for p in registered}, rows, space
        )
        within = {e["law"]: e["bound"] for e in (close or {}).get("laws", [])}
        out = []
        for p in registered:
            law = p["body"]["law"]
            if plan["exact"] and all((o.within or 0.0) == 0 for o in rows):
                told = {x: v for x, v in zip(p["body"]["x"], p["body"]["y"], strict=True)}
                off = [math.inf if told.get(o.x) is None else abs(told[o.x] - o.y) / (
                    abs(o.y) or plan["largest"] or 1.0) for o in rows]  # fmt: skip
                miss = max(off, default=math.inf)
                status = "untested" if not rows else (
                    "consistent" if miss <= self.tolerance else "rejected")  # fmt: skip
                out.append(
                    {"law": law, "m": len(rows), "status": status, "within": miss, "p": None}
                )
                continue
            design = p["body"].get("dispersion_design") or {}
            there = usable(rows, space)
            if "per" in design and there:
                told = judge_with(p["body"], [o.x for o in there], runs_of(there, space))
                status = "untested" if told["p"] is None else (
                    "consistent" if told["p"] >= self.question.alpha else "rejected")  # fmt: skip
                out.append({"law": law, **told, "status": status, "within": within.get(law)})
                continue
            test = judge_prediction(self.question, p["body"], rows, space)
            short = {k: v for k, v in test.items() if k != "points"}
            out.append({**short, "within": within.get(law)})
        return out

    def close(self, plan: dict, seen: dict, tests: list[dict]) -> None:
        """What a finished round changes in what the loop knows of itself."""
        kind, number = plan["step"], plan["round"]
        failed = [t["law"] for t in tests if t["status"] == "rejected"]
        for law in failed:
            self.rejected.setdefault(law, []).append(number)
        if self.lasts and kind != LAST:  # a last test counts until it is contradicted
            latest = self.lasts[-1]
            for told in ("passed", "within"):
                latest[told] = [law for law in latest[told] if law not in failed]
            latest["stood_it"] = bool(
                set(latest["passed"]) & set(latest["stood"]) or latest["law"] in latest["within"]
            )
        if kind in (NAME, KNOW):
            goal = (kind, plan["level"])
            self.tries[goal] = self.tries.get(goal, 0) + 1
        if kind == LAST:
            gave = [r["x"] for r in seen["rows"] if r["n"] and not self.taken.lost(r["x"])
                    and r["x"] in plan["aside"]]  # fmt: skip
            if gave:  # a setting where every run failed tests nothing: another is kept aside
                level = plan["level"] or self.tolerance
                passed = [t["law"] for t in tests if t["status"] == "consistent"]
                within = [
                    t["law"] for t in tests if t["within"] is not None and t["within"] <= level
                ]
                stood = plan.get("standing") or []
                stood_it = set(passed) & set(stood) or plan["law"] in within
                self.lasts.append({
                    "round": number, "at": gave, "passed": passed, "within": within,
                    "stood": stood, "law": plan["law"], "stood_it": bool(stood_it),
                })  # fmt: skip
            self.aside = tuple(x for x in self.aside if x in self.menu and x not in self.taken.at)
        elif kind in (AGAIN, BESIDE):
            about = [plan["about"]] if plan["about"] is not None else plan["chosen"]
            for x in about:
                self.looked[x] = self.looked.get(x, 0) + 1
            if kind == BESIDE:
                self.sides.append(plan["about"])
        elif kind == REPEAT:
            self.repeated = True
        elif kind == ROW:
            self.rowed = True
        elif kind == LATER:
            self.waited = True
        elif kind == KIND:
            self.kinds = True
        elif kind == BREAK:
            self.doubted += 1
        elif kind == FILL:
            self.filled += 1
        elif kind == NEARER:
            self.closer += 1
        elif kind == ACROSS and not plan.get("standing"):
            self.described = True

    def worth_testing(self, picture: Picture, law: str | None = None) -> list:
        """The laws whose predictions are written down: every one that stands, the question's own
        that are not hopelessly behind, the three best, whether they stand or not, and the one that
        the step is about."""
        lowest = min(picture.bics.values(), default=0.0)
        far = SCAN * self.question.decisive_bic
        near = {n for n in self.question.laws if picture.bics.get(n, math.inf) - lowest < far}
        wanted = near | {law} | {e.name for e in (*picture.standing, *picture.eligible[:3])}
        return [e for e in picture.eligible if e.name in wanted]

    # ---- the end ---------------------------------------------------------------------------------

    def outcome(self, entry: dict) -> Outcome:
        body = entry["body"]
        return Outcome(
            self.question, self.hash, body["verdict"], body.get("law"), body["note"],
            body["round"], int(body["runs"]), entry["hash"], body,
        )  # fmt: skip

    def awaiting(self, pending: Pending) -> Outcome:
        self.log("waiting for measurements")
        wanted = [{"x": x, "rows": n} for x, n in pending.wanted.items()]
        return Outcome(
            self.question, self.hash, AWAITING, None, pending.request, self.rounds, self.spent,
            None, {"measure": wanted, "results": pending.file},
        )  # fmt: skip

    def finish(self, last: Decision, **told) -> Outcome:
        """The last verdict: with it, what y is over the range, what it would take to know more,
        and where the laws that stand part company."""
        end, self.apart, self.aside = last.ahead, last.apart, last.aside
        entry = self.record("verdict", {
            "round": self.rounds, "verdict": end.verdict, "note": end.note, "law": end.law,
            "final": True, "runs": self.spent, "seconds": self.seconds, "apart": last.apart,
            **answer.reading(self, last.picture), **answer.accounts(self, last.bills),
            **answer.statement(self, last, end), **told,
        })  # fmt: skip
        self.log(f"{end.verdict}" + (f" ({end.law})" if end.law else "") + f": {end.note}")
        return self.outcome(entry)


def limits_of(given: dict) -> Limits:
    """The limits as an entry has them (None: no limit)."""
    runs, minutes = (math.inf if given[k] is None else float(given[k]) for k in ("runs", "minutes"))
    return Limits(runs, minutes)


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
    fingerprint: Callable[[], str | None] | None = None,
    made_again: dict | None = None,
    seeds_after: int = 0,
    expect: int | None = None,
    results: str | None = None,
    more: dict | None = None,
) -> Outcome:
    """See the module docstring. `experimenter.measure(labels, since, runs={x: (first seed, how
    many)}, stop_after=seconds)` makes the runs.

    `takes_over`: the hashes of observations that earlier questions made of the same experiment
    (`research_loop.taken.earlier_observations`), whose records are under `directory`;
    `made_again`: the runs that were made once more to see that they still come out the same.
    `follows`: what question this one comes from, and why. `resume`: the question entry of an
    earlier call to carry on from, which then says all of this. `fingerprint`: gives a hash of the
    experiment's files, asked before and after each measurement. `seeds_after`: a number above
    which no run of this experiment has had its seed. `expect`: the number that the question's
    entry must get. `results`: the file that a person fills in, for the record. `more`: what else
    the question's entry should say of the runs taken over: `corrected` and `gone`, rows of a file
    that are not as they were read, and `left_behind`, runs that could not be taken."""
    wrong = problems(question)
    if wrong:
        raise ValueError("; ".join(wrong))
    if question.kind == "table" and question.range is None:
        runs = 0.0  # its rows are all there is, and cost nothing
    elif resume is None:
        if not (runs < math.inf or minutes < math.inf) or not (runs > 0 and minutes > 0):
            raise ValueError("say what may be spent, runs, minutes or both, above 0")
        if question.kind in ("table", "manual") and not runs < math.inf:
            raise ValueError("a table or a person does not say how long a run takes: give runs")
    if resume is None:
        tolerance = tolerance if tolerance is not None else question.tolerance or TOLERANCE
        if not 0 < tolerance < 1:
            raise ValueError("tolerance is a share of y, between 0 and 1 (0.05 is 5%)")
        given = {
            "runs": runs, "minutes": minutes, "tolerance": tolerance,
            "takes_over": list(takes_over), "made_again": made_again, "seeds_after": seeds_after,
            **({"results": results} if question.kind == "manual" else {}), **(more or {}),
        }  # fmt: skip
        limits = Limits(float(runs), float(minutes))
    else:
        given = resume["body"]["going"]
        limits, tolerance = limits_of(given), given["tolerance"]
    going = Going(
        question, experimenter, ledger, limits, tolerance, log or (lambda _: None),
        fingerprint or (lambda: None),
    )  # fmt: skip
    going.begin(given, directory)
    if resume is None:
        resume = ledger.append("question", {
            "id": question.id, "title": question.heading(), "spec": question.to_dict(),
            "going": {
                **given, "menu": list(going.menu.settings), "aside": list(going.aside),
                "carried": {xkey(x): n for x, n in going.carried.items()},
                "rows_there": [list(t) for t in going.there.items()],
            },
            "provenance": provenance or {}, "records_file": records_file,
            "questions_asked_before": len(ledger.questions()),
            **({"follows": follows} if follows else {}),
        }, expect=expect)  # fmt: skip
    with np.errstate(all="ignore"):  # a curve may overflow far out: it is then left out, or cut off
        return going.run(resume)


def problems(question: Question) -> list[str]:
    """Why a question cannot go on by itself; empty when it can."""
    out = []
    if question.data != "values" or question.robust or question.summary != "mean":
        out.append(
            "lab go reads the plain values of runs; for counts, successes, medians or robust = "
            "true, use lab ask"
        )
    if question.groups:
        out.append("one group at a time: ask each group's own question")
    if question.experiment.get("y_err_column"):
        out.append(
            "lab go takes errors from the scatter of repeated runs, and would not use the "
            "table's own (y_err_column); lab ask does"
        )
    named = sorted(set(question.own_laws) & curves.TAKEN)
    if named:
        out.append(
            f"own law {named[0]!r} has the name of one of lab go's own curves: call it something "
            "else"
        )
    return out
