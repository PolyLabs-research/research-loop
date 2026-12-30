"""What `lab go` says: why it takes a step, and what it has to tell when it ends.

An answer has a sentence (`note`) and what goes with it (`caveats`): what was left out, how far
apart the settings measured are, how close the runs themselves hold y whatever the law, and which
average is meant. They are worked out from the runs and the record, never from what usually holds.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Sequence
from decimal import Decimal

import numpy as np
from kepler import LAWS as KNOWN
from kepler import intervals, predict
from scipy import stats

from research_loop import expect
from research_loop.analysis import bounded_to, limit_of, with_bounds
from research_loop.curves import in_words
from research_loop.experiment import EQUAL
from research_loop.formula import exchanges
from research_loop.menu import anything_between, half_way, steps_of, written
from research_loop.picture import LACK_OF_FIT
from research_loop.question import figures_in, narrow, tidy
from research_loop.scatter import VISITS

MANY = 4  # names in a sentence, before "and 3 more"
HARDLY = "hardly at all"  # how well y is known when that is not even to a factor of ten


def near_zero(going) -> str:
    return ("y is small beside how much the runs scatter, so "
            f"{going.tolerance:.0%} of it is out of reach")  # fmt: skip


# ---- words for numbers ---------------------------------------------------------------------------


def number(x: float) -> str:
    """A setting exactly as it was used."""
    return f"{x:.12g}"


def in_figures(value: float, most: int = 4) -> str:
    """A value of y in so many figures, written out where that can be read: "1,980"."""
    told = f"{value:.{most}g}"
    return f"{float(told):,.12g}" if 1e-4 <= abs(value) < 1e7 else told


def miss(share_of_y: float) -> str:
    """How far a law is from what was measured: "2.5%", "23%"."""
    size = abs(share_of_y)
    return f"{size:.1%}" if size < 0.095 else f"{size:.0%}"


def listed(names: Sequence[str], most: int = MANY) -> str:
    names = list(names)
    if len(names) > most:
        return ", ".join(names[:most]) + f" and {len(names) - most} more"
    return " and ".join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else "".join(names)


def settings(xs: Sequence[float], most: int = 6) -> str:
    return listed([number(x) for x in sorted(xs)], most)


def share(width: float, space: str = "log") -> str:
    """How well y is known, as one says it: "7.3%", or "a factor of 2.1" when that is clearer."""
    if not math.isfinite(width) or width > 1e6:
        return "nothing useful"
    if width < 0.5:
        return f"{width:.1%}" if width >= 0.0005 else "0.1%"
    figures = 3 if width < 1 else 2
    return f"a factor of {1 + width:.{figures}g}" if space == "log" else f"{width:.0%}"


def to(width: float, space: str = "log") -> str:
    """ "to 7.3%", "only to within a factor of 2.1", "hardly at all"."""
    if not math.isfinite(width) or width > 9:
        return HARDLY
    told = share(width, space)
    return f"to {told}" if width < 0.5 else f"only to within {told}"


def of_what(picture) -> str:
    """On the linear scale, where y gets small: what the percentages are of there."""
    if not picture.standing or not picture.small:
        return ""
    least = in_figures(0.1 * picture.largest, 3)
    return f" (or of {least}, a tenth of the largest y, where y is less)"


def count(n: int, what: str = "run") -> str:
    return f"{n:,} {what}{'' if n == 1 else 's'}"


def time(seconds: float) -> str:
    if seconds < 1:
        return f"{seconds * 1000:.3g} ms"
    if seconds < 90:
        return f"{seconds:.2g} s"
    return f"{seconds / 60:.3g} minutes" if seconds < 5400 else f"{seconds / 3600:.3g} hours"


def money(amount: float, unit: str) -> str:
    """ "$12.40", "$0.0031", "3.20 credits"."""
    if 0 < amount < 0.1:  # in two figures
        told = f"{amount:.{1 - math.floor(math.log10(amount))}f}".rstrip("0")
        told += "0" * (4 - len(told))
    else:
        told = f"{amount:,.2f}"
    return f"{unit}{told}" if len(unit) == 1 else f"{told} {unit}"


def took(amount: float, unit: str | None) -> str:
    """What runs took: time, or money in `unit`."""
    return money(amount, unit) if unit else time(amount)


def budget(limits, unit: str | None = None) -> str:
    parts = [count(int(limits.runs))] if math.isfinite(limits.runs) else []
    parts += [f"{limits.minutes:g} minutes"] if math.isfinite(limits.minutes) else []
    parts += [money(limits.spend, unit or "$")] if math.isfinite(limits.spend) else []
    return " and ".join(parts)


def left(going) -> str:
    parts = [count(int(max(going.left_runs(), 0)))] if math.isfinite(going.limits.runs) else []
    if going.limits.metered:
        parts.append(took(max(going.left_amount(), 0.0), going.question.money))
    return " and ".join(parts) + " of what was allowed" + (" are" if parts else "") + " not used"


def price(going, bill) -> str:
    """A bill in words: the whole of it, what to allow for it, and its parts."""
    if not bill.arrives:
        return "more than can be planned"
    whole = bill.whole()
    n = sum(whole.values())
    told = f"about {count(n)}"
    if going.limits.metered:
        told += f" ({took(going.price(whole), going.question.money)})"
    if bill.route or n >= 100:
        more = 2.0 if bill.goal == "tell the laws apart" and bill.route else 1.25
        told += f" (an estimate: allow {allowance(n, more):,})"
    what = "to rule out the rivals" if bill.goal == "tell the laws apart" else "to pin y down"
    where = "to check the whole range"
    if bill.goal == "join the settings":
        n = len(bill.check)
        where = "at one setting" if n == 1 else f"at {count(n, 'setting')} across the range"
    named = ((bill.route, what), (bill.check, where), (bill.last, "for the last test"))
    parts = [f"{sum(part.values()):,} {name}" for part, name in named if part]
    return told + (f": {listed(parts)}" if len(parts) > 1 else f" {parts[0].partition(' ')[2]}"
                   if parts else "")  # fmt: skip


def allowance(n: int, more: float = 1.25) -> int:
    """More than an estimate, in two figures: twice as much to tell laws apart, for which a quarter
    more was enough in about half of the questions tried, and a quarter more otherwise."""
    figures = 10 ** max(len(str(n)) - 2, 0)
    return math.ceil(more * n / figures) * figures


# ---- why a step is taken -------------------------------------------------------------------------


def why_route(going, picture, bill) -> str:
    runs = f"about {count(sum(bill.route.values()))}"
    if bill.goal == "tell the laws apart":
        rivals = picture.names(picture.blocking())
        if not rivals:
            return (f"{picture.leader.name} leads only because of one setting; ruling out what "
                    f"would lead without it should take {runs}")  # fmt: skip
        return f"{picture.leader.name} leads; ruling out {listed(rivals)} should take {runs}"
    known = to(picture.known_to(), picture.space)
    return (f"y is known {known} over the range{_but_not(going, picture, known=known)}; "
            f"{share(bill.level, picture.space)} should take {runs}")  # fmt: skip


def _so_far(going, picture, bill) -> str:
    if bill.goal == "tell the laws apart":
        return f"{picture.leader.name} can be named"
    known = to(picture.known_to(), picture.space)
    return f"y is known {known}{_but_not(going, picture, known=known)}"


def why_check(going, picture, bill) -> str:
    how = f", measured to {bill.level:.0%}?" if bill.level > going.tolerance else "?"
    return f"{_so_far(going, picture, bill)}; is that so across the whole range{how}"


def why_break(going, picture, bill, weak) -> str:
    if picture.exact:
        return (f"{_so_far(going, picture, bill)}; does it come out the same again at the "
                f"{count(len(weak), 'setting')} that were measured once?")  # fmt: skip
    where = f"{settings(weak)}, where the runs so far leave the most room for it"
    return (f"{_so_far(going, picture, bill)}; but does {picture.leader.name} miss by more than "
            f"{bill.level:.0%} at {where}?")  # fmt: skip


def why_last(going, picture, bill, aside) -> str:
    at = settings([x for x in bill.last if x in aside])
    so_far = _so_far(going, picture, bill)
    if going.lasts:
        return f"{so_far}; does it hold at {at}, after the last test at " + (
            f"{settings(going.lasts[-1]['at'])}?")  # fmt: skip
    if any(going.taken.made(x) for x in bill.last if x in aside):
        return (f"{so_far}, and every setting was measured before; does it hold in "
                f"new runs at {at}?")  # fmt: skip
    where = "the setting kept aside" if len(aside) == 1 else "the settings kept aside"
    return f"{so_far}; does it hold at {where}, {at}?"


NO_OTHER = {  # why y is known only where it was measured (`Going.takes_every`)
    "unlike": "no setting tells how y is at another",
    "own": "each setting seems to have something of its own",
}


def why_join(going, lines, bill) -> str:
    """Why settings are measured that straight lines are to join (`research_loop.joined`)."""
    to = f"to within {lines.level:.0%}"
    if why := going.takes_every(lines):
        return f"no law fits, and {NO_OTHER[why]}; so y is measured at every one there is, {to}"
    again = [x for x in going.trying(lines) if x in bill.check]
    odd, wide = ([g for g in some if g.middle in bill.check]
                 for some in (lines.in_doubt(), lines.too_wide()))  # fmt: skip
    off = [x for x in lines.against() if x in bill.check]
    if again and set(again) == set(bill.check):
        return (f"visits to one setting differ by more than their runs do, so one says little; is "
                f"y at {settings(again)}, where the lines were tried, as near them in "
                "others?")  # fmt: skip
    if not (odd or wide or off):
        return (f"no law fits, but what y is can be measured {to}: that takes more runs at "
                f"{count(len(bill.check), 'setting')} across the range")  # fmt: skip
    told = [f"between {number(g.low)} and {number(g.high)} y does not go on as it does on either "
            "side" for g in odd[:1]]  # fmt: skip
    told += [f"between {number(g.low)} and {number(g.high)} y may bend by more than that"
             for g in wide[:1] if g not in odd]  # fmt: skip
    told += [f"what was measured at {settings(off)} speaks against a straight line there"
             for _ in off[:1]]  # fmt: skip
    return f"y is known {to} at settings across the range; but {listed(told)}"


def why_compare(lines) -> str:
    """Why settings are measured right beside others, and then those that stand out once more."""
    if some := lines.odd():
        return ("settings right beside one another differ by more than their runs explain; do "
                f"those that stand out most, {settings(some)}, come out the same at another "
                "visit?")  # fmt: skip
    return ("y goes up and down from one setting to the next by more than the scatter of its runs "
            "explains; do others right beside some of them, chosen for where they lie and not for "
            "what y does there, differ from them as much?")  # fmt: skip


def why_try(going, lines, aside) -> str:
    """Why straight lines between settings are put to a last test."""
    told = f"y is known to within {lines.level:.0%} at settings across the range"
    if any(going.taken.made(x) for x in aside):
        return f"{told}, and nothing lies between them; does it come out the same in new runs?"
    return f"{told}; does it lie as near the line between two of them, at {settings(aside)}?"


# ---- the answers ---------------------------------------------------------------------------------


def _where(going, picture=None) -> str:
    """The range that is spoken of; and when the settings measured leave a hole in it, that."""
    told = f"from {number(going.menu.low)} to {number(going.menu.high)}"
    if picture is None or going.covered(picture):
        return told
    a, b = going.gap(picture)
    return (f"{told}, if nothing happens between the settings measured (the widest gap is "
            f"{number(a)} to {number(b)})")  # fmt: skip


def jumps(going, picture, own: bool = False) -> list[tuple[float, float]]:
    """Between which settings the laws that stand (`own`: the leading one) leave open how y goes
    (`Picture.jumps`); or, when none stands, the one that comes closest. Where there is anything in
    between: the question allows a setting there, or it has no range, and then y goes on between
    its settings all the same."""
    over = picture.jumps(own) if picture.standing else picture.gaps_of_the_closest()
    return [(a, b) for a, b in over if anything_between(going.question, a, b)]


def at_once(going, picture, own: bool = False) -> list[tuple[float, float]]:
    """The other jumps: those from one setting to the next that there is."""
    over = jumps(going, picture, own)
    return [j for j in picture.jumps(own) if j not in over] if picture.standing else []


def _but_not(going, picture, own: bool = False, known: str = "") -> str:
    """Where in the range nothing is said of y: ", but not between 4 and 4.5". `known`: how well
    it is known elsewhere, in words; where that is hardly at all, there is nothing to add."""
    told = "" if known == HARDLY else _over(jumps(going, picture, own))
    return f", but not {told}" if told else ""


def _over(stretches: Sequence[tuple[float, float]]) -> str:
    """Stretches between two settings: "between 4 and 4.5"."""
    return listed([f"between {number(a)} and {number(b)}" for a, b in stretches])


def _tested(going, names: Sequence[str]) -> str:
    """The last test that one of these laws passed, if there was one."""
    if not going.passed(names):
        return ""
    who = [n for n in going.lasts[-1]["passed"] if n in names]
    whose = "it" if len(names) == 1 else listed(who, 3)
    at = going.lasts[-1]["at"]
    before = {x for e in going.mine("plan") if e["body"]["round"] == going.lasts[-1]["round"]
              for x in e["body"].get("fit_labels") or []}  # fmt: skip
    new = " (new runs at a setting measured before)" if before & set(at) else ""
    return f"{whose} passed the last test at {settings(at)}{new}"


def found(going, picture, apart) -> str:
    entry = picture.leader
    listed_law = entry.name in going.question.laws
    kind = "" if entry.name in going.question.laws else (
        f" ({in_words(entry.name)}: a stand-in curve, not on the question's list, so a "
        "description with no reason behind it)")  # fmt: skip
    if entry.name == "constant" and not picture.exact:
        return f"{_no_trend(going, picture)}; {_tested(going, ['constant'])}"
    if picture.exact:
        but = f", but for the setting {number(apart)}" if apart is not None else ""
        return (
            f"{entry.name}{kind} gives y exactly at every one of the {len(picture.xs)} settings "
            f"measured {_where(going)}{but}{_but_not(going, picture, listed_law)}"
            + (f"; {t}" if (t := _tested(going, [entry.name])) else "")
        )
    width = picture.known_to(listed_law)
    but = f" but the setting {number(apart)}" if apart is not None else ""
    return (
        f"{entry.name}{kind} fits everything measured{but}{_if_only_just(picture, [entry.name])}, "
        f"and every law or curve as simple is ruled out; {_tested(going, [entry.name])}. "
        + ("If it is exactly right, it gives y " if listed_law else
           "Whichever law or curve that still stands is right, y is known ")
        + f"{to(width, picture.space)}{of_what(picture)} anywhere {_where(going, picture)}"
        + _but_not(going, picture, listed_law)
    )  # fmt: skip


def _if_only_just(picture, names: Sequence[str]) -> str:
    """That the best of these laws fits only just, when it does."""
    fits = [p for n in names if (p := picture.p.get(n)) is not None]  # (None: nothing was asked)
    if picture.exact or not fits or max(fits) >= ONLY_JUST:
        return ""
    return f", if only just (p = {max(fits):.2g})"


def known(going, picture, apart) -> str:
    names = picture.names()
    tested = _tested(going, names)
    if picture.exact:
        return _nearly(going, picture) + (f"; {tested}" if tested else "")
    if flat(picture):
        return f"{_no_trend(going, picture)}; {tested}"
    if len(names) == 1:
        return (
            f"{names[0]} is the one law that still stands{_if_only_just(picture, names)}, and if "
            f"it is right y is known "
            f"{to(picture.known_to(), picture.space)}{of_what(picture)} everywhere "
            f"{_where(going, picture)}{_but_not(going, picture)}; {tested}"
        )
    return (
        f"which law it is stays open ({len(names)} still stand: {listed(names)}) and makes no "
        f"practical difference: whichever is right, y is known "
        f"{to(picture.known_to(), picture.space)}{of_what(picture)} everywhere "
        f"{_where(going, picture)}{_but_not(going, picture)}; {tested}"
    )


def every(going, picture) -> str:
    """When an outcome that repeats exactly was measured at every setting there is."""
    told = (
        "it repeats exactly, and y was measured at every one of the "
        f"{len(picture.xs)} settings there are {_where(going)}: the table has it"
    )
    if right := [n for n in picture.names() if picture.right(n)] if picture.standing else []:
        return f"{told}. {listed(right)} give{'s' if len(right) == 1 else ''} it exactly"
    if picture.standing:
        name, near = picture.leader.name, _rounded(picture)
        may = f". But {near}: that may be the law, and y rounded" if near else ""
        off = share(picture.miss[name])
        return f"{told}. No law gives it exactly; {name} comes within {off}{may}"
    how = going.how(picture).told["note"]
    return f"{told}. No law comes within {going.tolerance:.0%} of it; {how}"


def drifts(going, picture) -> str:
    """When what a setting gives goes with when it was measured."""
    d = picture.drift
    size = math.expm1(d.size) if picture.space == "log" else d.size
    much = f"{abs(size):.0%}" if picture.space == "log" else f"{abs(size):.3g}"
    how = "a warm-up, by the look of it, since most of that came early" if d.settles else (
        "it drifts, or something else changed meanwhile")  # fmt: skip
    return (
        "the experiment does not stay the same: at the same settings the last runs came out "
        f"{much} {'higher' if size > 0 else 'lower'} than the first ({how}; p = {d.p:.1g}). "
        "Nothing is said of y, since it depends on when it is measured"
    )


def _reach(going, picture) -> str:
    """Which settings were measured, when they do not reach across the range."""
    if going.covered(picture):
        return ""
    low, high = going.gap(picture, ends=True)
    where = f"only {number(picture.xs[0])} to {number(picture.xs[-1])} was measured"
    if high == going.menu.high and high not in picture.xs:
        return f"; {where}, and nothing above {number(low)}"
    if low == going.menu.low and low not in picture.xs:
        return f"; {where}, and nothing below {number(high)}"
    return f"; nothing was measured between {number(low)} and {number(high)}"


def flat(picture) -> bool:
    """Whether one value is as good as any law: then there is no sign that y depends on x. When it
    still stands but another law is clearly ahead, there is one, if not enough to go by; and there
    is one when an outcome that repeats exactly is not everywhere the same."""
    if not picture.standing or picture.leader.name != "constant":
        return False
    return not picture.exact or picture.right("constant")


def _about_zero(going, picture) -> str:
    """Where y is about zero, and some law of x does better than one value."""
    told = (f"y is known to about {picture.known_to(share=False):.2g}, in its own units, "
            f"{_where(going)}{_but_not(going, picture)}")  # fmt: skip
    if "constant" in picture.names():
        behind = picture.bics["constant"] - min(picture.bics.values())
        told += (f"; {picture.leader.name} does better than one value by {behind:.1f} BIC points, "
                 "too little to go by")  # fmt: skip
    return told


def _no_trend(going, picture) -> str:
    """What to say when one value explains everything: the value, and how far y can still be from
    it anywhere in the range if one of the other laws that stand is right."""
    if picture.exact:
        rows = picture.rows
        return (f"no sign that y depends on x: one value, {rows[0].y:.6g}, at every one of the "
                f"{len(rows)} settings measured")  # fmt: skip
    entry = next(e for e in picture.standing if e.name == "constant")
    y, low, high = (float(v[0]) for v in predict(entry.fit, [picture.menu.low]))
    down, up = picture.envelope()
    at = math.log(y) if picture.space == "log" else y
    far = max(float(np.max(up)) - at, at - float(np.min(down)))
    how = share(math.expm1(min(far, 700.0))) if picture.space == "log" else f"{far:.3g}"
    told = (f"no sign that y depends on x: one value, {y:.4g} ({low:.4g} to {high:.4g}), fits all "
            f"{int(picture.runs.n_runs):,} runs")  # fmt: skip
    if not going.covered(picture):
        return told
    return f"{told}, and whichever law is right y stays within {how} of it {_where(going)}"


def close(going, picture, entry, direct) -> str:
    worst = max(b for _, _, b in direct)
    return (
        f"no law fits exactly, but {entry.name} ({in_words(entry.name)}) comes within "
        f"{share(worst)} of y at every one of the {len(direct)} settings measured {_where(going)}, "
        f"by the runs made there (95%, all at once), and did so in the last test at "
        f"{settings(going.lasts[-1]['at'])}"
        + (f"; how y goes {told} it leaves open" if (told := _over(jumps(going, picture))) else "")
    )


def _nearly(going, picture) -> str:
    """What a law that could not be named says of an outcome that repeats exactly."""
    lead, over = picture.leader.name, _over(jumps(going, picture))
    beyond = f"; and how y goes {over} is not known" if over else ""
    if right := [n for n in picture.names() if picture.right(n)]:
        why = "over these settings they are one and the same curve, and none of them is named"
        if len(right) == 1:
            why = "it could not be made sure enough to be named"
        return (
            f"{listed(right)} give{'s' if len(right) == 1 else ''} y exactly at every one of the "
            f"{len(picture.xs)} settings measured {_where(going)}; {why}{beyond}"
        )
    near = _rounded(picture)
    return (
        f"{lead} comes within {share(max(picture.miss[lead], 1e-9))} of y at every one of the "
        f"{len(picture.xs)} settings measured {_where(going)}; the outcome repeats exactly, so "
        f"{lead} is not the law itself{f', unless y is rounded ({near})' if near else ''}, and at "
        "a setting that was not measured it can miss by more "
        f"(allow {share(picture.known_to(), picture.space)}{beyond})"
    )


def _rounded(picture) -> str:
    """That the law which leads is off an exact outcome by no more than rounding is, if so."""
    told = predict(picture.leader.fit, picture.xs)[0]
    return by_the_digit(picture.xs, [o.y for o in picture.rows], told, picture.leader.name)


def by_the_digit(
    xs: Sequence[float], seen: Sequence[float], told: Sequence[float], law: str
) -> str:  # fmt: skip
    """Of a law that misses an exact outcome: that it is nowhere off by as much as one in the last
    digit that y has, when that is so. A program may round what it gives, and that is then off the
    very law that it goes by. (But rounded or not, y goes down nowhere when the law only goes up;
    and a law that is level has one value, and not two.)"""
    order = np.argsort(np.asarray(xs, dtype=float), kind="stable")
    goes, went = (np.diff(np.asarray(v, dtype=float)[order]) for v in (told, seen))
    if any(np.any(way * went > 0) and not np.any(way * goes > 0) for way in (1, -1)):
        return ""
    digits = [Decimal(repr(float(y))).normalize() for y in seen]
    off = np.abs(np.asarray(told, dtype=float) - np.asarray(seen, dtype=float))
    places = max(0, max(-d.as_tuple().exponent for d in digits))
    figures = max(len(d.as_tuple().digits) for d in digits)
    if np.all(off < 10.0**-places):
        if not places:
            return f"it is always a whole number, and {law} is nowhere off by as much as 1"
        has = count(places, "decimal")
    elif np.all(off < [10.0 ** (d.adjusted() + 1 - figures) for d in digits]):
        has = count(figures, "figure")
    else:
        return ""
    return f"it has {has}, and {law} is nowhere off by as much as one in the last"


def _prices(going, bills, picture, apart) -> list[str]:
    whole = every_setting(going, picture)
    if whole:
        return [f"to have y at every setting there is would take {whole[0]['price']} (every = true "
                "in the question)"]  # fmt: skip
    out = []
    for bill in (going.anew(b, picture, apart) for b in bills):
        if bill.goal == "tell the laws apart":
            out.append(f"to name a law would take {price(going, bill)}")
        elif bill.level <= going.tolerance:
            known = picture.known_to() <= going.tolerance and not bill.route
            what = "to check that and test it" if known else f"to know y to {going.tolerance:.0%}"
            out.append(f"{what} would take {price(going, bill)}")
    return out


def unsettled(going, picture, bills, apart) -> str:
    """When nothing that would settle it can be paid for: what is known all the same, with what it
    rests on, and what would settle it."""
    lead, names = picture.leader.name, picture.names()
    if flat(picture):
        told = _no_trend(going, picture)
    elif picture.about_zero:
        told = _about_zero(going, picture)
    elif picture.exact:
        how = "gives y exactly" if picture.right(lead) else (
            f"comes within {share(max(picture.miss[lead], 1e-9))} of y")  # fmt: skip
        told = f"{lead} {how} at every one of the {len(picture.xs)} settings measured"
    else:
        which = f"{listed(names).replace(' and ', ' or ')} is right" if len(names) <= MANY else (
            f"one of the {len(names)} laws and curves that still stand is right")  # fmt: skip
        known = to(picture.known_to(), picture.space)
        told = (f"y is known {known} over the range{_but_not(going, picture, known=known)} "
                f"if {which}")  # fmt: skip
    told += _reach(going, picture)
    if going.closed:
        return told + "; the table has no more to say (*What to test next* does)"
    if picture.about_zero:
        return "; ".join([told, near_zero(going), left(going)])
    rest = [b for b in bills if b.whole() or not b.arrives]
    return "; ".join([told, *_prices(going, rest, picture, apart), left(going)])


def roughly(going, picture, apart, bill, bills) -> str:
    """When y is known to a coarser level than was asked, checked and tested."""
    told = (f"y is known {to(picture.known_to(), picture.space)}{of_what(picture)} "
            f"{_where(going)}{_but_not(going, picture)}, "
            f"checked to {share(bill.level)}, not to the {going.tolerance:.0%} asked for; "
            f"{_tested(going, picture.names())}")  # fmt: skip
    if picture.exact and not picture.right(picture.leader.name):
        told = f"{_nearly(going, picture)}; {_tested(going, picture.names())}"
    if picture.about_zero:
        told = _no_trend(going, picture) if flat(picture) else _about_zero(going, picture)
        return "; ".join([told, _tested(going, picture.names()), near_zero(going), left(going)])
    if flat(picture):
        told = (f"{_no_trend(going, picture)}, checked to {share(bill.level)}; "
                f"{_tested(going, picture.names())}")  # fmt: skip
    if going.closed:
        return told
    rest = [b for b in bills if b is not bill and (b.whole() or not b.arrives)]
    return "; ".join([told, *_prices(going, rest, picture, apart), left(going)])


def none(going, picture, how, lines=None, bills=()) -> str:
    """When no law fits: that, how well y is known all the same (`lines`), and how they miss."""
    told = [_none_fits(going, picture)]
    if lines is not None:
        told.append(_measured_all_the_same(going, lines))
    told.append(how.told["note"])
    alone, said = [], how.told["kind"] in ("classes", "jumpy")  # (which say as much)
    if lines is None and not said and going.by_the_runs(picture):
        alone = going.alone(picture)
    if len(alone) > 1:
        told.append(f"y at {settings(alone)} is far from what the settings right beside them give, "
                    "so what was measured says nothing of the settings in between")  # fmt: skip
    if lines is None and (some := compared(going, picture)) is not None:
        told.append(_of_its_own(_own(going, some)))
    for bill in bills[:1]:
        if not (bill.arrives and bill.whole()):
            continue
        finer = going.lines(picture, going.tolerance)
        whether, first = _asked_first(going, finer, bill)
        own = _own(going, finer)
        each = _at_each(going, finer) if own and own["shows"] else []
        if first and each:
            told.append(f"to {each[0]['what']} would take {each[0]['price']}")
        elif first:
            told.append(f"what it takes to know y to {going.tolerance:.0%} hangs on {whether}: "
                        f"{first['price']} would show that")  # fmt: skip
        else:
            told.append(f"to know y to {going.tolerance:.0%} by measuring alone would take "
                        f"{price(going, bill)}")  # fmt: skip
    return "; ".join(told)


def compared(going, picture):
    """Where no y is told along lines: the lines all the same, for what they show of offsets, when
    settings were measured right beside others and each is seen to have something of its own (or
    that has to be allowed for); None otherwise."""
    if not going.compared or not going.by_the_runs(picture):
        return None
    lines = going.lines(picture, going.tolerance)
    return lines if _own(going, lines) else None


def _asked_first(going, lines, bill) -> tuple[str, dict | None]:
    """What has to be asked before anybody can say what it takes to know y, when that is all that
    a way (`bill`) has so far beside its last test (else None): whether each setting has something
    of its own, or whether that comes back at another visit to it."""
    batch = going.to_compare(lines)
    if not batch or bill.check != batch:
        return "", None
    whether = what = "whether each setting has something of its own"
    if not lines.unsure():
        what = "whether what settings side by side differ by comes back at another visit"
        whether = "whether that comes back at another visit"
    return whether, {
        "what": f"see {what}", "arrives": True, "runs": sum(batch.values()),
        going.meter: going.price(batch) if going.limits.metered else None,
        "at": {number(x): n for x, n in sorted(batch.items())},
        "price": f"{_in_all(going, batch)} at {count(len(batch), 'setting')}",
    }  # fmt: skip


def _still_to_ask(going, picture, bills) -> list[dict]:
    """What would show more of y where no law fits and nothing is told along lines (`none`): what
    has to be asked first; and, where each setting has something of its own that is more than the
    tolerance, runs at every setting there is."""
    if not going.by_the_runs(picture):
        return []
    lines = going.lines(picture, going.tolerance)
    first = _asked_first(going, lines, bills[0])[1] if bills else None
    if first is None:
        return _at_each(going, lines) if going.takes_every(lines) == "own" else []
    own = _own(going, lines)
    return [first, *(_at_each(going, lines) if own and own["shows"] else [])]


def _none_fits(going, picture) -> str:
    told = "no law on the list and none of the stand-in curves fits everything measured"
    told += ", also after measuring again where they missed" * bool(going.looked)
    left = picture.refused
    return f"{told}; {not_judged(left, within=picture.comes_within(left))}" if left else told


def not_judged(names: Sequence[str], name=str, within: float | None = None) -> str:
    """Of the laws and curves that are not ranked and might be right (`Picture.refused`), that.
    `within`: how near they come to an exact outcome that they do not give."""
    fit, come = ("they fit", "they come") if len(names) > 1 else ("it fits", "it comes")
    how = fit if within is None else f"{come} within {share(within)} of"
    return (f"not judged: {listed([name(n) for n in names])}, whose constants cannot be told from "
            f"what was measured, though {how} all of it")  # fmt: skip


def joined(going, lines) -> str:
    """When no law fits, and y is known by the settings themselves."""
    how = going.how(lines.picture).told["note"]
    return f"{_none_fits(going, lines.picture)}; {_measured_all_the_same(going, lines)}; {how}"


def _told(going, lines) -> dict:
    """What a verdict keeps of the lines (`Joined.told`). Where y goes by classes of settings (odd
    and even, say) it looks as if each had something of its own; but those of a class do tell of
    each other."""
    return {**lines.told(), "own": _own(going, lines)}


def _own(going, lines) -> dict | None:
    """What each setting has of its own (`Joined.told_own`)."""
    return None if going.how(lines.picture).classes is not None else lines.told_own()


def _measured_all_the_same(going, lines) -> str:
    """What straight lines from one measured setting to the next say of y, and what it rests on."""
    told, latest = _told(going, lines), going.lasts[-1]
    at = ", ".join(f"{in_figures(y)} at {number(x)}" for x, y in in_short(told))
    known = _as_asked(going, lines)
    over = f"from {number(lines.knots[0])} to {number(lines.knots[-1])}"
    if told["widest"] or lines.open():
        out = (f"y was measured all the same, and is known to within {known} {over}, along "
               f"straight lines from one measured setting to the next ({at})")  # fmt: skip
    else:
        out = (f"y was measured all the same at every setting there is {over}, and is known there "
               f"to within {known.rstrip(',')} ({at})")  # fmt: skip
    if told["widest"]:
        a, b = told["widest"][0]
        out += (", if nothing sudden happens between two of them (the widest gap is "
                f"{number(a)} to {number(b)})")  # fmt: skip
    if len(alone := going.alone(lines.picture)) > 1:
        out += (f"; at {settings(alone)} it is far from what the settings right beside them give, "
                "so no setting tells how y is at another")  # fmt: skip
    if own := told["own"]:
        out += f"; {_of_its_own(own)}"
    if len(told["breaks"]) > FEW:
        out += f"; it {places(told, lines.space)}"
    for step in told["breaks"] if len(told["breaks"]) <= FEW else []:
        a, b = number(step["from"]), number(step["to"])
        low, high = in_figures(step["y_from"]), in_figures(step["y_to"])
        change = f"{low} to {high}"
        slowly, at_once = CLIMBS if step["y_to"] > step["y_from"] else FALLS
        if by := step["by"]:
            out += (f"; between {a} and {b} it goes from {low} to {in_figures(by['y'])} at "
                    f"{number(by['x'])} and back to {high}")  # fmt: skip
            out += ", and what it does on the way is not known" * step["open"]
        elif step["open"]:
            out += (f"; between {a} and {b} it goes from {change}, and whether it {slowly} or "
                    f"{at_once} there is not known")  # fmt: skip
        else:
            out += f"; from {a} to {b}, the next setting there is, it {at_once} from {change}"
    off = share(latest["off"])  # (as finely as how well y is said to be known)
    most = "at most " * (len(latest["at"]) > 1)
    return f"{out}; in the last test, at {settings(latest['at'])}, it lay {most}{off} off"


def _as_asked(going, lines) -> str:
    """How well y is known along lines; and when that is not as well as was asked for, that."""
    known, asked = (share(v, lines.space) for v in (lines.level, going.tolerance))
    if going.reached(lines.level):
        return f"{known}{_of_what(lines)}"
    if known == asked:
        return f"just over {known}{_of_what(lines)}"
    return f"{known}{_of_what(lines)}, not to the {going.tolerance:.0%} asked for,"


def _of_its_own(own: dict) -> str:
    """What each setting has of its own (`Joined.told_own`), as surely as that is known."""
    size = share(own["size"])
    if own["shows"]:
        return (f"from one setting to the next y goes up and down by about {size} more than its "
                "runs explain (one standard deviation): each has something of its own, which no "
                "runs at the others can tell")  # fmt: skip
    if own.get("visits"):
        return (f"settings right beside one another differ by about {size} (one standard "
                "deviation) more than their runs explain: each setting has something of its own, "
                "or each visit to one, and that is allowed for")  # fmt: skip
    return (f"that allows for something of its own at each setting, of about {size} (one standard "
            "deviation), there or not")  # fmt: skip


CLIMBS, FALLS = ("climbs", "jumps"), ("slides", "drops")  # little by little, and all at once
FEW = 3  # places where y does not go on as beside them, up to which each is told by itself


def places(told: dict, space: str) -> str:
    """Where y does not go on as it does on either side, in one go when there are many: between
    which settings, and by how much. (What y does; the reader knows that it is y.)"""
    ways = {b["y_to"] > b["y_from"] for b in told["breaks"] if not b["by"]}
    how = " or ".join(CLIMBS if ways == {True} else FALLS if ways == {False} else
                      ("jumps", "goes fast"))  # fmt: skip
    some, unit = [], " times as much"  # (which is said once)
    for b in told["breaks"]:
        a, z, by = b["y_from"], b["y_to"], b["by"]
        if by:
            far = f"to {in_figures(by['y'])} at {number(by['x'])} and back"
        elif space == "log":
            far, unit = f"{in_figures(z / a, 3)}{unit}", ""
        else:
            far = f"{in_figures(abs(z - a), 3)} {'more' if z > a else 'less'}"
        some.append(f"{number(b['from'])} and {number(b['to'])} ({far})")
    return f"{how} between {listed(some, 8)}"


def in_short(told: dict) -> list[tuple[float, float]]:
    """(setting, y) at the first of the settings that lines go through and at the last; and between
    them on either side of the longest way that y goes where it does not go on as beside it, or else
    where the lines turn nearest to the middle of the range (or at the middle one of them all)."""
    knots = {k["x"]: k["y"] for k in told["knots"]}
    xs, place = list(knots), math.log if told["powers"] else float
    middle = (place(xs[0]) + place(xs[-1])) / 2
    turns = [p["to"] for p in told["pieces"][:-1]] or xs[1:-1]
    some = [min(turns, key=lambda x: abs(place(x) - middle))] if turns else []
    ways = [[b["from"], *([b["by"]["x"]] if b["by"] else []), b["to"]] for b in told["breaks"]]
    if ways:
        up = min(knots.values()) > 0
        far = lambda x, z: abs(  # noqa: E731
            math.log(knots[z] / knots[x]) if up else knots[z] - knots[x]
        )
        some = max(ways, key=lambda way: far(*way[:2]))
    return [(x, knots[x]) for x in dict.fromkeys([xs[0], *some, xs[-1]])]


def _of_what(lines) -> str:
    """On the linear scale, where y gets small: what the percentages are of there."""
    least, ys = 0.1 * lines.picture.largest, lines.picture.seen[lines.at]
    if lines.space == "log" or min(ys) >= least or max(ys) <= -least:
        return ""
    where = "less" if min(ys) >= 0 else "nearer to zero"
    return f" (or of {in_figures(least, 3)}, a tenth of the largest y, where y is {where})"


def too_little(going) -> str:
    n = len(going.taken.settings())
    why = f" ({going.reasons[0]})" if going.reasons else ""
    lost = [x for x in going.taken.at if going.taken.lost(x)]
    left_out = "" if not lost else (
        f" ({settings(lost)} left out, because too many of the runs there failed)")  # fmt: skip
    kind, advice = going.dead_kind(), ""
    if kind and kind[0] == 2:  # (a range with twice the step asks for the others alone)
        low, step = going.question.range[0], going.question.step
        low += 0 if kind[1] else step
        rest = f"[{number(low)}, {number(going.question.range[1])}, {number(2 * step)}]"
        advice = f". Every other setting gave nothing: range = {rest} asks for the others alone"
    return (
        f"only {count(n, 'setting')} gave numbers that can be used{left_out}, and at least "
        f"{going.question.min_points} are needed to fit anything{why}{advice}"
    )


def all_failed(going) -> str:
    why = going.reasons[0] if going.reasons else "the experiment gave no number and no reason"
    return f"every run failed: {why}"


def failed_lasts(going) -> str:
    n = going.failed_lasts()
    at = settings([x for t in going.lasts[-n:] for x in t["at"]])
    return f"the laws that stood failed {n} last tests in a row (at {at})"


# ---- what goes with an answer --------------------------------------------------------------------

ONLY_JUST = 0.05  # a law that stands and fits the runs worse than this does so only just


def only_just(final: dict) -> dict | None:
    """When what an answer goes by fits the runs only just: which law fits best of those that it
    goes by (the one it names, or all that stand), how often a right law would miss by as much or
    more (`p`), and the settings furthest from what the answer says by their own errors, each with
    how far what was measured there lies above it (`off`). Worked out from the final verdict, so
    that it can be said of an answer that was given before."""
    by = [final["law"]] if final.get("law") else final.get("standing") or []
    fits = {r["law"]: r["p"] for r in final.get("ranking") or []
            if r["law"] in by and r.get("p") is not None}  # fmt: skip
    if final.get("exact") or not fits or max(fits.values()) >= ONLY_JUST:
        return None
    best = max(fits, key=lambda law: fits[law])
    log, least = final.get("space") == "log", 0.1 * (final.get("largest") or 0.0)
    said, off = {float(b["x"]): b["y"] for b in final.get("over_the_range") or []}, []
    for m in final.get("measured") or []:
        y, told = m["y"], said.get(float(m["x"]))
        if told is None or not m.get("se") or (log and min(y, told) <= 0):
            continue
        errors = math.log(y / told) * y / m["se"] if log else (y - told) / m["se"]
        above = y / told - 1 if log else (y - told) / (max(abs(told), least) or 1.0)
        off.append((abs(errors), m["x"], above))
    far = [(x, above) for errors, x, above in sorted(off, reverse=True)[:3] if errors >= 2]
    return {"law": best, "p": fits[best], "off": sorted(far)}


def how_well(told: dict, name=str) -> str:
    """What `only_just` found, for a reader: how rare such a misfit is, and where it lies."""
    out = (
        f"{name(told['law'])} fits what was measured only just: a right law would miss by this "
        f"much or more about once in {1 / told['p']:.0f} times (p = {told['p']:.2g}), and below "
        f"{LACK_OF_FIT:g} it would have been ruled out."
    )
    if told["off"]:
        where = [f"{number(x)}, where what was measured lies {miss(off)} "
                 f"{'above' if off > 0 else 'below'} what is said here"
                 for x, off in told["off"][:1]]  # fmt: skip
        where += [f"{number(x)}, {miss(off)} {'above' if off > 0 else 'below'}"
                  for x, off in told["off"][1:]]  # fmt: skip
        out += f" Furthest off by their own errors: {'; '.join(where)}."
    return out


def set_apart(going, picture, apart: float) -> dict:
    """The setting left out: what it gave, what the leading law says there, and the settings on
    either side, between which nothing is known."""
    from research_loop.experiment import observe

    o = observe(apart, [{"y": y} for y in going.taken.good(apart)])
    told = float(predict(picture.leader.fit, [apart])[0][0]) if picture.standing else math.nan
    mean = math.exp(o.log_mean) if picture.space == "log" and o.log_mean is not None else o.y
    near = [x for x in going.taken.settings() if x != apart]
    return {
        "x": apart, "y": mean, "runs": o.n, "law_says": told,
        "off": (mean - told) / abs(told) if told else math.nan,
        "below": max((x for x in near if x < apart), default=None),
        "above": min((x for x in near if x > apart), default=None),
    }  # fmt: skip


def by_the_runs(going, picture) -> tuple[float, list[float], list[float]] | None:
    """(how far y can be from the leading law, by each setting's own runs, at the settings that
    were measured about as well as the check asks; those settings; the others)."""
    told = picture.direct()
    if not told:
        return None
    from research_loop.picture import CHECK

    errors = picture._errors(picture.leader.fit) * picture.scale_at(picture.xs)
    enough = 1.5 * picture.allowance(going.tolerance) / CHECK
    well = [t for t, se in zip(told, errors, strict=True) if se <= enough]
    if len(well) < 3:
        well = told
    xs = [x for x, _, _ in well]
    return max(b for _, _, b in well), xs, [x for x, _, _ in told if x not in xs]


def means(going, picture) -> dict | None:
    """In log space y is the geometric mean of the runs. How far their plain mean lies above it,
    over all settings (`typical`), and at most, and where, among those with ten runs or more, for
    a handful of runs says little about that; None on the linear scale."""
    if picture is None or picture.space != "log" or picture.exact:
        return None
    ratio = [(o.y / math.exp(o.log_mean) - 1, o.x, o.n) for o in picture.rows
             if o.log_mean is not None]  # fmt: skip
    if not ratio:
        return None
    typical = float(np.average([r for r, _, _ in ratio], weights=[n for _, _, n in ratio]))
    most, at = max(((r, x) for r, x, n in ratio if n >= 10), default=(typical, None))
    return {"typical": typical, "most": most, "at": at}


def caveats(going, picture, apart, end, lines=None) -> list[str]:
    """What a reader has to know beside the answer, the most pressing first. `lines`: those that
    say what y is, when no law does."""
    out, taken = [], going.taken
    if picture is None:
        return out
    if apart is not None and picture.standing:
        s = set_apart(going, picture, apart)
        way = "above" if s["off"] > 0 else "below"
        out.append(
            f"The setting {number(apart)} is left out: over {count(s['runs'])} it lies "
            f"{abs(s['off']):.0%} {way} what the rest says. What y does between "
            f"{number(s['below'])} and {number(s['above'])} is not known."
        )
    if going.unasked and lines is None and not picture.drifts:
        at = list(dict.fromkeys(going.unasked))
        were, them = ("was", "it") if len(at) == 1 else ("were", "them")
        over = jumps(going, picture, end.law in going.question.laws)
        why = f"y jumps around {them}, and nothing had been said of y there that could be tested"
        if not all(any(a <= x <= b for a, b in over) for x in at):  # (it may be measured by now)
            why = ("what had been measured by then did not tell the laws how y goes there, and "
                   "nothing could be tested")  # fmt: skip
        out.append(
            f"{settings(at)} {were} kept aside for the last test. But {why}; "
            + (f"the last test was made at {settings(going.lasts[-1]['at'])} instead."
               if going.lasts else "no other was made.")
        )  # fmt: skip
    wild = wild_runs(going)
    if wild:
        x, y, middle, n = max(wild, key=lambda w: abs(w[1] - w[2]))
        seed = next((s for s, v in going.taken.at[x].items() if v == y), None)
        which = "" if seed is None or going.rows else f" (seed {seed})"
        out.append(
            f"{count(len(wild), 'run')} lie{'s' if len(wild) == 1 else ''} far from all the others "
            f"at {'its' if len(wild) == 1 else 'their'} setting: at {number(x)} one{which} gave "
            f"{in_figures(y, 3)} where the {n} there centre on {in_figures(middle, 3)}. If "
            f"something went wrong in {'it' if len(wild) == 1 else 'them'}, the answer is better "
            "without. "
            f"{'It counts' if len(wild) == 1 else 'They count'} for little in the fits: what is "
            "given as y is what an ordinary run gives, and not the average of all."
        )
    early = sum(e["body"].get("there_before") or 0 for e in going.mine("plan"))
    if early:
        asked = sum(sum(e["body"]["runs"].values()) for e in going.mine("plan"))
        out.append(
            f"{early:,} of the {asked:,} rows that tested a prediction were in the file before it "
            "was written down. The loop had not read them; whether anybody had, it cannot know."
        )
    visits = _visits(picture, lines.scatter if lines else picture.scatter)
    if visits:
        out.append(visits)
    if going.own_errors:
        out.append(
            "The experiment gives errors of its own with its values. They are in the records and "
            "were not used: here every error comes from how repeated runs scatter. lab ask uses "
            "them."
        )
    if picture.exact and not going.closed:
        proved = [o.x for o in picture.rows if o.n > 1]
        again = sum(o.n - 1 for o in picture.rows)
        if proved:
            rest = "" if len(proved) == len(picture.xs) else "; the others were measured once"
            out.append(
                f"That it repeats exactly was seen at {count(len(proved), 'setting')}, from "
                f"{number(proved[0])} to {number(proved[-1])}: every run gave the same{rest}. "
                f"With {count(again, 'run')} made a second time and none that differed, up to one "
                f"in {max(again // 3, 1)} may still do so (95%)."
            )
    if going.raised_by and end.law and end.law != going.raised_by:
        out.append(f"This was asked because {going.raised_by} seemed to fit here. With the runs "
                   f"made since, it is {end.law}.")  # fmt: skip
    failed = taken.told()
    if failed:
        why = f" The first said: {going.reasons[0]}" if going.reasons else ""
        told = f"{failed['failed']:,} of {failed['of']:,} runs gave no number."
        if failed["left_out"]:
            told += f" Left out for that: {settings(failed['left_out'])}."
        out.append(told + why)
    for whose, n, why, *_ in going.left_behind:
        out.append(f"{count(n)} that {whose} made of this experiment are not used: {why}.")
    if picture.drifts:  # nothing is said of y, so there is nothing to qualify
        return out
    beyond = [x for x in (failed or {}).get("left_out", []) if x > going.menu.high]
    if beyond:
        out.append(f"Nothing is said of what lies above {number(going.menu.high)}: "
                   f"no run gave a number at {number(min(beyond))}.")  # fmt: skip
    if end.law and going.rejected.get(end.law):
        rounds = going.rejected[end.law]
        out.append(f"{end.law}'s own predictions failed in round{'s' if len(rounds) > 1 else ''} "
                   f"{listed([str(r) for r in rounds], 9)}, before the later runs.")  # fmt: skip
    if picture.standing and not picture.exact:
        told = by_the_runs(going, picture)
        if told:
            most, well, few = told
            who = end.law or "one of the laws that still stand"
            rest = "" if not few else (
                f" (at {settings(few)} too few runs were made to say as much)")  # fmt: skip
            within = share(most, picture.space)
            if picture.about_zero:
                within = f"{most * 0.1 * picture.largest:.2g} (in its own units)"
            out.append(
                f"That takes {who} to be right. The runs alone, whatever the law, put y within "
                f"{within} of {picture.leader.name} at the {count(len(well), 'setting')} measured "
                f"well, all at once with 95% confidence{rest}."
            )
    if lines is None and (picture.standing or end.verdict == "known"):
        seen = {o.x: math.exp(o.log_mean) if picture.space == "log" else o.y for o in picture.rows}
        own, near = end.law in going.question.laws, picture.standing or picture.closest()[:1]
        for a, b in jumps(going, picture, own):
            one = end.law or (near[0].name if len(near) == 1 else None)
            both = f"{f'{one} passes' if one else 'the laws that stand pass'} both"
            both = both if picture.standing else f"{one} comes as near to both"
            out.append(f"From {number(a)} to {number(b)} y goes from {in_figures(seen[a], 3)} to "
                       f"{in_figures(seen[b], 3)}, and how is not known: {both}, whichever "
                       "way y takes in between.")  # fmt: skip
        for a, b in at_once(going, picture, own):
            what = f"{in_figures(seen[a], 3)} to {in_figures(seen[b], 3)}"
            out.append(
                f"From {number(a)} to {number(b)}, the next setting there is, y goes at once from "
                f"{what}."
            )
    gap = going.gap(picture)
    if gap and lines is None:  # (what is said of lines has it)
        by_factors = gap[0] > 0 and not narrow(going.menu.low, going.menu.high)
        apart_by = f"a factor of {gap[1] / gap[0]:.3g}" if by_factors else (
            number(float(f"{gap[1] - gap[0]:.6g}")))  # fmt: skip
        out.append(
            f"y was measured at {count(len(picture.xs), 'setting')}, the furthest neighbours "
            f"{apart_by} apart ({number(gap[0])} and {number(gap[1])}). A feature that fits "
            "between two of them would not have been seen."
        )
    if not picture.standing and picture.space != "log":
        small = [x for x, y in zip(picture.xs, picture.seen, strict=True)
                 if abs(y) < 0.1 * picture.largest]  # fmt: skip
        if small:
            out.append(f"At {settings(small)} y is close to zero, and what is given there as a "
                       "percentage is one of a tenth of the largest y measured.")  # fmt: skip
    if picture.standing and picture.small and not picture.about_zero:
        far = np.maximum(picture.widths(*picture.envelope()), picture.least) / picture.scale
        there = [f for x, f in zip(going.menu.settings, far, strict=True) if x in picture.small]
        known = " to ".join(dict.fromkeys(f"{of(there):.2g}" for of in (min, max)))
        out.append(
            f"At {settings(picture.small, 4)} y is small beside the largest measured, and a share "
            f"is there one of {in_figures(0.1 * picture.largest, 3)}. In y's own units it is known "
            f"to {known} there."
        )
    average = _average(going, picture)
    if average:
        out.insert(0 if average[1] else len(out), average[0])
    return out


def _average(going, picture) -> tuple[str, bool] | None:
    """(which average y is, whether it makes a difference that a reader has to know first)."""
    told = means(going, picture)
    if not told:
        return None
    text, much = "y is the typical value of the runs, their geometric mean.", False
    if told["most"] > going.tolerance / 3:
        much = True
        most = "" if told["at"] is None else (
            f", and by up to {told['most']:.0%} (at {number(told['at'])})")  # fmt: skip
        text += (f" Their plain average is higher, by about {told['typical']:.0%}{most}: for a law "
                 "of the average, set space = \"linear\" in the question.")  # fmt: skip
    return text, much


def _visits(picture, scatter) -> str | None:
    """When runs made in one round share an error that others do not."""
    if scatter is None or not scatter.visit:
        return None
    size = math.sqrt(scatter.visit)
    told = f"{math.expm1(size):.1%} of y" if picture.space == "log" else f"{size:.3g}"
    if scatter.visit_p >= VISITS:  # (what rests on single settings allows for it this soon)
        return (
            "Runs of one setting made in different rounds differ by more than runs made together "
            f"(p = {scatter.visit_p:.1g}). That may be chance, which does it one time in twenty; "
            "or the experiment drifts, or every visit has an error of its own, of about "
            f"{told}. The errors given here allow for it either way."
        )
    return (
        "Runs of one setting made in different rounds differ by more than runs made together (p = "
        f"{scatter.visit_p:.1g}): the experiment drifts, or every visit has an error of "
        f"its own, of about {told}. The errors given here allow for one that all the settings of a "
        "round share. More runs in one round do not mend it; more rounds do."
    )


WILD = 8.0  # robust standard deviations from the others at a setting


def wild_runs(going) -> list[tuple[float, float, float, int]]:
    """(setting, its value, the median of the others there, runs) of runs far from all the others
    at their setting: something else may have happened in them. Far is by the scatter of the
    middle half of the runs, no less at any setting than it usually is at the others."""
    values = {x: np.array(going.taken.good(x)) for x in going.taken.settings()}
    log = all(np.all(y > 0) for y in values.values())
    told = {}
    for x, y in values.items():
        z = np.log(y) if log else y
        told[x] = (y, z, float(np.median(z)), float(np.median(np.abs(z - np.median(z)))))
    usual = [size for y, _, _, size in told.values() if len(y) >= 4]
    if len(usual) < 3:
        return []
    out = []
    if not np.median(usual) > 0:  # most runs give the very same: one that does not stands out
        largest = max(abs(float(np.median(y))) for y, _, _, _ in told.values())
        for x, (y, _, _, _) in told.items():
            middle = float(np.median(y))
            off = np.abs(y - middle) > going.tolerance * (abs(middle) or largest)
            if len(y) >= 4 and 0 < np.sum(off) <= len(y) / 4:
                out += [(x, float(v), middle, len(y)) for v in y[off]]
        return out
    for x, (y, z, middle, size) in told.items():
        far = np.abs(z - middle) > WILD * 1.4826 * max(size, float(np.median(usual)))
        if len(y) >= 4:
            out += [(x, float(v), float(np.median(y)), len(y)) for v in y[far]]
    return out


def next_steps(going, picture, bills, end) -> list[dict]:
    """What further testing would be worth, the cheapest first, whether or not it can be paid for
    here; and where, outside the range, the laws that stand part company."""
    out = []
    for bill in bills:
        name = bill.goal == "tell the laws apart"
        if not name and bill.level > going.tolerance or (bill.arrives and not bill.whole()):
            continue
        bill = going.anew(bill, picture, going.apart)
        if end.law or (name and picture.exact and not picture.right(picture.leader.name)):
            continue
        rivals = picture.names(picture.blocking())
        what = (f"tell {picture.leader.name} from {listed(rivals)}" if name and rivals else
                f"name {picture.leader.name}" if name else
                f"know y to {going.tolerance:.0%} everywhere in the range")  # fmt: skip
        whole = bill.whole()
        out.append({
            "what": what, "arrives": bill.arrives, "runs": sum(whole.values()),
            going.meter: going.price(whole) if going.limits.metered else None,
            "at": {number(x): n for x, n in whole.items()} if bill.arrives else {},
            "price": price(going, bill),
        })  # fmt: skip
    out += every_setting(going, picture) + fill_gaps(going, picture) + cross(going, picture)
    out.sort(key=lambda s: (not s["arrives"], s["runs"]))
    far = part_company(going, picture)
    return out + ([far] if far else [])


def every_setting(going, picture) -> list[dict]:
    """What it takes to have y at every setting there is, for an outcome that repeats exactly and
    that no law gives exactly."""
    if not picture.repeats or going.question.range is None or going.question.step is None or (
        picture.standing and picture.right(picture.leader.name)):  # fmt: skip
        return []
    low, high = going.menu.low, going.menu.high
    rest = round((high - low) / going.question.step) + 1 - len(picture.xs)
    if rest < 1:
        return []
    batch = {x: 1 for x in going.menu.settings if not going.taken.count(x)}
    amount = going.price(batch) / max(len(batch), 1) * rest if going.limits.metered else None
    return [{
        "what": "have y at every setting there is, law or no law (set every = true in the "
                "question)", "arrives": True, "runs": rest, going.meter: amount, "at": {},
        "price": count(rest),
    }]  # fmt: skip


def fill_gaps(going, picture) -> list[dict]:
    """For a question without a range: settings that would leave no gap wider than a check's."""
    if going.question.range is not None or going.covered(picture):
        return []
    xs, out = picture.xs, []
    one = steps_of(xs, math.inf)  # whole numbers between whole numbers, in any unit
    step = 1.3 * going.menu.step(1.5)
    for a, b in zip(xs, xs[1:], strict=False):
        low, high = going.menu.at(a), going.menu.at(b)
        n = math.ceil((high - low) / step)
        figures = figures_in(a, b, n) if narrow(xs[0], xs[-1]) else 3
        for part in (i / n for i in range(1, n)):
            x = float(f"{going.menu.back(low + part * (high - low)):.{figures}g}")
            out.append(tidy(round(x / one) * one))
    out = [x for x in dict.fromkeys(out) if x not in xs][:20]
    if not out:
        return []
    n = max(1, int(np.median(list(picture.counts.values()))))
    return [{
        "what": "see whether anything happens in the gaps", "arrives": True, "runs": n * len(out),
        going.meter: None, "at": {number(x): n for x in out}, "price": count(n * len(out), "row"),
    }]  # fmt: skip


def cross(going, picture) -> list[dict]:
    """The settings half-way across the jumps that the laws which stand leave open. A question
    without a range asks for new rows, or settings, half-way between its own."""
    free, over, n = going.question.range is None, jumps(going, picture), going.unit(picture)
    if free:
        one = steps_of(picture.xs, math.inf)
        middle = lambda a, b: going.menu.back((going.menu.at(a) + going.menu.at(b)) / 2)  # noqa: E731
        places = {(a, b): tidy(round(written(middle(a, b), b - a) / one) * one) for a, b in over}
        over = [(a, b) for a, b in over if a < places[a, b] < b]
        n = max(1, int(np.median(list(picture.counts.values()))))
    if not over:
        return []
    batch = {places[a, b] if free else half_way(going.question, a, b): n for a, b in over}
    paid = going.limits.metered and not free
    return [{
        "what": f"see how y goes {_over(over)}", "gaps": True, "arrives": True,
        "runs": sum(batch.values()), going.meter: going.price(batch) if paid else None,
        "at": {number(x): n for x, n in batch.items()},
        "price": count(sum(batch.values()), "row") if going.closed else _in_all(going, batch),
    }]  # fmt: skip


def beyond(going, fit) -> list[dict]:
    """What a law says at two and four times the furthest setting, where nothing was measured (or,
    past a range that is narrow beside where it lies, as far again as the range goes and twice as
    far), with its own 95% band; where it says anything finite."""
    low, top = going.menu.low, going.menu.high
    if top <= 0 and not narrow(low, top):
        return []
    xs = [2 * top - low, 3 * top - 2 * low] if narrow(low, top) else [2.0 * top, 4.0 * top]
    if going.question.range is not None:
        xs = [going.question.snap(x) for x in xs]
    told = np.array(predict(fit, xs), dtype=float)
    return [{"x": x, "y": y, "low": low, "high": high}
            for x, y, low, high in zip(xs, *told, strict=True)
            if all(math.isfinite(v) for v in (y, low, high))]  # fmt: skip


def part_company(going, picture) -> dict | None:
    """Where, outside the range, the laws that still stand part company: the lowest and the
    highest that any of their own bands allows, and the two whose bands lie furthest apart, if any
    do (`apart`): those are the ones that runs there would tell from each other."""
    told = {e.name: beyond(going, e.fit) for e in picture.standing}
    at = []
    for x in sorted({t["x"] for many in told.values() for t in many}):
        here = [{"law": n, **t} for n, many in told.items() for t in many if t["x"] == x]
        if len(here) > 1:
            low, high = min(t["low"] for t in here), max(t["high"] for t in here)
            under, over = min(here, key=lambda t: t["high"]), max(here, key=lambda t: t["low"])
            pair = [under, over] if under["high"] < over["low"] else None
            at.append({"x": x, "low": low, "high": high, "laws": len(here), "apart": pair})
    if not at:
        return None
    return {"what": "outside the range, where the laws that stand part company", "beyond": at}


# ---- what the ledger holds -----------------------------------------------------------------------


def reading(going, picture) -> dict:
    """What a plan or a verdict records of the reading it rests on."""
    if picture is None:
        return {"failures": going.taken.told()}
    low = min(picture.bics.values(), default=0.0)
    out = {
        "space": picture.space, "tolerance": going.tolerance, "exact": picture.exact,
        "largest": max(abs(o.y) for o in picture.rows),
        "from": going.menu.low, "to": going.menu.high,
        "failures": going.taken.told(),
        "ranking": [
            {"law": e.name, "behind": picture.bics[e.name] - low, "constants": e.n_constants,
             "p": picture.p.get(e.name), "miss": picture.miss.get(e.name)}
            for e in picture.eligible
        ],
    }  # fmt: skip
    if left := picture.unjudged:
        out["unjudged" if picture.standing else "refused"] = left
        if (near := picture.comes_within(left)) is not None:
            out["comes_within"] = near
    if picture.drift is not None and picture.drift.p < 0.001:
        out["drift"] = {**dataclasses.asdict(picture.drift), "matters": picture.drifts}
    if picture.standing:
        widths = picture.widths(*picture.envelope())
        out |= {
            "standing": picture.names(), "leader": picture.leader.name,
            "blocking": picture.names(picture.blocking()), "width": picture.width,
            "widest_at": picture.menu.settings[int(np.argmax(widths))],
        }  # fmt: skip
        if over := jumps(going, picture):  # and how well it is known but for these
            out |= {"jumps": [list(j) for j in over], "but_for_jumps": picture.known_to()}
    return out


def accounts(going, bills) -> dict:
    """What was spent, what is left, and what the ways to settle the question cost."""
    return {
        "spent": going.spent, "left_runs": going.left_runs(),
        f"left_{going.meter}": going.left_amount() if going.limits.metered else None,
        "prices": [
            {"goal": b.goal, "level": b.level, "arrives": b.arrives, "runs": b.runs,
             **{part: {number(x): n for x, n in sorted(getattr(b, part).items())}
                for part in ("route", "check", "last")}}
            for b in bills
        ],
    }  # fmt: skip


def _constants(fit) -> dict:
    return {
        "law": fit.name, "formula": fit.formula, "words": in_words(fit.name),
        "params": dict(sorted(zip(fit.param_names, fit.params, strict=True))),
        "stderr": dict(sorted(zip(fit.param_names, fit.stderr, strict=True))),
        **({"limit": told} if (told := limit_of(fit)) else {}), **with_bounds(fit),
    }  # fmt: skip


def measured(going, picture, lines=None) -> list[dict]:
    """Every setting that gave numbers: its value as the fits use it, that value's own standard
    error, the plain mean, and its runs. `lines`: those that say what y is, when no law does."""
    out = []
    fit = picture.eligible[0].fit if picture.eligible else None
    errors = (
        picture._errors(fit) if fit is not None and not picture.exact else [0.0] * len(picture.xs)
    )
    if lines is not None:
        errors = lines.errors
    for o, se in zip(picture.rows, errors, strict=True):
        y = math.exp(o.log_mean) if picture.space == "log" else o.y
        out.append({"x": o.x, "y": y, "se": float(se) * (y if picture.space == "log" else 1.0),
                    "mean": o.y, "runs": o.n})  # fmt: skip
    return out


def statement(going, last, end) -> dict:
    """The body of a final verdict beyond the reading: everything the report and whoever tests
    next will want."""
    picture, apart = last.picture, last.apart
    if picture is None:
        return {"caveats": [], "nothing_measured": not going.taken.settings()}
    out = {
        "measured": measured(going, picture, last.lines),
        "caveats": caveats(going, picture, apart, end, last.lines),
        "means": means(going, picture), "last_tests": going.lasts,
    }  # fmt: skip
    if going.question.expect:
        out["expected"] = expected(going, picture, end, last.lines)
    if picture.drifts:
        return out
    if last.lines is not None:
        return out | by_lines(going, last)
    if apart is not None and picture.standing:
        out["set_apart"] = set_apart(going, picture, apart)
    if picture.standing:
        i = picture.lead
        if flat(picture) and not picture.exact:
            y, low, high = (float(v[0]) for v in predict(picture.leader.fit, [1.0]))
            out["one_value"] = {"y": y, "low": low, "high": high}
        own = end.law in going.question.laws
        low, high = picture.band(i) if own else picture.envelope()
        back = np.exp if picture.space == "log" else (lambda v: v)
        told = zip(going.menu.settings, back(picture.centre[i]), back(low), back(high), strict=True)
        out |= {
            "over_the_range": [
                {"x": x, "y": m, "low": lo, "high": hi, "runs": going.taken.count(x)}
                for x, m, lo, hi in told
            ],
            "constants": _constants(picture.leader.fit),
            "laws": [_constants(e.fit) for e in sorted(
                picture.standing, key=lambda e: e is not picture.leader)],
            "beyond_the_range": beyond(going, picture.leader.fit),
            "next": next_steps(going, picture, last.bills, end),
        }  # fmt: skip
        if end.verdict in ("found", "known") or going.covered(picture):
            # if the named law is right, or else one of those that stand
            seen = picture.repeats and going.seen_all()
            out["known_to"] = 0.0 if seen else picture.known_to(own)
        if over := jumps(going, picture, own):
            out["jumps"] = [list(j) for j in over]
        if over := at_once(going, picture, own):
            out["at_once"] = [list(j) for j in over]
        told = by_the_runs(going, picture)
        if told:
            out["by_the_runs_alone"], out["measured_well"] = told[0], told[1]
        return out
    if not picture.eligible:
        return out
    how = going.how(picture).told
    nearest = picture.closest()
    entry = nearest[0] if nearest and end.verdict == "known" else picture.eligible[0]
    y, _, _ = predict(entry.fit, list(going.menu.settings))
    near = nearest and end.verdict == "known"
    out |= {
        "misses": how, "constants": _constants(picture.as_near() if near else entry.fit),
        "nearest": [[x, float(v)] for x, v in zip(going.menu.settings, y, strict=True)],
        "next": [
            *(cross(going, picture) if near else []),
            *_still_to_ask(going, picture, last.bills), *_where_to_look(going, picture, how),
            *every_setting(going, picture),
        ],
    }  # fmt: skip
    if (lines := compared(going, picture)) is not None:
        out["own"] = _own(going, lines)
    if nearest:
        out["closest"] = {"law": nearest[0].name, "within": max(b for _, _, b in nearest[1])}
    if end.verdict == "known" and (over := jumps(going, picture)):
        out["jumps"] = [list(j) for j in over]
    return out


def by_lines(going, last) -> dict:
    """What a verdict has when no law fits, and straight lines from one measured setting to the
    next say what y is (`research_loop.joined`)."""
    picture, lines = last.picture, last.lines
    return {
        "from": lines.knots[0], "to": lines.knots[-1], "known_to": lines.level,
        "lines": {**_told(going, lines), "single": single_runs(going, lines)},
        "over_the_range": lines.curve(going.taken.count), "misses": going.how(picture).told,
        "next": _more_along(going, last) + every_setting(going, picture),
    }  # fmt: skip


def so_far(lines) -> dict:
    """What a plan and the verdict of a round record of the lines that they are about."""
    if lines is None:
        return {}
    most = max((lines.margins[i] for i in lines.at), default=None)
    return {"joined": {
        "level": lines.level, "margin": None if most is None else lines.picture.share(float(most)),
        "known": len(lines.knots), "of": len(lines.picture.xs), "width": lines.width,
        "open": lines.open(), "own": lines.told_own(),
    }}  # fmt: skip


def single_runs(going, lines) -> dict | None:
    """How near a single run comes to the typical value of its setting, over the settings that the
    lines reach across, each counted alike: what share of the runs come within the tolerance of it
    (`within`); on the log scale, how many times it the middle half of them are (`half`); and the
    setting where the fewest come so near, among those with ten runs or more (`least`). None when
    every run gives the same."""
    picture, shares, ratios = lines.picture, [], []
    if picture.exact:
        return None
    log, least = picture.space == "log", 0.1 * picture.largest
    for x, middle in zip(picture.xs, picture.seen, strict=True):
        if not lines.inside(x):
            continue
        y = np.array(going.taken.good(x), dtype=float)
        off = np.log(y) - middle if log else (y - middle) / max(abs(middle), least)
        near = float(np.mean(np.abs(off) <= picture.allowance(going.tolerance)))
        shares.append((near, x, len(y)))
        ratios += [(float(v), 1 / len(y)) for v in off]
    ratios.sort()
    so_many = np.cumsum([w for _, w in ratios]) / len(shares)
    at = [math.exp(ratios[int(np.searchsorted(so_many, q))][0]) for q in (0.25, 0.75)]
    few = min((s for s in shares if s[2] >= 10), default=None)
    return {
        "within": float(np.mean([s[0] for s in shares])), "tolerance": going.tolerance,
        "half": at if log else None,
        "least": few and {"x": few[1], "within": few[0], "runs": few[2]},
    }  # fmt: skip


def _more_along(going, last) -> list[dict]:
    """When straight lines say what y is: what would have it known to the tolerance, when it is
    not; what would show how y goes where that was left open; and whether anything happens in the
    widest gaps between settings. (`gaps`: runs that try the answer may have looked there since.)"""
    lines, out = last.lines, []
    better = next((b for b in last.bills if b.level <= going.tolerance), None)
    unit, finer = going.unit(lines.picture), going.lines(lines.picture, going.tolerance)
    short = not going.reached(lines.level)
    each_its_own = short and finer.least > finer.want
    if each_its_own:
        n = math.ceil(np.median([finer.runs_for(x) for x in lines.picture.xs]) / unit) * unit
        each = float(np.median([going.price({x: n}) for x in lines.picture.xs]))
        cost = f" ({took(each, going.question.money)})" * going.limits.metered
        out.append({
            "what": f"know y to {going.tolerance:.0%} at a setting that was not measured",
            "arrives": True, "runs": n, going.meter: each if going.limits.metered else None,
            "at": {}, "price": f"about {count(n)}{cost} at that very one, since each "
            f"{'has' if finer.told_own()['shows'] else 'may have'} something of its own",
        })  # fmt: skip
    first = short and better is not None and _asked_first(going, finer, better)[1]
    if first or each_its_own and not (better is not None and better.arrives):
        out += _still_to_ask(going, lines.picture, [better] * (better is not None))
    elif short and better is not None:
        whole = better.whole()
        out.append({
            "what": f"know y to {going.tolerance:.0%} everywhere in the range",
            "arrives": better.arrives, "runs": sum(whole.values()),
            going.meter: going.price(whole) if going.limits.metered else None,
            "at": {number(x): n for x, n in whole.items()} if better.arrives else {},
            "price": price(going, better),
        })  # fmt: skip
    for what, some in (
        ("see how y goes where that is not known", [(g.low, g.high) for g in lines.gaps if g.open]),
        ("see whether anything happens in the widest gaps", lines.told()["widest"]),
    ):
        middles = [half_way(going.question, a, b) for a, b in some]
        batch = {x: math.ceil(lines.runs_for(x) / unit) * unit for x in middles
                 if x is not None and not going.gone(x)}  # fmt: skip
        if batch:
            out.append({
                "what": what, "gaps": True, "arrives": True, "runs": sum(batch.values()),
                going.meter: going.price(batch) if going.limits.metered else None,
                "at": {number(x): m for x, m in sorted(batch.items())},
                "price": _in_all(going, batch),
            })  # fmt: skip
    return out


def _in_all(going, batch: dict[float, int]) -> str:
    """What some runs come to, in words."""
    cost = f" ({took(going.price(batch), going.question.money)})" * going.limits.metered
    return f"about {count(sum(batch.values()))}{cost}"


def _at_each(going, lines) -> list[dict]:
    """What it takes to know y at every setting there is to the level of these lines, where none
    tells how it is at another. Of a range with more than a thousand nothing is said."""
    every = [x for x in going.question.every_setting(1000) or [] if not going.gone(x)]
    batch = {x: n for x in every if (n := going.to_be_joined(lines, x))}
    if not batch:
        return []
    return [{
        "what": f"know y to {lines.level:.0%} at every setting there is", "arrives": True,
        "runs": sum(batch.values()), "at": {},
        going.meter: going.price(batch) if going.limits.metered else None,
        "price": f"{_in_all(going, batch)} at the {len(batch):,} that are left",
    }]  # fmt: skip


def without_last_digits(
    value: float, low: float, high: float, largest: float
) -> tuple[float, bool]:
    """(What the law of an exact outcome gives, without what the arithmetic adds: 2 and not
    2.0000000003, 0 and not 1e-16, but pi as it is; whether its interval is no wider than about a
    millionth of it, or, of a 0, of the `largest` y, which may be 0 as well)."""
    nought = abs(value) <= 1e-6 * (high - low) < math.inf
    six = 0.0 if nought else float(f"{value:.6g}")
    told = six if abs(six - value) <= 1e-8 * abs(value) or nought else value
    return told, high - low <= 2e-5 * ((largest or math.inf) if nought else abs(told))


def as_written(value: float, largest: float) -> float:
    """A value of an exact outcome without the last digits that its program's arithmetic leaves:
    0.3, and not 0.30000000000000004, which is more than 0.3. (`largest`: the largest y.)"""
    return 0.0 if abs(value) <= EQUAL * largest else float(f"{value:.12g}")


def _in_six(value: float, low: float, high: float, largest: float) -> tuple[float, float, float]:
    """The same with its interval; alone where that is so narrow and six figures are all of it."""
    told, narrow_ = without_last_digits(value, low, high, largest)
    return (told,) * 3 if narrow_ and told == float(f"{told:.6g}") else (told, low, high)


def expected(going, picture, end, lines=None) -> list[dict]:
    """What was written down beforehand, and how it came out (`research_loop.expect`). `lines`:
    those that say what y is, when no law does."""
    named = end.law if end.verdict == "found" else None
    fits, near = [e.fit for e in picture.standing], None
    if named in going.question.laws:
        fits = [picture.leader.fit]
    elif not fits and end.verdict == "known" and lines is None:
        near = picture.closest()
        fits = [picture.as_near()] if near else []

    def y_at(x: float) -> tuple | None:
        """(y, low, high, whether it was measured there, whether its own runs say so alone)"""
        there = going.taken.count(x) > 0
        if there and (x == going.apart or not fits and not picture.drifts):
            told = _by_its_runs(going, picture, x, lines)  # no law speaks for it, and they do
            return told and (*told, True, True)
        if lines is not None and lines.claims(x) and not going.taken.made(x):
            return (*(v[0] for v in lines.band([x])), False)
        if not fits or not going.menu.low <= x <= going.menu.high:
            return None
        if going.taken.made(x) and not there:  # not one run gave a number, or too few did
            return None
        if picture.exact and there:
            return (*(as_written(going.taken.good(x)[0], picture.largest),) * 3, True)
        told = np.array([predict(f, [x]) for f in fits], dtype=float)[:, :, 0]
        y = float(predict(picture.leader.fit if picture.standing else fits[0], [x])[0][0])
        low, high = float(np.min(told[:, 1])), float(np.max(told[:, 2]))
        if near:  # its law does not fit: y is known to lie so near it, and no nearer
            far = max(b for _, _, b in near[1])
            if picture.space == "log":
                return y, min(low, y / (1 + far)), max(high, y * (1 + far)), there
            far *= max(abs(y), 0.1 * picture.largest)
            return y, min(low, y - far), max(high, y + far), there
        if picture.exact:
            y, low, high = _in_six(y, low, high, picture.largest)
        return y, low, high, there

    constants, ways = {}, []
    if named:
        fit = picture.leader.fit
        reach, ways = intervals(fit), exchanges(KNOWN[named].formula, tuple(fit.param_names))
        constants = {name: (v, *reach[name])
                     for name, v in zip(fit.param_names, fit.params, strict=True)}  # fmt: skip
        if picture.exact:
            most = picture.largest
            constants = {name: _in_six(*told, most) for name, told in constants.items()}
    out = expect.score(
        going.question.expect, named=named, settled=end.verdict in ("found", "known"),
        standing=[e.name for e in picture.standing], tried=picture.laws, constants=constants,
        y_at=y_at, bounded=bounded_to(picture.leader.fit) if named else None, exact=picture.exact,
        ways=ways, refused=picture.refused,
    )  # fmt: skip
    if lines is None:
        return out
    return [{"by_the_lines" if k == "by_the_law" else k: v for k, v in e.items()} for e in out]


def _by_its_runs(going, picture, x: float, lines=None) -> tuple[float, float, float] | None:
    """y at a setting by the runs made there alone, with a 95% interval; None when one run, of an
    outcome that scatters, says nothing of how far it may be off. `lines`: those that say what y is
    when no law does; the errors that are given with them are used then."""
    good = np.array(going.taken.good(x), dtype=float)
    log = picture.space == "log"
    if lines is not None and x in picture.xs:
        i = picture.xs.index(x)
        y, far = float(picture.seen[i]), 2 * float(lines.errors[i])
        return tuple(math.exp(v) if log else v for v in (y, y - far, y + far))
    if not len(good) or (log and np.any(good <= 0)) or (len(good) == 1 and not picture.exact):
        return None
    told, n = np.log(good) if log else good, len(good)
    far = 0.0
    if n > 1 and not picture.exact:
        far = float(stats.t.isf(0.025, n - 1) * np.std(told, ddof=1) / math.sqrt(n))
    y = float(np.mean(told))
    return tuple(math.exp(v) if log else v for v in (y, y - far, y + far))


def _where_to_look(going, picture, how) -> list[dict]:
    """When no law fits: settings worth measuring next, on either side of the worst misses."""
    xs, out = picture.xs, []
    free = np.array([not going.taken.count(x) for x in going.menu.settings])
    for x in how["worst"][:4]:
        i = xs.index(x)
        for other in (xs[i - 1] if i else None, xs[i + 1] if i + 1 < len(xs) else None):
            new = going.menu.between(x, other, free) if other is not None else None
            if new is not None and new not in out:
                out.append(new)
    if not out:
        return []
    n = int(np.median(list(picture.counts.values())))
    return [{
        "what": f"see how y goes where {how['best']} misses most", "arrives": True,
        "runs": n * len(out), going.meter: None, "at": {number(x): n for x in sorted(out)},
        "price": f"about {count(n * len(out))}",
    }]  # fmt: skip
