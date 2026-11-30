"""The question's experiment: run(L, seed, group) is one soup's settling time (settle_lib)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from settle_lib import settle  # noqa: E402  (imported once, so its caches last)


def run(size, seed, group):
    return settle(size, seed, group)
