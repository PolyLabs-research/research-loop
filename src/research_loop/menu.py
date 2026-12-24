"""The settings `lab go` may choose from."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

import numpy as np

from research_loop.question import Question, scale_of, tidy

SPACING = 1.15  # between the settings of a menu, about, when a range is given
FINEST = 20  # and no range is divided into fewer steps than this
MANY = 40  # a range with no more settings than this in all has every one of them on the menu
MOST = 2000  # and no more than this many when a question wants every one (`every = true`)
STEPS = (7, 20)  # a check across the range takes at least and at most this many steps, about


@dataclass(frozen=True)
class Menu:
    """The settings, and where each lies on the scale that they are divided on (`where`): log x
    when they are all above zero (`logarithmic`), see `research_loop.question.scale_of`."""

    settings: tuple[float, ...]
    where: np.ndarray = field(repr=False)
    logarithmic: bool
    complete: bool = False  # these are all the settings there are
    at: Callable = field(default=float, repr=False)
    back: Callable = field(default=float, repr=False)

    @classmethod
    def of(
        cls, settings: Sequence[float], complete: bool = False, step: float | None = None
    ) -> Menu:  # fmt: skip
        xs = tuple(sorted({float(x) for x in settings}))
        at, back = scale_of(xs[0], xs[-1], step)
        return cls(xs, np.array([at(x) for x in xs]), xs[0] > 0, complete, at, back)

    @property
    def low(self) -> float:
        return self.settings[0]

    @property
    def high(self) -> float:
        return self.settings[-1]

    def __contains__(self, x: float) -> bool:
        return float(x) in self.settings

    def index(self, x: float) -> int:
        return self.settings.index(float(x))

    def step(self, factor: float) -> float:
        """The longest step of a check across the range: a factor, unless that makes too few steps
        or too many (`STEPS`); in a range with zero inside it, a ninth of it."""
        whole = float(self.where[-1] - self.where[0])
        if self.low < 0:
            return whole / 9
        return min(max(math.log(factor), whole / STEPS[1]), whole / STEPS[0])

    def path(self, cost: np.ndarray, factor: float) -> list[float]:
        """The cheapest settings that cover the range in steps of `factor` at most (longer only
        where nothing in between can be used). `cost` is what using each setting costs, infinite
        where it cannot be used. The first and the last that can be are always in it."""
        can = [i for i in range(len(self.settings)) if math.isfinite(cost[i])]
        if not can:
            return []
        most = self.step(factor) + 1e-9
        best, came = {can[0]: float(cost[can[0]])}, {}
        for n, j in enumerate(can[1:], 1):
            near = [i for i in can[:n] if self.where[j] - self.where[i] <= most] or [can[n - 1]]
            came[j] = min(near, key=lambda i: (best[i], -i))
            best[j] = best[came[j]] + float(cost[j])
        out = [can[-1]]
        while out[-1] != can[0]:
            out.append(came[out[-1]])
        return [self.settings[i] for i in reversed(out)]

    def gaps(self, measured: Sequence[float], allowed: np.ndarray) -> list[float]:
        """The allowed settings that have not been measured, the one furthest from any measured
        setting first."""
        have, seen = np.array([self.at(x) for x in measured]), {float(x) for x in measured}
        out = [
            (-float(np.min(np.abs(have - self.where[i]))), x)
            for i, x in enumerate(self.settings)
            if allowed[i] and x not in seen
        ]
        return [x for _, x in sorted(out)]

    def between(self, a: float, b: float, allowed: np.ndarray) -> float | None:
        """The allowed setting nearest to half-way between two others, if there is one."""
        low, high = sorted((a, b))
        middle = (self.at(low) + self.at(high)) / 2
        there = [
            (abs(self.where[i] - middle), x)
            for i, x in enumerate(self.settings)
            if allowed[i] and low < x < high
        ]
        return min(there)[1] if there else None

    def widest(self, measured: Sequence[float]) -> tuple[float, float] | None:
        """The two neighbours among the measured settings that are furthest apart, with something
        in between that was not measured."""
        xs = sorted(float(x) for x in measured)
        if self.complete:  # nothing exists between two settings that follow each other
            place = {x: i for i, x in enumerate(self.settings)}
            pairs = [(a, b) for a, b in zip(xs, xs[1:], strict=False) if place[b] - place[a] > 1]
        else:
            pairs = list(zip(xs, xs[1:], strict=False))
        return max(pairs, key=lambda p: self.at(p[1]) - self.at(p[0]), default=None)


def half_way(question: Question, x: float, other: float) -> float | None:
    """The setting half-way from x to `other` that the question allows, on the menu or not; None
    when there is none in between."""
    if question.range is None:
        return None
    middle = math.sqrt(x * other) if x > 0 and other > 0 else (x + other) / 2
    out = question.snap(middle)
    if question.step is None:
        out = tidy(float(f"{out:.4g}"))
    return out if min(x, other) < out < max(x, other) else None


def right_beside(question: Question, x: float) -> list[float]:
    """The settings nearest to x on either side: one step away, or 1% where every number is
    allowed. Empty without a range."""
    if question.range is None:
        return []
    low, high = question.range[0], question.top()
    apart = question.step or float(f"{0.01 * (abs(x) or high - low):.1g}")
    return [v for v in (tidy(x - apart), tidy(x + apart)) if low <= v <= high]


def whole(values: Sequence[float]) -> bool:
    return all(float(v).is_integer() for v in values)


def menu_for(question: Question) -> Menu:
    """The settings the loop may choose from. With no `range`, those the question names and no
    others. With one, every setting in it when they are few; otherwise the settings named and,
    between them, others about a factor of 1.15 apart (halving towards zero when the range begins
    there, evenly spaced when zero lies inside it): whole numbers when the ends are, or three
    figures, so that a setting is always used exactly as it is written."""
    named = {float(x) for x in (*question.fit_at, *question.heldout_pool, *question.confirm_at)}
    if question.range is None:
        return Menu.of(named, complete=True)
    every = question.every_setting(MOST if question.extra.get("every") else MANY)
    if every is not None:
        return Menu.of(every, complete=True)
    low, high = question.range[0], question.top()
    named = {x for x in named if low <= x <= high} | {low, high}
    at, back = scale_of(low, high, question.step)
    whole = at(high) - at(low)
    count = 30 if low < 0 else max(FINEST, math.ceil(whole / math.log(SPACING)))
    made = [back(at(low) + whole * i / count) for i in range(count + 1)]
    if question.step is not None:
        made = [question.snap(x) for x in made]
    else:
        figures = 3 if low <= 0 or high / low > 1.5 else 5
        made = [float(f"{x:.{figures}g}") for x in made]
    near = 0.4 * whole / count
    out = sorted(named)
    for x in made:
        if low < x < high and min(abs(at(x) - at(v)) for v in out) > near:
            out.append(tidy(x))
    return Menu.of(out, step=question.step)
