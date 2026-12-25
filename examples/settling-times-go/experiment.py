"""How long one random soup takes to settle, for two of the eight rules of ../settling-times.

It is the generation at which a soup on an L x L torus enters its final cycle, or empties
(LatticeLife, by ../settling-times-large/settle_lib.py). The seeds begin past 10,000, so every soup
is new: the 4,640 on record, seeds 1 to 100, are not read and not run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "settling-times-large"))
from settle_lib import simulate  # noqa: E402  (imported once, so its caches last)

FRESH = 10_000


def triangle(size, seed):
    return simulate("triangle-edge.B123-S012", int(size), FRESH + int(seed))


def square(size, seed):
    return simulate("square.B3567-S248", int(size), FRESH + int(seed))
