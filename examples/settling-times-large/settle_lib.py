"""One settling run of a life-like rule on an L x L torus, with LatticeLife.

The eight rules and their lattices are those of ../settling-times (sources.json there).
LatticeLife's runs are deterministic: a rule, a torus and a seed give one soup and one
settling time. So a run already recorded in ../settling-times/settling.csv is read from it,
and any other is simulated; twelve recorded runs simulated again came out identical
(README.md). A run is the generation at which the soup enters its final cycle, or empties.
A soup still unsettled at the cap is a run that failed (None).

Needs LatticeLife at the commit lattice-lab uses:
    uv pip install "latticelife @ git+https://github.com/PolyLabs-research/gameoflife_advanced@f0ee136e7bae1b0508c76279f7aeb7c6b445a5a0"
"""

from __future__ import annotations

import csv
import functools
import json
from dataclasses import replace
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "settling-times"
CAP = 8000  # generations; the longest recorded settling time is 670


@functools.cache
def groups() -> dict:
    return json.loads((SOURCE / "sources.json").read_text())["groups"]


@functools.cache
def recorded() -> dict:
    with (SOURCE / "settling.csv").open(newline="") as f:
        return {
            (r["rule"], int(r["L"]), int(r["seed"])): int(r["settling_time"])
            for r in csv.DictReader(f)
            if r["settling_time"]
        }


@functools.cache
def _config(triangle_mode):
    from latticelife.config import DEFAULT_CONFIG_PATH, load_config

    config = load_config(DEFAULT_CONFIG_PATH)
    if triangle_mode:
        config = replace(config, grid=replace(config.grid, triangle_mode=triangle_mode))
    return config


def simulate(group: str, size: int, seed: int) -> int | None:
    from latticelife.experiments.sweeps import SweepTask, sweep_point

    g = groups()[group]
    task = SweepTask(_config(g["triangle_mode"]), g["rule"], g["lattice"], size, 0.5, seed, CAP)
    record = sweep_point(task)
    if record.transient is not None:
        return int(record.transient)
    if record.extinction_step is not None:
        return int(record.extinction_step)
    return None


def settle(size: int, seed: int, group: str) -> int | None:
    key = (group, int(size), int(seed))
    known = recorded().get(key)
    return known if known is not None else simulate(*key)
