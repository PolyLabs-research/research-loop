"""research-loop: run your experiment, and the loop analyses it.

lattice-lab's law-discovery loop with the lattices taken out: fit every candidate law, choose
the held-out settings where they disagree, record each law's predictions, measure, judge,
report. With it, lattice-lab's registered studies and a data ledger for work that is not
"how does y depend on x".

    research_loop.question     a question: x, y, the settings, the experiment
    research_loop.experiment   function, command, table and by-hand experiments
    research_loop.loop         ask: the discovery loop, resumable from the ledger
    research_loop.analysis     fit, predict, judge, decide, fragility
    research_loop.planner      choosing the next experiment
    research_loop.report       a question's report, from the ledger alone
    research_loop.selfcheck    the loop against laws it was not told
    research_loop.ledger       the hash-chained ledger and the order check
    research_loop.study        registered studies: Study, register, run, resume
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
