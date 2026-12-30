"""Straight lines from one measured setting to the next: what is said of y when no law fits.

Every law and curve on offer may be wrong, and the runs still show how y goes. What can be said then
rests on nothing but the settings themselves:

**Knots.** A setting is a knot when its own runs, whatever any law has to say, give y there to the
level that is wanted: 95%, for all the settings measured at once. The knots reach across the whole
range, in steps no longer than those of a check.

**Lines.** From each knot to the next goes a straight line: on log-log paper where all that is
measured is above zero, so a power of x from one to the other; else in x as it is. Nothing is
fitted, so nothing is chosen by how the runs happened to fall, and what a setting showed is what is
said of it.

**Between two knots** y was not measured, and may leave the line. What is allowed for is what the
two knots leave open, and as much bending again as shows in the knots around them: twice as far as
the smooth curve through the two and one knot on either side lies from the line. Where that is more
than the level, the setting half-way is measured and becomes a knot itself; where the two are close
by already, they get more runs, and where a little over twice as many would not do, that stretch is
left open and nothing is claimed there. All of it takes y to go on between two settings as it does
around them, which no number of runs at the settings can show.

**A jump** is what breaks that, and it can show. A line that is steeper than both beside it, or less
steep, by 1.5 standard errors and by enough to matter, gets the setting half-way as well, and so
does the half of it that is still out of line, until nothing lies between the two or they are an
eighth of a check's step apart. A stretch that is out of line even then, and where y goes further
than the level or is out of line by 3 standard errors and more than half the level, is left open: y
goes from here to there between these two settings, whether it climbs or jumps is not known, and
nothing is claimed there. (Where y does not go so far, the line comes within the level of it either
way.) What is out of line by so much also says nothing of how y bends beside it, and is left out of
that.

**A setting alone** is one where y lies far from what the settings right beside it on both sides
give: it goes there and comes straight back. (Not the top of a hill, or the foot of a valley: from
there y goes on in the same way beyond those beside it.) One of these is told as what it is. Two
show that y goes by something else than how large x is (powers of two, say), and any setting that
was not measured may be another one: a line says nothing then (`alone`), and the loop draws none, or
measures every setting where they are few (`research_loop.go`).

**Settings that are no knots**, for want of runs, are looked at too: where one speaks against the
line it is measured until it is a knot.

**Visits.** Runs made at one time can share an error that those of another do not. A law's constants
are made of many visits. What rests on single settings, each visited a time or two, has such an
error in full, so here one is allowed for as soon as it shows at 5%, where a law's fit asks for
more.

**Something of its own.** From one setting to the next y may go up and down for good, by more than
the runs scatter, and then no setting tells how it is at another (`research_loop.own`). Where that
is so, y at a setting between two knots can be off by what it has of its own and by what these two
have, and that is allowed for: the lines are as wide as before at the settings measured, and wider
in between, whatever is measured there. What is out of line counts as a jump only beyond that.

The rest is as for every answer of the loop. The lines are tried at settings that nobody has
measured, in the widest gaps there are, before anything is claimed (`research_loop.go`), and again
on fresh runs (`research_loop.trial`). `pieces` puts the knots into as few straight stretches as
come within the level of each: a summary for a reader, on which nothing rests.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass

import numpy as np
from scipy import stats

from research_loop.analysis import runs_of
from research_loop.curves import JOINED
from research_loop.menu import half_way
from research_loop.own import AT_LEAST, PAIRS, SURE, Own
from research_loop.picture import CLOSE_BY, FLOOR, Picture
from research_loop.scatter import errors_of

BENDING = 2.0  # times what the smooth curve says that y bends between two knots
EXACT_BENDING = 3.0  # the same for an outcome that repeats, where nothing else is allowed for
OUT_OF_LINE = 1.5  # standard errors by which a line differs from both beside it, to be looked into
A_JUMP = 3.0  # and to be taken for a jump
BESIDE = 0.8  # of a gap's width: a knot nearer to the gap than this does not tell how y goes there
AIM = 0.93  # of the level: what the runs are planned for, since more settings have to hold at once
TWICE = 0.7  # what is left of a setting's margin when it gets twice the runs
SEEN = 0.9  # of the way along the lines: a jump there would have been looked into
ALONG = np.linspace(0.0, 1.0, 21)  # places along a line, as shares of it
DOUBT, AT_ODDS = 0.1, 1.5  # as in research_loop.go: a setting that speaks against what is said


@dataclass(frozen=True)
class Gap:
    """Two knots next to each other. Distances are on the scale of `Picture.allowance`."""

    low: float
    high: float
    width: float  # the furthest that y may lie from the line, by what is allowed for
    bare: float  # the same, were there nothing that each setting has of its own
    bend: float  # half-way along, the part of that which is for bending; on the fit scale
    off: float  # by how much y goes further from one to the other than the lines beside it do
    sure: float  # that in standard errors; 0 where one of them is steeper and the other less steep
    error: float  # the standard error of such a difference
    beside: tuple[float, ...]  # how y would change over it by each line beside it; on the fit scale
    middle: float | None  # the setting to look at between them; None when there is none, or no need
    between: bool  # whether there is any setting between them at all
    doubt: bool  # out of line by enough to matter, and more than chance often makes it
    open: bool  # looked at as closely as it can be, and it may be a jump: nothing is claimed inside


class Joined:
    """The lines through the settings of a picture that give y to `level` by their own runs.
    `middle`: the setting to look at between two others, None where nothing can be had; half-way
    when it is left out. `asked`: whether settings were measured right beside others, to see whether
    each has something of its own (or cannot be); `pairs`: which ones, beside which. `each`: what
    the settings show of that, where it was worked out before (it is the same at every level)."""

    def __init__(
        self, picture: Picture, level: float,
        middle: Callable[[float, float], float | None] | None = None, asked: bool = False,
        pairs: Collection[tuple[float, float]] = (), each: Own | None = None,
    ) -> None:  # fmt: skip
        self.picture, self.level = picture, level
        self.middle = middle or (lambda a, b: half_way(picture.question, a, b))
        self.space, self.menu = picture.space, picture.menu
        self.powers = picture.space == "log" and picture.menu.low > 0
        self.want = picture.allowance(level)
        self.scatter = picture.scatter and picture.scatter.looser()
        self.visit = self.scatter.visit if self.scatter else 0.0  # as in Picture.visit
        self.errors = self.reach = np.zeros(len(picture.xs))
        if self.scatter is not None:
            self.errors = np.sqrt(self.scatter.per)
            self.reach = np.broadcast_to(picture._reach_of_one(), len(picture.xs)).astype(float)
        # how far y can be from each setting's mean, at all of them at once
        self.margins = self.reach * self.errors * picture.scale_at(picture.xs)
        self.at = [i for i, m in enumerate(self.margins) if m <= self.want * (1 + 1e-9)]
        self.knots = [picture.xs[i] for i in self.at]
        self.u = np.array([self.place(x) for x in picture.xs])
        # which of those measured have the next one right beside them
        next_to = list(zip(picture.xs, picture.xs[1:], strict=False))
        close = [self._beside(a, b) for a, b in next_to]
        self.close = [a or b for a, b in zip([False, *close], [*close, False], strict=True)]
        self.each = each or self._of_their_own(next_to, close, asked, pairs)
        # how large the offsets are that each setting has of its own; and how far y goes up and down
        # from one to the next by what is no offset
        self.own, self.rough = self.each.shown, self.each.rough
        self.gaps = self._gaps() if len(self.at) > 1 else []

    # ---- the lines -------------------------------------------------------------------------------

    def _runs_leave(self) -> np.ndarray:
        """The covariance of the errors that the runs leave in the settings' means."""
        if self.scatter is None:
            return np.zeros((len(self.u), len(self.u)))
        return np.diag(self.scatter.per) + self.scatter.common

    def _of_their_own(
        self, next_to: Sequence[tuple[float, float]], close: Sequence[bool], asked: bool,
        pairs: Collection[tuple[float, float]],
    ) -> Own:  # fmt: skip
        """What the settings show of offsets of their own. Each mean counts with all of its error:
        one that the settings of a round share would part no neighbours, but nothing says that they
        share it. (Runs that are a matter of the setting and the seed alone are alike at every
        visit.)"""
        seen, scatter = self._without_law(), self.scatter
        if scatter is None:
            return Own(self.u, seen, np.zeros(len(self.u)))
        same, most = self.picture.question.reproducible and not scatter.visit, scatter.at_most()
        near = [self._near(a, b) for a, b in next_to]
        every = self._all_tell()
        fair = [(a, b) in pairs or (b, a) in pairs for a, b in next_to]
        return Own(self.u, seen, scatter.per, close, asked, most, near, fair, same, every)

    def _all_tell(self) -> bool:
        """Whether every two settings next to each other tell of that, and not only those chosen for
        it. (In a range of a few settings steps from one to the next would look the same.)"""
        return not self.menu.complete and self.whole()

    def _without_law(self) -> np.ndarray:
        """The settings' means without what the nearest law says of the way from one to the next."""
        if self.picture.eligible:
            return -self.picture._off(self.picture.eligible[0].fit)
        return self.picture.seen

    def place(self, x: float) -> float:
        """Where a setting lies on the paper that the lines are straight on."""
        return math.log(x) if self.powers else float(x)

    def apart(self, x: float, other: float) -> float:
        """How far two settings are from each other on that paper, as a share of the range. (In a
        range that begins at 0 the settings on offer lie closer and closer towards it, and what is
        a long way from one to the next there is none on plain paper.)"""
        whole = self.place(self.menu.high) - self.place(self.menu.low)
        return round(abs(self.place(x) - self.place(other)) / whole, 9)

    def weights(self, xs: Sequence[float]) -> np.ndarray:
        """How much each measured setting has to do with what the lines say at `xs` (settings
        measured by these); not a number outside the knots."""
        out = np.full((len(self.picture.xs), len(xs)), np.nan)
        if not self.at:
            return out
        at = self.u[self.at]
        for j, x in enumerate(xs):
            u = self.place(x) if x > 0 or not self.powers else -math.inf
            if not at[0] - 1e-12 <= u <= at[-1] + 1e-12:
                continue
            i = min(max(int(np.searchsorted(at, u, side="right")) - 1, 0), max(len(at) - 2, 0))
            out[:, j] = 0.0
            if len(at) == 1:
                out[self.at[0], j] = 1.0
                continue
            w = min(max((u - at[i]) / (at[i + 1] - at[i]), 0.0), 1.0)
            out[self.at[i], j], out[self.at[i + 1], j] = 1.0 - w, w
        return out

    def says(self, xs: Sequence[float]) -> np.ndarray:
        """The lines at some settings, on the fit scale."""
        weights = self.weights(xs)
        return np.where(np.isnan(weights[0]), np.nan, self.picture.seen @ np.nan_to_num(weights))

    def covariance(self, xs: Sequence[float]) -> np.ndarray:
        """Of the errors that the runs leave in what the lines say there."""
        weights = self.weights(xs)
        return weights.T @ self._runs_leave() @ weights

    def _size(self, centre: np.ndarray) -> np.ndarray:
        """What turns a distance on the fit scale into a share of y, where the lines are so high."""
        if self.space == "log":
            return np.ones(np.shape(centre))
        return 1.0 / np.maximum(np.abs(centre), FLOOR * self.picture.largest)

    def inside(self, x: float) -> bool:
        return len(self.knots) > 1 and self.knots[0] <= x <= self.knots[-1]

    def claims(self, x: float) -> bool:
        """Whether anything is said of y at a setting: between the first knot and the last, but for
        the inside of a gap that is left open."""
        return self.inside(x) and not any(g.open and g.low < x < g.high for g in self.gaps)

    def margin(self, x: float) -> float:
        """How far y can be from a measured setting's mean, on the scale of `Picture.allowance`."""
        return float(self.margins[self.picture.xs.index(x)])

    def far(self, xs: Sequence[float]) -> np.ndarray:
        """How far y may lie from the lines at some settings, as a share of it on the scale of
        `Picture.allowance`: infinite where nothing is claimed."""
        out = np.full(len(xs), math.inf)
        place = [self.u[i] for i in self.at]
        for j, x in enumerate(xs):
            u = self.place(x) if x > 0 or not self.powers else -math.inf
            if not self.claims(x):
                continue
            if x in self.knots:
                out[j] = self.margin(x)
                continue
            i = min(max(int(np.searchsorted(place, u, side="right")) - 1, 0), len(place) - 2)
            w = (u - place[i]) / (place[i + 1] - place[i])
            out[j] = float(self._along(i, np.array([w]), self.gaps[i].bend, own=self.own)[0])
        return out

    # ---- between two knots -----------------------------------------------------------------------

    def _along(
        self, i: int, w: np.ndarray, bend: float, part: float = 1.0, own: float = 0.0
    ) -> np.ndarray:  # fmt: skip
        """How far y may lie from the line of gap `i` at the shares `w` of the way along it, when it
        bends away by `bend` half-way (on the fit scale). `part`: of the margins of its two ends;
        `own`: how large the offsets are that each setting has of its own, those two as well."""
        a, b = self.at[i], self.at[i + 1]
        seen, scatter = self.picture.seen, self.scatter
        noise = np.zeros(len(w))
        if scatter is not None:
            p, q = (1 - w) * self.reach[a], w * self.reach[b]  # each end by its own runs
            shared = 2 * p * q * scatter.common[a, b]
            noise = part * np.sqrt(p**2 * scatter.per[a] + q**2 * scatter.per[b] + shared)
            offset = own * max(self.reach[a], self.reach[b]) * np.sqrt(1 + w**2 + (1 - w) ** 2)
            noise = np.hypot(noise, offset)
        return (noise + 4 * w * (1 - w) * bend) * self._size((1 - w) * seen[a] + w * seen[b])

    def _width(self, i: int, bend: float, part: float = 1.0, own: float = 0.0) -> float:
        """The furthest that y may lie from the line of gap `i`, as in `_along`."""
        return float(np.max(self._along(i, ALONG, bend, part, own)))

    def _nearest(self, low: int, high: int, side: int, walls: set[int]) -> int | None:
        """Which knot on one side of a stretch (from knot `low` to knot `high`) tells how y goes
        there: the nearest that is about as far from it as it is wide, with no jump (`walls`) in
        between."""
        at = self.u[self.at]
        h, j = at[high] - at[low], low if side < 0 else high
        while 0 <= j + side < len(at):
            if (j - 1 if side < 0 else j) in walls:
                return None
            j += side
            away = at[low] - at[j] if side < 0 else at[j] - at[high]
            if away >= BESIDE * h * (1 - 1e-9):
                return j
        return None

    def _bend(self, i: int, walls: set[int]) -> float:
        """How far y may bend away from the line of gap `i`, half-way along it and on the fit
        scale: a few times as far as the cubic through the two knots and one on either side lies
        from it there, or the parabola through three when one side has none."""
        seen, u = self.picture.seen[self.at], self.u[self.at]
        others = [self._nearest(i, i + 1, side, walls) for side in (-1, 1)]
        some = [i, i + 1, *(j for j in others if j is not None)]
        middle, line = (u[i] + u[i + 1]) / 2, (seen[i] + seen[i + 1]) / 2
        if len(some) == 2:  # nothing to go by: y may be anywhere between the two
            return abs(float(seen[i + 1] - seen[i])) / 2
        told = sum(
            seen[j] * math.prod((middle - u[k]) / (u[j] - u[k]) for k in some if k != j)
            for j in some
        )
        times = EXACT_BENDING if self.picture.exact else BENDING
        return times * abs(float(told - line))

    def _off(self, low: int, high: int) -> tuple[float, float, float, tuple[float, ...]]:
        """(by how much y goes further, or less far, from knot `low` to knot `high` than both lines
        beside them would have it; how many standard errors that is, both 0 when it lies between
        them; the standard error; and how far those two would have it go). At either end of the
        range there is only one line to go by."""
        seen, u = self.picture.seen[self.at], self.u[self.at]
        per = self.errors[self.at] ** 2 + self.own**2
        h, rise, found = u[high] - u[low], float(seen[high] - seen[low]), []
        for side, near, end in ((-1, low, high), (1, high, low)):
            j = self._nearest(low, high, side, set())
            if j is None:  # none so far off: the furthest there is
                j = 0 if side < 0 else len(u) - 1
            if j == near:
                continue
            r = h / abs(u[near] - u[j])
            slope = (seen[near] - seen[j]) / (u[near] - u[j])
            error = math.sqrt(per[end] + (1 + r) ** 2 * per[near] + r**2 * per[j])
            found.append((rise - float(slope * h), error))
        beside = tuple(rise - d for d, _ in found)
        size = float(self._size(np.array((seen[low] + seen[high]) / 2)))
        error = max((e for _, e in found), default=0.0) * size
        if not found or (len(found) == 2 and found[0][0] * found[1][0] <= 0):
            return 0.0, 0.0, error, beside
        sure = min(abs(d) / e if e > 0 else math.inf for d, e in found)
        return min(abs(d) for d, _ in found) * size, float(sure), error, beside

    def _gaps(self) -> list[Gap]:
        steps, out = [self._off(i, i + 1) for i in range(len(self.at) - 1)], []
        # what looks like a jump says nothing of how y bends beside it, traced to its place or not
        walls = {i for i, (off, sure, *_) in enumerate(steps)
                 if sure > A_JUMP and off > self.want / 2}  # fmt: skip
        # one that lies right beside another is not out of line with it: where y jumped at two
        # places, every stretch along which it goes further than the level may be a jump as well
        steep = sum(i - 1 not in walls for i in walls) > 1
        for i, (off, sure, error, beside) in enumerate(steps):
            low, high = self.knots[i : i + 2]
            middle, between = self._middle(low, high)
            bend = self._bend(i, walls) if between else 0.0
            if between and not self._near(low, high):
                bend += self.rough * float(max(self.reach[self.at[i]], self.reach[self.at[i + 1]]))
            ends = float(max(self.margins[self.at[i]], self.margins[self.at[i + 1]]))
            far = self.rise(low, high) > self.want
            doubt = sure > OUT_OF_LINE and off + ends > self.want
            left = i in walls or doubt and far or self._width(i, bend, TWICE) > self.want
            out.append(Gap(
                low, high, self._width(i, bend, own=self.own), self._width(i, bend), bend, off,
                sure, error, beside, middle, between, doubt or steep and far and middle is not None,
                between and middle is None and left,
            ))  # fmt: skip
        return out

    def rise(self, a: float, b: float) -> float:
        """How far the lines go from one setting to another, on the scale of `Picture.allowance`; 0
        where they do not reach both."""
        p, q = (float(v) for v in self.says([a, b]))
        if not math.isfinite(p + q):
            return 0.0
        return round(abs(q - p) * float(self._size(np.array((p + q) / 2))), 9)

    def _near(self, a: float, b: float) -> bool:
        """Whether two settings are so close to each other that what lies between them is not
        divided any further."""
        return self.menu.at(b) - self.menu.at(a) <= CLOSE_BY * self.menu.step(1.5) * (1 + 1e-9)

    def _beside(self, a: float, b: float) -> bool:
        """Whether two settings lie right beside one another: with none between them, or that close.
        (Those on either side of one that gives no numbers need not.)"""
        return half_way(self.picture.question, a, b) is None or self._near(a, b)

    def whole(self) -> bool:
        """Whether every setting there is was measured, from one end of the range to the other."""
        xs, asked = self.picture.xs, self.picture.question
        ends = xs[0] <= self.menu.low and xs[-1] >= self.menu.high
        return ends and all(half_way(asked, a, b) is None for a, b in zip(xs, xs[1:], strict=False))

    def _middle(self, a: float, b: float) -> tuple[float | None, bool]:
        """(the setting to look at between two knots, whether there is any between them): none when
        they are close by already, or when nothing can be had there."""
        if half_way(self.picture.question, a, b) is None:
            return None, False
        return (None if self._near(a, b) else self.middle(a, b)), True

    def _apart(self, a: int, i: int, b: int, seen: np.ndarray) -> float:
        """How far y at a measured setting lies outside of what two others give, one on either side
        of it, on the scale of `Picture.allowance`; 0 when that is not sure. `seen`: to go by."""
        per = self.errors**2 + self.own**2
        off = [float(seen[i] - seen[j]) for j in (a, b)]
        if off[0] * off[1] <= 0:
            return 0.0
        sure = all(abs(d) > A_JUMP * math.sqrt(per[i] + per[j])
                   for d, j in zip(off, (a, b), strict=True))  # fmt: skip
        size = float(self._size(np.array(self.picture.seen[i])))
        return min(map(abs, off)) * size if sure else 0.0

    def alone(self) -> list[float]:
        """Measured settings, knots or not, where y goes further than the level from what those
        right beside them give on both sides, and comes straight back: those two lie nearer to each
        other than to it. What the nearest law says of the way from one to the next is taken out
        first; but a law that does not fit can make a peak of either side of a jump, so y as it is
        has to lie that far off the line between the two as well."""
        xs, out, seen, y = self.picture.xs, [], self._without_law(), self.picture.seen
        for i in range(1, len(xs) - 1):
            if not (self._beside(xs[i - 1], xs[i]) and self._beside(xs[i], xs[i + 1])):
                continue
            if self._apart(i - 1, i, i + 1, seen) <= self.want:
                continue
            a, b, c = (float(v) for v in seen[i - 1 : i + 2])
            back = abs(c - a) <= min(abs(b - a), abs(b - c))
            part = (self.u[i] - self.u[i - 1]) / (self.u[i + 1] - self.u[i - 1])
            off = abs(y[i] - y[i - 1] - part * (y[i + 1] - y[i - 1])) * self._size(y[i])
            goes_on = all(self._goes_on(i, side, seen) for side in (-1, 1))
            if back and off > self.want and not goes_on:
                out.append(xs[i])
        return out

    def _goes_on(self, i: int, side: int, seen: np.ndarray) -> bool:
        """Whether y goes on beyond the neighbour of measured setting `i` on one side as it goes
        from the one to the other, at least half as steeply."""
        j, k = i + side, i + 2 * side
        if not 0 <= k < len(seen):
            return False
        near = (seen[j] - seen[i]) / abs(self.u[j] - self.u[i])
        far = (seen[k] - seen[j]) / abs(self.u[k] - self.u[j])
        return near * far > 0 and abs(far) >= abs(near) / 2

    # ---- what they lack --------------------------------------------------------------------------

    def in_doubt(self) -> list[Gap]:
        """The gaps where the line is out of line with both beside it, by enough to matter, and
        that can be looked into."""
        return [g for g in self.gaps if g.doubt and g.middle is not None]

    def too_wide(self) -> list[Gap]:
        """The gaps where y may lie further from the line than the level allows, for what it may
        bend there and for what the runs leave open. (What each setting has of its own is counted
        in where the rest can be made small enough beside it: to look half-way does nothing about
        that.)"""
        return [
            g for i, g in enumerate(self.gaps) if g.between and not g.open and (
                g.bare > self.want or g.width > self.want >= self._at_best(i, g))
        ]  # fmt: skip

    def _at_best(self, i: int, gap: Gap) -> float:
        """How far y may lie from the line of a gap once it was looked into half-way, so that it
        hardly bends any more; or, with nothing to look at there, once its ends got more runs."""
        if gap.middle is not None:
            return self._width(i, 0.0, own=self.own)
        return self._width(i, gap.bend, TWICE, self.own)

    def for_ends(self) -> dict[float, float]:
        """The runs in all that knots need when the gap between them is too wide and there is
        nothing to look at inside it: up to about 2.4 times what they have."""
        out: dict[float, float] = {}
        for i, g in enumerate(self.gaps):
            if g not in self.too_wide() or g.middle is not None:
                continue
            own = self.own if self._at_best(i, g) <= self.want else 0.0
            some = [p for p in np.linspace(1.0, TWICE, 7)
                    if self._width(i, g.bend, p, own) <= self.want]  # fmt: skip
            for x in (g.low, g.high):
                more = self.picture.counts[x] / (max(some, default=TWICE) * AIM) ** 2
                out[x] = max(out.get(x, 0.0), more)
        return out

    def against(self) -> list[float]:
        """Settings that are no knots, for want of runs, and speak against the lines: they leave
        room for y to be further off than the level, and do not lie where the lines say."""
        picture, out = self.picture, []
        some = [x for x in picture.xs if x not in self.knots and self.claims(x)]
        said = self.says(some) if some else np.array([])
        of = self.covariance(some) if some else None
        for j, x in enumerate(some):
            i = picture.xs.index(x)
            size = float(self._size(np.array(said[j])))
            off = abs(float(picture.seen[i] - said[j])) * size
            error = math.sqrt(float(of[j, j]) + self.errors[i] ** 2 + 2 * self.own**2) * size
            beyond = stats.norm.sf((self.want - off) / error) + stats.norm.sf(
                (self.want + off) / error)  # fmt: skip
            if beyond > DOUBT and off > AT_ODDS * error:
                out.append(x)
        return out

    def unsure(self) -> bool:
        """Whether it seems that each setting has something of its own, which nobody has asked, and
        with that y would not be known to the level along these lines; or, as long as there are
        none, for that alone."""
        size, some = self.each.hinted, [(i, g) for i, g in enumerate(self.gaps) if g.between]
        if not self.gaps:
            return self._by_itself(size) > self.want
        wide = (self._width(i, g.bend, own=size) > self.want for i, g in some if not g.open)
        return size > 0 and any(wide)

    def odd(self) -> list[float]:
        """The settings that lie furthest off their neighbours, where each has something of its own:
        to be visited again, as long as visits may explain it."""
        if not self.own or self.each.beyond < SURE:
            return []
        off = self.each.off
        return [self.picture.xs[i] for i in np.argsort(-off, kind="stable")[:PAIRS] if off[i] > 0]

    def _times(self, x: float) -> float:
        """One over the variance that the mean of a setting may have for it to be a knot, by what is
        planned; half of that for the runs and half for the visits, when these differ."""
        reach = float(np.max(self.reach))
        if x in self.picture.xs:
            reach = float(self.reach[self.picture.xs.index(x)])
        return (2 if self.visit else 1) * (reach / (AIM * self.want)) ** 2

    def runs_for(self, x: float) -> float:
        """The runs that a setting needs in all to be a knot."""
        return self.picture.one_run(x) * self._times(x) if self.scatter else 1.0

    def visits_for(self, x: float) -> int:
        """And how often it has to be visited, when every visit has an error of its own."""
        picture = self.picture
        near = min(picture.xs, key=lambda v: abs(self.menu.at(v) - self.menu.at(x)))
        size = float(picture.scale_at([near])[0]) ** 2
        return max(1, math.ceil(self.visit * size * self._times(x)))

    @property
    def visits(self) -> int:
        """The visits that most settings need."""
        if not self.visit:
            return 1
        return int(np.median([self.visits_for(x) for x in self.picture.xs]))

    @property
    def usual(self) -> int:
        """The runs of the middle one of the knots."""
        return int(np.median([self.picture.counts[x] for x in self.knots])) if self.knots else 0

    # ---- what is told ----------------------------------------------------------------------------

    @property
    def width(self) -> float:
        """How well y is known all along the lines, as a share of it, but for the stretches that
        are left open; infinite while they do not reach across the range."""
        if len(self.at) < 2:
            return math.inf
        far = [*self.margins[self.at], *(g.width for g in self.gaps if not g.open and g.between)]
        return self.picture.share(float(max(far)))

    @property
    def least(self) -> float:
        """How far y at a setting that was not measured may lie from the lines whatever is measured
        elsewhere, for what each setting has of its own; 0 with no such setting between the knots.
        On the scale of `Picture.allowance`."""
        return self._by_itself(self.own)

    def _by_itself(self, size: float) -> float:
        """The same for offsets of some size; as long as there are no lines, for a setting next to
        any of those measured."""
        far = size * math.sqrt(2) * self.reach * self._size(self.picture.seen)
        if not self.gaps:
            return float(np.max(far))
        some = [float(max(far[a], far[b])) for a, b, g in zip(
            self.at, self.at[1:], self.gaps, strict=False) if g.between and not g.open]  # fmt: skip
        return max(some, default=0.0)

    @property
    def unseen(self) -> float:
        """How large a jump between two knots has to be, as a share of y, for it to be looked into
        nine times in ten, wherever it lies and up or down, when it is one by itself and y goes on
        smoothly on either side of it: the line has to be out of line by that with both beside it
        (`_gaps`), and where y bends a part of the jump makes up for the bend. A smaller one may
        lie there, or several near each other, and nothing here speaks of them."""
        least, wide, seen = [], [], self.picture.seen
        for a, b, g in zip(self.at, self.at[1:], self.gaps, strict=False):
            if not g.between or g.open:
                continue
            need = max(OUT_OF_LINE * g.error, self.want - float(max(self.margins[[a, b]])))
            rise, size = seen[b] - seen[a], float(self._size((seen[a] + seen[b]) / 2))
            for way in (1, -1):
                bent = max((way * float(v - rise) for v in g.beside), default=0.0)
                least.append(max(need + bent * size, self.want))
                wide.append(self.apart(g.low, g.high))
        if not least:
            return self.picture.share(self.want)
        order = np.argsort(least)
        part = np.cumsum(np.array(wide)[order]) / sum(wide)
        return self.picture.share(least[order[int(np.searchsorted(part, SEEN - 1e-9))]])

    def open(self) -> list[tuple[float, float]]:
        """The stretches between knots where nothing is claimed."""
        return [(self.knots[i], self.knots[j]) for i, j, open in self.breaks() if open]

    def pieces(self) -> list[tuple[int, int]]:
        """The knots in as few straight stretches as come within the level of every one of them,
        each from one knot to another (their places among the knots); of those with as few, the
        one that passes nearest. What is left open is a stretch of its own, and so is a step from
        one setting to the next there is that goes three times as far as the lines beside it."""
        seen, u = self.picture.seen[self.at], self.u[self.at]
        size, breaks = self._size(seen), self.breaks()
        walls = {k for i, j, _ in breaks for k in range(i, j)}
        best: list[tuple[int, float, int]] = [(0, 0.0, -1)]
        for j in range(1, len(u)):
            found = []
            for i in range(j):
                if j - i > 1 and any(i <= k < j for k in walls):
                    continue
                w = (u[i : j + 1] - u[i]) / (u[j] - u[i])
                off = np.abs(seen[i] + w * (seen[j] - seen[i]) - seen[i : j + 1]) * size[i : j + 1]
                if np.all(off <= self.want):
                    found.append((best[i][0] + 1, best[i][1] + float(np.sum(off**2)), i))
            best.append(min(found))
        out, j = [], len(u) - 1
        while j > 0:
            i = next((i for i, k, _ in breaks if i < j <= k), best[j][2])
            out.append((i, j))
            j = i
        return out[::-1]

    def breaks(self) -> list[tuple[int, int, bool]]:
        """Where y may not go on as it does on either side: (from which knot, to which, whether that
        stretch is left open), those that go on from each other as one when any of it is open. Where
        no setting lies between two, that is when y goes at least three times as far from one to the
        other as either line beside them would take it, and further off than the level; and to the
        setting that is alone, and back. (Where several are, there is no course for it to break.)"""
        out: list[tuple[int, int, bool]] = []
        odd, inner = self.alone(), range(1, len(self.knots) - 1)
        alone = {i for i in inner if odd == [self.knots[i]] and self._by(i - 1, i + 1) is not None}
        for i, gap in enumerate(self.gaps):
            back = i in alone  # from a setting that is alone to the next
            if not (gap.open or back or i + 1 in alone or not gap.between and self._jumps(i, gap)):
                continue
            if out and out[-1][1] == i and (back or gap.open and out[-1][2]):
                out[-1] = (out[-1][0], i + 1, out[-1][2] or gap.open)
            else:
                out.append((i, i + 1, gap.open))
        return out

    def _by(self, low: int, high: int) -> int | None:
        """The knot inside a stretch that y goes to and comes back from: the one that lies furthest
        outside of what the two ends give, when that is further than the level."""
        far = {i: self._apart(self.at[low], self.at[i], self.at[high], self.picture.seen)
               for i in range(low + 1, high)}  # fmt: skip
        most = max(far, key=far.__getitem__, default=None)
        return most if most is not None and far[most] > self.want else None

    def _jumps(self, i: int, gap: Gap) -> bool:
        rise = abs(float(self.picture.seen[self.at[i + 1]] - self.picture.seen[self.at[i]]))
        far = all(rise >= 3 * abs(v) for v in gap.beside)
        return bool(gap.beside) and far and gap.sure > A_JUMP and gap.off > self.want

    def told(self) -> dict:
        """What a verdict keeps of them. Slopes and changes are on the fit scale, by the place of
        x on the paper that the lines are straight on (its logarithm, where `powers`). `step`: from
        one setting to the next there is."""
        picture, back = self.picture, math.exp if self.space == "log" else float
        y = {x: back(float(picture.seen[i])) for x, i in zip(self.knots, self.at, strict=True)}
        gaps = [g for g in self.gaps if g.between and not g.open]
        gaps.sort(key=lambda g: (-self.apart(g.low, g.high), g.low))
        ends = lambda i, j: {  # noqa: E731
            "from": self.knots[i], "to": self.knots[j],
            "y_from": y[self.knots[i]], "y_to": y[self.knots[j]],
        }  # fmt: skip
        pieces, breaks = [], self.breaks()
        for i, j in self.pieces() if self.gaps else []:
            p, q = self.at[i], self.at[j]
            along = self.place(self.knots[j]) - self.place(self.knots[i])
            step = j == i + 1 and not self.gaps[i].between
            own = 0.0 if step else self.own  # (what it is at those two is a part of the step)
            pieces.append({
                **ends(i, j), "slope": float(picture.seen[q] - picture.seen[p]) / along,
                "error": math.hypot(self.errors[p], self.errors[q], own, own) / along,
                "breaks": any((i, j) == some[:2] for some in breaks), "step": step,
            })  # fmt: skip
        return {
            "level": self.level, "powers": self.powers, "unseen": self.unseen,
            "alone": self.alone(),
            "own": self.told_own(), "own_hinted": self.typical(self.each.hinted),
            "own_rough": self.typical(self.rough),
            "own_shows_from": self.typical(self.each.would_show),
            "knots": [
                {"x": x, "y": y[x], "margin": picture.share(float(self.margins[i])),
                 "runs": picture.counts[x]}
                for x, i in zip(self.knots, self.at, strict=True)
            ],
            "breaks": [{**ends(i, j), "beside": list(self._off(i, j)[3]), "open": open,
                        "by": None if (k := self._by(i, j)) is None else
                        {"x": self.knots[k], "y": y[self.knots[k]]}} for i, j, open in breaks],
            "widest": [[g.low, g.high] for g in gaps[:3]], "pieces": pieces,
        }  # fmt: skip

    def told_own(self) -> dict | None:
        """What each setting has of its own, which no runs at the others can tell: the standard
        deviation of it as a share of y; at how many places that was asked (`pairs`; 0 where it
        could not be), or that `every` setting of a long range was measured, so that all those next
        to each other tell it; how often chance has the two at each differ by as much as these do
        (`p`: with visits as unlike as the runs leave room for, unless they are the `same`), with
        whether that is rare enough to say that it is there (`shows`: else it is only allowed for);
        and how far y at a setting that was not measured can lie from the lines for that alone.
        `visits`: it is there by the runs alone, and visits to a setting may be so unlike that it is
        theirs. None when nothing much speaks for it, or nothing has to be allowed for, since every
        setting was measured."""
        each, least = self.each, self.picture.share(self.least)
        if not self.own or not (each.certain or least):
            return None
        pairs = each.pairs if each.pairs >= AT_LEAST else 0
        return {"size": self.typical(self.own), "p": each.chance, "shows": each.certain,
                "visits": not each.certain and pairs > 0 and each.apart < SURE, "pairs": pairs,
                "every": self._all_tell(), "same": each.same, "least": least}  # fmt: skip

    def typical(self, size: float) -> float | None:
        """A distance on the fit scale as a share of y, where y is as large as it mostly is; None
        for one without an end, which was not looked for."""
        if math.isinf(size):
            return None
        middle = float(np.median(np.abs(self.picture.seen)))
        return self.picture.share(size * float(self._size(np.array(middle))))

    def curve(self, count: Callable[[float], int]) -> list[dict]:
        """The lines at every setting of the menu and every one that was measured, with how far y
        may lie from them; without the insides of what is left open. `count`: the runs at a
        setting."""
        xs = [x for x in sorted({*self.menu.settings, *self.picture.xs}) if self.claims(x)]
        return [{"x": x, "y": y, "low": low, "high": high, "runs": count(x)}
                for x, y, low, high in zip(xs, *self.band(xs), strict=True)]  # fmt: skip

    def band(self, xs: Sequence[float]) -> tuple[list[float], list[float], list[float]]:
        """(y, the lowest, the highest it may be) at some settings, all at once."""
        said = self.says(xs)
        far = self.far(xs) / self._size(said)
        back = np.exp if self.space == "log" else (lambda v: v)
        return tuple(
            np.asarray(back(v), dtype=float).tolist() for v in (said, said - far, said + far)
        )

    def prediction(self, labels: Sequence[float]) -> dict:
        """What the lines say of some settings, as the ledger records it beside the predictions of
        laws (`research_loop.analysis.prediction_body`), with `room`: how far off y may be for
        what is claimed to hold (on the fit scale)."""
        labels = [x for x in map(float, labels) if self.claims(x)]
        said, (y, low, high) = self.says(labels), self.band(labels)
        scatter, weights = self.scatter, self.weights(labels)
        design = None if scatter is None else scatter._design(np.zeros((len(self.picture.xs), 0)))
        return {
            "law": JOINED, "formula": "straight lines from one measured setting to the next",
            "space": self.space, "labels": labels, "x": labels, "centre": said.tolist(),
            "cov": self.covariance(labels).tolist(), "y": y, "low": low, "high": high,
            "room": (self.want / self._size(said)).tolist(), "level": self.level,
            "knots": self.knots, "fit_n": len(self.knots), "parts": weights.tolist(),
            "dispersion_design": design, "params": {}, "stderr": {}, "likelihood": "gaussian",
        }  # fmt: skip


def judge(
    prediction: dict, rows: Sequence, alpha: float, visit: float = 0.0,
    about: Sequence[float] | None = None, largest: float = 1.0,
) -> dict:  # fmt: skip
    """What new runs say of the lines (`rows`: observations with numbers, on the scale of the
    prediction). `off`: the furthest that their means lie from the line, as a share of y, at the
    settings `about` when it is given. `p`: the chance of runs so far beyond what is claimed (the
    prediction's `room`), were y at the very edge of it, for all the settings at once; the lines are
    rejected when that is below `alpha`. `within`: the most that y can be from them there."""
    log, index = prediction["space"] == "log", {x: i for i, x in enumerate(prediction["labels"])}
    rows = sorted((o for o in rows if o.x in index), key=lambda o: o.x)
    out = {"law": prediction["law"], "m": len(rows), "p": None, "within": None, "off": None}
    if not rows:
        return {**out, "status": "untested"}
    at = [index[o.x] for o in rows]
    centre, room = (
        np.array([prediction[k][i] for i in at], dtype=float) for k in ("centre", "room")
    )
    size = np.ones(len(rows))
    if not log:
        size = 1.0 / np.maximum(np.abs(centre), FLOOR * (largest or 1.0))
    d = np.array([o.centre(prediction["space"]) for o in rows], dtype=float) - centre
    error, dof = np.zeros(len(rows)), np.full(len(rows), math.inf)
    if (design := prediction["dispersion_design"]) is not None:
        new, dof = errors_of(prediction, runs_of(rows, prediction["space"]), visit)
        parts = np.asarray(prediction["parts"], dtype=float)[:, at]
        of = np.diag(np.asarray(design["per"], dtype=float))
        if design.get("common") is not None:
            of = of + np.asarray(design["common"], dtype=float)
        error = np.sqrt(new**2 + np.einsum("ij,ik,kj->j", parts, of, parts))
    share = lambda v: math.expm1(min(float(v), 700.0)) if log else float(v)  # noqa: E731
    with np.errstate(all="ignore"):
        beyond = np.where(error > 0, stats.t.sf((np.abs(d) - room) / error, dof),
                          np.where(np.abs(d) > room, 0.0, 1.0))  # fmt: skip
        reach = np.where(error > 0, stats.t.isf(0.025 / len(rows), dof) * error, 0.0)
    told = [share(v) for v, o in zip(np.abs(d) * size, rows, strict=True)
            if about is None or o.x in about]  # fmt: skip
    p = min(1.0, len(rows) * float(np.min(beyond)))
    return {
        **out, "p": p, "status": "rejected" if p < alpha else "consistent",
        "within": share(np.max((np.abs(d) + reach) * size)), "off": max(told, default=None),
    }  # fmt: skip
