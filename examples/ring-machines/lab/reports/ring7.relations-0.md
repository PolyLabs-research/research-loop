# Which settings of cells tell about which others, for cycle length?

**Verdict: relations hold**

y(7x) = 7 y(x) held at 11 of 11 settings held out, so it fails at no more than 24% of settings like them (95%); no target is within reach.

| | |
| --- | --- |
| Question | `ring7.relations`, ledger entry 0 `a0f034f9a204` |
| Asked | 2026-12-23T22:58:04+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:ring7`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/ring7.relations-0.jsonl` |
| Runs of the experiment | 73 |

## What settles each cells asked about

| Target | What settles it | Predicted |
| --- | --- | --- |
| 138 | nothing in the pool settles it | - |
| 139 | nothing in the pool settles it | - |
| 141 | nothing in the pool settles it | - |
| 142 | nothing in the pool settles it | - |
| 148 | nothing in the pool settles it | - |
| 150 | nothing in the pool settles it | - |
| 156 | nothing in the pool settles it | - |
| 157 | nothing in the pool settles it | - |
| 161 | nothing in the pool settles it | - |
| 173 | nothing in the pool settles it | - |
| 201 | nothing in the pool settles it | - |
| 205 | nothing in the pool settles it | - |
| 207 | nothing in the pool settles it | - |
| 218 | nothing in the pool settles it | - |
| 256 | nothing in the pool settles it | - |
| 260 | nothing in the pool settles it | - |
| 261 | nothing in the pool settles it | - |
| 262 | nothing in the pool settles it | - |
| 263 | nothing in the pool settles it | - |
| 267 | nothing in the pool settles it | - |
| 271 | nothing in the pool settles it | - |
| 272 | nothing in the pool settles it | - |
| 273 | nothing in the pool settles it | - |
| 290 | nothing in the pool settles it | - |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 52, 56, 58, 60, 63, 64, 68, 70, 72, 76, 77, 80, 84, 86, 88, 91, 96, 98, 104, 105, 112, 119, 120, 126, 128, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(7x) = 7 y(x)` | 4 of 4 | 11 of 11 | 12% | 5e-05 | 24% | holds |
| `y(2x) = y(x)` | 13 of 21 (not 12, 14, 16, 20, 24, 32, 36, 40) | 5 of 9 (not 52, 60, 76, 84) | 7% | 5e-05 |  | rejected: too few of its predictions agreed |
| `y(8x) = 8 y(x)` | 2 of 4 (not 32, 40) | 1 of 8 (not 56, 64, 72, 80, 88, 112, 120) | 2% | 0.13 |  | rejected: too few of its predictions agreed |
| `y(4x) = 2 y(x)` | 4 of 10 | not tested | | | | |
| `y(5x) = 200 y(x)` | 2 of 6 | not tested | | | | |
| `y(6x) = 8 y(x)` | 2 of 6 | not tested | | | | |
| `y(3x) = 19 y(x)` | 2 of 10 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 6 | - | 0 |  |
| 4 | 1 | 6 | - | 0 |  |
| 5 | 1 | 48 | - | 0 |  |
| 6 | 1 | 6 | - | 0 |  |
| 7 | 1 | 21 | - | 0 |  |
| 8 | 1 | 6 | - | 0 |  |
| 9 | 1 | 114 | - | 0 |  |
| 10 | 1 | 48 | - | 0 |  |
| 11 | 1 | 16800 | - | 0 |  |
| 12 | 1 | 12 | - | 0 |  |
| 13 | 1 | 39200 | - | 0 |  |
| 14 | 1 | 42 | - | 0 |  |
| 15 | 1 | 1200 | - | 0 |  |
| 16 | 1 | 12 | - | 0 |  |
| 17 | 1 | 721000 | - | 0 |  |
| 18 | 1 | 114 | - | 0 |  |
| 19 | 1 | 342 | - | 0 |  |
| 20 | 1 | 96 | - | 0 |  |
| 21 | 1 | 42 | - | 0 |  |
| 22 | 1 | 16800 | - | 0 |  |
| 23 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 24 | 1 | 48 | - | 0 |  |
| 25 | 1 | 48 | - | 0 |  |
| 26 | 1 | 39200 | - | 0 |  |
| 27 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 28 | 1 | 42 | - | 0 |  |
| 29 | 1 | 824000 | - | 0 |  |
| 30 | 1 | 1200 | - | 0 |  |
| 31 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 32 | 1 | 96 | - | 0 |  |
| 33 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 34 | 1 | 721000 | - | 0 |  |
| 35 | 1 | 336 | - | 0 |  |
| 36 | 1 | 684 | - | 0 |  |
| 37 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 38 | 1 | 342 | - | 0 |  |
| 39 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 40 | 1 | 2400 | - | 0 |  |
| 41 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 42 | 1 | 42 | - | 0 |  |
| 43 | 1 | 342 | - | 0 |  |
| 44 | 1 | 16800 | - | 0 |  |
| 45 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 46 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 47 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 48 | 1 | 48 | - | 0 |  |

## Held out

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 147 | - | 0 |  |
| 50 | 1 | 48 | - | 0 |  |
| 52 | 1 | 78400 | - | 0 |  |
| 56 | 1 | 42 | - | 0 |  |
| 58 | 1 | 824000 | - | 0 |  |
| 60 | 1 | 2400 | - | 0 |  |
| 63 | 1 | 798 | - | 0 |  |
| 64 | 1 | 4800 | - | 0 |  |
| 68 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 70 | 1 | 336 | - | 0 |  |
| 72 | 1 | 118000 | - | 0 |  |
| 76 | 1 | 684 | - | 0 |  |
| 77 | 1 | 118000 | - | 0 |  |
| 80 | 1 | 2400 | - | 0 |  |
| 84 | 1 | 84 | - | 0 |  |
| 86 | 1 | 342 | - | 0 |  |
| 88 | 1 | 16800 | - | 0 |  |
| 91 | 1 | 275000 | - | 0 |  |
| 96 | 1 | 96 | - | 0 |  |
| 98 | 1 | 294 | - | 0 |  |
| 104 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 105 | 1 | 8400 | - | 0 |  |
| 112 | 1 | 84 | - | 0 |  |
| 119 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 120 | 1 | 2400 | - | 0 |  |
| 126 | 1 | 798 | - | 0 |  |
| 128 | 0 | - | - | 1 | 1 of 1 runs gave no number |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
