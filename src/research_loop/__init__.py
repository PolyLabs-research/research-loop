"""research-loop: a research loop for any starting data.

Registered predictions, tests on data nobody has looked at, and an append-only record of every
result. The machinery is lattice-lab's (the hash-chained ledger, registered studies, verify),
with its lattice and law-fitting parts left behind and a data ledger added, so that a project
can start from whatever data it is handed.

    research_loop.ledger       the hash-chained ledger and the order check
    research_loop.study        Study, register, run, resume
    research_loop.claims       claim and judge: held, failed, not tested
    research_loop.data         sources, splits, sealed tranches, seeds
    research_loop.provenance   which code produced a result
    research_loop.cli          the `lab` command
"""

from research_loop import data
from research_loop.claims import claim, judge
from research_loop.study import Study, append_records, main

__all__ = ["Study", "append_records", "claim", "data", "judge", "main"]
__version__ = "0.1.0"
