"""Whether each setting has something of its own: y goes up and down from one to the next.

What is said of y at settings that nobody measured, by a law or by lines from one measured setting
to the next, takes y to go on there as it does around them. It need not. How long an answer is that
a machine gives can hang on the very number it was asked about, and how fast a program runs on how
its data happen to lie. Such an offset stays, however often the setting is measured, and at the next
setting it is another one. No setting tells anything of it at those beside it, so what can be said
is how large such offsets are.

The settings that were measured show it, where y goes smoothly but for them:

**Off its neighbours.** How far each setting lies from the straight line through the two on either
side of it, in standard errors of that difference by the runs alone; less what a curve through two
on either side lies from that line on the same side, since y may bend there. Were there nothing but
the scatter of the runs, the squares of these would come to so and so much, which a thousand draws
show: `p` is how often they would come to as much as they do.

**A jump** is something else: one place, and not every setting. A step that y makes from one setting
to the next, further than either line beside it would have it, by three standard errors, is a jump,
and the settings on either side of it are left out. No difference counts for more than one of three
standard errors does. But large offsets look like many jumps, and a few jumps like offsets, which
then hide them. So it is the smallest offsets that count of those that go together with what is
taken for a jump. At first the errors are those of the runs alone, and the steps furthest out of
line are jumps, up to a sixth of all. What the other settings show of offsets is counted into the
errors, which leaves fewer jumps and more settings; and so on, until it stays as it is.

**How large** the offsets are (`size`, a standard deviation) is told by the draws as well: with
offsets of that size counted into the error of every difference, the squares come to what they do
in the draws half of the time. (Without, the largest would all count for the most that one may, and
offsets ten times as large would look the same.)

**Right beside one another.** A y that does a great deal on the way from one measured setting to the
next looks the same as this, and so does one that goes in many steps. Settings right beside one
another tell them apart: with offsets of their own two of them differ like any others; without, they
are alike, unless there is a step just there. As long as nobody has looked it can only look like it
(`hinted`). Where that matters it is asked (`asked`): one more setting is measured right beside each
of eight that are spread over the range whatever y does at them (`spread`). Beside those that stand
out there is a step more often than not, and they would find offsets in every y that goes in steps.
Offsets are allowed for (`shown`) where the two of such pairs (`fair`) differ by more than their
runs have them nine times in ten, and by no less than offsets of that size mostly would. (Whether
they are too alike for that goes by those that are close by distance, where there are such: 8 and 9
have nothing between them, and lie as far from each other as 80 and 90.) One in eight of the pairs
may have a step between the two all the same. That shows, since y is then as much further on from
the setting before them to the one after (`_step`), and by that it does not count. And where they
are alike, and those further apart still lie off their neighbours, y does more between two settings
than these can show (`rough`).

**Where it cannot be asked**, since nearly all settings have others right beside them already, these
pairs speak. They were mostly measured because y does something there, so offsets are allowed for by
them, and never said to be there. But once every setting of a long range was measured (`every`) none
of them was picked, and it shows better than by pairs: with offsets y goes from one setting to the
next and straight back, all along, and where it goes in steps it goes on from there
(`_there_and_back`).

**A visit's own.** What all runs of one visit to a setting share, and those of another do not, looks
the same where the settings were visited once. It does not come back: so when the pairs differ, the
settings that stand out are visited again (`research_loop.go`). What that shows of the visits counts
as an error of every mean from then on, and explains the differences or leaves offsets.

**To say that there are some** takes more (`certain`): that the pairs chosen whatever y does differ
by so much less than one time in fifty, were visits as unlike as the runs leave room for (`beyond`);
or by the runs alone (`apart`), where a visit cannot have anything of its own (`same`).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np

SHOWS = 0.02  # how rare such differences have to be by chance, for this to be asked at once
HINTS = 0.1  # for it to be asked at all; and to be believed, once it was
APART, SURE = 0.1, 0.02  # how rare the pairs' own: to allow for offsets, and to say there are some
ALIKE = 0.05  # and differences as small as those of the pairs, for them to have none after all
PAIRS, AT_LEAST = 8, 4  # settings that another one is measured right beside, to see it
BENDS = 2.0  # times what a curve through the settings around shows of a bend is taken for one
JUMP = 3.0  # standard errors by which a step is out of line with both sides: one place, not all
MOST = 9.0  # a squared difference counts for no more than this
BACK = 2.0  # and one that y goes there and back for no more than so many errors
FEW = 4  # settings to look at below which nothing is asked
BESIDE = 0.8  # of a step's length: a setting nearer to it than this does not tell how y goes there
JUMPS = 1 / 6  # of all steps (and two at least) are jumps at most
EASY = 0.2  # how rare the differences have to be at first, without all the steps out of line
TURNS = 4  # times that jumps and offsets are told from each other, one by the other
MORE = 1.75  # times as large as for the differences alone to show: for all that is asked
DRAWS, SOME = 1000, 200  # for how rare they are, and for how large


class Own:
    """What settings at some places (in ascending order) show of offsets of their own, from their
    means and the variance of the error that the runs leave in each. For each setting but the last,
    `close`: whether the next one lies right beside it, with nothing between them or close by
    distance; `near`: whether it is the latter; `fair`: whether one of the two was measured to see
    how it goes with the other, which was chosen whatever y does there. `asked`: whether that was
    done, or cannot be; `every`: whether that is every setting of a long range. `most`: those
    variances, were the visits to a setting as unlike as the runs leave room for (infinite where
    these say nothing of that); `same`: whether visits are said to be alike, and nothing shows
    otherwise."""

    def __init__(
        self, place: Sequence[float], seen: np.ndarray, variance: np.ndarray,
        close: Sequence[bool] = (), asked: bool = False, most: np.ndarray | None = None,
        near: Sequence[bool] = (), fair: Sequence[bool] = (), same: bool = False,
        every: bool = False,
    ) -> None:  # fmt: skip
        self.u, self.seen, self.variance = np.asarray(place, dtype=float), seen, variance
        self.asked, self.same, self.most = asked, same, variance if most is None else most
        n = len(self.u)
        self.size, self.p = 0.0, 1.0
        self.pairs = 0  # how many pairs tell of it that were not picked for what y does there
        self.apart = 1.0  # how often the runs alone would have two such differ by as much
        self.beyond = 1.0  # the same, were the visits as unlike as they may be
        self.alike = 1.0  # and how often they would be as alike as they are, with such offsets
        self.off = np.zeros(n)  # how far each setting lies off its neighbours, as a square
        self.use = np.zeros(max(n - 2, 0), dtype=bool)  # which of these count
        if n < FEW + 2 or not np.all(variance > 0):
            return
        self.lines, self.bends = _differences(self.u)
        rng = np.random.default_rng([n, 19])
        self.noise = rng.standard_normal((DRAWS, n)) * np.sqrt(variance)
        self.unit = math.sqrt(float(np.median(variance)))
        self.drawn = rng.standard_normal((SOME, n))
        self.error = self.lines**2 @ variance  # (squared)
        self.adds = np.sum(self.lines**2, axis=1)  # and what offsets of size 1 add to it
        flags = (np.array([*v, *[False] * n], dtype=bool)[: n - 1] for v in (close, near, fair))
        self._tell(*flags, every)

    @property
    def shown(self) -> float:
        """The standard deviation of the offsets that have to be allowed for; 0 when nothing much
        speaks for any, and while it can be asked and nobody has."""
        there = self.asked and self.apart < APART and self.alike >= ALIKE
        return self._at(HINTS) if there else 0.0

    @property
    def certain(self) -> bool:
        """Whether there are offsets, and not only room for them."""
        return self.shown > 0 and self.pairs >= AT_LEAST and self.chance < SURE

    @property
    def chance(self) -> float:
        """How often the pairs would differ by as much without any."""
        return self.apart if self.same else self.beyond

    @property
    def rough(self) -> float:
        """What is left, once it was asked and is no offset: settings right beside one another are
        alike, and those further apart are not where the ones around them would have them. So y does
        more between two settings than these can show."""
        return self._at(HINTS) if self.asked and not self.shown else 0.0

    @property
    def hinted(self) -> float:
        """What the offsets would be, as soon as it looks like any and while nobody has asked."""
        return 0.0 if self.asked else self._at(HINTS)

    @property
    def urgent(self) -> bool:
        """Whether it looks like it more than chance often does, so that it is asked at once."""
        return self.hinted > 0 and self.p < SHOWS

    def _at(self, rare: float) -> float:
        return self.size if self.p < rare else 0.0

    @property
    def would_show(self) -> float:
        """How large they have to be to be found nine times in ten; infinite when nothing is asked.
        As the loop asks (without the furthest steps, by those right beside one another, and by
        another visit to what stands out), it takes three quarters as much again as for the
        differences to be so rare once: counted on settings such as it has them."""
        if not np.any(self.use):
            return math.inf
        rare = float(np.quantile(self._all(self.noise), 1 - SHOWS))

        def missed(size: float) -> bool:  # about the course that y was seen to take, bends and all
            return np.quantile(self._all(self.seen + size * self.drawn), 0.1) < rare

        return MORE * self._size(missed)

    def _off(self, y: np.ndarray, size: float = 0.0) -> np.ndarray:
        """How far each setting but the first and the last lies off its neighbours, as a square: in
        errors of that difference by the runs, and by offsets of some size."""
        return _beyond(y, self.lines, self.bends) / (self.error + size**2 * self.adds)

    def _all(self, y: np.ndarray, size: float = 0.0) -> np.ndarray:
        return np.sum(np.minimum(self._off(y, size)[..., self.use], MOST), axis=-1)

    def _rare(self) -> float:
        """How often the differences that count would come to as much by chance."""
        as_much = np.sum(self._all(self.noise) >= self._all(self.seen) * (1 - 1e-9))
        return (1 + int(as_much)) / (DRAWS + 1)

    def _with(self, size: float) -> np.ndarray:
        """Means as they might be with offsets of that size, and nothing else."""
        return self.noise[:SOME] + size * self.drawn

    def _as_seen(self) -> float:
        """The size of the offsets with which the differences that count come to what they do."""
        return self._size(
            lambda size: np.median(self._all(self._with(size), size)) < self._all(self.seen, size)
        )

    def _size(self, less: Callable[[float], bool]) -> float:
        """The size of the offsets up to which something is less than it should be."""
        if not less(0.0):
            return 0.0
        low, high = 0.0, 4 * self.unit
        while less(high) and high < 1e9 * self.unit:
            low, high = high, 4 * high
        for _ in range(10):
            middle = (low + high) / 2
            low, high = (middle, high) if less(middle) else (low, middle)
        return (low + high) / 2

    def _tell(self, close: np.ndarray, near: np.ndarray, fair: np.ndarray, every: bool) -> None:
        steps, size, n = _steps(self.u), 0.0, len(self.u)
        most = max(int(JUMPS * len(steps)), 2)
        for turn in range(TURNS):
            far = _out_of_line(steps, self.seen, self.variance + size**2)
            jumps = (far > JUMP) & (far >= np.sort(far)[-most])
            self.use = ~(jumps[:-1] | jumps[1:])
            if np.sum(self.use) < FEW:
                self.use[:] = False
                return
            p, before = self._rare(), size
            if p >= (HINTS if turn else EASY):
                size = 0.0
                break
            size = self._as_seen()
            if abs(size - before) <= 0.02 * size:
                break
        self.size, self.p = size, p
        self.off[1:-1] = np.where(self.use, self._off(self.seen), 0.0)
        which, *weights = _pairs(self.u, close & ~jumps, jumps)
        if not (which or every):
            return
        some, near = fair[which], near[which]
        self.pairs = n - 1 if every else int(np.sum(some))
        if self.pairs < AT_LEAST:
            some = np.ones(len(which), dtype=bool)

        def differ(y: np.ndarray, variance: np.ndarray, seen: bool = True) -> np.ndarray:
            if every:
                return _there_and_back(y, variance)
            return _apart(y, variance, *(w[some] for w in weights), seen)

        def rare(variance: np.ndarray) -> float:
            if not np.all(np.isfinite(variance)):
                return 1.0
            drawn = self.noise * np.sqrt(variance / self.variance)
            seen = differ(self.seen, variance)
            as_much = differ(drawn, variance, False) >= seen - 1e-9 * abs(seen)
            return (1 + int(np.sum(as_much))) / (DRAWS + 1)

        self.apart, self.beyond = rare(self.variance), rare(self.most)
        if size:
            some, whole = some & near if np.any(some & near) else some, self.variance + size**2
            with_some = differ(self._with(size), whole)
            self.alike = float(np.mean(with_some <= differ(self.seen, whole)))


def spread(places: Sequence[float], low: float, high: float, many: int = PAIRS) -> list[int]:
    """Which of some places lie nearest to the middles of so many equal parts of a range, each of
    them once: a choice that has nothing to do with what y does there."""
    left, out = list(range(len(places))), []
    for i in range(min(many, len(left))):
        middle = low + (i + 0.5) * (high - low) / many
        out.append(min(left, key=lambda j: (abs(places[j] - middle), j)))  # noqa: B023
        left.remove(out[-1])
    return sorted(out)


def _beyond(y: np.ndarray, lines: np.ndarray, bends: np.ndarray) -> np.ndarray:
    """How far some means lie from what straight lines give (`lines`: what each setting weighs in
    that), as squares, but for what a curve explains (`bends`): that goes the same way."""
    far = y @ lines.T
    bent = BENDS * np.maximum(np.sign(far) * (y @ bends.T), 0.0)
    return np.maximum(np.abs(far) - bent, 0.0) ** 2


def _apart(
    y: np.ndarray, variance: np.ndarray, pairs: np.ndarray, bends: np.ndarray, steps: np.ndarray,
    seen: bool,
) -> np.ndarray:  # fmt: skip
    """By how much the two of some pairs differ, all in all: the sum of the squares, in errors of
    each by some variance. One in eight that were `seen` counts for no more than what a step there
    does not explain; chance makes no steps."""
    far = np.minimum(_beyond(y, pairs, bends) / (pairs**2 @ variance), MOST)
    if not seen:
        return np.sum(far, axis=-1)
    error = steps**2 @ variance
    but = np.where(error > 0, (y @ steps.T) ** 2 / np.where(error > 0, error, 1.0), np.inf)
    less = np.sort(np.maximum(far - but, 0.0), axis=-1)[..., ::-1]
    return np.sum(far, axis=-1) - np.sum(less[..., : max(len(pairs) // PAIRS, 1)], axis=-1)


def _there_and_back(y: np.ndarray, variance: np.ndarray) -> np.ndarray:
    """How much y goes from one setting to the next and straight back, all in all, in errors by some
    variance, less how much it goes on the same way. Of two differences that follow each other the
    smaller one is what counts, as a square: a step is a large one, with small ones beside it."""
    d = np.diff(y, axis=-1) / np.sqrt(variance[1:] + variance[:-1])
    one, other = d[..., :-1], d[..., 1:]
    both = np.minimum(np.minimum(np.abs(one), np.abs(other)), BACK)
    return -np.sum(np.sign(one * other) * both**2, axis=-1)


def _through(u: np.ndarray, i: int, some: Sequence[int]) -> np.ndarray:
    """What each of some settings weighs in the curve through all of them, at setting `i`."""
    return np.array([math.prod((u[i] - u[k]) / (u[j] - u[k]) for k in some if k != j)
                     for j in some])  # fmt: skip


def _differences(u: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For every setting but the first and the last (rows), what each setting weighs in how far it
    lies from the line through the two beside it; and in how far a curve through two on either
    side (or the one there is) lies from that line."""
    n = len(u)
    lines, bends = np.zeros((n - 2, n)), np.zeros((n - 2, n))
    for i in range(1, n - 1):
        line = _through(u, i, [i - 1, i + 1])
        lines[i - 1, i], lines[i - 1, [i - 1, i + 1]] = 1.0, -line
        some = [j for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < n]
        curve = _through(u, i, some)
        if np.sum(np.abs(curve)) <= 3:  # (else it lies outside of what most of them span)
            bends[i - 1, some] += curve
            bends[i - 1, [i - 1, i + 1]] -= line
    return lines, bends


def _pairs(
    u: np.ndarray, close: np.ndarray, jumps: np.ndarray
) -> tuple[list[int], np.ndarray, np.ndarray, np.ndarray]:
    """For every two settings right beside one another (rows; which steps those are comes first),
    what each setting weighs in how much further y goes from the one to the other than from the
    setting before them to the one after; in how much further than that a curve through two on
    either side goes; and in what a step between the two does not explain. What lies beyond a jump
    tells nothing of either: they are compared with what there is on this side of it, as at the end
    of the range, and with nothing where there is none."""
    n, which, out, bends, steps = len(u), [], [], [], []
    for i in np.flatnonzero(close):
        first = max((k + 1 for k in np.flatnonzero(jumps[:i])), default=0)
        last = min((i + 1 + k for k in np.flatnonzero(jumps[i + 1 :])), default=n - 1)
        if last - first < 2:
            continue
        w, b = np.zeros(n), np.zeros(n)
        w[i + 1], w[i] = 1.0, -1.0
        low, high = max(i - 1, first), min(i + 2, last)
        part = (u[i + 1] - u[i]) / (u[high] - u[low])
        w[high] -= part
        w[low] += part
        some = [j for j in (i - 1, i - 2, i + 2, i + 3) if first <= j <= last]
        curve = [_through(u, j, some) for j in (i, i + 1)]
        if len(some) > 2 and max(np.sum(np.abs(c)) for c in curve) <= 3:
            b[some] += curve[1] - curve[0]
            b[high] -= part
            b[low] += part
        which.append(int(i))
        out.append(w)
        bends.append(b)
        steps.append(_step(u, i, first, last))
    return which, *(np.array(rows).reshape(-1, n) for rows in (out, bends, steps))


def _step(u: np.ndarray, i: int, first: int, last: int) -> np.ndarray:
    """What each setting weighs in how much further y goes from one setting to the next than all
    that it goes too far from the setting before them to the one after, by the lines beyond these:
    nothing, when a step lies just there. All 0 where that cannot be told."""
    w, low, high = np.zeros(len(u)), i - 1, i + 2
    sides = [(a, b) for a, b in ((low - 1, low), (high, high + 1)) if first <= a and b <= last]
    if low < first or high > last or not sides:
        return w
    w[i + 1], w[i], w[high], w[low] = 1.0, -1.0, -1.0, 1.0
    rest = (u[high] - u[low]) - (u[i + 1] - u[i])
    for a, b in sides:
        slope = rest / (u[b] - u[a]) / len(sides)
        w[b] += slope
        w[a] -= slope
    return w


def _steps(u: np.ndarray) -> list[list[np.ndarray]]:
    """For every two settings next to each other, what each setting weighs in how much further y
    goes from the one to the other than the line beside them would have it, on either side; by the
    nearest setting that is about as far from them as they are from each other."""
    n, out = len(u), []
    for i in range(n - 1):
        h, sides = u[i + 1] - u[i], []
        for near, side in ((i, -1), (i + 1, 1)):
            far = near + side
            while 0 <= far < n and abs(u[far] - u[near]) < BESIDE * h * (1 - 1e-9):
                far += side
            if 0 <= far < n:
                w = np.zeros(n)
                w[i + 1], w[i] = 1.0, -1.0
                slope = h / (u[near] - u[far])
                w[near] -= slope
                w[far] += slope
                sides.append(w)
        out.append(sides)
    return out


def _out_of_line(
    steps: list[list[np.ndarray]], seen: np.ndarray, variance: np.ndarray
) -> np.ndarray:
    """By how many standard errors each step from one setting to the next is out of line with both
    sides; 0 where it lies between them."""
    out = []
    for sides in steps:
        far = [float(w @ seen) / math.sqrt(float(w**2 @ variance)) for w in sides]
        one_way = bool(far) and (min(far) > 0 or max(far) < 0)
        out.append(min(map(abs, far)) if one_way else 0.0)
    return np.array(out)
