"""An answer of `lab go`, tried on runs that no part of it has seen.

**Where.** Up to five settings that nothing was measured at (ten, for an outcome that repeats
exactly): first those that somebody expects something of (`[[expect]]` with `at`), two at the most;
then, one after another, the furthest there is from those that were measured and from the others: of
the question's menu, or half-way between two that were measured. (Straight lines from one measured
setting to the next are tried where y goes furthest between two as well, every other time.) None of
them between two settings over which the answer leaves open how y goes, whoever expects something
there. Where there are none left, new runs at settings measured before. **How many.** A quarter as
many runs as the answer rests on, shared out as the settings around each of them had theirs, or as
many as what is left pays for, the furthest settings first; from three settings up.

**What is judged is what the answer claims**, and what it says of each setting is in the ledger
before the runs are made:

- a law that was *named* has to fit all the fresh runs together, at the question's `alpha`. For an
  outcome that repeats exactly it has to give every one of them, as it gave every one before;
- when y is said to be *known* to so much, no fresh setting may show it further off than that,
  beyond what its own runs leave open. Whether the laws that stand fit the fresh runs as well is
  told beside it, and does not decide. That is so too when no law fits and straight lines from one
  measured setting to the next say what y is (`research_loop.joined`). Where those leave open how y
  goes, or the laws do because it jumps there, nothing is claimed, and nothing is tried;
- a setting where the fresh runs give no number, or (for an answer on the log scale) a value that is
  not above zero, speaks against either: there is something in the range that the answer does not
  know of. That is, when more runs fail there than chance has it, going by how often runs failed
  where the answer comes from; until that can be told a few more are made there.

The runs of one round may share an error that those of another do not. An experiment that is said to
repeat has none; for any other, as large a one is allowed for as the rounds before leave room for,
whether or not it showed (`scatter.judge`).

The trial is a question of its own in the ledger, `<id>.fresh`, with a plan, predictions, runs and
a verdict, so `lab verify` checks its order like any other. One that was stopped is carried on when
what may be spent pays for the rest of it, and is otherwise left as it is. When what may be spent
ends before three settings were measured, or not one fresh run gives a number, it says nothing of
the answer, and another may be made later, at other settings than those that gave none."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from scipy import stats

from research_loop import go as going
from research_loop.analysis import open_by, prediction_body, runs_of, unsaid, usable
from research_loop.answer import budget, count, miss, number, reading, share
from research_loop.answer import settings as at_settings
from research_loop.experiment import Observation, observe
from research_loop.joined import JOINED, Joined
from research_loop.picture import FLOOR, RIGHT
from research_loop.provenance import Watch
from research_loop.question import Question, tidy, xkey
from research_loop.scatter import errors_of
from research_loop.taken import LOST

SETTINGS, EXACT = 5, 10
LEAST = 3
QUARTER = 0.25
EXPECTED = 2  # settings that somebody expects something of, among them
ONCE_MORE = 5  # the most runs added where the first gave no number

HELD, FAILED, UNTRIED = "held", "failed", "not tried"


@dataclass
class Trial:
    outcome: str
    why: str  # as a sentence goes on: "40 fresh runs at 5 settings came out as ..."
    entry: dict | None = None  # its question's entry in the ledger, when runs were made
    runs: int = 0
    amount: float = 0.0  # what they took: seconds, or money
    possible: bool = True  # whether more runs could still try it
    now: tuple[int, float] = (0, 0.0)  # what of that was made and taken by this very call
    at: tuple[float, ...] = ()  # the settings at which runs gave a number

    def told(self) -> dict:
        """What a finding keeps of it."""
        return {
            "outcome": self.outcome, "why": self.why, "runs": self.runs, "possible": self.possible,
            "question": self.entry and self.entry["hash"],
        }  # fmt: skip


# ---- where, and how many -------------------------------------------------------------------------


def expected_at(question: Question, low: float, high: float) -> list[float]:
    """The settings inside a range that somebody expects something of, where they can be
    measured."""
    some = [tidy(float(e["at"])) for e in question.expect if "at" in e]
    fits = lambda x: question.range is not None and question.snap(x) == x  # noqa: E731
    return [x for x in dict.fromkeys(some) if low <= x <= high and fits(x)]


def unseen(
    now: going.Going, most: int, dead: set[float] = frozenset(), lines: Joined | None = None,
    over: Sequence[Sequence[float]] = (),
) -> list[float]:  # fmt: skip
    """Up to `most` settings that nothing was measured at: those that somebody expects something
    of, and then the furthest from any that was first. `dead`: where earlier trials of the same
    answer got no number. `lines`: those that say what y is, when no law does; only settings that
    they say anything of are of use then, and how far one is from another goes by them. `over`:
    the stretches between two settings that the answer leaves open."""
    measured, menu = now.taken.settings(), now.menu
    free = {x for x, usable in zip(menu.settings, now.free(now.apart), strict=True) if usable}
    wanted = [x for x in expected_at(now.question, menu.low, menu.high) if x != now.apart]
    if now.question.range is not None:
        free |= {now.middle(a, b) for a, b in pairwise(measured)} - {None}
        free |= set(wanted)
    free -= {*now.taken.at, *now.aside, *dead, *(x for x in now.before.at if now.before.dead(x))}
    free = {x for x in free if not unsaid(over, x) and (lines is None or lines.claims(x))}
    if kind := now.dead_kind():  # the answer knows of those, and nothing new would be found there
        free = {x for x in free if now.place(x) % kind[0] != kind[1]} or free
    place, span = menu.at, float(menu.where[-1] - menu.where[0]) or 1.0
    if lines is not None:
        place, span = lines.place, lines.place(menu.high) - lines.place(menu.low)
    chosen = [x for x in wanted if x in free][: min(EXPECTED, most)]
    free, asked = free - set(chosen), len(chosen)
    while free and len(chosen) < most:
        there = sorted(x for x in (*measured, *chosen) if lines is None or lines.inside(x))
        near = np.array([place(x) for x in there])

        def steep(x: float) -> float:
            """How far y goes between the two around a setting, for one half-way between them."""
            i = int(np.searchsorted(near, place(x)))  # noqa: B023
            if not 0 < i < len(there):  # noqa: B023
                return 0.0
            a, b = there[i - 1 : i + 1]  # noqa: B023
            part = (place(x) - place(a)) / (place(b) - place(a))
            return round(lines.rise(a, b) * min(part, 1 - part), 9)

        far = {x: round(np.min(np.abs(near - place(x))) / span, 9) for x in free}
        way = {x: 0.0 for x in free}
        if lines is not None and (len(chosen) - asked) % 2 == 0:
            way = {x: steep(x) for x in free}
        best = max(sorted(free), key=lambda x: (way[x], far[x]))  # noqa: B023
        chosen.append(best)
        free.remove(best)
    return chosen


def batch_for(
    now: going.Going, picture, dead: set[float] = frozenset(), lines: Joined | None = None,
    over: Sequence[Sequence[float]] = (),
) -> tuple[dict[float, int], str]:  # fmt: skip
    """(the runs at each setting, "") or ({}, why there can be none). `lines` and `over` as in
    `unseen`."""
    exact, measured = picture.repeats, now.taken.settings()
    chosen = unseen(now, EXACT if exact else SETTINGS, dead, lines, over)
    if exact:
        if not chosen:
            some = " that it says anything of" if over else ""
            return {}, (f"every setting there is{some} was measured ({len(measured)} of them), and "
                        "each gives the same every time")  # fmt: skip
        batch = dict.fromkeys(chosen, 1)
    else:
        known = [x for x in measured if x != now.apart]
        if lacking := SETTINGS - len(chosen):
            there = lines.knots if lines is not None else known
            places = np.linspace(0, len(there) - 1, min(lacking, len(there)))
            chosen += [there[i] for i in sorted({round(v) for v in places})]

        def nearby(x: float) -> float:
            sides = {*[v for v in known if v <= x][-1:], *[v for v in known if v >= x][:1]}
            return float(np.mean([now.taken.count(v) for v in sides]))

        share, many = {x: nearby(x) for x in chosen}, QUARTER * sum(picture.counts.values())
        batch = {x: max(2, round(many * n / sum(share.values()))) for x, n in share.items()}
    enough, least = min(LEAST, len(chosen)), 1 if exact else 2
    if now.limits.nothing:
        return {}, "nothing was left to spend on any"
    while batch and not now.covers(batch):
        if max(batch.values()) > least:
            batch = {x: max(least, int(0.8 * n)) for x, n in batch.items()}
        else:  # the dearest goes first, and among those that cost the same the one chosen last
            batch.pop(max(batch, key=lambda x: (now.cost(x), chosen.index(x))))
    if len(batch) < enough:
        left = budget(now.limits, now.question.money)
        return {}, f"{left} would not have paid for {enough} settings"
    return dict(sorted(batch.items())), ""


# ---- what is judged ------------------------------------------------------------------------------


def claimed(picture) -> list:
    """The laws that an answer speaks for: those that stand, or the one that comes near enough."""
    if picture.standing:
        return list(picture.standing)
    near = picture.closest()
    return [near[0]] if near else []


def lines_of(now: going.Going, picture, final: dict) -> Joined | None:
    """The straight lines that an answer goes by (`final`: its verdict's body), made again from
    the runs that it rests on; None when it goes by a law."""
    told = final.get("lines")
    return now.lines(picture, told["level"]) if told else None


def known_to(final: dict) -> float | None:
    """How well an answer says that y is known, as a share of it."""
    known, near = final.get("known_to"), final.get("closest")
    return known if known is not None else near["within"] if near else None


def failed_before(now: going.Going) -> list[int]:
    """[how many runs gave no number, of how many] at the settings where others did, among all that
    the answer rests on."""
    bad = made = 0
    for x in now.taken.at:
        if now.taken.good(x):  # (runs taken over that had failed are only in `before`)
            gone = now.before.failures(x) if x in now.before.at else 0
            bad, made = bad + now.taken.failures(x) + gone, made + now.taken.made(x) + gone
    return [bad, made]


def _by_chance(plan: dict) -> float:
    """How often a run may fail without that saying anything: a little more often than was seen,
    since a few runs cannot show that none ever will."""
    bad, made = plan.get("failed_before") or (0, 0)
    return min((bad + 1) / (made + 2), 0.99)


def _against(rows: list[dict], reasons: list[str]) -> str | None:
    """What the fresh settings that did not give what they should have say against the answer."""
    dead = [r["x"] for r in rows if r["dead"]]
    if dead:
        why = f": {reasons[0]}" if reasons else ""
        never = [r["x"] for r in rows if r["dead"] and not r["n"]]
        if never:
            return f"no run gave a number at {at_settings(never)}{why}"
        return f"too many runs gave no number at {at_settings(dead)}{why}"
    below = [r for r in rows if r["n"] and r["y"] is None]
    if below:
        r = below[0]
        return (f"at {at_settings([r['x'] for r in below])} there were runs that gave "
                f"{r['lowest']:.4g}, and the answer is for values above zero")  # fmt: skip
    return None


def _beside_it(plan: dict, rows: list[dict]) -> str:
    """What else is to be told of a trial: settings that it did not get to, or that gave nothing
    which says anything."""
    out = ""
    if plan.get("planned", 0) > len(rows):
        out += f" (of {plan['planned']} settings planned, when what could be spent ended)"
    if quiet := [r for r in rows if not r["n"] and not r["dead"]]:
        runs, (bad, made) = sum(r["made"] for r in quiet), plan.get("failed_before") or (0, 0)
        often = f"as {bad} of {made} had before" if bad else "too few to say anything by that"
        out += f"; {count(runs)} at {at_settings([r['x'] for r in quiet])} gave no number, {often}"
    return out


def judged(plan: dict, rows: list[dict], tests: list[dict], reasons: list[str]) -> dict:
    """What the fresh runs say of what was claimed: {"verdict", "why", "p", "judged_by", ...}.
    `plan`: `law`, the one that was named; `leader`, whose curve the answer gives; `claim`, how
    well y is said to be known; `planned`, at how many settings; `failed_before`, how many runs had
    failed of how many. `rows`: the settings that runs were made at."""
    law, leader, exact = plan["law"], plan["leader"], plan["exact"]
    good = [r for r in rows if r["n"]]
    made = sum(r["made"] for r in rows)
    told = f"{count(made, 'fresh run')} at {count(len(rows), 'setting')}"
    out, more = {"judged_by": law or leader, "p": None, "miss": None}, _beside_it(plan, rows)
    if len(rows) < min(LEAST, plan.get("planned", 0)):
        return {**out, "verdict": UNTRIED, "why": "what could be spent ended after "
                f"{told}, of {plan['planned']} planned"}  # fmt: skip
    if not good:
        why = f": {reasons[0]}" if reasons else ""
        return {**out, "verdict": UNTRIED, "why": f"none of {told} gave a number{why}"}
    odd = f"{told} came out otherwise than the answer had said"
    if against := _against(rows, reasons):
        return {**out, "verdict": FAILED, "why": f"{odd}: {against}"}
    worst = max(good, key=lambda r: abs(r["off"]))
    out["miss"] = {"x": worst["x"], "off": worst["off"]}
    way = "above" if worst["off"] > 0 else "below"
    far = f"{miss(worst['off'])} {way} it at {number(worst['x'])}"
    if exact:
        limit = RIGHT if law else max(plan["claim"] or 0.0, RIGHT)
        if beyond := [r for r in good if abs(r["off"]) > max(limit, r["room"])]:
            r = max(beyond, key=lambda r: abs(r["off"]))
            far = f"{miss(r['off'])} {'above' if r['off'] > 0 else 'below'} it at {number(r['x'])}"
            return {**out, "verdict": FAILED, "why": f"{odd}: {far}{more}"}
        how = "exactly as the answer had said they would" if abs(worst["off"]) <= RIGHT else (
            f"as the answer had said they would, to within {miss(worst['off'])}")  # fmt: skip
        return {**out, "verdict": HELD, "why": f"{told} came out {how}{more}"}
    test = next((t for t in tests if t["law"] == (law or leader)), None)
    out["p"] = test and test["p"]
    if law:
        if test is None or test["status"] == "untested":
            return {**out, "verdict": UNTRIED, "why": f"{told} gave nothing to judge by"}
        p = "" if test["p"] is None else f" (p = {test['p']:.2g})"
        if test["status"] == "rejected":
            return {**out, "verdict": FAILED, "why": f"{odd}{p}; the most, {far}{more}"}
        return {**out, "verdict": HELD, "why": f"{told} came out as the answer had said they "
                f"would{p}{more}"}  # fmt: skip
    # y is said to be known to so much: does any setting show it further off?
    beyond = [stats.t.sf((abs(r["d"]) - r["room"]) / r["error"], r["dof"]) for r in good]
    out["p_beyond"] = p = min(1.0, len(good) * float(min(beyond)))
    laws = [t for t in tests if t["law"] != JOINED]
    out["laws_rejected"] = bool(laws) and all(t["status"] == "rejected" for t in laws)
    claim = share(plan["claim"], plan["space"])
    if p < plan["alpha"]:
        i = int(np.argmin(beyond))
        x, off = good[i]["x"], good[i]["off"]
        way = "above" if off > 0 else "below"
        return {**out, "verdict": FAILED, "why": f"{odd}: {miss(off)} {way} it at {number(x)}, "
                f"where y was said to be known to {claim}{more}"}  # fmt: skip
    if any(abs(r["d"]) > r["room"] for r in good):
        return {**out, "verdict": HELD, "why": f"{told} came out up to {far}, which is no more "
                f"than their own scatter allows for beside the {claim} that y is said to be known "
                f"to{more}"}  # fmt: skip
    return {**out, "verdict": HELD, "why": f"{told} showed y no further from the answer than the "
            f"{claim} that it is said to be known to{more}"}  # fmt: skip


def would_show(plan: dict, rows: list[dict], tests: list[dict]) -> dict | None:
    """How far y would have had to be from what was said for these runs to show it four times in
    five, by the rule that judged them: as a share of y, at whichever one of the settings (`one`),
    and at all of them the same way (`all`, for a law that was named). When none was, only what is
    beyond the claim shows."""
    log, good = plan["space"] == "log", [r for r in rows if r["n"] and r.get("error")]
    if plan["exact"] or not good:
        return None
    if plan["law"]:
        test = next((t for t in tests if t["law"] == plan["law"]), {})
        told = {k: test.get(k) for k in ("one", "all")}
        if None in told.values():
            return None
    else:
        limit = [stats.t.isf(plan["alpha"] / len(good), r["dof"]) + stats.t.isf(0.2, r["dof"])
                 for r in good]  # fmt: skip
        told = {"one": max((r["room"] + n * r["error"]) / r["size"]
                           for n, r in zip(limit, good, strict=True)), "all": None}  # fmt: skip
    return {k: v if v is None or not log else math.expm1(min(v, 50.0)) for k, v in told.items()}


def _rows(plan: dict, said: dict, seen: dict, visit: float = 0.0) -> list[dict]:
    """Each fresh setting that runs were made at: what was said of it, and what came of it. `seen`:
    the observations, as the ledger has them."""
    space, log = plan["space"], plan["space"] == "log"
    kept = {float(r["x"]): Observation.from_json({**r, "complete": True}) for r in seen["rows"]}
    fine = usable([o for o in kept.values() if o.n], space)
    errors, dof = {}, {}
    if fine and not plan["exact"]:
        runs = runs_of(fine, space)
        se, free = errors_of(said, runs, visit)
        errors = dict(zip(runs.x.tolist(), se.tolist(), strict=True))
        dof = dict(zip(runs.x.tolist(), free.tolist(), strict=True))
    fails, among = _by_chance(plan), max(len(said["x"]), 1)
    out = []
    for i, x in enumerate(said["x"]):
        o, y0 = kept.get(float(x)), said["y"][i]
        got = [y for v, _, y in seen["taken"] if float(v) == float(x)]
        if not got:
            continue  # what could be spent had ended
        numbers, bad = [y for y in got if y is not None], sum(y is None for y in got)
        by_chance = stats.binom.sf(bad - 1, len(got), max(LOST, fails) if numbers else fails)
        row = {
            "x": float(x), "made": len(got), "n": len(numbers), "said": y0, "low": said["low"][i],
            "high": said["high"][i], "y": None, "lowest": min(numbers, default=None),
            "dead": bool(bad and by_chance < plan["alpha"] / among),
        }  # fmt: skip
        if o in fine:
            y = math.exp(o.log_mean) if log else o.y
            size = 1.0 if log else max(abs(y0), FLOOR * plan["largest"]) or 1.0
            d = o.centre(space) - said["centre"][i]
            row |= {"y": y, "d": d, "off": math.expm1(d) if log else d / size, "se": 0.0,
                    "size": size}  # fmt: skip
            if plan["exact"]:  # (as a picture has it: near zero, a share of what is not)
                row["off"] = (y - y0) / (max(abs(y), 0 if log else FLOOR * plan["largest"]) or 1.0)
                row["room"] = 4 * open_by(said, float(x), plan["largest"])  # (as `Going.judge`)
            else:
                claim = plan["claim"] or 0.0
                error = errors[float(x)]  # on the fit scale, as `d` and `room`
                row |= {"error": error, "se": error * y if log else error, "dof": dof[float(x)],
                        "room": math.log1p(claim) if log else claim * size}  # fmt: skip
        out.append(row)
    return out


# ---- the trials that there were ------------------------------------------------------------------


def _verdict(ledger, trial: dict) -> dict | None:
    mine = [v for v in ledger.of("verdict") if v["body"].get("question") == trial["hash"]]
    return mine[-1]["body"] if mine else None


def _made_in(ledger, trial: dict) -> list[dict]:
    """The observations of a trial."""
    return [e["body"] for e in ledger.of("observations") if e["body"]["question"] == trial["hash"]]


def _trials(ledger, question_hash: str) -> list[dict]:
    return [q for q in ledger.questions()
            if q["body"].get("fresh") and q["body"].get("parent") == question_hash]  # fmt: skip


def past(ledger, question_hash: str) -> tuple[dict | None, dict | None, dict | None]:
    """(the trial of a question's answer that said something, its verdict, one that was begun and
    can be carried on)."""
    done, verdict, begun = None, None, None
    for q in _trials(ledger, question_hash):
        told = _verdict(ledger, q)
        if told is None:  # (one whose question was left has its last measurement closed)
            begun = None if any(b["role"] == "stopped" for b in _made_in(ledger, q)) else q
        elif told["verdict"] in (HELD, FAILED):
            done, verdict = q, told
    return done, verdict, begun


def taken_so_far(ledger, question_hash: str, meter: str) -> tuple[int, float]:
    """The runs that all trials of a question's answer have made, and what those took."""
    made = [b for q in _trials(ledger, question_hash) for b in _made_in(ledger, q)]
    return sum(b["runs"] for b in made), math.fsum(
        v[0] for b in made for v in (b.get(meter) or {}).values()
    )


def _gave_none(ledger, question_hash: str) -> set[float]:
    """The settings at which no run of any trial of this answer has given a number."""
    runs: dict[float, list] = {}
    for q in _trials(ledger, question_hash):
        for b in _made_in(ledger, q):
            for x, _, y in b["taken"]:
                runs.setdefault(float(x), []).append(y)
    return {x for x, ys in runs.items() if all(y is None for y in ys)}


def recall(ledger, question, question_hash: str) -> Trial | None:
    """The trial that was made of a question's answer, if one said anything."""
    done, told, _ = past(ledger, question_hash)
    if done is None:
        return None
    return Trial(
        told["verdict"], told["note"], done, int(told["runs"]),
        float(told.get(question.meter) or 0), at=_looked_at(told.get("settings") or []),
    )  # fmt: skip


def _looked_at(rows: Sequence[dict]) -> tuple[float, ...]:
    return tuple(float(r["x"]) for r in rows if r["n"])


# ---- the trial -----------------------------------------------------------------------------------


def try_afresh(chain, asked, limits: going.Limits) -> Trial:
    """The trial of an answer (module docstring), within `limits`."""
    question, ledger = asked.question, chain.ledger
    entry = ledger.get(asked.hash)
    if (before := recall(ledger, question, entry["hash"])) is not None:
        return before
    if question.kind in ("table", "manual"):
        return Trial(UNTRIED, "its runs are rows of a file, and only a person can add to that",
                     possible=False)  # fmt: skip
    watch = Watch(question.experiment)
    files, was = watch(), chain.given(entry)["files"]
    if files is None and was is not None:
        return Trial(UNTRIED, "the experiment is not where it was when it was asked about")
    if files != was:
        return Trial(UNTRIED, "the experiment's files are not those that it was found with")
    begun = past(ledger, entry["hash"])[2]
    if limits.nothing and not begun:
        return Trial(UNTRIED, chain.nothing_to_spend)
    dead = _gave_none(ledger, entry["hash"])

    def put(seq: int, records: str) -> Trial:
        first = chain.experimenter(question, records, question.id)
        now, picture = going.as_answered(question, first, ledger, entry, chain.lab)
        now.limits, now.spent, now.amount = limits, 0, 0.0
        fitted, final, trial = list(now.fits), chain.final(entry), begun
        lines = picture and lines_of(now, picture, final["body"])
        over = final["body"].get("jumps") or []
        if picture is None or not (lines or claimed(picture)):
            return Trial(UNTRIED, "the answer names no curve to try", possible=False)
        if trial is None:
            batch, why = batch_for(now, picture, dead, lines, over)
            if not batch:
                return Trial(UNTRIED, why, possible=not why.startswith("every setting"))
            trial = ledger.append("question", {
                "id": f"{question.id}.fresh", "title": f"{question.heading()} (on fresh runs)",
                "spec": question.to_dict(), "parent": entry["hash"],
                "fresh": {"verdict": final["hash"], "runs": limits.runs, "minutes": limits.minutes,
                          "spend": limits.spend},
                "provenance": {**chain.provenance, "experiment_sha256": files,
                               "experiment_files": [str(f) for f in watch.files]},
                "records_file": records, "questions_asked_before": len(ledger.questions()),
            }, expect=seq)  # fmt: skip
        now.hash, now.records_file = trial["hash"], trial["body"]["records_file"]
        now.rounds, now.files, now.fingerprint = 1, files, watch
        now.experimenter = chain.experimenter(question, now.records_file, question.id)
        plan = next(iter(now.mine("plan")), None)
        if plan is None:
            batch, why = batch_for(now, picture, dead, lines, over)
            if not batch:
                return Trial(UNTRIED, why)
            leader = JOINED if lines else asked.law or claimed(picture)[0].name
            if picture.standing and not asked.law:
                leader = picture.leader.name
            plan = now.record("plan", {
                "round": 1, "step": "fresh runs", "why": "does it hold for runs that no part of "
                "the answer has seen?", "chosen": sorted(batch), "apart": now.apart, "aside": [],
                "runs": {xkey(x): n for x, n in batch.items()}, "fit_labels": picture.xs,
                **reading(now, picture), "law": asked.law, "leader": leader,
                "claim": known_to(final["body"]), "alpha": question.alpha,
                "level": now.tolerance, "planned": len(batch),
                "failed_before": failed_before(now),
            })  # fmt: skip
        body = plan["body"]
        batch = {float(x): int(n) for x, n in body["runs"].items()}
        made = chain.open_runs(trial)
        rest = dict(batch)
        for (x, _, _), _ in made:
            rest[float(x)] = rest.get(float(x), 0) - 1
        seen = now.mine("observations", part=1)
        if not seen and not now.covers({x: n for x, n in rest.items() if n > 0}):
            left = count(sum(n for n in rest.values() if n > 0))
            return Trial(UNTRIED, f"its trial was stopped, and {left} of it are still to be made")
        written = {e["body"]["law"] for e in now.mine("prediction")}
        if not now.mine("run_started"):
            if lines and JOINED not in written:
                now.record("prediction", {
                    "round": 1, "plan": plan["hash"], **lines.prediction(sorted(batch)),
                })  # fmt: skip
            for e in () if lines else claimed(picture):
                if e.name not in written:
                    now.record("prediction", {
                        "round": 1, "plan": plan["hash"],
                        **prediction_body(e.fit, sorted(batch), picture.rows, picture.space),
                    })  # fmt: skip
        registered = now.mine("prediction")
        parts = [_measured(chain, now, trial, batch, 1)]
        if more := _once_more(now, body, parts[0][1]["body"]):
            parts.append(_measured(chain, now, trial, more, 2))
        said = next(p["body"] for p in registered if p["body"]["law"] == body["leader"])
        seen = _together([o["body"] for _, o in parts])
        tests = now.judge(body, registered, seen, afresh=True)
        rows = _rows(body, said, seen, now.own_round(said.get("dispersion_design") or {}))
        verdict = judged(body, rows, tests, seen["reasons"])
        first, *other = [
            {"run_started": run["hash"], "heldout_observations": o["hash"]} for run, o in parts
        ]
        runs, amount = taken_so_far(ledger, entry["hash"], now.meter)
        now.record("verdict", {
            "round": 1, "verdict": verdict["verdict"], "note": verdict["why"], "law": asked.law,
            "final": True, "runs": sum(o["body"]["runs"] for _, o in parts),
            now.meter: math.fsum(v[0] for _, o in parts for v in o["body"][now.meter].values()),
            "tests": tests, **{k: v for k, v in verdict.items() if k not in ("verdict", "why")},
            "shows": would_show(body, rows, tests), "settings": rows, "reasons": seen["reasons"],
            "cites": {
                "predictions": [e["hash"] for e in registered], **first,
                **({"beside": other} if other else {}), "fit_observations": fitted,
                "plan": plan["hash"],
            },
        })  # fmt: skip
        return Trial(verdict["verdict"], verdict["why"], trial, runs, amount,
                     now=(now.spent, now.amount), at=_looked_at(rows))  # fmt: skip

    with np.errstate(all="ignore"):
        if begun:
            return put(begun["seq"], begun["body"]["records_file"])
        return chain.numbered(f"{question.id}.fresh", put)[0]


def _measured(chain, now, trial: dict, batch: dict[float, int], part: int) -> tuple[dict, dict]:
    """The run and observations entries of a part of a trial, made if they are not there. What was
    made of it before a stop counts towards the batch, and was paid for then."""
    there = now.mine("observations", part=part)
    if not there:
        made = [amount for _, w in chain.open_runs(trial) if (amount := w["amount"]) is not None]
        chain.log(f"trying the answer on {count(sum(batch.values()), 'fresh run')} at "
                  f"{at_settings(list(batch))}")  # fmt: skip
        before = now.spent, now.amount
        now.spent, now.amount = before[0] - len(made), before[1] - math.fsum(made)
        run, seen = now.measured("heldout", batch, part)
        now.absorb(seen)
        return run, seen
    run = next(e for e in now.mine("run_started", part=part))
    return run, there[0]


def _together(parts: list[dict]) -> dict:
    """The observations of a trial's parts as one."""
    taken = [t for b in parts for t in b["taken"]]
    by_x: dict[float, list[dict]] = {}
    for x, _, y in taken:
        by_x.setdefault(float(x), []).append({"y": y})
    reasons = dict.fromkeys(r for b in parts for r in b.get("reasons") or [])
    return {"rows": [{**observe(x, some).to_json(), "values": None}
                     for x, some in sorted(by_x.items())],
            "taken": taken, "reasons": list(reasons)}  # fmt: skip


def _once_more(now, plan: dict, seen: dict) -> dict[float, int]:
    """More runs where not one gave a number and that may be luck: as many as it takes to tell, a
    few at the most. None when nothing gave any."""
    numbers: dict[float, list] = {}
    for x, _, y in seen["taken"]:
        numbers.setdefault(float(x), []).append(y is not None)
    if now.mine("run_started", part=2):
        return {float(x): n for e in now.mine("run_started", part=2)
                for x, (_, n) in e["body"]["runs"].items()}  # fmt: skip
    if not any(any(got) for got in numbers.values()):
        return {}
    limit, fails = plan["alpha"] / plan["planned"], _by_chance(plan)
    enough = math.floor(math.log(limit) / math.log(fails)) + 1
    more = {x: min(enough - len(got), ONCE_MORE) for x, got in numbers.items()
            if not any(got) and len(got) < enough}  # fmt: skip
    return more if more and now.covers(more) else {}
