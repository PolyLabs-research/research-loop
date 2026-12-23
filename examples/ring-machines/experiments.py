"""The systems of machines.py as experiments for a question file: experiments.py:ring7 and so on,
each called as run(x, seed). The seed is not used: these systems have no chance in them."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # machines.py, wherever lab is run from

from machines import COUNTS, SYSTEMS, measure  # noqa: E402


def _experiment(system):
    def run(x, seed):
        return measure(system, int(x))

    return run


for _name in (*SYSTEMS, *COUNTS):
    globals()[_name] = _experiment(_name)
