"""The pod's self-test: a few soups through complete.run and through LatticeLife's sweep_point
(exact detector) must agree, on the machine that will run the soups."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from complete import _config, run  # noqa: E402

from latticelife.experiments.sweeps import SweepTask, sweep_point  # noqa: E402

jobs = {j["group"]: j for j in json.loads((Path(__file__).resolve().parent / "jobs.json").read_text())}
bad = 0
for group, job in jobs.items():
    for size, seed in ((64, 1), (128, 2), (256, 3)):
        exact = sweep_point(SweepTask(_config(job["triangle_mode"]), job["rule"], job["lattice"], size, 0.5, seed, 8000))
        mine = run({**job, "size": size, "seed": seed}, 8000)
        same = (exact.period, exact.transient, exact.extinction_step) == (mine["period"], mine["transient"], mine["extinction_step"])
        bad += not same
        print(group, size, seed, exact.period, exact.transient, "same" if same else "DIFFERENT", flush=True)
sys.exit(1 if bad else 0)
