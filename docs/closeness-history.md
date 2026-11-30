# The closeness check: every run

`scripts/closeness_check.py` asks synthetic questions whose true law is known and checks, in
each, that every law's closeness bound held at every held-out setting (it should, in at least
95% of questions), and that no law was named "approximate" whose recorded predictions in truth
missed by more than the question's tolerance (10%). The marks are in `thresholds.toml`
[closeness], written before the registered run they judge and never edited to pass.

## Look 1, 2026-11-30 (stopped by a crash)

The first try stopped after two cells: in a question where a law's prediction was not finite
(the ledger keeps such a number as null), `decide` raised, which would have ended a real
question too. Fixed (research-loop 813ce02: such a law gets no bound), with a test.

## Look 2, 2026-11-30

Salts 21 and 22, 40 questions a cell (20 with three groups), research-loop 813ce02, the
normal, thin and many regimes, with and without the true law in the library, and three groups
pooled on normal data: [closeness-look.md](closeness-look.md).

**The bounds held in 1663 of 1680 questions (99.0%)**; in every one of the 48 cells at least
95% (the lowest, 95.0%, in two cells of 40 and 20). The bound is conservative, as built
(Bonferroni over the settings, and the worst setting for each law).

**No law was named approximate**, so this look says nothing about that verdict. With a
tolerance of 10%, a law can be named only when the held-out settings' own runs pin their true
values to well inside 10%, and in these regimes they do not: with 20 runs at a spread of 35%
the reach alone is about 23%, and with 100 runs about 10%. The closest law's median bound runs
from 12% (many runs) to several hundred percent (thin data).

So a fourth regime was added after this look, before any run of it: **precise**, 40 runs per
setting at a spread of 5%, where the held-out values are known to a few percent and a law that
is close but not exact can be named approximate. It gets a look of its own before the marks.
