"""Complete the soups left unsettled at L = 1024: each run again, with a far longer cap.

    python complete.py jobs.json OUT_DIR [--cap 256000] [--workers N]

The registered run (../lab) capped every soup at 8,000 generations, and 37 soups at L = 1024
had not entered their final cycle by then, so three rules went untested. This runs each of
those soups again from its seed, each in its own process, until it repeats a state (or empties)
or reaches the cap. It is a completion done after the verdict, following lattice-lab's rule for
unsettled soups (run them again with a longer cap); it does not change the verdict.

The loop is LatticeLife's own `sweep_session` (latticelife.experiments.sweeps) with one
change: LatticeLife's CycleDetector keeps every generation's grid bit for bit, about 130 KB a
generation at this size, 33 GB a soup at the cap. Here each generation keeps a 128-bit BLAKE2b
digest of the same packed grid instead (`DigestDetector`), so a repeat is found by digest. A
false repeat needs two different grids with the same 128-bit digest. check_digest.py runs
both detectors side by side and finds the same answer for every soup it tries.

Each soup writes OUT_DIR/progress/NAME.json every 60 seconds (the generation it has reached)
and OUT_DIR/done/NAME.json when it is settled, empty, or at the cap. A soup cut off by the
machine's deadline has no done file; its progress file says how far it got.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np


class DigestDetector:
    """LatticeLife's CycleDetector, with a 128-bit digest of each packed grid kept in place of
    the grid itself."""

    def __init__(self) -> None:
        self._first_seen: dict[bytes, int] = {}

    def observe(self, occupancy: np.ndarray, generation: int):
        key = hashlib.blake2b(np.packbits(np.asarray(occupancy) != 0).tobytes(), digest_size=16).digest()
        first = self._first_seen.get(key)
        if first is not None:
            return generation - first, first
        self._first_seen[key] = generation
        return None


def _config(triangle_mode):
    from latticelife.config import DEFAULT_CONFIG_PATH, load_config

    config = load_config(DEFAULT_CONFIG_PATH)
    if triangle_mode:
        config = replace(config, grid=replace(config.grid, triangle_mode=triangle_mode))
    return config


def run(job: dict, cap: int, out: Path | None = None, detector=DigestDetector, every: float = 60.0) -> dict:
    """One soup: sweep_session's loop (steps = cap), reporting progress to `out`."""
    from latticelife.core.rules import Rule
    from latticelife.experiments.sweeps import single_species_session

    name = f"{job['group']}__{job['seed']}"
    began = time.time()
    rule = Rule.from_bs_string(job["rule"])
    session = single_species_session(_config(job["triangle_mode"]), rule, job["lattice"], job["size"], 0.5, job["seed"])
    absorbing_empty = 0 not in rule.birth
    seen = detector()
    alive = int(np.count_nonzero(session.grid.occupancy))
    seen.observe(session.grid.occupancy, 0)
    extinction_step = 0 if alive == 0 else None
    period = transient = None
    stopped_at = 0
    last_report = began
    for step in range(1, cap):
        if absorbing_empty and alive == 0:
            break
        session.step()
        stopped_at = step
        alive = int(np.count_nonzero(session.grid.occupancy))
        if extinction_step is None and alive == 0:
            extinction_step = step
        repeat = seen.observe(session.grid.occupancy, step)
        if repeat is not None:
            period, transient = repeat
            break
        if out is not None and time.time() - last_report > every:
            last_report = time.time()
            _write(out / "progress" / f"{name}.json",
                   {**job, "generation": step, "alive": alive, "seconds": round(last_report - began, 1)})
    absorbed = absorbing_empty and alive == 0
    result = {**job, "cap": cap, "period": period, "transient": transient, "extinction_step": extinction_step,
              "stopped_at": stopped_at, "no_repeat_before": None if period is not None or absorbed else stopped_at,
              "alive": alive, "seconds": round(time.time() - began, 1)}
    if out is not None:
        _write(out / "done" / f"{name}.json", result)
    return result


def _write(path: Path, body: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(body))
    os.replace(temporary, path)


def _one(arguments):
    job, cap, out = arguments
    return run(job, cap, out)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("jobs", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cap", type=int, default=256_000)
    parser.add_argument("--workers", type=int, default=0, help="processes (default: one a soup)")
    args = parser.parse_args(argv)
    jobs = json.loads(args.jobs.read_text())
    done = {p.stem for p in (args.out / "done").glob("*.json")}
    todo = [j for j in jobs if f"{j['group']}__{j['seed']}" not in done]
    workers = args.workers or len(todo)
    print(f"{len(todo)} of {len(jobs)} soups to run, cap {args.cap}, {workers} processes", flush=True)
    with Pool(max(1, workers), maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(_one, [(j, args.cap, args.out) for j in todo]):
            print(json.dumps({k: r[k] for k in ("group", "seed", "period", "transient", "extinction_step",
                                                 "no_repeat_before", "seconds")}), flush=True)


if __name__ == "__main__":
    main()
