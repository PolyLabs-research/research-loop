"""When no law fits: are the straight lines as near to y as `lab go` says they are?

    python scripts/lines_study.py ask  --hidden scripts/lines_hidden.py --part smooth|own|laws
                                       --salt N --each K --runs R --out FILE.jsonl [--minutes M]
    python scripts/lines_study.py tell FILE.jsonl... --old FILE.jsonl... [--ids NAME=ID...]
                                       [--short]

Curves that whoever wrote the loop had not seen are asked of `lab go` in memory. As many runs, or
every run that was allowed, are spent by plain designs beside it: settings spaced evenly, and
straight lines between them, throughout or but for the gaps in which y steps out of line (`steps`).
A plain design can say that y is known as well: its settings are all measured once more, round after
round, until its own standard errors are small enough (`until_sure`).
`ask` goes on where its file ends. `tell` counts what docs/lines-predictions.md is about
(`RESULT`), each beside its control from the same questions (`CONTROL`), and then prints the tables
of docs/lines-results.md.

A hidden file has `KINDS`, a tuple of (name, group), and `question(name, key)`, a dict with `truth`
(y at x), `low`, `high`, `scatter`, `added` (the scatter is absolute, not a share of y) and, for
groups other than "smooth", `places`: the (from, to) in which something sudden or narrow lies.

Parts: "smooth" asks the curves as they are. "own" gives every setting something of its own as well
(a share OWN of y, one standard deviation), for the kinds of the group "smooth" whose scatter is a
share of y. "laws" asks laws of the catalogue, to see that nothing has changed where one stands.

An answer is judged in two ways. The predictions let it be off by more than was said at 2% of the
settings. For the marks those were up to 400, evenly spaced, and a miss (`off`) was a share of y, or
of a tenth of the largest y where y is less. `lab go` means that only where it works with y itself.
Where it works with log y, "to within 10%" is a factor of 1.1 either way, however small y is, and
`off` is too kind. That was seen after the marks were in. The tables take each miss as the answer
means it (`strictly`), at every whole setting that is spoken of, and ask whether any is more than
the 10% asked for, where y is "known", or than the level that is given, where it is rougher.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
import zlib
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

OWN = 0.08
TOLERANCE = 0.10
FEW = 0.02  # of the settings: so many may be off by more than was said where a mark says "right"
PLAIN = 10  # settings of the plain design that the predictions name
EVEN = (10, 20, 30, 40, 50, 60)  # and of those that were looked at afterwards
SURE = (3.0, 3.5, 4.0)  # standard errors within the tolerance: a plain design then says "known"
GROUPS = ("smooth", "jump", "narrow")  # of the kinds of curve in a hidden file

LAWS = {  # name: (law of x and the random numbers u in 0..1, low, high)
    "power": (lambda x, u: (2 + 5 * u[0]) * x ** (0.3 + 0.9 * u[1]), 4, 400),
    "exponential": (lambda x, u: 80 * math.exp(-x * (0.01 + 0.02 * u[0])), 1, 120),
    "logarithmic": (lambda x, u: 20 + 12 * u[0] + (8 + 6 * u[1]) * math.log(x), 2, 300),
    "shifted_power": (lambda x, u: 6 + 6 * u[0] + 60 * x ** (-0.7 - 0.6 * u[1]), 2, 200),
    "relaxation": (lambda x, u: 60 - (30 + 20 * u[0]) * math.exp(-x / (15 + 20 * u[1])), 2, 200),
}


def number(text: str) -> int:
    return zlib.crc32(text.encode())


class Drawn:
    """y = truth(x), with a scatter that is a share of y or absolute, and something of each
    setting's own."""

    def __init__(self, truth, scatter, added, own, key):
        from research_loop.experiment import Measurement, observe

        self.smooth, self.scatter, self.added, self.own, self.key = truth, scatter, added, own, key
        self._measurement, self._observe = Measurement, observe

    def truth(self, x):
        if not self.own:
            return self.smooth(x)
        z = np.random.default_rng([self.key, 990, round(1000 * (x + 100))]).normal()
        return self.smooth(x) * math.exp(self.own * z)

    def offset(self):
        return 0

    def y(self, x, seed):
        z = np.random.default_rng([self.key, round(1000 * (x + 100)), seed]).normal()
        y = self.truth(x)
        return y + self.scatter * z if self.added else y * math.exp(self.scatter * z)

    def measure(self, labels, since, runs=None, stop_after=math.inf):
        xs = sorted(labels)
        taken = [(float(x), s, self.y(x, s)) for x in xs for s in range(runs[x][0], sum(runs[x]))]
        rows = [self._observe(x, [{"y": y} for v, _, y in taken if v == x]) for x in xs]
        return self._measurement(rows, runs=len(taken), taken=taken, seconds={})


def asked(low, high):
    from research_loop.question import Question

    experiment = {"kind": "function", "function": "a.py:run"}
    return Question.from_dict(
        {"id": "t", "range": (low, high), "repeats": 10, "experiment": experiment}
    )


def off(said: dict, truth, largest: float, log_y: bool = True) -> dict:
    """{x: how far y said lies from the truth}, as the marks were given: as a share of the truth
    (or of the y that is said, where y may be about zero), and of a tenth of the largest y where y
    is less."""
    out = {}
    for x, y in said.items():
        t = truth(x)
        out[x] = abs(y - t) / max(abs(t) if log_y else abs(y), 0.1 * largest)
    return out


def strictly(said: dict, truth, largest: float, log_y: bool = True) -> dict:
    """The same as the answer means it: where the loop works with log y, the factor between the two,
    whichever is larger, less one."""
    if not log_y:
        return off(said, truth, largest, log_y)
    return {x: math.exp(abs(math.log(y / truth(x)))) - 1 for x, y in said.items()}


def scored(misses: dict, level: float) -> dict:
    """The largest miss, where it is, and at which share of the settings y is off by more than was
    said, and by more than the tolerance."""
    worst = max(misses, key=misses.get)
    return {
        "furthest": float(f"{misses[worst]:.5g}"),
        "at": worst,
        "off_level": sum(v > level for v in misses.values()) / len(misses),
        "off_ten": sum(v > TOLERANCE for v in misses.values()) / len(misses),
    }


def scale(low, high):
    """(forth, back) of the paper that the loop would take: the logarithm where the range spans a
    factor of ten or more."""
    return (math.log, math.exp) if low > 0 and high / low >= 10 else (float, float)


def evenly(low, high, many) -> list:
    """`many` whole numbers evenly spaced on that paper from `low` to `high`; every one, where there
    are few."""
    place, back = scale(low, high)
    spread = np.linspace(place(low), place(high), max(2, many))
    return sorted({float(min(high, max(low, round(back(v))))) for v in spread})


def apart(low, high, many) -> list:
    """`many` DIFFERENT whole numbers as even as they come there (now and then one more); every one,
    where there are no more. (`evenly` gives fewer where two fall on the same number.)"""
    tries = (evenly(low, high, n) for n in itertools.count(many))
    return next(xs for xs in tries if len(xs) >= min(many, high - low + 1))


def shared(runs, xs, rest=True) -> dict:
    """{setting: runs}: `runs` shared over `xs`; what is left over goes to the first of them, or is
    not made (`rest`)."""
    each, left = divmod(runs, len(xs))
    return {x: max(1, each + (rest and i < left)) for i, x in enumerate(xs)}


def made(drawn, runs: dict) -> dict:
    """{setting: what its runs gave}, for the plain designs: other runs than those of `lab go`."""
    return {x: [drawn.y(x, 10**6 + s) for s in range(n)] for x, n in runs.items()}


class Even:
    """A plain design: the runs at each of its settings, and straight lines between their means."""

    def __init__(self, low, high, values: dict):
        self.place = scale(low, high)[0]
        self.runs = sum(map(len, values.values()))
        self.log = all(v > 0 for some in values.values() for v in some)
        values = {x: np.log(v) if self.log else np.array(v) for x, v in values.items()}
        self.xs, self.means = list(values), [float(np.mean(v)) for v in values.values()]
        spare = sum(len(v) - 1 for v in values.values())
        within = sum(float(np.sum((v - np.mean(v)) ** 2)) for v in values.values())
        fewest = min(map(len, values.values()))
        self.error = math.sqrt(within / spare / fewest) if spare else math.inf  # of one mean

    def says(self, at) -> dict:
        line = np.interp([self.place(x) for x in at], [self.place(x) for x in self.xs], self.means)
        return {x: math.exp(v) if self.log else float(v) for x, v in zip(at, line, strict=True)}

    def sure(self, strict) -> bool:
        """Whether so many standard errors come to no more than the tolerance at every setting."""
        if self.log:
            return strict * self.error <= math.log1p(TOLERANCE)
        sizes = np.abs(self.means)
        return strict * self.error <= TOLERANCE * min(np.maximum(sizes, 0.1 * max(sizes)))

    def steps(self) -> list:
        """The gaps between two settings in which y steps out of line: the rise from one to the
        other differs from what the slopes on both sides of it make of it, the same way, by more
        than the tolerance and by more than three standard errors. (With log y alone.)"""
        if not self.log:
            return []
        wide = np.diff([self.place(x) for x in self.xs])
        slope, out = np.diff(self.means) / wide, []
        for i in range(len(slope)):
            off = [(slope[i] - slope[j]) * wide[i] for j in (i - 1, i + 1) if 0 <= j < len(slope)]
            least = max(math.log1p(TOLERANCE), 3 * math.sqrt(6) * self.error)
            if min(off) > least or max(off) < -least:
                out.append((self.xs[i], self.xs[i + 1]))
        return out


def until_sure(drawn, low, high, many, allowed):
    """`many` even settings, all measured once more, round after round: for each degree in SURE
    (how strict it is, the design at which it is `sure` of y or None, the runs made by then). No
    more than `allowed`."""
    xs = apart(low, high, many)
    most = max(3, allowed // len(xs))
    values = made(drawn, dict.fromkeys(xs, most))
    designs = (Even(low, high, {x: v[:n] for x, v in values.items()}) for n in range(3, most + 1))
    design = next(designs)
    for strict in SURE:
        while design and not design.sure(strict):
            design = next(designs, None)
        yield strict, design, design.runs if design else most * len(xs)


def read(body, xs, across=False) -> dict:
    """{x: y} as an answer gives it, read as anyone would from what it says: along the straight
    lines from one knot to the next where it draws such lines, else along its curve; without what it
    leaves open, or straight `across` that as well."""
    lines, log_y = body.get("lines"), body.get("space") == "log"
    if lines and len(lines["knots"]) > 1:
        rows, log_x = [(k["x"], k["y"]) for k in lines["knots"]], lines["powers"]
        shut = [(b["from"], b["to"]) for b in lines["breaks"] if b["open"]]
    else:
        rows = [(b["x"], b["y"]) for b in body.get("over_the_range") or [] if b["y"] is not None]
        log_x, shut = bool(rows) and rows[0][0] > 0, [tuple(j) for j in body.get("jumps") or []]
    if len(rows) < 2:
        return {}
    place = math.log if log_x else float
    u, v = [place(x) for x, _ in rows], [math.log(y) if log_y else y for _, y in rows]
    curve = (lambda at: np.interp(at, u, v)) if lines else PchipInterpolator(u, v)
    shut = [] if across else shut
    xs = [x for x in xs if rows[0][0] <= x <= rows[-1][0] and not any(a < x < b for a, b in shut)]
    said = curve([place(x) for x in xs]) if xs else []
    return {x: math.exp(y) if log_y else float(y) for x, y in zip(xs, said, strict=True)}


def one(part, name, group, q, key, runs) -> dict:
    """One question: what `lab go` answers, and how far that and the plain designs are off."""
    from research_loop import go as going
    from research_loop.ledger import Ledger

    drawn, began = drawn_for(part, q, key), time.process_time()
    out = going.go(asked(q["low"], q["high"]), drawn, Ledger(None), runs=runs, minutes=math.inf)
    row = {"part": part, "kind": name, "group": group, "key": key, "verdict": out.verdict}
    row |= {"law": out.law, "runs": out.runs, "cpu": round(time.process_time() - began, 1)}
    row |= {"low": q["low"], "high": q["high"], "scatter": q["scatter"]}
    row |= {"added": q.get("added", False), "places": q.get("places", [])}
    return row | judge(row, drawn, out.body, out.note, runs)


def drawn_for(part, q, key) -> Drawn:
    own = OWN if part == "own" else 0.0
    return Drawn(q["truth"], q["scatter"], q.get("added", False), own, key)


def judge(question, drawn, body, note, allowed) -> dict:
    """How far off an answer is (`body`; `note` is what it says), and how far off plain designs are,
    with as many runs and with all that were `allowed`."""
    low, high, runs, wheres = (question[k] for k in ("low", "high", "runs", "places"))
    row = {"known_to": body.get("known_to"), "space": body.get("space")}
    row["jumps"] = [(float(a), float(b)) for a, b in body.get("jumps") or []]
    row["used"] = sorted(m["x"] for m in body.get("measured") or [])
    at = evenly(low, high, 400)  # (the settings at which the marks judge an answer)
    whole = [float(x) for x in range(low, high + 1)]
    told, log_y, level = read(body, at), row["space"] == "log", row["known_to"] or TOLERANCE

    def score(said, by, how, largest):
        return scored(how({x: by[x] for x in said}, drawn.truth, largest, log_y), level)

    if told:
        largest = max(abs(drawn.truth(x)) for x in at)
        far = score(told, told, off, largest)
        few = shared(runs, evenly(low, high, PLAIN), rest=False)
        ten = Even(low, high, made(drawn, few))
        easy = score(told, ten.says(at), off, largest)
        row |= {"said_at": len(told), "left_open": 1 - len(told) / len(at)}
        row |= {"furthest": far["furthest"], "furthest_at": far["at"]}
        row |= {"share_off": far["off_level"], "share_off_tolerance": far["off_ten"]}
        row |= {"plain_furthest": easy["furthest"], "plain_share_off": easy["off_ten"]}
        row |= {"plain_share_off_level": easy["off_level"], "beside": []}
        # whether y is right at every whole setting beside a place where something sudden lies: as
        # told, and by the plain design
        for a, b in wheres:
            near = [
                float(x) for x in range(math.floor(a) - 1, math.ceil(b) + 2) if low <= x <= high
            ]
            said, by = read(body, near), ten.says(near)
            worst = [
                max(off(s, drawn.truth, largest, log_y).values(), default=1) for s in (said, by)
            ]
            row["beside"].append([len(said) == len(near) and worst[0] <= level, worst[1] <= level])
    else:
        row |= {"says": note, "own_without_lines": body.get("own")}

    # and once more at every whole setting, each miss as the answer means it
    truth, told = {x: drawn.truth(x) for x in whole}, read(body, whole)
    largest = max(map(abs, truth.values()))

    def strict(said):
        return scored(strictly(said, truth.get, largest, log_y), level)

    if told:
        row |= {"go": strict(told), "open": 1 - len(told) / len(whole)}
        through = strict(read(body, whole, across=True))
        row["across"] = [through["furthest"], round(through["off_ten"], 5)]
        # how often the band that the report has beside y at a setting does not hold the truth
        rows = [b for b in body["over_the_range"] if b["low"] is not None]
        missed = sum(not b["low"] <= drawn.truth(b["x"]) <= b["high"] for b in rows)
        row["band"] = [missed, len(rows)]
    row["even"] = {
        name: {
            str(n): beside(
                Even(low, high, made(drawn, shared(spent, apart(low, high, n)))), whole, strict
            )
            for n in EVEN
        }
        for name, spent in (("as many", runs), ("all", allowed))
    }
    # and whether a plain design says itself that y is known, whether that is so, and its runs
    row["sure"] = {
        str(n): {
            str(least): [bool(d), bool(d) and beside(d, whole, strict)["but"][1] == 0, spent]
            for least, d, spent in until_sure(drawn, low, high, n, allowed)
        }
        for n in EVEN
    }
    lines = body.get("lines")
    if lines:
        row |= {"lines": True, "knots": len(lines["knots"]), "level": lines["level"]}
        row |= {"own": lines["own"], "own_hinted": lines["own_hinted"]}
        row["breaks"] = [[b["from"], b["to"], b["open"]] for b in lines["breaks"]]
    return row


def beside(design, whole, strict) -> dict:
    """How far a plain design is off, with its line drawn throughout and with the gaps in which y
    steps left open: the largest miss, and the share of the settings where it is more than the
    tolerance."""
    said, steps = design.says(whole), design.steps()
    left = {x: y for x, y in said.items() if not any(a < x < b for a, b in steps)}
    throughout, but = strict(said), strict(left)
    return {
        "throughout": [throughout["furthest"], round(throughout["off_ten"], 5)],
        "but": [but["furthest"], round(but["off_ten"], 5)],
        "open": round(1 - len(left) / len(whole), 5),
    }


def questions(args):
    if args.part == "laws":
        for name, (law, low, high) in LAWS.items():
            for i in range(args.each):
                key = number(f"{args.salt}/laws/{name}/{i}")
                u = np.random.default_rng([key, 5]).random(2)
                q = {"truth": lambda x, law=law, u=u: law(x, u), "low": low, "high": high}
                yield name, "law", q | {"scatter": 0.15}, key
        return
    sys.path.insert(0, str(Path(args.hidden).resolve().parent))
    hidden = __import__(Path(args.hidden).stem)
    for i in range(args.each):
        for name, group in hidden.KINDS:
            key = number(f"{args.salt}/{name}/{i}")
            q = hidden.question(name, key)
            if args.part == "own" and (group != "smooth" or q.get("added")):
                continue
            yield name, group, q, key


def ask(args) -> int:
    done, until = set(), time.time() + 60 * args.minutes
    out = Path(args.out)
    if out.exists():
        rows = map(json.loads, out.read_text().splitlines())
        done = {(r["part"], r["kind"], r["key"]) for r in rows}
    with out.open("a") as f:
        for name, group, q, key in questions(args):
            if (args.part, name, key) in done:
                continue
            if time.time() > until:
                print("out of time; ask again to go on")
                return 1
            row = one(args.part, name, group, q, key, args.runs)
            f.write(json.dumps(row, default=float) + "\n")
            f.flush()
    print(f"all asked: {out}")
    return 0


def percent(some) -> str:
    some = list(some)
    return f"{100 * sum(some) / len(some):.1f}" if some else "nan"


def shows(row) -> bool:
    return bool(row.get("own") and row["own"]["shows"])


def left_open(row) -> list:
    """The stretches of which an answer says that how y goes there is not known, or that something
    sudden is in there."""
    return [*(row.get("breaks") or []), *(row.get("jumps") or [])]


def placed(row, breaks, side=0) -> bool:
    """Whether each place at which something sudden lies is in a stretch that is told, or else y is
    right at the settings on either side of it (`side` 1: by the plain design)."""
    beside = row.get("beside") or [[False, False]] * len(row["places"])
    return all(
        any(a <= high and low <= b for a, b, *_ in breaks) or right[side]
        for (low, high), right in zip(row["places"], beside, strict=True)
    )


def by_chance(row, draws=2000) -> float:
    """How often as many stretches as wide as those told, laid anywhere in the range, would have
    every place in them."""
    if not left_open(row):
        return float(placed(row, [], 1))
    rng = np.random.default_rng([row["key"], 7])
    place, back = scale(row["low"], row["high"])
    low, high, hits = place(row["low"]), place(row["high"]), 0
    for _ in range(draws):
        some = []
        for a, b, *_ in left_open(row):
            wide = place(b) - place(a)
            start = low + rng.random() * (high - low - wide)
            some.append((back(start), back(start + wide)))
        hits += placed(row, some, 1)
    return hits / draws


def same(row, before) -> bool:
    level, was = row.get("known_to") or 0, before.get("known_to") or 0
    return (
        (row["verdict"], row["law"]) == (before["verdict"], before["law"])
        and abs(row["runs"] - before["runs"]) <= 0.1 * before["runs"]
        and math.isclose(level, was, rel_tol=0.1)
    )


def counts(smooth, own, laws, before) -> dict:
    """What the predictions are about: {name: (value, its control, how many questions)}."""

    def share(rows, field):
        return percent(r[field] <= FEW for r in rows)

    curves = [r for r in smooth if r["group"] in ("smooth", "jump")]
    known = [r for r in curves if r["verdict"] == "known"]
    old = [before[r["part"], r["kind"], r["key"]] for r in curves]
    rough = [r for r in own if r.get("lines") and r["verdict"] != "known"]
    jumps = [r for r in smooth if r["group"] == "jump" and r.get("beside")]
    narrow = [r for r in smooth if r["group"] == "narrow" and "share_off" in r]
    chance = 100 * float(np.mean([by_chance(r) for r in jumps])) if jumps else math.nan
    pairs = {
        "known_right": (known, share(known, "share_off"), share(known, "plain_share_off")),
        "known": (curves, *(percent(r["verdict"] == "known" for r in s) for s in (curves, old))),
        "own_told": (own, *(percent(bool(r.get("own")) for r in s) for s in (own, smooth))),
        "own_fact_where_none": (smooth, *(percent(map(shows, s)) for s in (smooth, own))),
        "rough_right": (rough, share(rough, "share_off"), share(rough, "share_off_tolerance")),
        "named": (curves, *(percent(r["verdict"] == "found" for r in s) for s in (curves, laws))),
        "jumps_placed": (jumps, percent(placed(r, left_open(r)) for r in jumps), f"{chance:.1f}"),
        "narrow_right": (
            narrow, share(narrow, "share_off"), share(narrow, "plain_share_off_level"),
        ),
    }  # fmt: skip
    return {name: (value, control, len(some)) for name, (some, value, control) in pairs.items()}


def kept(row, few=0.0) -> bool:
    """Whether y is nowhere, or at no more than `few` of the settings, off by more than was said: by
    more than the tolerance where it is "known", else by more than the level that is given."""
    return row["go"]["off_ten" if row["verdict"] == "known" else "off_level"] <= few


def median(some, form="{:,g}") -> str:
    some = list(some)
    return form.format(float(np.median(some))) if some else "-"


def percents(values, *by) -> str:
    values = list(values)
    return ", ".join(f"{100 * float(f(values)):.1f}%" for f in by) if values else "-"


def around(row, xs) -> list:
    """How wide the stretch is between the two of the settings `xs` that each jump lies between, as
    a share of the range on the plain designs' paper."""
    place = scale(row["low"], row["high"])[0]
    whole = place(row["high"]) - place(row["low"])
    ends = [(max(x for x in xs if x <= a), min(x for x in xs if x >= b)) for a, b in row["places"]]
    return [(place(b) - place(a)) / whole for a, b in ends]


def table(head, rows) -> None:
    print("\n| " + " | ".join(head) + " |\n|" + " --- |" * len(head))
    for cells in rows:
        print("| " + " | ".join(map(str, cells)) + " |")


def tell(args) -> int:
    new, old = (
        [r for f in files for r in map(json.loads, Path(f).read_text().splitlines())]
        for files in (args.files, args.old)
    )
    before = {(r["part"], r["kind"], r["key"]): r for r in old}
    smooth, own, laws = ([r for r in new if r["part"] == p] for p in ("smooth", "own", "laws"))
    lost = sum((r["part"], r["kind"], r["key"]) not in before for r in smooth + laws)
    if before and lost:
        print(f"no marks: the version before was not asked {lost} of these questions")
    elif before:
        marks(smooth, own, laws, before, dict(v.split("=") for v in args.ids))
    if smooth or own:
        what_it_said(smooth, own)
    if smooth:
        beside_it(smooth)
        kinds(smooth, own)
    print("\nAnswers that say nothing of y:")
    for r in [r for r in smooth + own if "says" in r]:
        print(f"- {r['part']} {r['kind']} {r['key']}, {r['runs']} runs: {r['says']}")
    for r in [] if args.short else sorted(new, key=lambda r: (r["part"], r["kind"], r["key"])):
        far = r.get("go") or dict.fromkeys(("furthest", "at"), math.nan)
        print(
            f"{r['part']} {r['kind']} {r['key']}: {r['verdict']} {r['law'] or '-'}, "
            f"{r['runs']} runs, to {r['known_to'] or math.nan:.3f}; furthest off "
            f"{far['furthest']:.3f} at {far['at']:g}"
        )
    return 0


def marks(smooth, own, laws, before, ids) -> None:
    for name, (value, control, n) in counts(smooth, own, laws, before).items():
        print(f"{name}: {value} (beside it {control}) of {n}")
        if name in ids:
            print(f"RESULT {ids[name]} {value}\nCONTROL {ids[name]} {control}")
    other = [r for r in laws if not same(r, before["laws", r["kind"], r["key"]])]
    print(f"laws: {len(other)} of {len(laws)} answered otherwise than before")
    if "laws" in ids:
        print(f"RESULT {ids['laws']} {len(other)}")


def what_it_said(smooth, own) -> None:
    """The table of what was said, and whether it was so."""
    told, offsets = ([r for r in some if "go" in r] for some in (smooth, own))
    known = [r for r in told if r["verdict"] == "known"]
    groups = {
        f"y known to 10%, {what}": [r for r in known if r["group"] == group]
        for group, what in zip(GROUPS, ("a smooth curve", "jumps", "something narrow"), strict=True)
    } | {
        "y to a rougher level": [r for r in told if r["verdict"] != "known"],
        "8% of its own, y known to 10%": [r for r in offsets if r["verdict"] == "known"],
        "8% of its own, y to a rougher level": [r for r in offsets if r["verdict"] != "known"],
    }
    print(
        "\nSo at every setting: nowhere that the answer speaks of is y off by more than the 10%"
        "\nasked for, where it is known, or than the level given, where that is rougher."
    )
    table(
        ("What it said", "Questions", "So at every setting", "At all but 2% of them",
         "Level given: least, middle, most", "Largest miss: middle, nine in ten below, most",
         "Runs", "Settings", "Of the range left open: mean, most",
         "The report's band holds at all it names"),
        [
            (name, len(some), sum(map(kept, some)), sum(kept(r, FEW) for r in some),
             percents([r["known_to"] for r in some if r["known_to"]], min, np.median, max),
             percents([r["go"]["furthest"] for r in some], np.median, ninth, max),
             median(r["runs"] for r in some), median(len(r["used"]) for r in some),
             percents([r["open"] for r in some], np.mean, max),
             sum(r["band"][0] == 0 for r in some))
            for name, some in groups.items() if some
        ],
    )  # fmt: skip
    print(f"nothing of y: {sum('says' in r for r in smooth)} of {len(smooth)},"
          f" and {sum('says' in r for r in own)} of {len(own)} with 8% of its own")  # fmt: skip


def ninth(values) -> float:
    return float(np.quantile(values, 0.9))


def near(row, way="go", n=0, how="but") -> bool:
    """Whether y is within the tolerance at every setting that is spoken of (or, "throughout", at
    every setting, with a line drawn across what is left open): by `lab go`, or by `n` even settings
    with as many runs or with "all" that were allowed."""
    if way == "go":
        return "go" in row and (row["go"]["off_ten"] if how == "but" else row["across"][1]) == 0
    return row["even"][way][str(n)][how][1] == 0


def beside_it(smooth) -> None:
    """The table of `lab go` beside plain designs, and how far they close in on a jump."""
    groups = [[r for r in smooth if r["group"] == group] for group in GROUPS] + [smooth]
    head = (f"{name}: {len(some)}" for name, some in zip((*GROUPS, "all"), groups, strict=True))
    ways = [
        ("`lab go`", "go", 0, "but"), ("`lab go`, a line throughout", "go", 0, "throughout"),
    ] + [
        (f"{n} even settings, {runs}, {what}", way, n, how)
        for way, runs in (("as many", "as many runs"), ("all", "all runs"))
        for how, what in (("but", "steps left open"), ("throughout", "a line throughout"))
        for n in EVEN
    ]  # fmt: skip
    print(
        "\ny within 10% at every setting that is spoken of, and how much of the range is left open:"
    )
    table(
        ("", *head, "Left open where y jumps: mean, most", "Elsewhere: mean, most"),
        [
            (name, *(sum(near(r, way, n, how) for r in some) for some in groups),
             *(percents([r["open"] if way == "go" else r["even"][way][str(n)]["open"]
                         for r in smooth if (r["group"] == "jump") == jump and (n or "go" in r)],
                        np.mean, max) if how != "throughout" else "0" for jump in (True, False)))
            for name, way, n, how in ways
        ],
    )  # fmt: skip
    print("runs that `lab go` made:", ", ".join(f"{sum(r['runs'] for r in g):,}" for g in groups))
    said = [r for r in smooth if r["verdict"] == "known"]
    print('\nWho says that y is known to 10%, and is right at every setting that is spoken of, or '
          "wrong at one or more; and the runs made in all the questions")  # fmt: skip
    table(
        ("", *(f"until {least:g} standard errors are within 10%" for least in SURE)),
        [(f"{n} even settings", *(who_knows([r["sure"][str(n)][str(least)] for r in smooth])
                                  for least in SURE)) for n in EVEN],
    )  # fmt: skip
    print("`lab go`:", who_knows([(r in said, r in said and kept(r), r["runs"]) for r in smooth]))
    for name, find in (
        ("`lab go`", lambda r: r["used"]),
        ("as many even settings", lambda r: apart(r["low"], r["high"], len(r["used"]))),
    ):
        some = [w for r in said if r["group"] == "jump" for w in around(r, find(r))]
        print(f"the settings on either side of a jump, {name}, in shares of the range apart "
              f"(middle case, most): {percents(some, np.median, max)}")  # fmt: skip


def who_knows(some) -> str:
    """Of (says that y is known, it is so, runs): how many are right, how many wrong, all runs."""
    says, so, runs = (sum(column) for column in zip(*some, strict=True))
    return f"{so} right, {says - so} wrong, {runs:,} runs"


def kinds(smooth, own) -> None:
    table(
        ("Kind", "Known to 10%", "So at every setting", "To a rougher level", "So at every setting",
         "Nothing said", "Largest miss, middle case", "Runs", "Settings", "Within 10% wherever it"
         " speaks", "40 even settings, as many runs, steps left open", "With 8% of its own: allowed"
         " for", "As a fact", "y told", "So at every setting", "At all but 2%", "Level", "Runs"),
        [by_kind(kind, smooth, own) for kind in dict.fromkeys(r["kind"] for r in smooth)],
    )  # fmt: skip


def by_kind(kind, smooth, own) -> tuple:
    some, more = ([r for r in part if r["kind"] == kind] for part in (smooth, own))
    known = [r for r in some if r["verdict"] == "known"]
    rough = [r for r in some if r["verdict"] != "known" and "go" in r]
    allowed = [r for r in more if r.get("own") or r.get("own_without_lines")]
    told = [r for r in more if "go" in r]
    return (
        kind, len(known), sum(map(kept, known)), len(rough), sum(map(kept, rough)),
        sum("says" in r for r in some),
        median((100 * r["go"]["furthest"] for r in known + rough), "{:.0f}%"),
        median(r["runs"] for r in some), median(len(r["used"]) for r in known + rough),
        sum(map(near, some)), sum(near(r, "as many", 40) for r in some),
        *((len(allowed), sum(map(shows, more)), len(told), sum(map(kept, told)),
           sum(kept(r, FEW) for r in told),
           median((100 * r["known_to"] for r in told if r["known_to"]), "{:.0f}%"),
           median(r["runs"] for r in more)) if more else "-" * 7),
    )  # fmt: skip


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="do", required=True)
    a = sub.add_parser("ask")
    a.add_argument("--hidden", default="")
    a.add_argument("--part", choices=("smooth", "own", "laws"), required=True)
    a.add_argument("--salt", type=int, required=True)
    a.add_argument("--each", type=int, default=8)
    a.add_argument("--runs", type=int, default=1500)
    a.add_argument("--minutes", type=float, default=1e9)
    a.add_argument("--out", required=True)
    t = sub.add_parser("tell")
    t.add_argument("files", nargs="+")
    t.add_argument("--old", nargs="*", default=[], help="the version before; the marks need it")
    t.add_argument("--ids", nargs="*", default=[], help="NAME=ID: which prediction a count is for")
    t.add_argument("--short", action="store_true")
    args = ap.parse_args(argv)
    with np.errstate(all="ignore"):
        return {"ask": ask, "tell": tell}[args.do](args)


if __name__ == "__main__":
    raise SystemExit(main())
