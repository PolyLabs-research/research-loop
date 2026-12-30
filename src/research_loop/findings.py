"""What `lab go` finds, written up: the last step, once there is an answer.

An answer ("found": a law by name; "known": y to the tolerance over the range) becomes a *finding*,
with a number of its own, F1, F2 and so on. Before it does,

1. **its record is checked.** The ledger's chain has to be whole, and the order of everything
   that the answer rests on right, as `lab verify` checks it. For an experiment that is said to
   repeat, three of its runs are made again, once, and have to come out as they did. The rows of a
   table or a person's file have to be the ones that were read;
2. **it is tried on fresh runs** (`research_loop.trial`). The answer was chosen, out of many, for
   how well it fits all the runs before, its last test among them. These chose nothing, so they are
   the one test of it that its own search cannot have flattered. When they speak against it there
   is no finding, and the question is asked again with them, once (`research_loop.chain`);
3. **it is held against earlier findings** about the same experiment (`beside`). What two of them
   say of y is compared over the settings they share, and where one of them leaves a setting out;
   then what they name, and how sure they are. The same again is no new finding. One that covers
   the range of an earlier one and says more, or something else, takes its place. One that does not
   cover it stands beside it, and puts it in doubt where it says otherwise.

What speaks against an earlier finding puts it *in doubt*: fresh runs that failed an answer like
it, a later answer or a later reading of more runs that says otherwise. When runs that a finding
rests on were made again and came out otherwise, or rows of its table have been corrected, the
finding is *of an earlier version* of the experiment. That the experiment's files were touched is
no evidence of it. A finding stands again when the same answer comes back for all of its range, and
holds for fresh runs where any can be made.

Then it is written up (`research_loop.writeup`), from the ledger alone: `findings/F1-<question>.md`
with its chart, and a line in `findings/README.md`, the list of them all. The ledger keeps an entry
of each writing, with the sha256 of text and chart. A text that was not changed since is left alone;
one that is made anew, because it was lost or edited, gets an entry of its own.

A stop at any place, and another command at work on the same ledger, lose nothing: a change is made
to a finding as it is at that moment, while no other command can write, and what one finding was to
do to another is done the next time that anything is written up (`settle`).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from kepler import intervals
from scipy import stats

from research_loop import go as going
from research_loop import trial as trials
from research_loop.analysis import only_bounded
from research_loop.answer import count, number, without_last_digits
from research_loop.curves import TAKEN
from research_loop.formula import evaluate, exchanges
from research_loop.ledger import (
    Ledger,
    LedgerError,
    canonical,
    check_order,
    clean,
    sha256_text,
)
from research_loop.picture import EXACTLY, RIGHT
from research_loop.provenance import Watch
from research_loop.question import step_of, tidy
from research_loop.taken import alike
from research_loop.trial import FAILED, HELD, UNTRIED, Trial, known_to
from research_loop.writeup import chart_for, every_setting, register, render

AGAIN = 3  # runs made again
SURE = 0.01  # how unlikely, for one finding to be told from another or put in doubt
SAME = 3.0  # standard errors within which two findings' constants agree
SHARPER = 0.7  # an interval has to shrink by this factor to be news
FURTHER = 0.05  # and a range to grow by this share of itself
SLACK = 0.01  # of y: what the band of a curve, read between two of its settings, may be off by
EXACT = 1e-6  # and the same for a law that gives every outcome exactly

STANDS, REPLACED, DOUBTED, EARLIER = "stands", "replaced", "in doubt", "of an earlier version"
MARKS = {"replaced": REPLACED, "doubt": DOUBTED, "earlier": EARLIER}  # what one does to another


# ---- the record ----------------------------------------------------------------------------------


def _rests_on(ledger: Ledger, entry: dict) -> set[str]:
    """The questions whose runs an answer rests on, its own among them."""
    out = {entry["hash"]}
    for digest in (entry["body"].get("going") or {}).get("takes_over") or []:
        out.add(ledger.get(digest)["body"]["question"])
    return out


def _repeated(ledger: Ledger, question_hash: str, files: str | None) -> dict | None:
    """The runs of an answer that were already made again with these files."""
    for e in reversed(ledger.of("repeated")):
        if e["body"]["question"] == question_hash and e["body"]["files"] == files:
            return e["body"]["made_again"]
    return None


def step_took(ledger: Ledger, question, question_hash: str) -> tuple[int, float]:
    """What writing up a question's answer has taken so far, in runs and in seconds or money: the
    runs made again and every trial of it."""
    runs, amount = trials.taken_so_far(ledger, question_hash, question.meter)
    for e in ledger.of("repeated"):
        if e["body"]["question"] == question_hash:
            runs += int(e["body"]["made_again"]["runs"])
            amount += float(e["body"]["made_again"].get(question.meter) or 0.0)
    return runs, amount


def unsound(chain, asked, limits: going.Limits) -> tuple[str | None, dict | None]:
    """(why an answer's record cannot be relied on, or None; what was made again to see). Runs are
    made again once for an answer, and what came of it is in the ledger."""
    ledger, question = chain.ledger, asked.question
    entry = ledger.get(asked.hash)
    wrong = ledger.verify() + check_order(ledger, chain.lab, _rests_on(ledger, entry))
    if wrong:
        more = f" (and {len(wrong) - 1} more)" if len(wrong) > 1 else ""
        return f"`lab verify` finds something wrong with the ledger: {wrong[0]}{more}", None
    experimenter = chain.experimenter(question, entry["body"]["records_file"], question.id)
    if question.kind in ("table", "manual"):
        experimenter = chain.experimenter(
            question, entry["body"]["records_file"], chain.results_of(entry)
        )
        moved = chain.rows_changed(experimenter, entry)
        return (f"{moved}: ask again with `lab go`" if moved else None), None
    files = Watch(question.experiment)()
    if not question.reproducible or files != chain.given(entry)["files"]:
        return None, None  # (nothing can be tried either, when its files are others)
    told = _repeated(ledger, entry["hash"], files)
    if told is None:
        if limits.nothing:
            return None, None
        told = chain.made_again(
            experimenter, [entry["hash"]], chain.rests_on(entry), limits, AGAIN
        )  # fmt: skip
        if told["runs"]:
            ledger.append("repeated", {
                "question": entry["hash"], "files": files, "made_again": told,
            })  # fmt: skip
    if told["differ"]:
        why = chain.differs(told)
        return f"{why}: say `reproducible = false` if it is not meant to repeat", told
    return None, told


# ---- one answer beside another -------------------------------------------------------------------


def latest(ledger: Ledger) -> dict[int, dict]:
    """Every finding as it is now: the last entry of each number."""
    return {e["body"]["number"]: e for e in ledger.of("finding")}


def of_question(ledger: Ledger, question_hash: str) -> dict | None:
    """The finding that a question's answer became, or came out the same as."""
    for e in latest(ledger).values():
        same = [a["question"] for a in e["body"].get("asked_again") or []]
        if question_hash in (e["body"]["question"], *same):
            return e
    return None


def last_said(ledger: Ledger, body: dict) -> int:
    """The place in the ledger of the last answer that a finding is: its own, or the same given
    again."""
    told = [body["verdict"], *(a["verdict"] for a in body.get("asked_again") or [])]
    return max(ledger.get(v)["seq"] for v in told)


def still_standing(body: dict) -> list[str]:
    """The laws that a verdict leaves standing. For an outcome that repeats exactly those are the
    ones that give it exactly: there the others are only near enough to be of use."""
    standing = body.get("standing") or []
    if not body.get("exact"):
        return standing
    miss = {r["law"]: r.get("miss") for r in body.get("ranking") or []}
    return [law for law in standing if miss.get(law) is not None and miss[law] <= RIGHT]


@dataclass
class Hole:
    """A setting at which an answer does not hold: `low` and `high`, the nearest settings on either
    side where it does; `what` came of the runs there."""

    x: float
    low: float
    high: float
    what: str


@dataclass
class Said:
    """What an answer, or a reading that came to none, says of y: for comparing two of them."""

    law: str | None
    constants: dict | None
    low: float
    high: float
    known_to: float | None
    space: str
    exact: bool
    standing: list[str]
    curve: list[tuple[float, float, float, float]]  # x, y, and its band
    largest: float = 1.0
    holes: list[Hole] = field(default_factory=list)
    tried: list[str] = field(default_factory=list)  # the laws that were fitted
    asked: bool = True  # whether the law is one that was asked about
    form: tuple[str, dict] | None = None  # the curve's formula, and its constants
    open: list[tuple[float, float]] = field(default_factory=list)  # between these it says nothing
    none_fits: bool = False  # it says how y goes, and that no law does (`research_loop.joined`)
    whole: bool = False  # what it says is what every setting there is gave, exactly

    @classmethod
    def of(cls, verdict: dict, constants: dict | None = None, spec: dict | None = None) -> Said:
        """`spec`: the question's."""
        b, fit = verdict["body"], verdict["body"].get("constants") or {}
        standing, laws = still_standing(b), spec and spec["laws"]
        whole = bool(spec and b.get("exact") and not b.get("law") and not b.get("lines")
                     and b.get("verdict") == going.KNOWN and every_setting(spec, b))  # fmt: skip
        out = cls(
            b.get("law"), constants, b["from"], b["to"], known_to(b), b.get("space") or "log",
            bool(b.get("exact")), standing, [], b.get("largest") or 1.0, holes_of(b),
            [*{*standing, *(r["law"] for r in b.get("ranking") or [])}],
            laws is None or b.get("law") in laws,
            (fit["formula"], fit["params"]) if fit.get("formula") and fit.get("params") else None,
            [*((s["from"], s["to"]) for s in (b.get("lines") or {}).get("breaks") or []),
             *map(tuple, b.get("jumps") or [])],
            bool(b.get("lines")) or whole and not standing, whole,
        )  # fmt: skip
        if whole:  # (the law that comes nearest is told as well, and nothing is claimed by it)
            out.known_to, out.form = 0.0, None
            out.curve = sorted((m["x"], m["y"], m["y"], m["y"]) for m in b["measured"])
            return out
        rows = [(r["x"], r["y"], r["low"], r["high"]) for r in b.get("over_the_range") or []
                if None not in (r["y"], r["low"], r["high"])]  # fmt: skip
        near = out.known_to or 0.0
        if out.exact and not out.law:  # (what is claimed is how near it comes, and not a band)
            rows = [(x, y, *out.around(y, near)) for x, y, _, _ in rows]
        for x, y in () if rows else b.get("nearest") or []:
            if y is not None:
                rows.append((x, y, *out.around(y, near)))
        out.curve = sorted(rows)
        return out

    def around(self, y: float, share: float) -> tuple[float, float]:
        if self.space == "log":
            return y / (1 + share), y * (1 + share)
        far = share * max(abs(y), 0.1 * self.largest)
        return y - far, y + far

    def hole(self, x: float) -> Hole | None:
        return next((h for h in self.holes if h.low < x < h.high or h.x == x), None)

    def at(self, x: float) -> tuple[float, float, float] | None:
        """y and its band there: the curve itself, and how wide the band is read between the
        settings on either side. None where it says nothing."""
        xs = [r[0] for r in self.curve]
        if not xs or not xs[0] <= x <= xs[-1] or self.hole(x):
            return None
        if any(low < x < high for low, high in self.open):
            return None
        rows = np.array(self.curve, dtype=float)
        u, v = (np.log(rows[:, 0]), math.log(x)) if xs[0] > 0 else (rows[:, 0], x)
        up = bool(np.all(rows[:, 1:] > 0))
        told = np.log(rows[:, 1:]) if up else rows[:, 1:]
        read = lambda column: float(np.interp(v, u, column))  # noqa: E731
        y = evaluate(*self.form, x) if self.form else None
        if y is None or (up and y <= 0):
            y = math.exp(read(told[:, 0])) if up else read(told[:, 0])
        below, above = read(told[:, 1] - told[:, 0]), read(told[:, 2] - told[:, 0])
        return (y, y * math.exp(below), y * math.exp(above)) if up else (y, y + below, y + above)

    @property
    def slack(self) -> float:
        return EXACT if self.exact and self.law and self.form else SLACK

    def span(self) -> tuple[float, float]:
        """Its range on the scale that ranges are divided on."""
        return (math.log(self.low), math.log(self.high)) if self.low > 0 else (self.low, self.high)


def holes_of(b: dict) -> list[Hole]:
    """Where an answer leaves a setting of its range out: the one that is set apart, and those
    where too many runs failed."""
    out, seen = [], sorted(float(m["x"]) for m in b.get("measured") or [])
    apart, low, high = b.get("set_apart"), b.get("from"), b.get("to")
    if apart:
        out.append(Hole(float(apart["x"]), float(apart["below"]), float(apart["above"]),
                        f"{count(apart['runs'])} gave {apart['y']:.4g}"))  # fmt: skip
    failures = b.get("failures") or {}
    many = {float(x): (n, of) for x, n, of in failures.get("at") or []}
    for x in map(float, failures.get("left_out") or []):
        if low is None or not low <= x <= high:
            continue
        bad, of = many.get(x, (0, 0))
        what = "no run gave a number" if bad == of else f"{bad} of {count(of)} gave no number"
        out.append(Hole(x, max((v for v in seen if v < x), default=x),
                        min((v for v in seen if v > x), default=x), what))  # fmt: skip
    return out


def differs(new: Said, old: Said) -> tuple[float, float, float] | None:
    """The setting at which two answers are furthest from saying the same of y, their bands apart,
    with what each says there; None when there is none among those that both speak of."""
    worst, slack = None, max(new.slack, old.slack)
    for x in sorted({r[0] for r in (*new.curve, *old.curve)}):
        here, there = new.at(x), old.at(x)
        if here is None or there is None:
            continue
        size = max(abs(here[0]), abs(there[0]), 0.1 * old.largest * (old.space != "log")) or 1.0
        gap = max(there[1] - here[2], here[1] - there[2]) - slack * size
        if gap > 0 and (worst is None or gap / size > worst[0]):
            worst = (gap / size, x, here[0], there[0])
    return worst and worst[1:]


def _constants(new: Said, old: Said) -> tuple[tuple | None, list[float]]:
    """(the constant of one law that two answers do not agree on: its name and both values, or
    None; how much narrower the new one knows each: but for those that an exact outcome settles, for
    these are only taken to be known to a millionth, and at more settings to less). Two that can
    change places in the law have no name of their own: they agree if they do one way or another."""
    now = new.constants or {}
    ways = exchanges(new.form[0], tuple(now)) if new.form and now else []
    told = [_each(new, old, {c: now[way.get(c, c)] for c in now}) for way in ({}, *ways)]
    return next((one for one in told if one[0] is None), told[0])


def _each(new: Said, old: Said, now: dict) -> tuple[tuple | None, list[float]]:
    """`_constants`, for the new ones by these names."""
    ratios, was = [], old.constants or {}
    settled = lambda *told: new.exact and old.exact and without_last_digits(  # noqa: E731
        *told, old.largest)[1]  # fmt: skip
    for name in now:
        if name not in was or None in (*was[name], *now[name]):
            continue
        (v, low, high), (u, lo, hi) = now[name], was[name]
        error = max(math.hypot(high - low, hi - lo) / 3.92, 1e-9 * abs(u))  # (0 for an exact law)
        if abs(v - u) > SAME * error:
            return (name, v, u), []
        if hi - lo > 1e-9 * abs(u) and not settled(u, lo, hi):
            ratios.append((high - low) / (hi - lo))
    return None, ratios


@dataclass
class Beside:
    """How a new answer goes with an earlier finding. `effect` is what becomes of that one: "again"
    (it stands, and the new answer is no finding of its own), "replaced", "doubt", "earlier" (it is
    about another version of the experiment) or "both" (each stands). `how` in a word; `new` and
    `old` say it to the reader of either: `new` of the earlier finding ("there"), `old` of the new
    one."""

    effect: str
    how: str
    new: str
    old: str = ""


def beside(new: Said, old: Said, changed: str | None = None, doubted: bool = False) -> Beside:
    """What a new answer means for an earlier finding about the same experiment. `changed`: what
    shows that the experiment is another one by now; `doubted`: the finding does not stand as it
    is."""
    (low, high), (was_low, was_high) = new.span(), old.span()
    if (new.low > 0) != (old.low > 0):
        low, high, was_low, was_high = new.low, new.high, old.low, old.high
    slack = FURTHER * (was_high - was_low)
    covers = low <= was_low + slack and high >= was_high - slack
    wider = low < was_low - slack or high > was_high + slack
    over = lambda one: f"from {number(one.low)} to {number(one.high)}"  # noqa: E731
    named = lambda one: f"names {one.law}" if one.law else "names no law"  # noqa: E731
    place = "replaced" if covers else "both"
    against = "replaced" if covers else "doubt"
    if changed:
        return Beside("replaced" if covers else "earlier", "changed", f"{changed} since then",
                      f"{changed} since, and this is about what it was")  # fmt: skip
    for hole in new.holes:
        if there := old.at(hole.x):  # it leaves out a setting that the other speaks of
            where = f"{number(hole.x)}, where {hole.what}"
            return Beside(against, "leaves out", f"it says {there[0]:.4g} at {where}",
                          f"it leaves out {where}, and this says {there[0]:.4g}")  # fmt: skip
    if other := differs(new, old):
        x, y, was = other
        return Beside(against, "other", f"it says {was:.4g} at {number(x)}, and this one {y:.4g}",
                      f"it says {y:.4g} at {number(x)}, and this one {was:.4g}")  # fmt: skip
    ratios: list[float] = []
    if new.law and new.law == old.law and not _stand_in(new.law):
        other, ratios = _constants(new, old)
        if other:
            name, v, u = other
            return Beside(against, "other", f"it has {name} = {u:.4g}, and this one {v:.4g}",
                          f"it has {name} = {v:.4g}, and this one {u:.4g}")  # fmt: skip
    # ruled out for all of a wider range, a law may still hold for the part that it was found on
    gone = old.law and old.law in new.tried and old.law not in new.standing
    if gone and not wider:
        return Beside(against, "ruled out", f"it {named(old)}, which is ruled out here",
                      f"{old.law} is ruled out there")  # fmt: skip
    # (below, it is rounding, or what an exact outcome is taken to be known to)
    least = EXACTLY if new.exact and old.exact else 1e-6
    if new.known_to is not None and (old.known_to or 0.0) > least:
        ratios.append(new.known_to / old.known_to)
    much = 1 / max(float(np.median(ratios)), 1e-9) if ratios else 1.0
    if new.none_fits != old.none_fits and not (new.law or old.law):
        fits = lambda one: "that no law fits" if one.none_fits else (  # noqa: E731
            "that laws still stand")  # fmt: skip
        return Beside(place, "fits", f"it says {fits(old)}, {over(old)}",
                      f"it says {fits(new)}, {over(new)}")  # fmt: skip
    if new.law == old.law:
        return _same_law(new, old, covers, wider, much, doubted)
    if old.law and new.law is None:
        still = "still stands" if old.law in new.standing else (
            "is ruled out for all of that" if gone else "was not tried")  # fmt: skip
        if not wider:
            return Beside("both", "part", f"it names {old.law}, and is in doubt",
                          "it says the same there, and names no law") if (
                doubted and not covers) else (
                Beside("again", "again", f"{old.law} {still}", ""))  # fmt: skip
        return Beside("both", "wider", f"it names {old.law}, {over(old)}; {old.law} {still} "
                      f"{over(new)}, and no law is named", f"it reaches {over(new)}, where "
                      f"{old.law} {still}, and names no law")  # fmt: skip
    if gone:
        place = "replaced" if covers else "both"
    elif old.law and not covers:
        place = "both"
    return Beside(place, "other law" if old.law else "names",
                  f"it {named(old)}, {over(old)}", f"it {named(new)}, {over(new)}")  # fmt: skip


def _same_law(new: Said, old: Said, covers, wider, much: float, doubted: bool) -> Beside:
    """`beside` for two answers that say the same of y, and name the same law or neither any."""
    over = lambda one: f"from {number(one.low)} to {number(one.high)}"  # noqa: E731
    same, less = "it says the same", much < SHARPER
    if new.whole and not old.whole:
        return Beside("replaced" if covers else "both", "whole", f"{same}, {over(old)}, "
                      f"and here every setting was measured",
                      f"{same}, and measured every setting there is {over(new)}")  # fmt: skip
    if wider and not less:
        return Beside("replaced" if covers else "both", "wider" if covers else "elsewhere",
                      f"{same}, {over(old)}", f"{same}, {over(new)}")  # fmt: skip
    if wider:
        return Beside("both", "wider", f"{same} {over(old)}, {1 / much:.2g} times more exactly",
                      f"{same} {over(new)}, {1 / much:.2g} times less exactly")  # fmt: skip
    if covers and new.law and new.asked and not old.asked:
        return Beside("replaced", "asked", f"{same}, by a curve that nobody had asked about",
                      f"{new.law} was asked about there, and is named")  # fmt: skip
    if much > 1 / SHARPER:
        return Beside("replaced" if covers else "both", "sharper",
                      f"{same}, {much:.2g} times less exactly",
                      f"{same}, {much:.2g} times more exactly {over(new)}")  # fmt: skip
    if doubted and not covers:  # what speaks against that one may lie outside of this one's range
        return Beside("both", "part", f"{same} {over(new)}, and is in doubt",
                      f"{same} {over(new)}")  # fmt: skip
    return Beside("again", "again", same, same)


def _stand_in(law: str) -> bool:
    """A stand-in curve: its constants may go with the range that it is written about, so what two
    of them say is compared and not they themselves."""
    return law in TAKEN


def against(rows: list[dict], old: Said, alike: bool = True) -> str | None:
    """What measurements say against what a finding says of y, in words. Each row: `x`, `y` (None
    for one that a log scale has no place for), `se`; `dead`, where no run, or too few, gave a
    number. `alike`: they are on the finding's own scale; if not, only a value that it has no place
    for says anything."""
    found = []
    for r in rows:
        x = float(r["x"])
        there = old.at(x)
        if there is None:
            continue
        if r.get("dead"):
            return f"at {number(x)} {r.get('what') or 'no run gave a number'}"
        least = r.get("lowest") if r.get("lowest") is not None else r.get("mean", r["y"])
        if old.space == "log" and least is not None and least <= 0:
            return f"at {number(x)} y came out at {least:.4g}, and this is for values above zero"
        if r["y"] is None or not alike:
            continue
        y, low, high = there
        room = old.slack * max(abs(y), 0.1 * old.largest * (old.space != "log"))
        gap = max(low - r["y"], r["y"] - high) - room
        if gap > 0:
            se = r.get("se") or 0.0
            odds = float(stats.norm.sf(gap / se)) if se else 0.0
            found.append((odds, -gap / (room or 1.0), x, y, r["y"]))
    if not found:
        return None
    odds, _, x, y, seen = min(found)
    if odds * len(rows) > SURE:
        return None
    return f"at {number(x)} y came out at {seen:.4g}, where this says {y:.4g}"


def about_the_same(
    ledger: Ledger, entry: dict, final: dict, files: str | None
) -> list[tuple[dict, bool]]:  # fmt: skip
    """The findings about this question's experiment that have not been replaced, for settings of
    the same kind and a range that overlaps; and whether each is about the same scale of y. (The
    typical value is one thing, the plain average another.)"""
    spec, out = entry["body"]["spec"], []
    for e in latest(ledger).values():
        b = e["body"]
        if b["state"] == REPLACED:
            continue
        old = ledger.get(b["question"])["body"]
        digest = (old.get("provenance") or {}).get("experiment_sha256")
        if not alike(old["spec"], digest, spec, files):
            continue
        mine, its = step_of(spec), step_of(old["spec"])
        if mine and its and spec.get("range") and old["spec"].get("range"):
            apart = (old["spec"]["range"][0] - spec["range"][0]) / mine
            if abs(mine - its) > 1e-9 * mine or abs(apart - round(apart)) > 1e-6:
                continue
        if min(b["to"], final["to"]) > max(b["from"], final["from"]):
            scale = ledger.get(b["verdict"])["body"].get("space")
            out.append((e, bool(final.get("exact")) or scale == final.get("space")))
    return out


def _changed(ledger: Ledger, entry: dict, old: dict) -> str | None:
    """What shows that the experiment which a finding is about is another one by now: when this
    question was asked, runs that the finding rests on were made again and came out otherwise, or
    rows of its table were not as they had been read."""
    given = entry["body"].get("going") or {}
    rests = [ledger.get(h)["body"] for h in old["body"]["rests_on"]]
    asked = {b["question"] for b in rests}
    for told in given.get("left_behind") or []:
        _, _, why, whose, differ = (*told, None, None)[:5]
        if differ and whose in asked:
            return f"the experiment has been changed ({why})"
    others = {(tidy(x), int(seed)) for x, seed, *_ in (
        *(given.get("corrected") or []), *(given.get("gone") or []))}  # fmt: skip
    mine = {(tidy(x), int(seed)) for b in rests for x, seed, _ in b.get("taken") or []}
    if n := len(others & mine):
        return f"{count(n, 'row')} that it rests on have been corrected or taken out"
    return None


# ---- writing up ----------------------------------------------------------------------------------


@dataclass
class Written:
    """What became of an answer: a finding's entry, or why there is none."""

    entry: dict | None
    note: str
    trial: Trial | None = None
    runs: int = 0  # that this step has made for the answer, in all
    amount: float = 0.0  # and what they took
    files: dict[str, Path] | None = None
    now: tuple[int, float] = (0, 0.0)  # what of that this very call made and took

    def summary(self) -> dict:
        if self.entry is None:
            return {"number": None, "why_not": self.note}
        b = self.entry["body"]
        return {
            "number": f"F{b['number']}", "state": b["state"], "note": self.note,
            "fresh_runs": tried(b)["outcome"], **{k: str(v) for k, v in (self.files or {}).items()},
        }  # fmt: skip


def tried(body: dict) -> dict:
    """The trial that a finding goes by: its own, or that of the same answer given again."""
    told = [body["trial"], *(a["trial"] for a in body.get("asked_again") or [])]
    return next((t for t in told if t["outcome"] != UNTRIED), body["trial"])


def write_up(chain, asked, limits: going.Limits, anew: bool = False) -> Written | None:
    """The last step for one question (module docstring). None when it has no answer, and nothing
    that was found before is touched by that. `limits`: what may be spent on it; for `lab go` that
    is what its answer left, and what this step has taken of that before counts. `anew`: what may
    be spent is given for this call (`lab writeup`)."""
    ledger, question = chain.ledger, asked.question
    entry = ledger.get(asked.hash)
    final = chain.final(entry)
    if final is None:
        return None
    settle(chain)
    files = chain.given(entry)["files"]
    if asked.verdict not in (going.FOUND, going.KNOWN):
        return _cast_doubt(chain, asked, entry, final, files)
    began = step_took(ledger, question, asked.hash)

    def told(finding: dict | None, note: str, trial=None, files=None) -> Written:
        now = step_took(ledger, question, asked.hash)
        return Written(finding, note, trial, *now, files, (now[0] - began[0], now[1] - began[1]))

    limits = limits if anew else limits.less(*began)
    trial = trials.recall(ledger, question, asked.hash)
    if (there := of_question(ledger, asked.hash)) is not None:
        had = tried(there["body"])
        if had["outcome"] != UNTRIED or not had["possible"] or limits.nothing:
            return told(there, _before(there["body"]), trial, write_files(ledger, chain.lab, there))
    else:
        for e, _ in about_the_same(ledger, entry, final["body"], files):
            if last_said(ledger, e["body"]) > final["seq"]:
                return told(None, f"a later answer is written up as F{e['body']['number']}")
    again = _repeated(ledger, asked.hash, files)
    if trial is None:
        wrong, again = unsound(chain, asked, limits)
        if wrong and there is not None and again and again["differ"]:
            there = revised(ledger, chain.lab, there["body"]["number"],
                            {"state": DOUBTED, "why": wrong, "by": None})  # fmt: skip
            return told(there, f"F{there['body']['number']} is in doubt: {wrong}", None,
                        write_files(ledger, chain.lab, there))  # fmt: skip
        if wrong:
            return told(None, wrong)
        now = step_took(ledger, question, asked.hash)
        left = limits.less(now[0] - began[0], now[1] - began[1])
        trial = trials.try_afresh(chain, asked, left)
    if there is not None:  # it was written up before there were any runs to try it on
        entry, note = _tried_later(chain, there, trial, again, asked)
        return told(entry, note, trial, write_files(ledger, chain.lab, entry))
    if trial.outcome == FAILED:
        _doubt(chain, entry, final, files, trial)
    if trial.outcome == FAILED or (trial.outcome == UNTRIED and trial.entry):
        _mark_changed(chain, entry)
        write_list(ledger, chain.lab)
        note = f"it did not hold: {trial.why}" if trial.outcome == FAILED else trial.why
        return told(None, note, trial)
    now, picture = going.as_answered(
        question, chain.experimenter(question, entry["body"]["records_file"], question.id), ledger,
        entry, chain.lab,
    )  # fmt: skip
    constants = None
    if asked.law:
        fit = next(e.fit for e in picture.standing if e.name == asked.law)
        reach = intervals(fit) | dict.fromkeys(only_bounded(fit), (None, None))
        constants = {name: [v, *reach[name]]
                     for name, v in zip(fit.param_names, fit.params, strict=True)}  # fmt: skip
    runs, amount = step_took(ledger, question, asked.hash)
    body = clean({
        "question": entry["hash"], "verdict": final["hash"], "law": asked.law,
        "constants": constants, "from": final["body"]["from"], "to": final["body"]["to"],
        "known_to": known_to(final["body"]), "rests_on": list(now.fits), "made_again": again,
        "trial": trial.told(), "took": {"runs": runs, question.meter: amount},
        "code": chain.provenance, "revision": 1, "state": STANDS,
    })  # fmt: skip
    # (looked up now, with what other commands have written while the fresh runs were made)
    with_it, mine = [], Said.of(final, constants, entry["body"]["spec"])
    for e, same in about_the_same(ledger, entry, final["body"], files):
        n, its = e["body"]["number"], _said(ledger, e)
        changed, doubted = _changed(ledger, entry, e), e["body"]["state"] != STANDS
        if same or changed:
            way = beside(mine, its, changed, doubted)
        elif why := against(_seen(final["body"]), its, alike=False):
            way = Beside("doubt", "other", f"{why}, by the typical value", why)
        else:
            continue  # the typical value is one thing, the plain average another
        if way.effect == "again":
            same, note = _the_same(chain, n, entry, final, asked, trial)
            settle(chain)
            return told(same, note, trial, write_files(ledger, chain.lab, same))
        with_it.append({"number": n, **asdict(way)})
    new = _put(ledger, chain.lab, lambda: {**body, "beside": with_it})
    settle(chain)
    _mark_changed(chain, entry)
    n = new["body"]["number"]
    chain.log(f"written up as F{n}")
    return told(new, f"written up as F{n}", trial, write_files(ledger, chain.lab, new))


def _before(body: dict) -> str:
    """What to say of a finding that was there already."""
    if body["state"] == STANDS:
        return "written up before"
    by = f" by F{body['by']}" if body["state"] == REPLACED and body.get("by") else ""
    return f"written up before; F{body['number']} is {body['state']}{by}: {body['why']}"


def _said(ledger: Ledger, finding: dict) -> Said:
    b = finding["body"]
    spec = ledger.get(b["question"])["body"]["spec"]
    return Said.of(ledger.get(b["verdict"]), b["constants"], spec)


def _seen(b: dict) -> list[dict]:
    """What a verdict has of every setting that was measured, for `against`: those it left out are
    among them."""
    rows = [*(b.get("measured") or []), *filter(None, [b.get("set_apart")])]
    return rows + [{"x": h.x, "y": None, "dead": True, "what": h.what} for h in holes_of(b)
                   if not (b.get("set_apart") and h.x == b["set_apart"]["x"])]  # fmt: skip


def owed(ledger: Ledger) -> list[tuple[dict, dict, dict]]:
    """What a finding was to do to an earlier one and has not done, since a stop came between or
    another command wrote at the same time: (the finding, what it says of the other, the other)."""
    now, out = latest(ledger), []
    marked = {(e["body"]["number"], e["body"].get("by")) for e in ledger.of("finding")}
    for n, new in sorted(now.items()):
        for told in new["body"].get("beside") or []:
            old = now.get(told["number"])
            if told["effect"] not in MARKS or old is None or (told["number"], n) in marked:
                continue
            if old["body"]["state"] == REPLACED:
                continue
            if last_said(ledger, old["body"]) < last_said(ledger, new["body"]):
                out.append((new, told, old))
    return out


def settle(chain) -> None:
    """Every finding does to the earlier ones what it was to do (`owed`)."""
    ledger = chain.ledger
    for new, told, old in owed(ledger):
        out = revised(ledger, chain.lab, old["body"]["number"], {
            "state": MARKS[told["effect"]], "by": new["body"]["number"], "since": new["time"],
            "why": told["old"],
        })  # fmt: skip
        write_files(ledger, chain.lab, out)


def _the_same(chain, n: int, entry, final, asked, trial: Trial) -> tuple[dict, str]:
    """The same answer again. The finding keeps count of it, with its trial; one that did not stand
    does so again when this one held, or cannot be tried."""
    ledger = chain.ledger
    runs, amount = step_took(ledger, asked.question, asked.hash)
    this = {"question": entry["hash"], "verdict": final["hash"], "time": final["time"],
            "runs": asked.runs, "trial": trial.told(), "law": asked.law,
            "took": {"runs": runs, asked.question.meter: amount},
            "from": final["body"]["from"], "to": final["body"]["to"]}  # fmt: skip
    sure = trial.outcome == HELD or not trial.possible
    was = latest(ledger)[n]["body"]

    def more(b: dict) -> dict:
        out = {"asked_again": [*(b.get("asked_again") or []), this]}
        newer = latest(ledger)[n]["seq"] > final["seq"]  # than this answer: it was not weighed here
        if b["state"] in (DOUBTED, EARLIER) and sure and not newer:
            out |= {"state": STANDS, "why": None, "by": None}
        return out

    new = revised(ledger, chain.lab, n, more)
    law = new["body"]["law"]
    same = "the same answer again" if asked.law == law else f"it goes with {law}"
    if was["state"] == STANDS:
        return new, f"F{n} stands: {same}"
    if new["body"]["state"] == STANDS:
        held = ", and fresh runs agree" if trial.outcome == HELD else ""
        return new, f"F{n} stands again: {same}{held}"
    return new, f"F{n} is {new['body']['state']}: {same}, and it was not tried on fresh runs"


def _tried_later(chain, there: dict, trial: Trial, again: dict | None, asked) -> tuple[dict, str]:
    """A finding that was written up without a trial, and has had one now."""
    ledger, n = chain.ledger, there["body"]["number"]
    if trial.outcome == UNTRIED:
        return there, f"F{n} was not tried: {trial.why}"
    runs, amount = step_took(ledger, asked.question, asked.hash)

    def more(b: dict) -> dict:
        out = {"trial": trial.told(), "took": {"runs": runs, asked.question.meter: amount},
               "made_again": again or b.get("made_again")}  # fmt: skip
        if trial.outcome == FAILED and b["state"] == STANDS:
            out |= {"state": DOUBTED, "why": trial.why, "by": None}
        return out

    new = revised(ledger, chain.lab, n, more)
    if trial.outcome == FAILED:
        entry = ledger.get(asked.hash)
        files = chain.given(entry)["files"]
        _doubt(chain, entry, chain.final(entry), files, trial, but=n)
    state = "" if new["body"]["state"] == STANDS else f"; it is {new['body']['state']}"
    return new, f"F{n}: {trial.why}{state}"


def _doubt(chain, entry: dict, final: dict, files, trial: Trial, but: int | None = None) -> None:
    """Fresh runs that failed an answer speak against every finding that says the same there."""
    ledger = chain.ledger
    told = trials.past(ledger, entry["hash"])[1]
    for e, same in about_the_same(ledger, entry, final["body"], files):
        n = e["body"]["number"]
        if e["body"]["state"] != STANDS or n == but:
            continue
        if last_said(ledger, e["body"]) > trial.entry["seq"]:
            continue  # it has come out the same again since then
        if why := against(told["settings"], _said(ledger, e), same):
            why = f"in {count(trial.runs, 'fresh run')} made to try the same answer, {why}"
            new = revised(ledger, chain.lab, n, {"state": DOUBTED, "why": why, "by": None})
            chain.log(f"F{n} is in doubt: {why}")
            write_files(ledger, chain.lab, new)


def _mark_changed(chain, entry: dict) -> Written | None:
    """Every finding that rests on runs which came out otherwise when this question was asked is of
    an earlier version of the experiment, whatever it is about."""
    ledger, last = chain.ledger, None
    for n, e in latest(ledger).items():
        if e["body"]["state"] in (REPLACED, EARLIER) or e["body"]["question"] == entry["hash"]:
            continue
        if last_said(ledger, e["body"]) > entry["seq"]:
            continue
        if why := _changed(ledger, entry, e):
            new = revised(ledger, chain.lab, n, {
                "state": EARLIER, "why": why, "by": None, "since": entry["time"],
            })  # fmt: skip
            chain.log(f"F{n} is {EARLIER}: {why}")
            last = Written(new, f"F{n} is {EARLIER}: {why}",
                           files=write_files(ledger, chain.lab, new))  # fmt: skip
    return last


def _cast_doubt(chain, asked, entry: dict, final: dict, files: str | None) -> Written | None:
    """A question that came to no answer, and what it says against earlier findings."""
    ledger, b = chain.ledger, final["body"]
    last = _mark_changed(chain, entry)
    if b.get("from") is None or not b.get("measured"):
        return last
    mine = Said.of(final, None, entry["body"]["spec"])
    for e, same in about_the_same(ledger, entry, b, files):
        n, old = e["body"]["number"], _said(ledger, e)
        if e["body"]["state"] != STANDS or last_said(ledger, e["body"]) > final["seq"]:
            continue
        why = against(_seen(b), old, same)
        inside = old.low <= mine.low and mine.high <= old.high
        if not why and same and inside and old.law in mine.tried and old.law not in mine.standing:
            why = f"{old.law} is ruled out"
        if why:
            why = f"asked again ({count(asked.runs)} more), {why}"
            new = revised(ledger, chain.lab, n, {
                "state": DOUBTED, "why": why, "by": None, "since": final["time"],
            })  # fmt: skip
            chain.log(f"F{n} is in doubt: {why}")
            last = Written(new, f"F{n} is in doubt: {why}",
                           files=write_files(ledger, chain.lab, new))  # fmt: skip
    return last


# ---- the files -----------------------------------------------------------------------------------


def _name(ledger: Ledger, body: dict) -> str:
    asked = ledger.get(body["question"])["body"]["id"]
    return f"F{body['number']}-{asked.removesuffix('.go').replace('.go.', '.')}"


def _made(ledger: Ledger, body: dict, lab: Path) -> tuple[str, str]:
    return render(ledger, body, lab), chart_for(ledger, body, lab)


def _put(ledger: Ledger, lab: Path, now: Callable[[], dict]) -> dict:
    """An entry of the ledger for a finding as it is now, with what its text and chart come to.
    `now` gives it, and a new one gets its number, once all that other commands have written is read
    and while none can write."""

    def written() -> dict:
        body = now()
        whole = {**body, "number": body.get("number") or max(latest(ledger), default=0) + 1}
        whole["file"] = f"findings/{_name(ledger, whole)}.md"
        whole = json.loads(canonical(whole))  # as it will be read back
        text, chart = _made(ledger, whole, lab)
        return {**whole, "text_sha256": sha256_text(text),
                "chart_sha256": sha256_text(chart) if chart else None}  # fmt: skip

    return ledger.append("finding", written)


def revised(ledger: Ledger, lab: Path, n: int, change: dict | Callable[[dict], dict]) -> dict:
    """A finding's next entry. `change`: what is new about it, or what gives that from the finding
    as it is at that moment."""

    def now() -> dict:
        body = latest(ledger)[n]["body"]
        body = {k: v for k, v in body.items() if not k.endswith("_sha256")}
        new = change(body) if callable(change) else change
        return {**body, "revision": body["revision"] + 1, **new}

    return _put(ledger, lab, now)


def _as_written(path: Path, digest: str | None) -> bool:
    if digest is None:
        return not path.is_file()
    return path.is_file() and sha256_text(path.read_bytes()) == digest


def write_files(ledger: Ledger, lab: Path, entry: dict) -> dict[str, Path]:
    """The finding, its chart and the list of all findings. Files that are as they were written are
    left alone. When one is not, and the text made now is another (by a later version of this
    package, or in another folder), that is a new writing, with an entry of its own."""
    path = lab / entry["body"]["file"]
    path.parent.mkdir(parents=True, exist_ok=True)
    chart = path.with_suffix(".svg")
    body = entry["body"]
    if not (_as_written(path, body["text_sha256"]) and _as_written(chart, body["chart_sha256"])):
        text, drawn = _made(ledger, body, lab)
        if sha256_text(text) != body["text_sha256"] or (drawn and sha256_text(drawn)) != (
            body["chart_sha256"] or ""):  # fmt: skip
            body = revised(ledger, lab, body["number"], {})["body"]
            text, drawn = _made(ledger, body, lab)
        path.write_bytes(text.encode())
        if drawn:
            chart.write_bytes(drawn.encode())
    out = {"file": path, **({"chart": chart} if body["chart_sha256"] else {})}
    return {**out, "list": write_list(ledger, lab)}


def to_list(ledger: Ledger) -> bool:
    """Whether there is anything to list: a finding, or an answer that did not hold."""
    fresh = {q["hash"] for q in ledger.questions() if q["body"].get("fresh")}
    return bool(ledger.of("finding")) or any(
        v["body"].get("question") in fresh and v["body"]["verdict"] == FAILED
        for v in ledger.of("verdict")
    )


def _list(lab: Path) -> Path:
    return lab / "findings" / "README.md"


def write_list(ledger: Ledger, lab: Path) -> Path:
    path = _list(lab)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(register(ledger, latest(ledger)).encode())
    return path


# ---- checking ------------------------------------------------------------------------------------


def check(ledger: Ledger, lab: Path) -> tuple[list[str], list[str]]:
    """(problems, warnings) with the findings of a ledger: what each rests on is there, came before
    it, and says what the finding says; no number is used twice, and what one does to another was
    done; and the files are what was written."""
    problems, warnings, numbers = [], [], {}
    for e in ledger.of("finding"):
        b = e["body"]
        where = f"finding F{b['number']} (entry {e['seq']})"
        if numbers.setdefault(b["number"], b["question"]) != b["question"]:
            problems.append(f"{where}: its number belongs to another finding")
        try:
            verdict, asked = ledger.get(b["verdict"]), ledger.get(b["question"])
            trial = ledger.get(b["trial"]["question"]) if b["trial"].get("question") else None
        except (KeyError, LedgerError) as exc:
            problems.append(f"{where}: cites a missing entry ({exc})")
            continue
        v = verdict["body"]
        fit = (v.get("constants") or {}).get("params") or {}
        close = all(
            abs(c[0] - fit[k]) <= 1e-3 * max(abs(c[0]), (c[2] or 0) - (c[1] or 0))
            for k, c in (b["constants"] or {}).items() if k in fit and None not in (c[0], fit[k])
        )  # fmt: skip
        answered = v.get("final") and v.get("verdict") in (going.FOUND, going.KNOWN)
        same = [v.get(k) for k in ("question", "law", "from", "to")] == [
            asked["hash"], b["law"], b["from"], b["to"]]  # fmt: skip
        if not answered or not same or not close or known_to(v) != b["known_to"]:
            problems.append(
                f"{where}: the verdict it cites (entry {verdict['seq']}) says otherwise"
            )
        if max(verdict["seq"], asked["seq"], trial["seq"] if trial else 0) > e["seq"]:
            problems.append(f"{where}: was written before what it rests on")
        if trial is not None:
            told = trials.past(ledger, trial["body"]["parent"])[1]
            if told is None or told["verdict"] != b["trial"]["outcome"]:
                problems.append(
                    f"{where}: its fresh runs (entry {trial['seq']}) did not come out so"
                )
    now = latest(ledger)
    done = {"replaced": "replaced by", "doubt": "put in doubt by",
            "earlier": "marked as of an earlier version by"}  # fmt: skip
    for new, told, old in owed(ledger):
        warnings.append(f"F{old['body']['number']} was to be {done[told['effect']]} F"
                        f"{new['body']['number']}: `lab writeup` does it")  # fmt: skip
    known = set()
    for n, e in now.items():
        b, path = e["body"], lab / e["body"]["file"]
        files = [(path, b["text_sha256"])]
        files += [(path.with_suffix(".svg"), b["chart_sha256"])] if b["chart_sha256"] else []
        known |= {f.name for f, _ in files}
        for file, digest in files:
            if not file.is_file():
                warnings.append(f"{file.name} is missing: `lab writeup F{n}` makes it again")
            elif not _as_written(file, digest):
                warnings.append(f"{file.name} is not as it was written (entry {e['seq']}): `lab "
                                f"writeup F{n}` makes it again")  # fmt: skip
    for file in sorted((lab / "findings").glob("F*.*")):
        if file.name not in known:
            warnings.append(f"{file.name} is in no entry of the ledger (were entries cut off its "
                            "end?)")  # fmt: skip
    if to_list(ledger) and not _as_written(_list(lab), sha256_text(register(ledger, now))):
        warnings.append("findings/README.md is not the list that the ledger gives: `lab writeup` "
                        "writes it again")  # fmt: skip
    return problems, warnings
