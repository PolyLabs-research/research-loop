"""Twelve small systems for `lab go`: each a function of one x and a seed.

`lab go` is told nothing about them but the range. What is known of each is in README.md."""

import importlib.util
import math
import random
from pathlib import Path

_file = Path(__file__).resolve().parent.parent / "ring-machines" / "machines.py"
_spec = importlib.util.spec_from_file_location("machines", _file)
machines = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(machines)


def birthday(days, seed):
    """People asked, one after another, until two share a birthday, in a year of so many days."""
    r, seen = random.Random(f"birthday {days} {seed}"), set()
    while True:
        day = r.randrange(days)
        if day in seen:
            return len(seen) + 1
        seen.add(day)


def coupons(kinds, seed):
    """Packets opened until every kind of card has turned up."""
    r, seen, n = random.Random(f"coupons {kinds} {seed}"), set(), 0
    while len(seen) < kinds:
        seen.add(r.randrange(kinds))
        n += 1
    return n


def queue(load, seed):
    """Mean wait of 3,000 customers at one counter: arrivals and service both at random, a service
    of 1 on average, and arrivals at `load` of the pace the counter can keep up with."""
    r, wait, total = random.Random(f"queue {load} {seed}"), 0.0, 0.0
    for _ in range(3000):
        total += wait
        wait = max(0.0, wait + r.expovariate(1.0) - r.expovariate(load))
    return total / 3000


def insertion(items, seed):
    """Neighbours swapped by insertion sort, for items in random order."""
    r = random.Random(f"insertion {items} {seed}")
    row = list(range(items))
    r.shuffle(row)
    return sum(row[i] > row[j] for i in range(items) for j in range(i + 1, items))


def pendulum(length, seed):
    """Seconds that a pendulum of this length (m) takes to swing back, let go at one radian."""
    g, dt = 9.81, 1e-3 * math.sqrt(length)
    angle, speed, t = 1.0, 0.0, 0.0
    push = lambda a: -g / length * math.sin(a)  # noqa: E731
    before = 0.0
    while True:  # leapfrog; a period is over when it stands still again at the side it came from
        speed += push(angle) * dt / 2
        angle += speed * dt
        speed += push(angle) * dt / 2
        t += dt
        if before > 0 >= speed:
            return t - dt * (0 - speed) / (before - speed)
        before = speed


def fall(height, seed):
    """Seconds that something with a top speed of 20 m/s takes to fall from this height (m)."""
    v, g = 20.0, 9.81
    return v / g * math.acosh(math.exp(g * height / v**2))


def trickle(share, seed):
    """1 when water finds a way down a 30 by 30 grid with this share of its cells open, else 0."""
    r, n = random.Random(f"trickle {share} {seed}"), 30
    grid = [[r.random() < share for _ in range(n)] for _ in range(n)]
    todo = [(0, j) for j in range(n) if grid[0][j]]
    seen = set(todo)
    while todo:
        i, j = todo.pop()
        if i == n - 1:
            return 1.0
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < n and 0 <= b < n and grid[a][b] and (a, b) not in seen:
                seen.add((a, b))
                todo.append((a, b))
    return 0.0


def cache(size, seed):
    """A task whose items cost three times as much each once they no longer fit in 64."""
    r = random.Random(f"cache {size} {seed}")
    return size * (3.0 if size > 64 else 1.0) * math.exp(0.05 * r.gauss(0, 1))


def visitors(day, seed):
    """Visitors on a day, day 1 a Monday: 1% more each week, half as many at weekends."""
    r = random.Random(f"visitors {day} {seed}")
    weekend = (day - 1) % 7 >= 5
    return 200 * 1.01 ** (day / 7) * (0.5 if weekend else 1.0) * math.exp(0.12 * r.gauss(0, 1))


def ring7(cells, seed):
    """The cycle of a ring of cells, each replaced by the sum of its neighbours modulo 7."""
    return machines.measure("ring7", cells)


def digits12(x, seed):
    """The length of the repeating block of 1/x in base 12."""
    return machines.measure("digits12", x)


def totient(x, seed):
    """How many whole numbers below x have no factor in common with it."""
    return machines.measure("totient", x)
