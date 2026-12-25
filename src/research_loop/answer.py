"""What `lab go` says: why it takes a step, and what it has to tell when it ends.

An answer has a sentence (`note`) and what goes with it (`caveats`): what was left out, how far
apart the settings measured are, how close the runs themselves hold y whatever the law, and which
average is meant. They are worked out from the runs and the record, never from what usually holds.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Sequence

import numpy as np
from kepler import predict

from research_loop.curves import in_words

MANY = 4  # names in a sentence, before "and 3 more"
UNITS = (0.02, 20_000.0)  # the size of y for which the errors of laws and curves were found right


def near_zero(going) -> str:
    return ("y is small beside how much the runs scatter, so "
            f"{going.tolerance:.0%} of it is out of reach")  # fmt: skip


# ---- words for numbers ---------------------------------------------------------------------------


def number(x: float) -> str:
    """A setting exactly as it was used."""
    return f"{x:.12g}"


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
        return "hardly at all"
    told = share(width, space)
    return f"to {told}" if width < 0.5 else f"only to within {told}"


def of_what(picture) -> str:
    """On the linear scale, where y gets small: what the percentages are of there."""
    if not picture.standing or not picture.small:
        return ""
    return f" (or of {0.1 * picture.largest:.3g}, a tenth of the largest y, where y is less)"


def count(n: int, what: str = "run") -> str:
    return f"{n:,} {what}{'' if n == 1 else 's'}"


def time(seconds: float) -> str:
    if seconds < 1:
        return f"{seconds * 1000:.3g} ms"
    if seconds < 90:
        return f"{seconds:.2g} s"
    return f"{seconds / 60:.3g} minutes" if seconds < 5400 else f"{seconds / 3600:.3g} hours"


def budget(limits) -> str:
    parts = [count(int(limits.runs))] if math.isfinite(limits.runs) else []
    parts += [f"{limits.minutes:g} minutes"] if math.isfinite(limits.minutes) else []
    return " and ".join(parts)


def left(going) -> str:
    parts = [count(int(max(going.left_runs(), 0)))] if math.isfinite(going.limits.runs) else []
    if going.limits.timed:
        parts.append(time(max(going.left_seconds(), 0.0)))
    return " and ".join(parts) + " of what was allowed" + (" are" if parts else "") + " not used"


def price(going, bill) -> str:
    """A bill in words: the whole of it, what to allow for it, and its parts."""
    if not bill.arrives:
        return "more than can be planned"
    whole = bill.whole()
    n = sum(whole.values())
    told = f"about {count(n)}"
    if going.limits.timed:
        told += f" ({time(going.price(whole))})"
    if bill.route or n >= 100:
        more = 2.0 if bill.goal == "tell the laws apart" and bill.route else 1.25
        told += f" (an estimate: allow {allowance(n, more):,})"
    what = "to rule out the rivals" if bill.goal == "tell the laws apart" else "to pin y down"
    parts = [f"{sum(part.values()):,} {name}" for part, name in (
        (bill.route, what), (bill.check, "to check the whole range"),
        (bill.last, "for the last test")) if part]  # fmt: skip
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
    return (f"y is known {to(picture.width, picture.space)} over the range; "
            f"{share(bill.level, picture.space)} should take {runs}")  # fmt: skip


def _so_far(picture, bill) -> str:
    if bill.goal == "tell the laws apart":
        return f"{picture.leader.name} can be named"
    return f"y is known {to(picture.width, picture.space)}"


def why_check(picture, bill, tolerance: float) -> str:
    how = f", measured to {bill.level:.0%}?" if bill.level > tolerance else "?"
    return f"{_so_far(picture, bill)}; is that so across the whole range{how}"


def why_break(picture, bill, weak) -> str:
    if picture.exact:
        return (f"{_so_far(picture, bill)}; does it come out the same again at the "
                f"{count(len(weak), 'setting')} that were measured once?")  # fmt: skip
    where = f"{settings(weak)}, where the runs so far leave the most room for it"
    return (f"{_so_far(picture, bill)}; but does {picture.leader.name} miss by more than "
            f"{bill.level:.0%} at {where}?")  # fmt: skip


def why_last(going, picture, bill, aside) -> str:
    at = settings([x for x in bill.last if x in aside])
    if going.lasts:
        return f"{_so_far(picture, bill)}; does it hold at {at}, after the last test at " + (
            f"{settings(going.lasts[-1]['at'])}?")  # fmt: skip
    if any(going.taken.made(x) for x in bill.last if x in aside):
        return (f"{_so_far(picture, bill)}, and every setting was measured before; does it hold in "
                f"new runs at {at}?")  # fmt: skip
    where = "the setting kept aside" if len(aside) == 1 else "the settings kept aside"
    return f"{_so_far(picture, bill)}; does it hold at {where}, {at}?"


# ---- the answers ---------------------------------------------------------------------------------


def _where(going, picture=None) -> str:
    """The range that is spoken of; and when the settings measured leave a hole in it, that."""
    told = f"from {number(going.menu.low)} to {number(going.menu.high)}"
    if picture is None or going.covered(picture):
        return told
    a, b = going.gap(picture)
    return (f"{told}, if nothing happens between the settings measured (the widest gap is "
            f"{number(a)} to {number(b)})")  # fmt: skip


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
    low, high = picture.band(picture.lead) if listed_law else picture.envelope()
    kind = "" if entry.name in going.question.laws else (
        f" ({in_words(entry.name)}: a stand-in curve, not on the question's list, so a "
        "description with no reason behind it)")  # fmt: skip
    if entry.name == "constant" and not picture.exact:
        return f"{_no_trend(going, picture)}; {_tested(going, ['constant'])}"
    if picture.exact:
        but = f", but for the setting {number(apart)}" if apart is not None else ""
        return (
            f"{entry.name}{kind} gives y exactly at every one of the {len(picture.xs)} settings "
            f"measured {_where(going)}{but}"
            + (f"; {t}" if (t := _tested(going, [entry.name])) else "")
        )
    width = float(np.max(picture.widths(low, high)))
    but = f" but the setting {number(apart)}" if apart is not None else ""
    return (
        f"{entry.name}{kind} fits everything measured{but}, and every law or curve as simple is "
        f"ruled out; {_tested(going, [entry.name])}. "
        + ("If it is exactly right, it gives y " if listed_law else
           "Whichever law or curve that still stands is right, y is known ")
        + f"{to(width, picture.space)}{of_what(picture)} anywhere {_where(going, picture)}"
    )  # fmt: skip


def known(going, picture, apart) -> str:
    names = picture.names()
    tested = _tested(going, names)
    if picture.exact:
        return _nearly(going, picture) + (f"; {tested}" if tested else "")
    if flat(picture):
        return f"{_no_trend(going, picture)}; {tested}"
    if len(names) == 1:
        return (
            f"{names[0]} is the one law that still stands, and if it is right y is known "
            f"{to(picture.width, picture.space)}{of_what(picture)} everywhere "
            f"{_where(going, picture)}; {tested}"
        )
    return (
        f"which law it is stays open ({len(names)} still stand: {listed(names)}) and makes no "
        f"practical difference: whichever is right, y is known {to(picture.width, picture.space)}"
        f"{of_what(picture)} everywhere {_where(going, picture)}; {tested}"
    )


def every(going, picture) -> str:
    """When an outcome that repeats exactly was measured at every setting there is."""
    told = (
        "it repeats exactly, and y was measured at every one of the "
        f"{len(picture.xs)} settings there are {_where(going)}: the table has it"
    )
    if picture.standing:
        name = picture.leader.name
        return f"{told}. No law gives it exactly; {name} comes within {share(picture.miss[name])}"
    return f"{told}. No law comes within {going.tolerance:.0%} of it; {going.how(picture)['note']}"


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
    still stands but another law is clearly ahead, there is one, if not enough to go by."""
    return picture.standing and picture.leader.name == "constant"


def _about_zero(going, picture) -> str:
    """Where y is about zero, and some law of x does better than one value."""
    far = picture.width * 0.1 * picture.largest
    told = f"y is known to about {far:.2g}, in its own units, {_where(going)}"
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
    )


def _nearly(going, picture) -> str:
    """What a law that is not the outcome itself says of an outcome that repeats exactly."""
    lead = picture.leader.name
    return (
        f"{lead} comes within {share(max(picture.miss[lead], 1e-9))} of y at every one of the "
        f"{len(picture.xs)} settings measured {_where(going)}; the outcome repeats exactly, so "
        f"{lead} is not the law itself, and at a setting that was not measured it can miss by more "
        f"(allow {share(picture.width, picture.space)})"
    )


def _prices(going, bills, picture, apart) -> list[str]:
    known = picture.width <= going.tolerance
    whole = every_setting(going, picture)
    if whole:
        return [f"to have y at every setting there is would take {whole[0]['price']} (every = true "
                "in the question)"]  # fmt: skip
    out = []
    for bill in (going.anew(b, picture, apart) for b in bills):
        if bill.goal == "tell the laws apart":
            out.append(f"to name a law would take {price(going, bill)}")
        elif bill.level <= going.tolerance:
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
        told = f"y is known {to(picture.width, picture.space)} over the range if {which}"
    told += _reach(going, picture)
    if going.closed:
        return told + "; the table has no more to say (*What to test next* does)"
    if picture.about_zero:
        return "; ".join([told, near_zero(going), left(going)])
    rest = [b for b in bills if b.whole() or not b.arrives]
    return "; ".join([told, *_prices(going, rest, picture, apart), left(going)])


def roughly(going, picture, apart, bill, bills) -> str:
    """When y is known to a coarser level than was asked, checked and tested."""
    told = (f"y is known {to(picture.width, picture.space)}{of_what(picture)} {_where(going)}, "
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


def none(going, picture, how) -> str:
    told = "no law on the list and none of the stand-in curves fits everything measured"
    if going.looked:
        told += ", also after measuring again where they missed"
    return f"{told}; {how['note']}"


def too_little(going) -> str:
    n = len(going.taken.settings())
    why = f" ({going.reasons[0]})" if going.reasons else ""
    lost = [x for x in going.taken.at if going.taken.lost(x)]
    left_out = "" if not lost else (
        f" ({settings(lost)} left out, because too many of the runs there failed)")  # fmt: skip
    return (
        f"only {count(n, 'setting')} gave numbers that can be used{left_out}, and at least "
        f"{going.question.min_points} are needed to fit anything{why}"
    )


def all_failed(going) -> str:
    why = going.reasons[0] if going.reasons else "the experiment gave no number and no reason"
    return f"every run failed: {why}"


def failed_lasts(going) -> str:
    n = going.failed_lasts()
    at = settings([x for t in going.lasts[-n:] for x in t["at"]])
    return f"the laws that stood failed {n} last tests in a row (at {at})"


# ---- what goes with an answer --------------------------------------------------------------------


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


def another_unit(picture) -> str | None:
    """A word when y is far from the size that the errors of laws and curves were checked with."""
    middle = float(np.median([abs(o.y) for o in picture.rows]))
    if picture.exact or not middle > 0 or UNITS[0] <= middle <= UNITS[1]:
        return None
    factor = round(math.log10(middle))
    way = f"divided by 1e{factor}" if factor > 0 else f"multiplied by 1e{-factor}"
    return (
        f"y lies around {middle:.1g} here. The errors of some laws and curves come out too small when "
        f"y is that far from 1 (they were found right between about {UNITS[0]:g} and "
        f"{UNITS[1]:,.0f}), and then too much is claimed. Give y {way}, in another unit."
    )


def caveats(going, picture, apart, end) -> list[str]:
    """What a reader has to know beside the answer, the most pressing first."""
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
    unit = another_unit(picture)
    if unit:
        out.append(unit)
    wild = wild_runs(going)
    if wild:
        x, y, middle, n = max(wild, key=lambda w: abs(w[1] - w[2]))
        seed = next((s for s, v in going.taken.at[x].items() if v == y), None)
        which = "" if seed is None or going.rows else f" (seed {seed})"
        out.append(
            f"{count(len(wild), 'run')} lie{'s' if len(wild) == 1 else ''} far from all the others "
            f"at {'its' if len(wild) == 1 else 'their'} setting: at {number(x)} one{which} gave "
            f"{y:.3g} where the {n} there centre on {middle:.3g}. If something went wrong in "
            f"{'it' if len(wild) == 1 else 'them'}, the answer is better without. "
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
    visits = _visits(going, picture)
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
    for whose, n, why in going.left_behind:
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
    gap = going.gap(picture)
    if gap:
        apart_by = (f"a factor of {gap[1] / gap[0]:.3g}" if gap[0] > 0
                    else number(gap[1] - gap[0]))  # fmt: skip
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
        out.append(
            f"At {settings(picture.small, 4)} y is small beside the largest measured, and a share "
            f"is there one of {0.1 * picture.largest:.3g}. In y's own units it is known to "
            f"{min(there):.2g} to {max(there):.2g} there."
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


def _visits(going, picture) -> str | None:
    """When runs made in one round share an error that others do not."""
    if not picture.visit:
        return None
    size = math.sqrt(picture.visit)
    told = f"{math.expm1(size):.1%} of y" if picture.space == "log" else f"{size:.3g}"
    return (
        "Runs of one setting made in different rounds differ by more than runs made together (p = "
        f"{picture.scatter.visit_p:.1g}): the experiment drifts, or every visit has an error of "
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
        for x, (y, _, _, _) in told.items():
            middle = float(np.median(y))
            off = np.abs(y - middle) > going.tolerance * (abs(middle) or 1.0)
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
            "seconds": going.price(whole) if going.limits.timed else None,
            "at": {number(x): n for x, n in whole.items()} if bill.arrives else {},
            "price": price(going, bill),
        })  # fmt: skip
    out += every_setting(going, picture) + fill_gaps(going, picture)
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
    seconds = going.price(batch) / max(len(batch), 1) * rest if going.limits.timed else None
    return [{
        "what": "have y at every setting there is, law or no law (set every = true in the "
                "question)", "arrives": True, "runs": rest, "seconds": seconds, "at": {},
        "price": count(rest),
    }]  # fmt: skip


def fill_gaps(going, picture) -> list[dict]:
    """For a question without a range: settings that would leave no gap wider than a check's."""
    if going.question.range is not None or going.covered(picture):
        return []
    xs, out = picture.xs, []
    step = 1.3 * going.menu.step(1.5)
    for a, b in zip(xs, xs[1:], strict=False):
        low, high = going.menu.at(a), going.menu.at(b)
        n = math.ceil((high - low) / step)
        for part in (i / n for i in range(1, n)):
            x = low + part * (high - low)
            x = float(f"{going.menu.back(x):.3g}")
            out.append(float(round(x)) if all(v.is_integer() for v in xs) else x)
    out = [x for x in dict.fromkeys(out) if x not in xs][:20]
    if not out:
        return []
    n = max(1, int(np.median(list(picture.counts.values()))))
    return [{
        "what": "see whether anything happens in the gaps", "arrives": True, "runs": n * len(out),
        "seconds": None, "at": {number(x): n for x in out}, "price": count(n * len(out), "row"),
    }]  # fmt: skip


def beyond(going, fit) -> list[dict]:
    """What a law says at two and four times the furthest setting, where nothing was measured,
    with its own 95% band; where it says anything finite."""
    top = going.menu.high
    if top <= 0:
        return []
    xs = [2.0 * top, 4.0 * top]
    told = np.array(predict(fit, xs), dtype=float)
    return [{"x": x, "y": y, "low": low, "high": high}
            for x, y, low, high in zip(xs, *told, strict=True)
            if all(math.isfinite(v) for v in (y, low, high))]  # fmt: skip


def part_company(going, picture) -> dict | None:
    """Where, outside the range, the laws that still stand part company: the lowest and the
    highest that any of their own bands allows."""
    told = {e.name: beyond(going, e.fit) for e in picture.standing}
    at = []
    for x in sorted({t["x"] for many in told.values() for t in many}):
        here = [t for many in told.values() for t in many if t["x"] == x]
        if len(here) > 1:
            low, high = min(t["low"] for t in here), max(t["high"] for t in here)
            at.append({"x": x, "low": low, "high": high, "laws": len(here)})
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
        "largest": picture.largest, "from": going.menu.low, "to": going.menu.high,
        "failures": going.taken.told(),
        "ranking": [
            {"law": e.name, "behind": picture.bics[e.name] - low, "constants": e.n_constants,
             "p": picture.p.get(e.name), "miss": picture.miss.get(e.name)}
            for e in picture.eligible
        ],
    }  # fmt: skip
    if picture.drift is not None and picture.drift.p < 0.001:
        out["drift"] = {**dataclasses.asdict(picture.drift), "matters": picture.drifts}
    if picture.standing:
        widths = picture.widths(*picture.envelope())
        out |= {
            "standing": picture.names(), "leader": picture.leader.name,
            "blocking": picture.names(picture.blocking()), "width": picture.width,
            "widest_at": picture.menu.settings[int(np.argmax(widths))],
        }  # fmt: skip
    return out


def accounts(going, bills) -> dict:
    """What was spent, what is left, and what the ways to settle the question cost."""
    return {
        "spent": going.spent, "left_runs": going.left_runs(),
        "left_seconds": going.left_seconds() if going.limits.timed else None,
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
    }  # fmt: skip


def measured(going, picture) -> list[dict]:
    """Every setting that gave numbers: its value as the fits use it, that value's own standard
    error, the plain mean, and its runs."""
    out = []
    fit = picture.eligible[0].fit if picture.eligible else None
    errors = (
        picture._errors(fit) if fit is not None and not picture.exact else [0.0] * len(picture.xs)
    )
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
    out = {"measured": measured(going, picture), "caveats": caveats(going, picture, apart, end),
           "means": means(going, picture), "last_tests": going.lasts}  # fmt: skip
    if picture.drifts:
        return out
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
            out["known_to"] = 0.0 if seen else (
                max(float(np.max(picture.widths(low, high))), picture.least))  # fmt: skip
        told = by_the_runs(going, picture)
        if told:
            out["by_the_runs_alone"], out["measured_well"] = told[0], told[1]
        return out
    if not picture.eligible:
        return out
    how = going.how(picture)
    nearest = picture.closest()
    entry = nearest[0] if nearest and end.verdict == "known" else picture.eligible[0]
    y, _, _ = predict(entry.fit, list(going.menu.settings))
    out |= {
        "misses": how, "constants": _constants(entry.fit),
        "nearest": [[x, float(v)] for x, v in zip(going.menu.settings, y, strict=True)],
        "next": _where_to_look(going, picture, how) + every_setting(going, picture),
    }  # fmt: skip
    if nearest:
        out["closest"] = {"law": nearest[0].name, "within": max(b for _, _, b in nearest[1])}
    return out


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
        "runs": n * len(out), "seconds": None, "at": {number(x): n for x in sorted(out)},
        "price": f"about {count(n * len(out))}",
    }]  # fmt: skip
