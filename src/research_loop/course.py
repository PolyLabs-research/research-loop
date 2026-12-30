"""The words for an answer that names no law and says all the same how y goes: along straight lines
from one measured setting to the next (`research_loop.joined`).

It is a description, and the words keep to that. The lines are never called a law, and nobody is
told that they fit: they go through what was measured. The one condition of it all, that nothing
sudden happens between two settings, stands in the sentence that has the number, and not at the foot
of the page. Where y may not go on as it does on either side, that is said and not smoothed over."""

from __future__ import annotations

import math
from collections.abc import Collection
from itertools import pairwise

from research_loop.answer import (
    CLIMBS,
    FALLS,
    FEW,
    count,
    in_short,
    listed,
    miss,
    not_judged,
    places,
    share,
)
from research_loop.writeup import (
    _capital,
    _fresh,
    _law,
    _stop,
    _table,
    _text,
    figure,
    number,
    percent,
    plain,
)

MOST = 6  # settings at which the opening gives y
TURNS = 5  # stretches that go another way than the last, up to which each is told in the opening
HARDLY = 0.02  # y changes by less than this with a tenth more x: it hardly goes up any more
TENTHS = 1.5  # what a tenth more x does is told where the range goes up by this factor at least


# ---- what a verdict has of them ------------------------------------------------------------------


def _half(final: dict, x: float, y: float) -> float:
    """Half the width of what is left open of y at a setting that the lines go through."""
    margin = next(k["margin"] for k in final["lines"]["knots"] if k["x"] == x)
    least = 0.0 if final.get("space") == "log" else 0.1 * (final.get("largest") or 0.0)
    return margin * max(abs(y), least)


def y_at(final: dict, x: float) -> str:
    """y at a setting that the lines go through, in the figures that its runs warrant."""
    y = next(k["y"] for k in final["lines"]["knots"] if k["x"] == x)
    return figure(y, _half(final, x, y))


def _corners(final: dict, most: int = MOST) -> list[float]:
    """The first setting, those where the lines turn the most, and the last."""
    pieces = final["lines"]["pieces"]
    turns = [(abs(b["slope"] - a["slope"]), b["from"]) for a, b in pairwise(pieces)]
    inner = sorted(x for _, x in sorted(turns, reverse=True)[: most - 2])
    return [pieces[0]["from"], *inner, pieces[-1]["to"]]


def _further(final: dict) -> float | None:
    """How much further x is taken for telling how fast y goes: None for a tenth more, where it goes
    by factors and the range has room for some such steps. Else (years, days counted from long ago,
    or a range that begins at 0) it is 1, or a round number: one that a short range has room for,
    and of a long one a thousandth or more, since y may hardly change with any less."""
    low, high = final["from"], final["to"]
    if final["lines"]["powers"] and high >= TENTHS * low:
        return None
    if high - low >= 3:
        return 10.0 ** max(0, math.floor(math.log10(high - low)) - 2)
    room = (high - low) / 3 * (1 + 1e-9)  # (0.3 / 3 falls short of 0.1)
    size = 10.0 ** math.floor(math.log10(room))
    return next((m * size for m in (5, 2, 1) if m * size <= room), size / 2)


def _along(final: dict, piece: dict) -> float:
    """How long a stretch is on the paper that the lines are straight on."""
    low, high = piece["from"], piece["to"]
    return math.log(high / low) if final["lines"]["powers"] else high - low


def _way(final: dict, piece: dict) -> str:
    """Which way y goes along a stretch, as far as the runs at its two ends show."""
    lines, sure = final["lines"], 2 * piece["error"]
    low, high = piece["slope"] - sure, piece["slope"] + sure
    if _further(final) is None:
        low, high, small = 1.1**low - 1, 1.1**high - 1, HARDLY
        hardly = max(-low, high) < small
    else:
        along = _along(final, piece)
        size = 1.0
        if final.get("space") != "log":
            ends = abs(piece["y_from"]), abs(piece["y_to"])
            size = max(*ends, 0.1 * (final.get("largest") or 0.0)) or 1.0
        low, high, hardly = low * along / size, high * along / size, False
        small = lines["level"]
    if low > 0:
        return "hardly goes up" if hardly else "goes up"
    if high < 0:
        return "hardly goes down" if hardly else "goes down"
    return "stays level" if max(-low, high) < small else "may go up or down"


def _in_steps(final: dict) -> str:
    """That y goes in steps, where it does: all of them one way, and further at each than it goes
    anywhere between them."""
    some, log = final["lines"]["breaks"], final.get("space") == "log"
    if len(some) < 2 or any(b["by"] for b in some):
        return ""

    def far(a: float, z: float) -> float:
        return math.log(z / a) if log else z - a

    steps = [far(b["y_from"], b["y_to"]) for b in some]
    level: list[list[float]] = [[]]  # y at the settings before the first, between each two, after
    for knot in final["lines"]["knots"]:
        level[-1].append(knot["y"])
        if any(knot["x"] == b["from"] for b in some):
            level.append([])
    most = max(far(min(ys), max(ys)) for ys in level)
    if min(steps) < 0 < max(steps) or most >= min(map(abs, steps)):
        return ""
    way = f"It goes {'up' if steps[0] > 0 else 'down'} in {len(some)} steps"
    if not most:
        return f"{way}, and stays the same between them."
    told = share(math.expm1(most)) if log else plain(most, 2)
    return f"{way}, and changes by no more than {told} between one and the next."


def direction(final: dict) -> str:
    """Which way y goes, from the first setting to the last, in a sentence."""
    if steps := _in_steps(final):
        return steps
    told: list[list] = []
    for piece in final["lines"]["pieces"]:
        if piece["breaks"]:  # (what it does there is said by itself)
            continue
        way = _way(final, piece)
        if told and told[-1][0] == way and told[-1][2] == piece["from"]:
            told[-1][2] = piece["to"]
        else:
            told.append([way, piece["from"], piece["to"]])
    if not told:
        return ""
    if len(told) == 1:
        way, low, high = told[0]
        if (low, high) == (final["from"], final["to"]) and way.startswith("may"):
            return "The runs do not show whether it goes up or down."
        if (low, high) == (final["from"], final["to"]):
            return f"It {way} all the way."
        return f"It {way} from {number(low)} to {number(high)}."
    if len(told) > TURNS:
        return _in_many(final, [way for way, *_ in told])
    parts, before = [], ""
    for way, low, high in told:
        more = " any more" if way.startswith("hardly") and before == f"goes {way[12:]}" else ""
        how = "again" if way == before else f"{way}{more}"
        parts.append(f"{how} from {number(low)} to {number(high)}")
        before = way
    return f"It {', '.join(parts[:-1])}{',' * (len(parts) > 2)} and {parts[-1]}."


def _in_many(final: dict, ways: list[str]) -> str:
    """Which way y goes over more stretches than are told one by one."""
    climbs = [way.split()[-1] for way in ways if way.startswith(("goes", "hardly"))]
    if turns := sum(a != b for a, b in pairwise(climbs)):
        return f"It goes up and down, and turns {'once' if turns == 1 else f'{turns} times'}."
    told = [f"goes {climbs[0]}"] if climbs else []
    told += ["stays level"] if "stays level" in ways else []
    if not told:
        return "The runs do not show whether it goes up or down."
    n = len(final["lines"]["breaks"])
    but = f", but for the {'stretch' if n == 1 else f'{n} stretches'} told below" if n else ""
    return f"It {' or '.join(told)}{but}."


def breaks(final: dict) -> list[str]:
    """Where y may not go on as it does on either side, a sentence or two for each."""
    out = []
    for b in final["lines"]["breaks"]:
        a, z = b["y_from"], b["y_to"]
        up, beside = z > a, []
        if final.get("space") == "log":
            how = f"{plain(z / a, 3)} times as much"
            beside = [plain(math.exp(min(v, 700.0)), 3) for v in b["beside"]]
        else:
            how = f"{plain(abs(z - a), 3)} {'more' if up else 'less'}"
            beside = [f"{plain(abs(v), 3)} {'more' if v > 0 else 'less'}" for v in b["beside"]]
        beside = list(dict.fromkeys(beside))
        side = "the lines on either side" if len(b["beside"]) > 1 else "the line beside it"
        where = f", where {side} would give {listed(beside)}" if beside else ""
        ends = f"from {y_at(final, b['from'])} to {y_at(final, b['to'])}"
        (slowly, at_once), low, high = CLIMBS if up else FALLS, number(b["from"]), number(b["to"])
        if by := b["by"]:
            told = f"Between {low} and {high} it goes {_by(final, b)}."
            if b["open"]:
                told += " What it does on the way is not known."
            else:
                told += f" {number(by['x'])} is the only setting there is between them."
        elif b["open"]:
            told = f"Between {low} and {high} it goes {ends}: {how}{where}. "
            told += f"Whether it {slowly} or {at_once} there is not known."
        else:
            told = f"From {low} to {high}, the next setting there is, it {at_once} {ends}: {how}"
            told += f"{where}."
        out.append(told)
    return out


def _by(final: dict, b: dict) -> str:
    """To a setting where y is far off, and back."""
    to = "up" if b["by"]["y"] > b["y_from"] else "down"
    return (f"from {y_at(final, b['from'])} {to} to {y_at(final, b['by']['x'])} at "
            f"{number(b['by']['x'])} and back to {y_at(final, b['to'])}")  # fmt: skip


def _in_between(final: dict) -> bool:
    """Whether there are settings between those measured, of which only the lines speak."""
    return bool(final["lines"]["widest"])


def _open(final: dict) -> str:
    some = [f"between {number(b['from'])} and {number(b['to'])}"
            for b in final["lines"]["breaks"] if b["open"]]  # fmt: skip
    if len(some) > FEW:
        return f" but for {len(some)} stretches (dashed on the chart)"
    return f" but {listed(some, FEW)}" if some else ""


def _own(final: dict, y: str) -> str:
    """That every setting has something of its own, when that was seen; or that y does more on the
    way from one to the next than they can show."""
    own, rough = final["lines"]["own"], final["lines"].get("own_rough")
    if own and own["shows"]:
        told = (f"Each setting has something of its own: from one to the next {y} goes up and down "
                f"by about {_about(own['size'])} (one standard deviation) more than its runs "
                "explain.")  # fmt: skip
        return told + (" What it is at a setting that was not measured cannot be told any closer "
                       "than that from the others.") * _in_between(final)  # fmt: skip
    if rough and _in_between(final):
        return (f"Settings right beside one another are alike, and those further apart lie off by "
                f"about {_about(rough)} (one standard deviation) more than their runs explain: {y} "
                "does more between two settings than these show. What is said leaves room for "
                "it.")  # fmt: skip
    return ""


def _about(part: float) -> str:
    """A share in two figures, for what is known no better than that."""
    return f"{100 * part:.2g}%" if part < 0.995 else share(part)


def _everywhere(final: dict) -> str:
    """Of which settings the answer speaks: where each has something of its own, one in many of
    those that were not measured may have more of it than is allowed for."""
    some = final["lines"]["own"] and _in_between(final)
    return "at nearly every setting" if some else "everywhere"


def _so_many(part: float) -> str:
    n = round(100 * part)
    return "all" if part >= 1 else f"{min(n, 99)} in 100" if n else "fewer than 1 in 100"


# ---- the finding ---------------------------------------------------------------------------------


def none_fits(final: dict) -> str:
    n = len(final.get("ranking") or [])
    how = "could be judged" if final.get("refused") else "were tried"
    return f"None of the {n} laws and curves that {how} fits"


def no_law_fits(verdict: dict) -> str:
    """The same in short. (`refused`: laws that fit, and whose constants cannot be told.)"""
    return f"no law{' that could be judged' * bool(verdict.get('refused'))} fits"


def means(final: dict) -> str:
    """What it means that y is told by lines, in the opening of the report."""
    how = "could be judged" if final.get("refused") else "was tried"
    return (f"No law that {how} fits. What y is was measured, and is read between the settings "
            "from straight lines.")  # fmt: skip


def answer(s) -> str:
    """The finding in a paragraph (`s`: a `research_loop.writeup.Story`)."""
    final, told = s.final, s.final["lines"]
    low, high = number(final["from"]), number(final["to"])
    at = listed([f"{y_at(final, x)} at {number(x)}" for x in _corners(final)], MOST)
    group = f", for {_text(s.group)}," if s.group else ""
    out = [
        f"**{none_fits(final)}. The runs show how {s.y} goes all the same: {at}.**",
        direction(final),
        f"{_capital(_everywhere(final))} from {low} to {high}{group}{_open(final)} it is known to "
        f"within {s.width(told['level'])}"
        + (", if nothing sudden happens between two settings that were measured."
           if _in_between(final) else "."),
        _own(final, s.y),
        *(breaks(final) if len(told["breaks"]) <= FEW else
          [f"It {places(told, final.get('space') or 'log')}."]),
    ]  # fmt: skip
    if single := told.get("single"):
        out.append("These are typical values of many runs. Of single runs, "
                   f"{_so_many(single['within'])} came within {percent(single['tolerance'])} of "
                   "them.")  # fmt: skip
    out.append(f"This is a description and no law: it gives no reason, and says nothing of {s.x} "
               f"below {low} or above {high}.")  # fmt: skip
    return " ".join(part for part in out if part)


def _pace(final: dict, piece: dict) -> str:
    """How fast y goes along a stretch, with what the runs at its two ends leave open."""
    lines, log = final["lines"], final.get("space") == "log"
    further, along = _further(final), _along(final, piece)
    around = [piece["slope"] + k * piece["error"] for k in (0, -2, 2)]
    if piece["breaks"]:
        slowly, at_once = CLIMBS if piece["y_to"] > piece["y_from"] else FALLS
        by = next(b["by"] for b in lines["breaks"] if b["from"] == piece["from"])
        if by:
            return f"to {y_at(final, by['x'])} at {number(by['x'])} and back"
        return f"it {at_once}" if piece["step"] else f"not known: it {slowly} or {at_once}"
    if piece["step"] and log:
        return f"one step: {_with(*(math.exp(k * along) for k in around), ' times as much')}"
    if _shorter(final, piece):
        if log:
            return _with(*(math.exp(k * along) for k in around), " times as much in all")
        return f"adds {_with(*(k * along for k in around))} in all"
    if further is None:
        value, low, high = (100 * (1.1**k - 1) for k in around)
        if low < 0 < high:
            half = (high - low) / 2
            return f"between {figure(-low, half)}% less and {figure(high, half)}% more"
        way = "% more" if value > 0 else "% less"
        return _with(abs(value), *sorted((abs(low), abs(high))), way, "%")
    each = further * along / (piece["to"] - piece["from"])
    if log:
        return f"multiplies it by {_with(*(math.exp(k * each) for k in around))}"
    return f"adds {_with(*(k * each for k in around))}"


def _shorter(final: dict, piece: dict) -> bool:
    """Whether a stretch ends before the step of x that the pace is told for: what y does along all
    of it is told then, and not what it would do if it went on."""
    further = _further(final)
    ends = 1.1 * piece["from"] if further is None else piece["from"] + further
    return ends - piece["to"] > 1e-9 * (piece["to"] - piece["from"])


def _with(value: float, low: float, high: float, after: str = "", unit: str = "") -> str:
    """A number with its interval, in no more figures than a reader has use for. `after`: what goes
    after the number; `unit`: after the two ends."""
    half = abs(high - low) / 2
    if half <= 1e-9 * abs(value):
        return f"{plain(value, 4)}{after}"
    value, low, high = (figure(v, 10 * half) for v in (value, low, high))
    return f"{value}{after} ({low}{unit} to {high}{unit})"


def stretches(final: dict, x: str, y: str) -> list[str]:
    """The course of y as a table: as few stretches as will do, and how fast it goes along each."""
    lines, further = final["lines"], _further(final)
    head = f"With a tenth more {x}" if further is None else f"Each further {number(further)} of {x}"
    rows = [[
        f"{number(p['from'])} to {number(p['to'])}",
        f"from {y_at(final, p['from'])} to {y_at(final, p['to'])}", _pace(final, p),
    ] for p in lines["pieces"]]  # fmt: skip
    out = _table([x, f"{y} goes", head], rows)
    told = []
    if further is None:
        told.append(f"(If {y} went in step with {x}, it would be 10% more.)")
    if any(_shorter(final, p) and not (p["breaks"] or p["step"]) for p in lines["pieces"]):
        told.append(f"Of a stretch that is shorter than that, it is what {y} does along all of it.")
    if len(rows) > 1:
        told.append(
            f"These stretches are a summary, made afterwards: as few straight lines as pass within "
            f"{share(lines['level'], final.get('space') or 'log')} of every setting along them."
        )
        if not lines["breaks"]:
            told.append("Nothing was seen to happen where one ends and the next begins.")
    return [*out, "", " ".join(told)] if told else out


def axes(final: dict, y: str) -> str:
    """How to read the chart."""
    if _further(final) is None:
        return (
            "On the chart both axes go by factors: from 10 to 100 is as far as from 100 to 1,000."
        )
    if final.get("space") == "log":
        return f"On the chart {y} goes by factors: from 10 to 100 is as far as from 100 to 1,000."
    return ""


def found(s, settings: list[str]) -> list[str]:
    """What was found, below the chart. `settings`: the table of all that were measured."""
    dashed = sum(b["open"] for b in s.final["lines"]["breaks"])
    dashed = f"Where the line is dashed it is not known how {s.y} goes." if dashed else ""
    told = [axes(s.final, s.y), dashed]
    out = [" ".join(t for t in told if t), ""] if any(told) else []
    out += [*stretches(s.final, _text(s.spec["x"]), s.y), ""]
    if len(s.final["lines"]["breaks"]) > FEW:  # (else the opening has them)
        out += [*(f"- {t}" for t in breaks(s.final)), ""]
    rests = "What is claimed rests on the settings, each by the runs made there"
    out += [f"{rests}, and on nothing else:" if not _in_between(s.final) else
            f"{rests}. Between two of them it is read from the straight line that joins them:",
            "", *settings]  # fmt: skip
    if not s.exact:
        out += ["", "± is one standard error: a margin of error is about twice that. The last "
                "column is wider, because it has to hold at all the settings at once."]  # fmt: skip
    return [*out, ""]


def _not_by_chance(own: dict, y: str) -> str:
    """Why what each setting has of its own is not taken for the scatter of the runs."""
    rare = next((n for n in (1000, 500, 200, 100) if own["p"] < 1 / n), 50)
    if own["every"]:
        told = "Every setting was measured"
        what = f"{y} would go up and down from one to the next as much as it does"
    else:
        told = (f"At {own['pairs']} places, chosen for where they lie and not for what was seen "
                "there, two settings right beside one another were measured")  # fmt: skip
        what = "those two would differ as much as they do"
    but = "" if own["same"] else (
        ", and visits to one setting differed by as much as those made leave room for")  # fmt: skip
    return (f"{told}. If only the runs scattered{but}, {what} in fewer than 1 in {rare:,} such "
            "experiments.")  # fmt: skip


def _no_law(final: dict) -> str:
    """That no law fits, by how much, and which came nearest."""
    ranking, how = final.get("ranking") or [], final.get("misses") or {}
    told = f"That {none_fits(final)[0].lower()}{none_fits(final)[1:]}."
    sure = [r["p"] for r in ranking if r.get("p") is not None]
    if sure and not final.get("exact"):
        power = min(max(int(-math.log10(max(*sure, 1e-6))), 2), 6)
        told += (" If one of them were right, misses as large as its own would come up in fewer "
                 f"than 1 in {10**power:,} such experiments.")  # fmt: skip
    at, off = how.get("largest") or (None, None)
    if off:
        told += f" The nearest, {_law(how['best'])}, is {miss(off)} off at {number(at)}."
    if left := final.get("refused"):
        told += f" {_capital(not_judged(left, _law, final.get('comes_within')))}."
    return told


def sure(s, elsewhere: list[str]) -> list[str]:
    """What was measured, what follows, and what nobody has looked at. `elsewhere`: what was
    measured as well, and is not part of the answer."""
    final, told = s.final, s.final["lines"]
    seen, runs = final["measured"], sum(m["runs"] for m in final["measured"])
    low, high = number(final["from"]), number(final["to"])
    known = {k["x"] for k in told["knots"]}
    of = "each" if len(known) == len(seen) else f"{len(known)} of them"
    one = [f"{s.y[0]}{s.y[1:]} at {count(len(seen), 'setting')} from {low} to {high}, over "
           f"{count(runs)}"]  # fmt: skip
    if s.exact:
        twice = sum(m["runs"] > 1 for m in seen)
        one[0] += (f". The {count(twice, 'setting')} measured more than once gave the same every "
                   "time.")  # fmt: skip
    else:
        most = max(k["margin"] for k in told["knots"])
        one[0] += (f"; at {of} the runs made there give it to within {s.width(most)} (95%, all of "
                   "them at once).")  # fmt: skip
    if (own := told["own"]) and own["shows"]:
        one.append(f"That each setting has something of its own. {_not_by_chance(own, s.y)}")
    one.append(_no_law(final))
    out = ["## How sure it is", "", "**Measured**", "", *(f"- {t}" for t in one), ""]
    beyond = [min([final["from"], *s.others]), max([final["to"], *s.others])]
    nobody = [f"Any {s.x} below {number(beyond[0])} or above {number(beyond[1])}."]
    if _in_between(final):
        times = "three times" if s.exact else "twice"
        out += [
            "**Follows, if nothing sudden happens between the settings measured**", "",
            f"- What {s.y} is {_everywhere(final)} from {low} to {high}{_open(final)}: to within "
            f"{s.width(told['level'])} at worst. That allows for it to leave the line between two "
            f"settings by {times} as much as the settings around them show"
            + (f", and for what each {'has' if own['shows'] else 'may have'} of its own."
               if own else "."), "",
        ]  # fmt: skip
        fresh = [r["x"] for r in _fresh(s.ledger, s.trial)[0] if r["n"]]
        wide = [_gap(a, b, fresh) for a, b in told["widest"]]
        gaps = f"The widest gaps are {listed(wide)}" if len(wide) > 1 else (
            f"The widest gap is {wide[0]}")  # fmt: skip
        nobody.append(
            f"Anything that happens only between two settings that were measured. {gaps}. One "
            f"jump by itself of {miss(told['unseen'])} or more, with {s.y} going on smoothly on "
            "either side of it, would have been looked into nine times in ten. A smaller one may "
            "have been missed, and so may one of several close together, and anything that is over "
            "before the next setting."
        )
        if not (own and own["shows"]):
            nobody.append("Whether each setting has something of its own, which no other one tells"
                          f"{_unsure_of_its_own(s, told)}")  # fmt: skip
    nobody += ["Why it goes like this. The lines say how, and nothing more.",
               "Whether it holds when anything else about the experiment is changed."]  # fmt: skip
    if elsewhere:
        out += ["**Measured as well, and not part of this**", "", *(f"- {t}" for t in elsewhere),
                ""]  # fmt: skip
    out += ["**Nobody has looked at**", "", *(f"- {t}" for t in nobody), ""]
    return [*out, "**To be kept in mind**", "", *(f"- {t}" for t in _in_mind(s)), ""]


def _gap(a: float, b: float, fresh: Collection[float]) -> str:
    """Two settings with nothing measured between them when the answer was given, and what has been
    since."""
    some = [number(x) for x in sorted(fresh) if a < x < b]
    return f"{number(a)} to {number(b)}" + (f" (fresh runs at {listed(some)})" if some else "")


def _unsure_of_its_own(s, told: dict) -> str:
    """What is known of something that each setting may have of its own, where it was not seen for
    sure: the end of a sentence, and what follows it."""
    own, room = told["own"], "What is said leaves room for"
    if own and own.get("visits"):
        return (f", or only each visit to one. Settings right beside one another differ by about "
                f"{_about(own['size'])} (one standard deviation) more than their runs explain, and "
                f"which of the two it is does not show. {room} either.")  # fmt: skip
    if own and own["pairs"]:
        return (f". It looks a little like that, by about {_about(own['size'])} from one to the "
                "next (one standard deviation), but not by more than chance does now and then. "
                f"{room} it.")  # fmt: skip
    if some := own["size"] if own else told["own_hinted"]:
        return (f". It looks like that, by about {_about(some)} from one to the next (one standard "
                "deviation), or like a course that goes up and down faster than these settings can "
                f"show. {room} either.")  # fmt: skip
    if told["own_shows_from"] is not None:
        return (f". Had it come to {_about(told['own_shows_from'])} (one standard deviation) or "
                "more at every setting, it would have shown nine times in ten; less, or in only a "
                "part of the range, may have been missed.")  # fmt: skip
    return ": that is not looked for in an outcome that repeats exactly." if s.exact else (
        ": there are too few settings here to see it.")  # fmt: skip


def _in_mind(s) -> list[str]:
    final, single = s.final, s.final["lines"].get("single")
    out = ["The lines go through what was measured, so that they fit is no evidence for them. Only "
           "runs made afterwards are."]  # fmt: skip
    if single and single["within"] < 1:
        told = f"One run is not the typical value: {_so_many(single['within'])} came within "
        told += f"{percent(single['tolerance'])} of it"
        if single["half"]:
            low, high = (f"{v:.2f}" for v in single["half"])
            told += f", and half of them lie between {low} and {high} times it"
        least = single["least"]
        if least and single["within"] - least["within"] >= 0.1:
            told += (f". At {number(least['x'])} it is {round(least['within'] * least['runs'])} of "
                     f"{least['runs']}")  # fmt: skip
        out.append(f"{told}.")
    how = final.get("misses") or {}
    if how.get("kind") in ("classes", "end", "two parts", "one setting", "some settings"):
        out.append(f"{_stop(_text(how['note']))} That is a question of its own.")
    return out + [_text(c) for c in final.get("caveats") or []]


def next_ones(final: dict, fresh: Collection[float] = ()) -> list[dict]:
    """What an answer says is worth measuring next, without the settings in gaps where runs were
    made since to try it (`fresh`)."""
    places, out = [m["x"] for m in final.get("measured") or []], []

    def looked_at(x: float) -> bool:
        """Whether fresh runs were made between the two measured settings that x lies between."""
        low = max((p for p in places if p < x), default=-math.inf)
        high = min((p for p in places if p > x), default=math.inf)
        return any(low < v < high for v in fresh)

    for n in final.get("next") or []:
        if n.get("gaps") and any(looked_at(float(x)) for x in n["at"]):
            at = {x: m for x, m in n["at"].items() if not looked_at(float(x))}
            if not at:
                continue
            runs = sum(at.values())
            n = {**n, "at": at, "runs": runs, "price": f"about {count(runs)}"}
        out.append(n)
    return out


def overturn(s) -> list[str]:
    """What would show it wrong, or make it sharper."""
    final, told = s.final, []
    fresh = [r["x"] for r in _fresh(s.ledger, s.trial)[0] if r["n"]]
    if _in_between(final):
        told.append(f"A typical value of {s.y} at a setting between two of these that lies outside "
                    "what is left open there.")  # fmt: skip
    for n in next_ones(final, fresh):
        if n.get("price"):
            some = [number(x) for x in sorted(map(float, n["at"]))] if n.get("gaps") else []
            at = f", at {listed(some, 6)}" if some else ""
            told.append(f"To {n['what']}: {n['price']}{at}.")
    return told


def headline(final: dict) -> str:
    """The answer in a few words."""
    at = ", ".join(f"{y_at(final, x)} at {number(x)}" for x, _ in in_short(final["lines"]))
    known = share(final["lines"]["level"], final.get("space") or "log")
    return f"{no_law_fits(final)}; measured: {at}, to within {known}"


def hardly_tried(final: dict, trial: dict | None) -> bool:
    """Whether the fresh runs could only have shown a miss of more than three times what is
    claimed. `trial`: the body of the verdict on them."""
    shown = (trial or {}).get("shows")
    return bool(shown) and shown["one"] > 3 * final["lines"]["level"]


def afterwards(verdict: dict) -> str:
    """How things stood after a round that the lines were about: `answer.so_far` has it, or the
    answer itself."""
    space, so_far = verdict.get("space") or "log", verdict.get("joined")
    along = lambda width: f"to within {share(width, space)} along straight lines"  # noqa: E731
    if not so_far:
        return f"{no_law_fits(verdict)}; y known {along(verdict['lines']['level'])}"
    most = so_far.get("margin") or so_far["level"]  # (older ledgers have the level alone)
    known = f"y known to within {share(most, space)} at {so_far['known']} of "
    known += f"{count(so_far['of'], 'setting')} by the runs made there"
    if math.isfinite(so_far["width"] or math.inf):
        known += f", and {along(so_far['width'])}"
    return f"{no_law_fits(verdict)}; {known}"
