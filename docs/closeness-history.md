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

## Look 3, the precise regime, 2026-11-30

Salts 21 and 22, the precise regime (40 runs per setting, spread 5%), research-loop 67e2fa6:
[closeness-look-precise.md](closeness-look-precise.md). **The bounds held in 710 of 720
questions (98.6%)**; the lowest cell 90% (the exponential with three groups, 18 of 20, the same
draws in both of its cells). Those two questions were looked at after the look: in each, one
held-out setting's mean lay 3.8 and 4.2 of its own standard errors from its true value. A run
of the generator itself (4,400 settings) gave errors of the size Student's t says (|z| above 3
in 0.41% of settings, against 0.47%), so they were chance, of the kind the 5% allows. **Again
no law was named approximate**: with the true law left out, the self-check's laws are far from
one another, and the closest misses by far more than 10%.

So near-miss truths were added (`--near`), before any run of them: a logarithm whose slope
eases at large x by a chosen amount, asked with the six laws, so that a logarithm fitted at 8
to 32 misses the held-out settings by about 2% (k = 2), 7% (k = 5), 14% (k = 8) and 22%
(k = 10) at the furthest.

## Look 4, near misses, 2026-11-30

Salts 21 and 22, precise regime, research-loop b9d5a03:
[closeness-look-near.md](closeness-look-near.md). **The bounds held in 231 of 240 questions
(96.3%)**, as expected nearer 95% here: the bounds are tight, and a question fails whenever any
held-out setting's interval misses its truth. **54 laws were named approximate, none of them in
truth beyond the tolerance.** Where the logarithm comes within the tolerance (k = 2 and 5) it
was named, found or approximate, in 82% of questions; where it does not (k = 8 and 10), never.

The marks for a registered run were written after this look (`thresholds.toml` [closeness]).

## Registered run, 2026-11-30: PASSED

Salts 23 and 24, the three parts of the looks, research-loop e84c9ed (the marks' commit) run
from a second checkout so that work could go on: [closeness-registered.md](closeness-registered.md).

| Check | Value | Mark | |
| --- | --- | --- | --- |
| coverage_all | 0.9848 | >= 0.95 | pass |
| coverage_groups | 0.9804 | >= 0.94 | pass |
| coverage_near | 0.9833 | >= 0.92 | pass |
| approximate_beyond | 0.0000 | <= 0.05 | pass |
| near_named | 0.7667 | >= 0.7 | pass |

Every law's bound held at every held-out setting in 2600 of 2640 questions: 98.3% in the
normal, thin and many regimes, 98.9% in the precise regime, 98.3% in the near misses. The
lowest cells were the exponential on thin data (37 of 40) and with three groups (18 of 20),
with and without its own law in the library, which are the same draws.

46 laws were named approximate, none of them in truth more than 10% off anywhere: 44 in the
near misses, and two where the true law was in the library and its exact test failed by
chance (a logarithm and a power law, each once in 40), so that the true law itself was named
approximate. Where the logarithm in truth comes within the tolerance (k = 2 and 5), it was named
in 77% of questions, found or approximate; where it does not (k = 8 and 10), never.

