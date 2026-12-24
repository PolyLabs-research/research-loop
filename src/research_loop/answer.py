"""What `lab go` says: why it takes a step, and what it has to tell when it ends.

An answer has a sentence (`note`) and what goes with it (`caveats`): what was left out, how far
apart the settings measured are, how close the runs themselves hold y whatever the law, and which
average is meant. They are worked out from the runs and the record, never from what usually holds.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
from kepler import predict

from research_loop.curves import in_words

MANY = 4  # names in a sentence, before "and 3 more"


# ---- words for numbers ---------------------------------------------------------------------------


def number(x: float) -> str:
    """A setting exactly as it was used."""
    return f"{x:.12g}"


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
    return f"a factor of {1 + width:.{figures}g}" if space == "log" else f"{width:.2g} times itself"


def to(width: float, space: str = "log") -> str:
    """ "to 7.3%", "only to within a factor of 2.1", "hardly at all"."""
    if not math.isfinite(width) or width > 9:
        return "hardly at all"
    told = share(width, space)
    return f"to {told}" if width < 0.5 else f"only to within {told}"


def count(n: int, what: str = "run") -> str:
    return f"{n:,} {what}{'' if n == 1 else 's'}"


def time(seconds: float) -> str:
    if seconds < 1:
        return f"{seconds * 1000:.2g} ms"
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
    """A bill in words: the whole of it, and its parts."""
    if not bill.arrives:
        return "more than can be planned"
    whole = bill.whole()
    told = f"about {count(sum(whole.values()))}"
    if going.limits.timed:
        told += f" ({time(going.price(whole))})"
    what = "to rule out the rivals" if bill.goal == "tell the laws apart" else "to pin y down"
    parts = [f"{sum(part.values()):,} {name}" for part, name in (
        (bill.route, what), (bill.check, "to check the whole range"),
        (bill.last, "for the last test")) if part]  # fmt: skip
    return told + (f": {listed(parts)}" if len(parts) > 1 else f" {parts[0].partition(' ')[2]}"
                   if parts else "")  # fmt: skip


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


def why_last(going, picture, bill) -> str:
    at = settings(bill.last)
    if going.lasts:
        return f"{_so_far(picture, bill)}; does it hold at {at}, after the last test at " + (
            f"{settings(going.lasts[-1]['at'])}?")  # fmt: skip
    where = "the setting kept aside" if len(bill.last) == 1 else "the settings kept aside"
    return f"{_so_far(picture, bill)}; does it hold at {where}, {at}?"


# ---- the answers ---------------------------------------------------------------------------------


def _where(going) -> str:
    return f"from {number(going.menu.low)} to {number(going.menu.high)}"


def _tested(going, names: Sequence[str]) -> str:
    """The last test that one of these laws passed, if there was one."""
    if not going.passed(names):
        return ""
    who = [n for n in going.lasts[-1]["passed"] if n in names]
    whose = "it" if len(names) == 1 else listed(who, 3)
    return f"{whose} passed the last test at {settings(going.lasts[-1]['at'])}"


def found(going, picture, apart) -> str:
    entry = picture.leader
    low, high = picture.band(picture.lead)
    kind = "" if entry.name in going.question.laws else (
        f" ({in_words(entry.name)}: a stand-in curve, not on the question's list, so a "
        "description with no reason behind it)")  # fmt: skip
    if entry.name == "constant" and not picture.exact:
        return f"{_no_trend(going, picture)}; {_tested(going, ['constant'])}"
    if picture.exact:
        return (
            f"{entry.name}{kind} gives y exactly at every one of the {len(picture.xs)} settings "
            f"measured {_where(going)}" + (f"; {t}" if (t := _tested(going, [entry.name])) else "")
        )
    width = float(np.max(picture.widths(low, high)))
    return (
        f"{entry.name}{kind} fits everything measured, and every law or curve as simple is ruled "
        f"out; {_tested(going, [entry.name])}. If it is exactly right, it gives y "
        f"{to(width, picture.space)} anywhere {_where(going)}"
    )


def known(going, picture, apart) -> str:
    names = picture.names()
    tested = _tested(going, names)
    if picture.exact:
        lead = picture.leader.name
        return (
            f"{lead} comes within {share(max(picture.miss[lead], 1e-9))} of every value measured, "
            f"and the outcome repeats exactly, so {lead} is not the law itself; what is said of y "
            f"between the settings measured is good to {share(picture.width, picture.space)}"
            + (f"; {tested}" if tested else "")
        )
    if "constant" in names:
        return f"{_no_trend(going, picture)}; {tested}"
    if len(names) == 1:
        return (
            f"{names[0]} is the one law that still stands, and if it is right y is known "
            f"{to(picture.width, picture.space)} everywhere {_where(going)}; {tested}"
        )
    return (
        f"which law it is stays open ({len(names)} still stand: {listed(names)}) and makes no "
        f"practical difference: whichever is right, y is known {to(picture.width, picture.space)} "
        f"everywhere {_where(going)}; {tested}"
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


def _no_trend(going, picture) -> str:
    """What to say when one value explains everything: the value, and how far y can still be from
    it anywhere in the range if one of the other laws that stand is right."""
    entry = next(e for e in picture.standing if e.name == "constant")
    y, low, high = (float(v[0]) for v in predict(entry.fit, [picture.menu.low]))
    down, up = picture.envelope()
    at = math.log(y) if picture.space == "log" else y
    far = max(float(np.max(up)) - at, at - float(np.min(down)))
    how = share(math.expm1(min(far, 700.0))) if picture.space == "log" else f"{far:.3g}"
    told = f"no sign that y depends on x: one value, {y:.4g} ({low:.4g} to {high:.4g}), fits all "
    return told + (f"{int(picture.runs.n_runs):,} runs, and whichever law is right y stays within "
                   f"{how} of it {_where(going)}")  # fmt: skip


def close(going, picture, entry, direct) -> str:
    worst = max(b for _, _, b in direct)
    return (
        f"no law fits exactly, but {entry.name} ({in_words(entry.name)}) comes within "
        f"{share(worst)} of y at every one of the {len(direct)} settings measured {_where(going)}, "
        f"by the runs made there (95%, all at once), and did so in the last test at "
        f"{settings(going.lasts[-1]['at'])}"
    )


def _prices(going, bills) -> list[str]:
    out = []
    for bill in bills:
        if bill.goal == "tell the laws apart":
            out.append(f"to name a law would take {price(going, bill)}")
        elif bill.level <= going.tolerance:
            out.append(f"to know y to {going.tolerance:.0%} would take {price(going, bill)}")
    return out


def unsettled(going, picture, bills, apart) -> str:
    """When nothing that would settle it can be paid for."""
    if "constant" in picture.names():
        told = _no_trend(going, picture)
    else:
        told = f"y is known {to(picture.width, picture.space)} over the range"
    if going.closed:
        return told + "; the table has no more to say (*What to test next* does)"
    parts = [told, *_prices(going, [b for b in bills if b.whole() or not b.arrives])]
    return "; ".join([*parts, left(going)])


def roughly(going, picture, apart, bill, bills) -> str:
    """When y is known to a coarser level than was asked, checked and tested."""
    told = (f"y is known {to(picture.width, picture.space)} {_where(going)}, checked to "
            f"{share(bill.level)}, not to the {going.tolerance:.0%} asked for; "
            f"{_tested(going, picture.names())}")  # fmt: skip
    if "constant" in picture.names():
        told = f"{_no_trend(going, picture)}; {told}"
    if going.closed:
        return told
    rest = [b for b in bills if b is not bill and (b.whole() or not b.arrives)]
    return "; ".join([told, *_prices(going, rest), left(going)])


def none(going, picture, how) -> str:
    told = "no law on the list and none of the stand-in curves fits everything measured"
    if going.looked:
        told += ", also after measuring again where they missed"
    return f"{told}; {how['note']}"


def too_little(going) -> str:
    n = len(going.taken.settings())
    why = f" ({going.reasons[0]})" if going.reasons else ""
    return (
        f"only {count(n, 'setting')} gave numbers, and at least {going.question.min_points} are "
        f"needed to fit anything{why}"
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
    """In log space y is the geometric mean of the runs. How far their plain mean lies from it, at
    most, and where; None on the linear scale."""
    if picture is None or picture.space != "log" or picture.exact:
        return None
    ratio = [(o.y / math.exp(o.log_mean) - 1, o.x) for o in picture.rows if o.log_mean is not None]
    most, at = max(ratio, default=(0.0, None))
    return {"most": most, "at": at}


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
    failed = taken.told()
    if failed:
        why = f" The first said: {going.reasons[0]}" if going.reasons else ""
        told = f"{failed['failed']:,} of {failed['of']:,} runs gave no number."
        if failed["left_out"]:
            told += f" Left out for that: {settings(failed['left_out'])}."
        out.append(told + why)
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
            out.append(
                f"That takes {who} to be right. The runs alone, whatever the law, put y within "
                f"{share(most, picture.space)} of {picture.leader.name} at the "
                f"{count(len(well), 'setting')} measured well, all at once with 95% "
                f"confidence{rest}."
            )
    gap = going.menu.widest([x for x in picture.xs if x in going.menu])
    if gap:
        apart_by = (f"a factor of {gap[1] / gap[0]:.3g}" if gap[0] > 0
                    else number(gap[1] - gap[0]))  # fmt: skip
        out.append(
            f"y was measured at {count(len(picture.xs), 'setting')}, the furthest neighbours "
            f"{apart_by} apart ({number(gap[0])} and {number(gap[1])}). A feature that fits "
            "between two of them would not have been seen."
        )
    if picture.standing and picture.small:
        low, high = min(picture.small), max(picture.small)
        where = number(low) if low == high else f"{number(low)} to {number(high)}"
        out.append(
            f"y is small there: at {where} the percentages are of a tenth of the largest y "
            f"measured ({0.1 * picture.largest:.3g}), not of y itself."
        )
    told = means(going, picture)
    if told:
        text = "y is the typical value of the runs, their geometric mean."
        if told["most"] > going.tolerance / 2:
            text += (f" Their plain average is higher, by up to {told['most']:.0%} (at "
                     f"{number(told['at'])}): for a law of the average, set space = "
                     '"linear" in the question.')  # fmt: skip
        out.append(text)
    return out


def next_steps(going, picture, bills, end) -> list[dict]:
    """What further testing would be worth, the cheapest first, whether or not it can be paid for
    here; and where, outside the range, the laws that stand part company."""
    out = []
    for bill in bills:
        name = bill.goal == "tell the laws apart"
        if not name and bill.level > going.tolerance or (bill.arrives and not bill.whole()):
            continue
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
    out.sort(key=lambda s: (not s["arrives"], s["runs"]))
    far = part_company(going, picture)
    return out + ([far] if far else [])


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
        "params": dict(zip(fit.param_names, fit.params, strict=True)),
        "stderr": dict(zip(fit.param_names, fit.stderr, strict=True)),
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
    if apart is not None and picture.standing:
        out["set_apart"] = set_apart(going, picture, apart)
    if picture.standing:
        i = picture.lead
        low, high = picture.band(i) if end.law else picture.envelope()
        back = np.exp if picture.space == "log" else (lambda v: v)
        told = zip(going.menu.settings, back(picture.centre[i]), back(low), back(high), strict=True)
        out |= {
            "over_the_range": [
                {"x": x, "y": m, "low": lo, "high": hi, "runs": going.taken.count(x)}
                for x, m, lo, hi in told
            ],
            "constants": _constants(picture.leader.fit),
            "laws": [_constants(e.fit) for e in picture.standing],
            "beyond_the_range": beyond(going, picture.leader.fit),
            "next": next_steps(going, picture, last.bills, end),
        }  # fmt: skip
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
        "next": _where_to_look(going, picture, how),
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
