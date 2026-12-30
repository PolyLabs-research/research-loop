"""The text of a finding: what was found, for a reader who was not there.

Everything in it is worked out from the ledger, so it can be made again at any time and says nothing
that the ledger does not. It keeps apart what was measured, what follows if the law is right, what
was seen that is not part of it, and what nobody has looked at."""

from __future__ import annotations

import math
import os
import re
from collections.abc import Callable
from dataclasses import MISSING, fields
from pathlib import Path

from kepler import GROWTH_LAWS

from research_loop import expect
from research_loop.answer import (
    by_the_digit,
    count,
    how_well,
    listed,
    miss,
    not_judged,
    only_just,
    share,
    took,
    without_last_digits,
)
from research_loop.formula import evaluate
from research_loop.ledger import Ledger, LedgerError
from research_loop.question import Question, on_grid, step_of, tidy
from research_loop.report import _code, _short
from research_loop.taken import made_of, runs_in

HALF = math.log(2.0)
MANY = 50.0  # a power of x beyond this is told as it is, and not by what a doubling does


# ---- numbers and names ---------------------------------------------------------------------------


def number(x: float) -> str:
    """A setting exactly as it was used, its thousands apart from ten thousand up: 1950, 12,800."""
    return f"{x:,.12g}" if abs(x) >= 1e4 else f"{x:.12g}"


def percent(part: float) -> str:
    return f"{100 * part:.3g}%"


def plain(value: float | None, figures: int = 4) -> str:
    """A number in so many figures; with more than four, a whole one as it is."""
    if value is None or not math.isfinite(value):
        return "-"
    if figures > 4 and abs(value) < 1e9 and abs(value - round(value)) <= 1e-11 * abs(value):
        return f"{round(value):,}"  # (it may have come by way of a logarithm)
    if value == 0:
        return "0"
    place = figures - 1 - math.floor(math.log10(abs(value)))
    if abs(value) >= 1e7 or abs(value) < 1e-4:
        return f"{value:.{figures}g}"
    text = f"{round(value, place):,.{max(place, 0)}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def figure(value: float | None, half: float, more: int = 0) -> str:
    """A number in as many figures as `half`, half the width of its interval, warrants: two of
    those of `half`, or `more`."""
    if value is None or not math.isfinite(value):
        return "-"
    if value == 0:
        return "0"
    if not math.isfinite(half) or half <= 1e-9 * abs(value):  # the arithmetic's own error
        return plain(value, 6 + more)
    last = math.floor(math.log10(half)) - 1 - more  # the place of the last figure that is told
    size = max(abs(value), half)
    if size >= 1e7 or size < 1e-4:
        return f"{value:.{max(math.floor(math.log10(size)) - last, 0)}e}"
    return f"{round(value, -last):,.{max(-last, 0)}f}"


def between(told: list | tuple, more: int = 0) -> str:
    """A number with its 95% interval: "2.003 (1.995 to 2.011)". `more`: figures of the number
    beside those that its interval warrants."""
    value, low, high = told
    if low is None or high is None or not (math.isfinite(low) and math.isfinite(high)):
        return f"{plain(value, 4 + more)} (with no bound on it)"
    half = (high - low) / 2
    if half <= 1e-9 * abs(value):
        return plain(value, 6 + more)
    told = figure(value, _least(half, value), more)
    return f"{told} ({figure(low, half)} to {figure(high, half)})"


def give(value: float, error: float | None, more: int = 0) -> str:
    """A number with its standard error: "3.691 ± 0.055"."""
    if not error:
        return plain(value, 6 + more)
    return f"{figure(value, _least(error, value), more)} ± {figure(error, error)}"


def _alone(told: list | tuple, exact: bool, largest: float | None) -> list | tuple:
    """A number and its interval; of an outcome that repeats exactly the number alone: what its
    law is taken to be known to, a millionth, is nothing that was measured. (But a constant that
    such a y hardly hangs on is known less well, and that is told.) `largest`: the largest y."""
    if not exact or None in told:
        return told
    value, narrow = without_last_digits(*told, largest or 0.0)
    return [value] * 3 if narrow else [value, *told[1:]]


def _least(error: float, value: float) -> float:
    """What the figures of a number go by: its error, or its own size when that is the smaller (a
    constant that the data only bound is told as it was fitted, and not as 0)."""
    return min(error, abs(value)) or error


def _by(told: list, change: Callable[[float], float]) -> list:
    """A number and its interval, both taken through a function that rises or falls throughout."""
    if None in told:
        return [change(told[0]), None, None]
    try:
        value, one, other = (change(v) for v in told)
    except (OverflowError, ValueError, ZeroDivisionError):
        return [change(told[0]), None, None]
    return [value, min(one, other), max(one, other)]


def _text(words: str) -> str:
    """Somebody's own words as they are, for Markdown: nothing in them is markup."""
    return re.sub(r"([*_`\\<>\[\]#|])", r"\\\1", " ".join(str(words).split()))


def _name(words: str) -> str:
    """The name of x or y in a sentence, set apart from the words around it."""
    return f"*{_text(words)}*"


def _law(name: str) -> str:
    return f"`{name}`"


def _cell(words: str) -> str:
    return str(words).replace("|", "\\|").replace("\n", " ")


def _capital(words: str) -> str:
    return words[:1].upper() + words[1:]


def _stop(words: str) -> str:
    """A sentence with its end."""
    return words if words.endswith((".", "?", "!")) else f"{words}."


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    line = lambda cells: "| " + " | ".join(cells) + " |"  # noqa: E731
    return [line(head), line(["---"] * len(head)), *(line(row) for row in rows)]


# ---- what a law says -----------------------------------------------------------------------------


def in_plain_words(law: str, c: dict, x: str, y: str) -> str:
    """What a law says of y, with its constants (`c`: {name: [value, low, high]}); "" for the laws
    that are said by their formula."""
    if law == "linear":
        return (
            f"{y} is a straight line in {x}: each further 1 adds {between(c['a'])}, and at 0 the "
            f"line is at {between(c['b'])}."
        )
    if law == "logarithmic":
        each = between(_by(c["a"], lambda v: v * HALF))
        return f"{y} is a straight line in the logarithm of {x}: each doubling adds {each}."
    if law == "power":
        told = f"{y} goes as {x} to the power {between(c['b'])}"
        if max(abs(v) for v in c["b"] if v is not None) > MANY:
            return f"{told}."
        twice = between(_by(c["b"], lambda v: 2.0**v))
        return f"{told}: doubling {x} multiplies {y} by {twice}."
    if law == "exponential":
        way = "doubles" if c["b"][0] > 0 else "halves"
        sure = None not in c["b"] and c["b"][1] * c["b"][2] > 0  # else it may be that it does not
        rate = c["b"] if sure else [c["b"][0], None, None]
        every = between(_by(rate, lambda v: HALF / abs(v)))
        return f"{y} is an exponential in {x}: it {way} with every {every} more."
    if law == "relaxation":
        level, half = between(c["c"]), between(_by(c["tau"], lambda v: abs(v) * HALF))
        if c["tau"][0] <= 0:
            return (
                f"{y} leaves a level of {level} exponentially: its distance from there doubles "
                f"with every {half} of {x}."
            )
        return f"{y} settles at {level}: its distance from there halves with every {half} of {x}."
    if law == "shifted_power":
        how = "settles towards" if c["b"][0] < 0 else "starts from"
        return (
            f"{y} {how} {between(c['c'])}, and its distance from there goes as {x} to the power "
            f"{between(c['b'])}."
        )
    return ""


# ---- what the ledger has of it -------------------------------------------------------------------


class Story:
    """A finding with everything of the ledger that its text draws on, read once. Of what other
    questions did, only what was there when the answer was given."""

    def __init__(self, ledger: Ledger, body: dict, lab: Path) -> None:
        from research_loop.findings import holes_of, still_standing, tried
        from research_loop.report_go import _given

        self.ledger, self.body, self.lab = ledger, body, lab
        self.asked, self.verdict = ledger.get(body["question"]), ledger.get(body["verdict"])
        self.spec, self.final = self.asked["body"]["spec"], self.verdict["body"]
        self.given = _given(ledger, self.asked)  # as last written down
        self.law, self.exact = body["law"], bool(self.final.get("exact"))
        self.lines = self.final.get("lines")  # that say what y is, when no law does (`course`)
        self.scale = self.final.get("space") or "log"
        self.x, self.y = _name(self.spec["x"]), _name(self.spec["y"])
        self.group = self.spec["experiment"].get("group")
        self.seen = self.final.get("measured") or []
        self.standing = self.final.get("standing") or []
        self.right = still_standing(self.final) if self.exact else []  # laws that give it exactly
        self.largest = self.final.get("largest") or 0.0
        told = (body["constants"] or {}).items()
        self.constants = {name: _alone(c, self.exact, self.largest) for name, c in told}
        self.apart = self.final.get("set_apart")
        self.trial = tried(body)
        self.follows = self.asked["body"].get("follows")
        step = step_of(self.spec)
        self.step = step if step and len(self.spec.get("range") or ()) > 2 else None
        self.whose: dict[float, set[str]] = {}  # the questions that made the runs in `others`
        self.others = self._others()
        self.silent = self._silent(holes_of(self.final))
        self.left_out = sorted([*self.silent, *([float(self.apart["x"])] if self.apart else [])])

    # ---- where it holds --------------------------------------------------------------------------

    def where(self) -> str:
        """The settings that it speaks of: "*side* from 4 to 100 in steps of 2, for pine"."""
        low, high = self.body["from"], self.body["to"]
        told = f"{self.x} from {number(low)} to {number(high)}"
        told += f" in steps of {number(self.step)}" if self.step and self.step != 1 else ""
        return told + (f", for {_text(self.group)}" if self.group else "")

    def every_one(self) -> bool:
        """Whether every setting that there is in its range was measured."""
        return every_setting(self.spec, self.final)

    def table_alone(self) -> bool:
        """Whether it is about a finished table, which has no other settings than its own."""
        return self.spec["experiment"]["kind"] == "table" and not self.spec.get("range")

    def small(self) -> str:
        """What a share of y is one of, where y gets small: nothing to say on the log scale."""
        rows = [r["y"] for r in self.final.get("over_the_range") or [] if r["y"] is not None]
        least = 0.1 * self.largest
        if self.scale == "log" or not rows or min(rows) >= least or max(rows) <= -least:
            return ""
        where = "less" if min(rows) >= 0 else "nearer to zero"
        return f" (of {plain(least, 3)} where it is {where} than that)"

    def width(self, part: float) -> str:
        return f"{share(part, self.scale)}{self.small()}"

    # ---- what else was measured ------------------------------------------------------------------

    def _others(self) -> dict[float, list]:
        """Every run of the same experiment, made before the answer, that it does not speak of: at
        settings outside its range, or that are not among those it lists."""
        mine = {float(m["x"]) for m in self.seen}
        mine |= {float(self.apart["x"])} if self.apart else set()
        files = (self.asked["body"].get("provenance") or {}).get("experiment_sha256")
        out: dict[float, list] = {}
        for e in self._same_experiment():
            theirs = self.ledger.get(e["body"]["question"])["body"].get("provenance") or {}
            if files and theirs.get("experiment_sha256") != files:
                continue  # another version of it, and not the same y
            for x, y in self._runs(e):
                if x not in mine:
                    out.setdefault(x, []).append(y)
                    self.whose.setdefault(x, set()).add(e["body"]["question"])
        return dict(sorted(out.items()))

    def _silent(self, holes: list) -> dict[float, tuple[int, int]]:
        """{setting: (runs that gave no number, of how many)} for the settings in its range of which
        it says nothing for that: too many runs failed there, or all of them."""
        low, high, out = self.body["from"], self.body["to"], {}
        failures = {float(x): (n, of) for x, n, of in (
            (self.final.get("failures") or {}).get("at") or [])}  # fmt: skip
        for hole in holes:
            if not self.apart or hole.x != self.apart["x"]:
                out[hole.x] = failures.get(hole.x, (0, 0))
        for x, y in self.others.items():
            if low < x < high and all(v is None for v in y):
                bad, of = out.get(x, (0, 0))
                out[x] = (max(bad, len(y)), max(of, len(y)))
        return dict(sorted(out.items()))

    def _same_experiment(self, before: int | None = None) -> list[dict]:
        """The observations of this experiment that stood in the ledger before an entry."""
        files = (self.asked["body"].get("provenance") or {}).get("experiment_sha256")
        end = self.verdict["seq"] if before is None else before
        return [e for e in made_of(self.ledger, self.spec, files) if e["seq"] < end]

    def _runs(self, e: dict) -> list[tuple[float, float | None]]:
        try:
            return [(x, y) for x, _, y in runs_in(self.ledger, e, self.lab)]
        except (LedgerError, OSError, KeyError):
            return []

    # ---- before it, and after --------------------------------------------------------------------

    def runs_before(self) -> tuple[int, bool]:
        """(how many runs of the experiment there were when what is expected was first written
        down, whether the same question had been answered before)."""
        spec = self.spec
        first = next(
            q for q in self.ledger.questions()
            if q["hash"] == self.asked["hash"]
            or (q["body"].get("spec") or {}).get("expect") == spec.get("expect")
            and q["body"]["spec"]["experiment"] == spec["experiment"]
        )  # fmt: skip
        there = self._same_experiment(first["seq"])
        runs = sum(len(self._runs(e)) for e in there)
        rows = sum(n for _, n in (first["body"].get("going") or {}).get("rows_there") or [])
        asked = {e["body"]["question"] for e in there}
        answered = any(
            v["body"].get("question") in asked and v["body"].get("final")
            and v["body"]["verdict"] in ("found", "known")
            for v in self.ledger.of("verdict") if v["seq"] < first["seq"]
        )  # fmt: skip
        return max(runs, rows), answered

    def first_answer(self) -> str:
        """That an earlier answer to the same question did not hold, and what it was."""
        from research_loop.trial import past

        told = self.given.get("instead_of")
        if not told:
            return ""
        old = next(v for v in self.ledger.of("verdict") if v["body"].get("final")
                   and v["body"].get("question") == told["question"])  # fmt: skip
        law, trial = old["body"].get("law"), past(self.ledger, told["question"])[1]
        said = f"named {_law(law)}" if law else "named no law"
        return (
            f"This is the second answer to the question. The first, which {said}, did not hold "
            f"for fresh runs: {_text(trial['note'])}. Those runs are among the ones that this "
            "answer rests on."
        )

    def asked_with(self) -> dict:
        """What the command that asked this might spend: of an answer that took the place of one
        that did not hold, not what that one had left of it."""
        told = self.given.get("command") or (self.given.get("instead_of") or {}).get("given")
        return {**self.given, **{k: v for k, v in (told or {}).items() if v is not None}}


def every_setting(spec: dict, final: dict) -> bool:
    """Whether every setting that there is in the range of an answer was measured."""
    step = step_of(spec)
    if not step or final.get("from") is None:
        return False
    there = round((final["to"] - final["from"]) / step) + 1
    return len(final.get("measured") or []) >= there


def _samples(s: Story) -> str:
    """What y is at the bottom, in the middle and at the top of the range: at settings that it says
    something of, and for an outcome that repeats exactly at settings that were measured."""
    seen = {float(m["x"]): m["y"] for m in s.seen}
    near = (s.final.get("closest") or {}).get("within")
    rows = [r for r in s.final.get("over_the_range") or [] if r["y"] is not None]
    rows = rows or [{"x": x, "y": y, "low": None} for x, y in s.final.get("nearest") or []
                    if y is not None]  # fmt: skip
    rows = [r for r in rows if r["x"] not in s.left_out and (not s.exact or r["x"] in seen)]
    if len(rows) < 3:
        return ""
    some = [rows[0], rows[len(rows) // 2], rows[-1]]
    if s.exact:
        told = [plain(seen[float(r["x"])], 6) for r in some]
    elif rows[0]["low"] is None:  # by a law that comes near: in the figures that this warrants
        told = [figure(r["y"], 10 * near * abs(r["y"])) if near else plain(r["y"], 3) for r in some]
    else:
        told = [between((r["y"], r["low"], r["high"])) for r in some]
    return listed([f"{y} at {number(r['x'])}" for y, r in zip(told, some, strict=True)])


def _one_value(told: list, largest: float | None) -> str:
    """The value of y that fits every setting, with its interval; 0 for what is left of it by the
    arithmetic when every run gave 0."""
    least = 1e-12 * (largest or 0.0) or 1e-100
    return "0" if all(v is None or abs(v) < least for v in told) else between(told)


def _nearest(s: Story) -> str:
    """The law that an exact outcome goes by here, and how far it is off at the worst setting."""
    law = (s.final.get("constants") or {}).get("law")
    off = next((r.get("miss") for r in s.final.get("ranking") or [] if r["law"] == law), None)
    return f" The nearest, {_law(law)}, is off by up to {share(off)}." if off is not None else ""


def _rounded(s: Story) -> str:
    """That the law which comes nearest to an exact outcome is off by no more than rounding is."""
    if not s.exact:
        return ""
    fit = s.final["constants"]
    xs, seen = [float(m["x"]) for m in s.seen], [m.get("mean", m["y"]) for m in s.seen]
    told = [evaluate(fit["formula"], fit["params"], x) for x in xs]
    near = by_the_digit(xs, seen, told, _law(fit["law"]))
    return f" But {near}: that may be the law, and {s.y} rounded." if near else ""


def _exactly(s: Story) -> str:
    """Which laws give every outcome exactly, when they do and none of them could be named."""
    names = listed([_law(n) for n in s.right])
    if len(s.right) == 1:
        return f"{names} gives every one exactly, and could not be made sure enough to be named."
    return f"{names} give every one exactly: over these settings they are one and the same curve."


def answer(s: Story) -> str:
    """The finding in a sentence or two."""
    from research_loop import course

    if s.lines:
        return course.answer(s)
    known = s.body.get("known_to")
    if s.law == "constant":
        one = _one_value(s.constants["a"], s.largest)
        but = f" but {listed([number(x) for x in s.left_out], 6)}" if s.left_out else ""
        told = (f"There is no sign that {s.y} depends on {s.x}: one value, {one}, fits every "
                f"setting that was measured{but}.")  # fmt: skip
        rest = f" That is for {s.where()}."
        if not s.exact and s.final.get("width"):
            rest = (f" Whichever law or curve is right, {s.y} stays within "
                    f"{s.width(s.final['width'])} of it, for {s.where()}.")  # fmt: skip
        return f"**{told}**{rest}{_but(s, True)}"
    if s.law:
        fit = s.final["constants"]
        told = "" if fit.get("limit") else in_plain_words(s.law, s.constants, s.x, s.y)
        told = told or f"{s.y} is given by {_law(s.law)}, `y = {fit['formula']}` ({fit['words']})."
        curve = "" if s.law in s.spec["laws"] else (
            f" {_capital(_law(s.law))} is a plain curve that describes {s.y}: it is not one of the "
            "laws that were asked about, and there is no reason behind it.")  # fmt: skip
        return (f"**{_capital(told)}** That holds for {s.where()}, as far as it was measured"
                f"{_but(s) or '.'}{curve}")  # fmt: skip
    at = _samples(s)
    if s.exact and (s.every_one() or s.table_alone()):
        there = f", {at}" if at else ""
        head = f"**{_capital(s.y)} is known for {s.where()}, at every setting there is**: each was "
        head += f"measured{there}."
        if s.table_alone():
            head = (f"**{_capital(s.y)} is known at the {len(s.seen)} values of {s.x} that are in "
                    f"the table**{there}. Of any other it says nothing.")  # fmt: skip
        laws = _capital(_exactly(s)) if s.right else (
            f"No law gives them all.{_nearest(s)}{_rounded(s)}")  # fmt: skip
        return f"{head} {laws}"
    sure, at = f" to {s.width(known)}" if known else "", f": {at}" if at else ""
    head = f"**{_capital(s.y)} is known{sure} for {s.where()}**{at}{_but(s) or '.'}"
    if s.right:
        return f"{head} {_capital(_exactly(s))}"
    if s.standing:
        if len(s.standing) > 1 and s.exact:
            return (f"{head} No law gives it exactly: {len(s.standing)} laws and curves come near."
                    f"{_rounded(s)}")  # fmt: skip
        if len(s.standing) > 1:
            return f"{head} No single law is named: {len(s.standing)} laws and curves still stand."
        why = "comes near, and none gives it exactly" if s.exact else (
            "still stands, and it could not be made sure enough to be named")  # fmt: skip
        return f"{head} No law is named: only {_law(s.standing[0])} {why}.{_rounded(s)}"
    near = (s.final.get("closest") or s.final["constants"])["law"]
    return f"{head} That is by {_law(near)}, which comes that near and does not fit exactly."


def _but(s: Story, sentence: bool = False) -> str:
    """Where the answer does not hold inside its range, as part of what it says: the setting it
    leaves out, and those at which no run, or too few, gave a number."""
    a, out = s.apart, []
    if a:
        way = "above" if a["off"] > 0 else "below"
        out.append(f"not at {number(a['x'])}: {count(a['runs'])} there gave {plain(a['y'])}, "
                   f"{miss(a['off'])} {way} what the rest says, and what {s.y} does between "
                   f"{number(a['below'])} and {number(a['above'])} is not known")  # fmt: skip
    for some, how in (
        ({x: t for x, t in s.silent.items() if t[0] == t[1]}, "none of {} gave a number"),
        ({x: t for x, t in s.silent.items() if t[0] < t[1]}, "{} of {} gave no number"),
    ):
        if some:
            bad, of = sum(t[0] for t in some.values()), sum(t[1] for t in some.values())
            told = [count(of)] if bad == of else [f"{bad:,}", count(of)]
            out.append(f"nothing is known at {listed([number(x) for x in some], 6)}, where "
                       f"{how.format(*told)}")  # fmt: skip
    seen = {float(m["x"]): m["y"] for m in s.seen}
    for x, z in s.final.get("jumps") or []:
        out.append(f"between {number(x)} and {number(z)} {s.y} goes from {plain(seen[x], 3)} to "
                   f"{plain(seen[z], 3)}, and how is not known")  # fmt: skip
    if not out:
        return ""
    return f" But {'; and '.join(out)}." if sentence else f", but {'; and '.join(out)}."


# ---- the fresh runs ------------------------------------------------------------------------------


def _fresh(ledger: Ledger, trial: dict) -> tuple[list[dict], dict, dict]:
    """(each fresh setting with what was said and what came, the plan, the verdict)."""
    asked = trial.get("question")
    if not asked:
        return [], {}, {}
    mine = lambda kind: next(  # noqa: E731
        (e["body"] for e in reversed(ledger.of(kind)) if e["body"].get("question") == asked), {}
    )
    return mine("verdict").get("settings") or [], mine("plan"), mine("verdict")


def chart_for(ledger: Ledger, body: dict, lab: Path) -> str:
    """The question's own chart, with the fresh runs in it."""
    from research_loop.findings import tried
    from research_loop.report_go import chart_of

    fresh = [
        {"x": r["x"], "y": r["y"], "low": r["y"] - 2 * r["se"], "high": r["y"] + 2 * r["se"],
         "fresh": True}
        for r in _fresh(ledger, tried(body))[0] if r["y"] is not None
    ]  # fmt: skip
    return chart_of(ledger, body["question"], lab, fresh)


def _then(s: Story) -> str:
    """How well it fits, when that is only just, and what came of trying it: the last sentences of
    the first paragraph."""
    told = only_just(s.final)
    who = "That one value" if s.law == "constant" else (
        "It" if s.law or len(s.standing) == 1 else "The best of them")  # fmt: skip
    fits = f"{who} fits what was measured only just (p = {told['p']:.2g}). " if told else ""
    if s.trial["outcome"] == "not tried":
        return f"{fits}It was not tried on fresh runs: {_text(s.trial['why'])}."
    return f"{fits}Then {_text(s.trial['why'])}."


def _tried(s: Story) -> list[str]:
    lines = ["## Tried on fresh runs", ""]
    rows, plan, told = _fresh(s.ledger, s.trial)
    if not rows:
        more = (" So the one test that the loop's own search could not have flattered is still to "
                "be made.") if s.trial.get("possible", True) else ""  # fmt: skip
        return [*lines, f"It was not: {_text(s.trial['why'])}.{more}", ""]
    before = {float(m["x"]) for m in s.seen} | {
        x for e in s._same_experiment() for x, _ in s._runs(e)}  # fmt: skip
    new = {r["x"] for r in rows} - before
    where = "that had not been measured" if len(new) == len(rows) else (
        "(some had been measured before)" if new else "that had been measured before")  # fmt: skip
    by = f"{_law(told['judged_by'])} says" if told.get("judged_by") else "the answer says"
    said = f"what {'the lines say' if s.lines else by} of them"
    lines += [
        f"Once there was an answer, {count(sum(r['made'] for r in rows), 'more run')} were made at "
        f"{count(len(rows), 'setting')} {where}. They took no part in choosing the answer, and "
        f"{said} was written in the ledger first.", "",
        *_table(["Setting", "Runs", "Said beforehand", "Measured"], [
            [number(r["x"]),
             f"{r['made']:,}" + ("" if r["n"] == r["made"] else f", {r['made'] - r['n']:,} failed"),
             plain(_alone((r["said"], r["low"], r["high"]), True, s.largest)[0], 6) if s.exact
             else between((r["said"], r["low"], r["high"])),
             "no number" if not r["n"] else f"down to {plain(r['lowest'])}" if r["y"] is None else
             give(r["y"], None if s.exact else r["se"])] for r in rows
        ]), "", _capital(_text(s.trial["why"])) + ".",
    ]  # fmt: skip
    if told.get("laws_rejected") and s.standing:
        lines.append("None of the laws and curves that stood before fits these runs as well, so "
                     "what is said between the settings rests on how near they came.")  # fmt: skip
    alpha = plan.get("alpha", 0.01)
    if s.law and told.get("p") is not None:
        lines.append(f"(p is how often fresh runs would differ from a right answer by this much or "
                     f"more. Below {alpha:g}, the answer is taken to have failed.)")  # fmt: skip
    if (shown := told.get("shows")) and shown["one"] > 3:
        lines.append(f"So few runs would only have shown {s.y} to be several times off.")
    elif shown:
        all_ = f", or {miss(shown['all'])} off at all of them" if shown["all"] is not None else ""
        lines.append(
            f"Had {s.y} been about {miss(shown['one'])} off{s.small()} at any one of these "
            f"settings{all_}, they would have shown it four times in five or more."
        )
    if first := s.first_answer():
        lines += ["", first]
    return [*lines, ""]


# ---- the other parts -----------------------------------------------------------------------------


def _banner(s: Story) -> list[str]:
    body, then = s.body, "What follows is as it was written"
    first = next((e["seq"] for e in s.ledger.of("finding")
                  if e["body"]["number"] == body["number"]), None)  # fmt: skip
    asked = body["trial"].get("question")
    if first is not None and asked and s.ledger.get(asked)["seq"] > first:
        then += ", but for the fresh runs, which were made later"
    why = _text(body.get("why") or "")
    if body["state"] == "replaced":
        return [f"> **Replaced by F{body['by']}** ({body['since'][:10]}): {why}. {then}.", ""]
    if body["state"] == "in doubt":
        by = f"F{body['by']} says otherwise: " if body.get("by") else ""
        return [f"> **In doubt**: {by}{why}. {then}.", ""]
    if body["state"] == "of an earlier version":
        return [f"> **Of an earlier version** ({body['since'][:10]}): {why}. What follows is about "
                "the experiment as it was.", ""]  # fmt: skip
    return []


def _since(s: Story) -> list[str]:
    """What has come of asking again."""
    out, body, tables = [], s.body, []
    for a in body.get("asked_again") or []:
        here = [a["from"], a["to"]] == [body["from"], body["to"]]
        place = "" if here else f" for {s.x} from {number(a['from'])} to {number(a['to'])}"
        came = "it gave the same answer" if a["law"] == body["law"] else (
            f"no law was named, and {_law(body['law'])} still stands")  # fmt: skip
        told = a["trial"]["outcome"] != "not tried" and a["trial"] != s.trial  # (told below)
        tried = f"; {_text(a['trial']['why'])}" if told else ""
        out.append(f"Asked again on {a['time'][:10]}{place}, with {count(int(a['runs']))} beside "
                   f"those there were, {came}{tried}.")  # fmt: skip
        expected = s.ledger.get(a["verdict"])["body"].get("expected") or []
        if expected and expected != (s.final.get("expected") or []):
            tables += ["What was expected when it was asked again:", ""]
            tables += [*expectations(expected), ""]
    return [" ".join(out), "", *tables] if out else []


def _asked(s: Story) -> list[str]:
    span, given = s.spec.get("range"), s.asked_with()
    free = f"could choose any {s.x} on its menu"
    if span:
        top = _top(span, step_of(s.spec))
        steps = f" in steps of {number(s.step)}" if s.step and s.step != 1 else ""
        free += f", from {number(span[0])} to {number(top)}{steps},"
    if given["runs"] == 0:
        free = "had a finished table"
    lines = [
        "## What was asked", "", _stop(_text(s.asked["body"]["title"])),
        f"The loop {free} and was to name a law, or know {s.y} to {percent(given['tolerance'])} "
        "everywhere.",
    ]  # fmt: skip
    if s.follows:
        lines += ["", _capital(_raised(s))]
    if s.spec.get("note"):
        lines += ["", " ".join(str(s.spec["note"]).split())]
    told = s.final.get("expected") or []
    if not told and (before := _expected_before(s)):
        return [*lines, "", "What was expected was written down in the question before it, of all "
                "that it asked about, and came out like this there:", "", *before, ""]  # fmt: skip
    if not told:
        return [*lines, "", "Nothing was written down beforehand about what to expect.", ""]
    had, answered = s.runs_before()
    when = "before anything was measured" if not had else (
        f"when {count(had)} of this experiment had been made already"
        + (", and the question had been answered" if answered else ""))  # fmt: skip
    if s.spec["experiment"]["kind"] == "table":
        when = "when the table was there already"
    fresh = {r["x"]: r for r in _fresh(s.ledger, s.trial)[0]}
    told = expectations(told, fresh)
    return [*lines, "", f"What was expected, written down {when}:", "", *told, ""]


def _top(span: list[float], step: float | None) -> float:
    """The highest setting there is in a range."""
    if not step:
        return span[1]
    return on_grid(span[0], math.floor((span[1] - span[0]) / step + 1e-9), step)


def _raised(s: Story) -> str:
    """Which question this one comes from, and what came of that one."""
    before = s.ledger.get(s.follows["question"])
    came = next((v["body"] for v in s.ledger.of("verdict") if v["body"].get("final")
                 and v["body"].get("question") == before["hash"]), None)  # fmt: skip
    told = f"the loop asked this itself, because {s.follows['why']}. "
    told += f"The question before it was: {_stop(_text(before['body']['title']))}"
    if came:
        law = f" ({_law(came['law'])})" if came.get("law") else ""
        told += f" It came out {came['verdict']}{law}: {_text(came['note'])}."
    return told


def _expected_before(s: Story) -> list[str]:
    """What was expected in the question that this one follows from, and how it came out there."""
    if not s.follows:
        return []
    came = next((v["body"] for v in s.ledger.of("verdict") if v["body"].get("final")
                 and v["body"].get("question") == s.follows["question"]), {})  # fmt: skip
    return expectations(came["expected"]) if came.get("expected") else []


def expectations(told: list[dict], fresh: dict[float, dict] | None = None) -> list[str]:
    """What was expected and how it came out, as a table. `fresh`: what runs that were made
    afterwards gave, by setting."""
    head = ["Expected", "In numbers", "Came out", ""]
    rows = [_expectation(e, (fresh or {}).get(float(e.get("at", math.nan)))) for e in told]
    if any("sure" in e for e in told):
        head.insert(2, "How sure")
        for row, e in zip(rows, told, strict=True):
            row.insert(2, f"{e['sure']:g}%" if "sure" in e else "")
    return _table(head, rows)


def _expectation(e: dict, fresh: dict | None = None) -> list[str]:
    if "constant" in e:
        form = f"{e['constant']}: {expect.in_bounds(e)}"
    elif "at" in e:
        form = f"at {number(e['at'])}: {expect.in_bounds(e)}"
    else:
        form = f"the law is {_law(e['law'])}"
    came, close = e.get("came") or between((e["value"], e["low"], e["high"])), ""
    if e.get("close"):
        over = [v for v in expect.bounds_of(e) if e["low"] < v < e["high"]]
        over = f"{over[0]:,.12g}" if over else "a bound"
        close = ", but not for sure: " + (
            f"the interval reaches past {over}" if e["outcome"] == "held" else
            f"{over} is inside the interval")  # fmt: skip
    alone = ""
    if e.get("by_the_law") or e.get("by_the_lines"):
        by = "the law" if e.get("by_the_law") else "the lines"
        alone = f", by {by} alone: nobody measured there"
        if fresh and fresh["y"] is not None:
            alone = f", by {by}; the fresh runs gave {give(fresh['y'], fresh['se'])} there"
            (low, high), error = expect.bounds_of(e), 2 * (fresh["se"] or 0.0)
            if e["outcome"] == "held" and not low - error <= fresh["y"] <= high + error:
                close += ", and the fresh runs speak against it"
    elif e.get("by_its_runs"):
        alone = ", by the runs made there alone"
    return [_text(e["says"]), _cell(form), _cell(came) + alone, f"**{e['outcome']}**{close}"]


def _found(s: Story, picture: str | None) -> list[str]:
    from research_loop import course

    lines, fit = ["## What was found", ""], s.final.get("constants")
    if picture:
        said = f"{s.spec['y']} against {s.spec['x']}: what was measured, and what is said of it"
        lines += [f"![{_text(said)}]({picture})", ""]
    if s.lines:
        return [*lines, *course.found(s, _measured(s))]
    near = s.final.get("closest")
    if s.law:
        told = s.constants
        more, many = _figures(s, fit, lambda k, more: between(told[k], more))
        order = sorted(told, key=lambda k: _place(fit["formula"], k))
        some = fit.get("bounded") or []
        parts = ", ".join(
            f"{k} = {plain(told[k][0], many)} (only bounded)" if k in some
            else f"{k} = {between(told[k], more)}" for k in order)  # fmt: skip
        sure = "" if s.exact else " (95% intervals)"
        if s.exact and any(None not in v and v[1] < v[2] for k, v in told.items() if k not in some):
            sure = " (in brackets, from where to where it may be if y is known to a millionth)"
        lines.append(f"`y = {fit['formula']}` with {parts}{sure}.{_at_its_limit(s, fit)}")
        if (at := _samples(s)) and s.law != "constant":
            lines.append(f"That makes {s.y} {at}.")
    elif s.final.get("laws"):
        names, lead = [f["law"] for f in s.final["laws"]], _law(fit["law"])
        told, way = "", "comes nearest" if s.exact else "still stands"
        if s.right:
            way = "gives every one exactly"
        if len(names) > 1:
            told = "Near it, or on it: " if s.right else "Near it: " if s.exact else (
                "Still standing: ")  # fmt: skip
            told += f"{listed([_law(n) for n in names], 8)}. "
            way = way if s.exact else "leads"
        lines.append(
            f"{told}{lead} {way}, and {s.y} is given by it here: `y = {fit['formula']}` with "
            f"{_with(s, fit)}.{_at_its_limit(s, fit)}"
        )
    elif near:
        lines.append(
            f"{_law(near['law'])}, `y = {fit['formula']}` with {_with(s, fit)}, comes within "
            f"{s.width(near['within'])} of every setting that was measured, and does not fit "
            f"exactly.{_at_its_limit(s, fit)}"
        )
    lines += ["", *_measured(s)]
    if not s.exact and any(m.get("se") for m in s.seen):
        lines += ["", "± is one standard error: a margin of error is about twice that."]
    return [*lines, ""]


def _at_its_limit(s: Story, fit: dict) -> str:
    """What goes with the constants of a law that the data only bound: that they do, and where y
    goes from one setting to the next that there is all at once."""
    out = f" {_capital(fit['limit'])}." if fit.get("limit") else ""
    seen = {float(m["x"]): m["y"] for m in s.seen}
    for x, z in s.final.get("at_once") or []:
        out += (f" From {number(x)} to {number(z)}, the next setting there is, {s.y} goes at once "
                f"from {plain(seen[x], 3)} to {plain(seen[z], 3)}.")  # fmt: skip
    return out


def _with(s: Story, fit: dict) -> str:
    """The constants of a law that was not named, each with its standard error."""
    told, errors, some = fit["params"], fit.get("stderr") or {}, fit.get("bounded") or []
    say = lambda k, more: give(told[k], None if s.exact else errors.get(k), more)  # noqa: E731
    more, many = _figures(s, fit, say)
    return ", ".join(
        f"{k} = {plain(told[k], many)} (only bounded)" if k in some else f"{k} = {say(k, more)}"
        for k in sorted(told, key=lambda k: _place(fit["formula"], k))
    )


def _figures(s: Story, fit: dict, say: Callable[[str, int], str]) -> tuple[int, int]:
    """How many figures more than its error warrants each constant needs, for the formula with them
    as they are printed (`say`: one, with so many more) to follow the curve: they go together, and
    one that is rounded by itself can take the curve out of its own band; or away from what an exact
    outcome is, or by more than it says from a law that only comes near. And how many figures those
    need that the data only bound, three at the least: a step has to stay between the two settings
    that it is between."""
    rows = [(r["x"], (r["high"] - r["low"]) / 2) for r in s.final.get("over_the_range") or []
            if None not in (r["low"], r["high"])]  # fmt: skip
    if near := s.final.get("closest"):
        rows = [(x, near["within"] * max(abs(y), 0.1 * s.largest))
                for x, y in s.final.get("nearest") or [] if y is not None]  # fmt: skip
    params, some = fit["params"], fit.get("bounded") or []
    if None in params.values():
        return 0, 3

    def follows(told: dict, there: list, least: float) -> bool:
        ys = [(evaluate(fit["formula"], told, x), evaluate(fit["formula"], params, x), half)
              for x, half in there]  # fmt: skip
        # (no number comes of a formula whose exponential is beyond what one can hold)
        far = lambda b, half: max(0.1 * half, least * max(abs(b), 0.1 * s.largest))  # noqa: E731
        return all(b is None or (a is not None and abs(a - b) <= far(b, half)) for a, b, half in ys)

    more, rest = 0, [k for k in params if k not in some]
    if rows:
        told = lambda n: {k: float(say(k, n).split()[0].replace(",", "")) for k in rest}  # noqa: E731
        ways, least = range(7), 1e-4 if s.exact else 1e-9
        more = next((n for n in ways if follows({**params, **told(n)}, rows, least)), 7)
    seen = [(float(m["x"]), 2 * (m.get("se") or 0.0)) for m in s.seen]
    short = lambda n: {k: float(plain(params[k], n).replace(",", "")) for k in some}  # noqa: E731
    enough = (n for n in range(3, 13) if follows({**params, **short(n)}, rows + seen, 1e-5))
    return more, next(enough, 13) if some else 3


def _place(formula: str, name: str) -> int:
    found = re.search(rf"\b{re.escape(name)}\b", formula)
    return found.start() if found else len(formula)


def _measured(s: Story) -> list[str]:
    final, log = s.final, s.scale == "log"
    said = {float(b["x"]): b for b in final.get("over_the_range") or []}
    if s.lines and s.exact:  # (they go through every one of them)
        said = {}
    near = {float(x): {"y": v} for x, v in final.get("nearest") or []}
    lead = (final.get("constants") or {}).get("law") or final.get("leader")
    head = [
        _text(s.spec["x"]),
        "Runs",
        "Measured" + (" (geometric mean)" if log and not s.exact else ""),
    ]
    if said or near:
        own = s.law and s.law in s.spec["laws"]
        band = "" if s.exact or near else ", with its 95% band" if own else (
            ", with the 95% band of all that stand")  # fmt: skip
        head.append("By the lines, with what the runs leave open (95%)" if s.lines else
                    f"By {_law(lead)}{band}")  # fmt: skip
    rows = []
    for m in s.seen:
        row = [number(m["x"]), f"{m['runs']:,}", give(m["y"], None if s.exact else m["se"])]
        if said or near:
            b = (said or near).get(float(m["x"])) or {"y": None}
            sure = said and not s.exact and b["y"] is not None
            alone = _alone((b["y"], b.get("low"), b.get("high")), s.exact, s.largest)[0]
            row.append(between((b["y"], b["low"], b["high"])) if sure else
                       plain(alone, 6 if s.exact else 4))  # fmt: skip
        rows.append(row)
    out = _table(head, rows)
    if s.apart:
        out += ["", f"Left out: {number(s.apart['x'])}, which gave {plain(s.apart['y'])} over "
                f"{count(s.apart['runs'])}."]  # fmt: skip
    if s.silent:
        told = [f"{number(x)} ({bad:,} of {count(of)})" for x, (bad, of) in s.silent.items()]
        out += ["", f"Left out, since runs gave no number there: {listed(told, 8)}."]
    return out


def _elsewhere(s: Story) -> list[str]:
    """What was measured before the answer, and that it does not speak of."""
    out, low, high = [], s.body["from"], s.body["to"]
    for text, some in (
        (f"below {number(low)}", {x: v for x, v in s.others.items() if x < low}),
        (f"above {number(high)}", {x: v for x, v in s.others.items() if x > high}),
        ("at other settings in the range", {x: v for x, v in s.others.items() if low <= x <= high}),
    ):
        if not some:
            continue
        runs, xs = sum(map(len, some.values())), list(some)
        good = {x: [y for y in v if y is not None] for x, v in some.items()}
        told = f"{_capital(text)}: {count(runs)} at {listed([number(x) for x in xs], 6)}"
        whose = set().union(*(s.whose[x] for x in some))
        if not any(good.values()):
            told += ". None of them gave a number"
        elif s.follows:
            before = {q["hash"] for q in s.ledger.questions() if s.follows["question"] in (
                q["hash"], q["body"].get("parent"))}  # fmt: skip
            told += (", made for the question before this one" if whose <= before else
                     ", made for other questions about this experiment")  # fmt: skip
        out.append(f"{told}.")
    return out


def _sure(s: Story) -> list[str]:
    """What was measured, what follows if the law is right, and what nobody has looked at."""
    from research_loop import course

    if s.lines:
        return course.sure(s, _elsewhere(s))
    final, law = s.final, s.law
    notes = [_text(re.sub(r"^That takes", "All of this takes", c))
             for c in final.get("caveats") or []]  # fmt: skip
    if told := only_just(final):
        notes.insert(0, how_well(told, _law))
    if left := final.get("unjudged"):
        notes.append(f"{_capital(not_judged(left, _law, final.get('comes_within')))}.")
    runs = sum(m["runs"] for m in s.seen)
    one = [f"{_capital(s.y)} at {count(len(s.seen), 'setting')}, over {count(runs)}."]
    if s.exact:
        twice = sum(m["runs"] > 1 for m in s.seen)
        one.append(f"The {count(twice, 'setting')} measured more than once gave the same every "
                   "time, so there is no scatter to allow for.")  # fmt: skip
    ranking, few = final.get("ranking") or [], s.spec.get("decisive_bic", 10.0)
    size = next((r["constants"] for r in ranking if r["law"] == law), None)
    rivals = [r for r in ranking if size and r["law"] != law and r["constants"] <= size]
    if rivals and not s.exact:
        near = min(rivals, key=lambda r: r["behind"])
        many = "One other law or curve as simple was" if len(rivals) == 1 else (
            f"{len(rivals)} other laws and curves as simple were")  # fmt: skip
        one.append(f"{many} tried on the same runs. The nearest, {_law(near['law'])}, is "
                   f"{near['behind']:,.0f} points behind, where {few:g} rule one out. (Points say "
                   "how much worse a law fits, with a charge for each constant: BIC.)")  # fmt: skip
    follows, known = [], s.body.get("known_to")
    but = [*(number(x) for x in s.left_out), *_over_jumps(final)]
    but = f" (except {listed(but, 6)})" if but else ""
    if known and not s.exact and (law or s.standing):
        follows.append(f"Between the settings measured{but}, {s.y} is known to {s.width(known)} at "
                       "worst.")  # fmt: skip
    some = (final.get("constants") or {}).get("bounded") or []
    if law and not s.exact and set(s.body["constants"]) - set(some):
        those = "The constants that have an interval lie in it" if some else (
            "The constants lie in the intervals given")  # fmt: skip
        follows.append(f"{those}, each with 95% confidence.")
    richer = [
        r["law"] for r in ranking if size and r["law"] in s.standing and r["constants"] > size
    ]
    if richer and not s.exact:
        follows.append(f"Richer curves fit as well ({listed([_law(n) for n in richer])}), and in "
                       "practice they cannot be told from it over this range.")  # fmt: skip
    nobody = []
    beyond = [min([s.body["from"], *s.others]), max([s.body["to"], *s.others])]
    if s.table_alone():
        nobody.append(f"Any {s.x} that is not in the table.")
    else:
        nobody.append(f"Any {s.x} below {number(beyond[0])} or above {number(beyond[1])}.")
    if not s.exact:
        gaps = ", or one that happens only between two settings that were measured"
        gaps = "" if s.every_one() else gaps
        nobody.append(f"A departure too small for these runs to show{gaps}.")
    nobody.append("Whether it holds when anything else about the experiment is changed.")
    out = ["## How sure it is", "", "**Measured**", "", *(f"- {t}" for t in one), ""]
    if follows:
        out += [f"**Follows, if {'the law' if law else 'one of the laws that stand'} is right**",
                "", *(f"- {t}" for t in follows), ""]  # fmt: skip
    if there := _elsewhere(s):
        out += ["**Measured as well, and not part of this**", "", *(f"- {t}" for t in there), ""]
    out += ["**Nobody has looked at**", "", *(f"- {t}" for t in nobody), ""]
    return out + (["**To be kept in mind**", "", *(f"- {c}" for c in notes), ""] if notes else [])


def _overturn(s: Story) -> list[str]:
    from research_loop import course

    told, seen_above = [], any(x > s.body["to"] for x in s.others)
    if s.lines:
        told = course.overturn(s)
    ahead = [b for b in s.final.get("beyond_the_range") or [] if None not in (b["low"], b["high"])]
    if ahead and s.law and not seen_above:
        at = listed(
            [f"{between(_alone((b['y'], b['low'], b['high']), s.exact, s.largest))} at "
             f"{number(b['x'])}" for b in ahead]
        )  # fmt: skip
        told.append(f"If {_law(s.law)} goes on past {number(s.body['to'])}, {s.y} is {at}. A "
                    "reading that clearly differs shows where it ends.")  # fmt: skip
    for n in s.final.get("next") or [] if not s.lines else []:
        pair = next((b for b in n.get("beyond") or [] if b.get("apart")), None)
        if pair and not seen_above:
            more = expect.figures_apart(*(t["y"] for t in pair["apart"])) - 6 if s.exact else 0
            told.append(f"At {number(pair['x'])}, " + " and ".join(
                f"{_law(t['law'])} says "
                + between(_alone((t["y"], t["low"], t["high"]), s.exact, s.largest), more)
                for t in pair["apart"]) + ": runs there would tell them apart.")  # fmt: skip
        elif n.get("price"):
            told.append(f"To {n['what']}: {n['price']}.")
    if s.trial["outcome"] == "not tried" and s.trial.get("possible", True):
        told.append(f"Fresh runs: `lab writeup F{s.body['number']} --runs N` tries it on some.")
    told = told or ["Runs at a setting in its range that clearly come out otherwise."]
    return ["## What would overturn it, or make it sharper", "", *(f"- {t}" for t in told), ""]


# ---- doing it again ------------------------------------------------------------------------------


def _toml(value) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float):
        return f"{value:.12g}"
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_toml(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {_toml(v)}" for k, v in value.items()) + " }"
    if isinstance(value, str):
        told = value.replace("\\", "\\\\").replace('"', '\\"')
        return '"' + re.sub(r"[\x00-\x1f\x7f]", lambda m: f"\\u{ord(m[0]):04x}", told) + '"'
    return str(value)


def _in_order(told: dict) -> list[tuple]:
    """The keys of a table of the file, those that say most first."""
    first = ("kind", "function", "command", "table", "says", "law", "constant", "at", "formula")
    return sorted(told.items(), key=lambda i: first.index(i[0]) if i[0] in first else len(first))


def _usual_settings(spec: dict) -> tuple[list, list] | None:
    """The settings that a range alone would have the loop begin with (fit_at, heldout_pool)."""
    from research_loop.question import _with_range

    if not spec.get("range"):
        return None
    told = _with_range({k: spec[k] for k in ("range", "confirm_at") if spec.get(k)})
    return tuple(sorted(tidy(v) for v in told[k]) for k in ("fit_at", "heldout_pool"))


def folder_of(asked: dict, lab: Path) -> Path:
    """Where the question's file lies, when the ledger says; else the folder that holds the lab."""
    told = (asked["body"].get("provenance") or {}).get("question_file")
    return Path(told).parent if told else lab.resolve().parent


def as_file(asked: dict, lab: Path, tolerance: float | None = None) -> list[str]:
    """The question as the file that asks it: what is not as it would be if nothing were said.
    `tolerance`: the one it was asked with, if that was given beside the file."""
    spec, home = asked["body"]["spec"], str(folder_of(asked, lab)) + "/"
    usual = {f.name: f.default for f in fields(Question) if f.default is not MISSING}
    usual |= {"laws": list(GROWTH_LAWS), "scatter": "varying", "groups": [], "max_runs": None}
    apart = {"id", "experiment", "own_laws", "expect", "extra", "fit_at", "heldout_pool"}
    lines = [f"id = {_toml(asked['body']['id'].removesuffix('.go'))}"]
    names = [f.name for f in fields(Question) if f.name in spec and f.name not in apart]
    lines += [f"{k} = {_toml(spec[k])}" for k in names if spec[k] != usual.get(k)]
    if tolerance and spec.get("tolerance") is None and tolerance != 0.1:
        lines.append(f"tolerance = {_toml(float(tolerance))}")
    mine = tuple(sorted(tidy(v) for v in spec[k]) for k in ("fit_at", "heldout_pool"))
    if spec["experiment"]["kind"] != "table" and mine != _usual_settings(spec):
        lines += [f"{k} = {_toml(spec[k])}" for k in ("fit_at", "heldout_pool")]
    lines += [f"{k} = {_toml(v)}" for k, v in (spec.get("extra") or {}).items()]
    for name, law in (spec.get("own_laws") or {}).items():
        lines += ["", f"[own_laws.{name}]", *(f"{k} = {_toml(v)}" for k, v in _in_order(law))]
    for e in spec.get("expect") or []:
        lines += ["", "[[expect]]", *(f"{k} = {_toml(v)}" for k, v in _in_order(e))]
    near = lambda v: v.removeprefix(home) if isinstance(v, str) else v  # noqa: E731
    lines += ["", "[experiment]"]
    for k, v in _in_order(spec["experiment"]):
        if v is None or (k == "cwd" and near(v + "/") == ""):
            continue
        short = [near(i) for i in v] if isinstance(v, list) else near(v)
        lines.append(f"{k} = {_toml(v if k == 'command' else short)}")
    return lines


def _again(s: Story) -> list[str]:
    """The question as a file that asks it, and the commands."""
    given, name = s.asked_with(), s.asked["body"]["id"].removesuffix(".go")
    allowed = f" --runs {given['runs']:.0f}" if given["runs"] else ""
    allowed += f" --minutes {given['minutes']:g}" if given["minutes"] is not None else ""
    allowed += f" --spend {given['spend']:g}" if given.get("spend") is not None else ""
    home, made_by = folder_of(s.asked, s.lab), s.asked["body"].get("provenance") or {}
    kind = s.spec["experiment"]["kind"]
    made = kind not in ("table", "manual") and s.spec.get("reproducible", True)
    allowed += " --fresh" if kind not in ("table", "manual") else ""
    lab = os.path.relpath(s.lab.resolve(), home)
    out = [
        "## How to do it again", "",
        f"With this as `{name}.toml` in `{home.name}/`, beside or above the experiment:", "",
        "```toml", *as_file(s.asked, s.lab, given["tolerance"]), "```", "", "```bash",
        f"lab go {name}.toml{allowed}" + (
            "     # with runs of its own, whatever there is already" if "--fresh" in allowed
            else ""),
        f"lab verify {lab}" + (" --rerun 5" if made else "") + "     # this one's own record: its "
        "order" + (", and five of its runs again" if made else ""), "```", "",
    ]  # fmt: skip
    if (s.spec.get("extra") or {}).get("settled"):
        out += ["It was asked of runs made after a warm-up, which the question before it had seen: "
                "warm the experiment up before.", ""]  # fmt: skip
    if files := made_by.get("experiment_files"):
        names = listed([f"`{Path(f).name}`" for f in files])
        out += [
            f"The experiment was {names}; one sha256 over the names and contents: "
            f"{_short(made_by.get('experiment_sha256'))}.", "",
        ]  # fmt: skip
    return out


def _record(s: Story) -> list[str]:
    asked, verdict, final, body = s.asked, s.verdict, s.final, s.body
    name = f"{asked['body']['id']}-{asked['seq']}"
    entry = lambda e: f"entry {e['seq']} {_short(e['hash'])}"  # noqa: E731
    unit = s.spec["experiment"].get("cost")
    amount = final.get("cost" if unit else "seconds")
    spent = count(int(final["runs"]))
    if amount:
        spent += f", {took(amount, unit)}{'' if unit else ' of the experiment'}"
    spent += f", in {count(int(final['round']), 'round')}"
    had = sum((asked["body"]["going"].get("carried") or {}).values())
    spent += f", beside {count(had)} made for earlier questions" if had else ""
    came = final["verdict"] + (f", {final['law']}" if final.get("law") else "")
    rows = [
        ["Asked", f"{asked['time']}, ledger {entry(asked)}"],
        ["Answered", f"{verdict['time']}, {entry(verdict)}: {came}"],
        ["In the loop's words", _text(final["note"])], ["It took", spent],
    ]  # fmt: skip
    trial, again = s.trial, body.get("made_again")
    if trial.get("question"):
        rows.append(["Fresh runs", f"{entry(s.ledger.get(trial['question']))}, "
                     f"{count(int(trial['runs']))}: {trial['outcome']}"])  # fmt: skip
    if again and again.get("runs"):
        how = "and all came out as before" if again["runs"] > 1 else "which came out as before"
        rows.append(["Made again", f"{count(int(again['runs']))} of those it rests on, {how}"])
    rows += [[f"Beside F{e['number']}", _text(e["new"])] for e in body.get("beside") or []]
    rows += [
        ["Every step, and why", f"[the full report](../reports/{name}.md)"],
        ["Every run", f"[a table](../tables/{name}.csv)"],
        ["Code", _code(body.get("code") or asked["body"].get("provenance") or {})],
    ]
    return ["## The record", "", *_table(["", ""], rows), "",
            "This text is made from the ledger, which has its sha256: `lab verify` says whether it "
            "is still as it was written.", ""]  # fmt: skip


def render(ledger: Ledger, body: dict, lab: Path) -> str:
    """The whole text of a finding (`body`: its entry's, or what is about to be one)."""
    s = Story(ledger, body, lab)
    drawn = Path(body["file"]).with_suffix(".svg").name if chart_for(ledger, body, lab) else None
    return "\n".join([
        f"# F{body['number']}. {_text(s.asked['body']['title'])}", "", *_banner(s),
        f"{answer(s)} {_then(s)}", "", *_since(s), *_asked(s), *_found(s, drawn), *_tried(s),
        *_sure(s), *_overturn(s), *_again(s), *_record(s),
    ])  # fmt: skip


# ---- the list of them all ------------------------------------------------------------------------


def headline(ledger: Ledger, body: dict) -> str:
    """A finding in a few words."""
    from research_loop import course
    from research_loop.findings import still_standing

    spec, final = (ledger.get(body[k])["body"] for k in ("question", "verdict"))
    spec, constants = spec["spec"], body["constants"] or {}
    alone = lambda c: _alone(c, bool(final.get("exact")), final.get("largest"))  # noqa: E731
    constants = {name: alone(c) for name, c in constants.items()}
    if final.get("lines"):
        return course.headline(final)
    if not body["law"]:
        right = still_standing(final) if final.get("exact") else []
        laws = f"{listed(right)} give{'' if len(right) > 1 else 's'} it exactly" if right else (
            "no law is named")  # fmt: skip
        if final.get("exact") and spec["experiment"]["kind"] == "table" and not spec.get("range"):
            return f"{spec['y']} is known at the {len(final['measured'])} settings there; {laws}"
        if final.get("exact") and every_setting(spec, final):
            return f"{spec['y']} is known at every setting; {laws}"
        known = f" to {share(body['known_to'])}" if body.get("known_to") else ""
        return f"{spec['y']} is known{known}; {laws}"
    if body["law"] == "constant":
        return f"no sign that it matters: {_one_value(constants['a'], final.get('largest'))}"
    first = {"power": "b", "exponential": "b", "logarithmic": "a", "linear": "a",
             "relaxation": "tau"}.get(body["law"])  # fmt: skip
    limit = (final.get("constants") or {}).get("limit")  # (then its constants say little)
    own = f": {first} = {between(constants[first])}" if first in constants and not limit else ""
    own += ", which fits only just" if only_just(final) else ""
    return body["law"] + ("" if body["law"] in spec["laws"] else " (a curve)") + own


def _over_jumps(final: dict) -> list[str]:
    """Between which settings the law that is named leaves open how y goes."""
    return [f"between {number(a)} and {number(b)}" for a, b in final.get("jumps") or []]


def _over(ledger: Ledger, body: dict) -> str:
    """The settings that a finding speaks of, in short: "8 to 256, not 20"."""
    from research_loop.findings import holes_of

    spec = ledger.get(body["question"])["body"]["spec"]
    step, final = step_of(spec), ledger.get(body["verdict"])["body"]
    left_out = [number(h.x) for h in holes_of(final)]
    left_out += [f"between {number(b['from'])} and {number(b['to'])}"
                 for b in (final.get("lines") or {}).get("breaks") or [] if b["open"]]  # fmt: skip
    left_out += _over_jumps(final)
    told = f"{number(body['from'])} to {number(body['to'])}"
    told += f" by {number(step)}" if step and step != 1 and len(spec["range"]) > 2 else ""
    group = spec["experiment"].get("group")
    told += f", {_text(group)}" if group else ""
    return told + (f", not {listed(left_out, 4)}" if left_out else "")


def register(ledger: Ledger, latest: dict[int, dict]) -> str:
    """The list of every finding, as things stand now."""
    from research_loop import course
    from research_loop.findings import tried

    rows = []
    for n, e in sorted(latest.items()):
        b, trial = e["body"], tried(e["body"])
        by = f" by F{b['by']}" if b.get("by") and b["state"] == "replaced" else ""
        final, outcome = ledger.get(b["verdict"])["body"], trial["outcome"]
        if final.get("lines") and course.hardly_tried(final, _fresh(ledger, trial)[2]):
            outcome = f"{outcome}, but hardly tried"
        rows.append([
            f"[F{n}]({Path(b['file']).name})", _text(ledger.get(b["question"])["body"]["title"]),
            _text(headline(ledger, b)), _over(ledger, b), outcome, b["state"] + by,
        ])  # fmt: skip
    lines = [
        "# Findings", "",
        "What `lab go` found in this lab, in order. Each was tried on fresh runs where that was "
        "possible, and is made from the ledger beside it.", "",
        *(_table(["", "Asked", "Found", "Over", "Fresh runs", "Now"], rows) if rows else
          ["None yet."]), "",
    ]  # fmt: skip
    trials = {q["hash"]: ledger.get(q["body"]["parent"]) for q in ledger.questions()
              if q["body"].get("fresh")}  # fmt: skip
    failed = [
        [f"{_text(trials[v['body']['question']]['body']['title'])} (entry "
         f"{trials[v['body']['question']]['seq']})", _text(_capital(v["body"]["note"]))]
        for v in ledger.of("verdict")
        if v["body"].get("question") in trials and v["body"]["verdict"] == "failed"
    ]  # fmt: skip
    if failed:
        lines += ["## Answers that did not hold", "",
                  "`lab go` gave these, and fresh runs spoke against them.", "",
                  *_table(["Asked", "What happened"], failed), ""]  # fmt: skip
    return "\n".join(lines)
