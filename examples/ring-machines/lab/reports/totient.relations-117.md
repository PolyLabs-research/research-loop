# Which settings of N tell about which others, for numbers with no factor in common?

**Verdict: none holds**

y(7x) = 6 y(x): 10 of 12 held-out predictions agreed (mostly right, and wrong where nothing had said it would be: a guess, no relation); y(5x) = 4 y(x): 13 of 16 held-out predictions agreed (mostly right, and wrong where nothing had said it would be: a guess, no relation); y(3x) = 2 y(x): 14 of 18 held-out predictions agreed (too few of its predictions agreed); y(2x) = y(x): 11 of 17 held-out predictions agreed (too few of its predictions agreed); y(4x) = 4 y(x): 8 of 18 held-out predictions agreed (too few of its predictions agreed); y(8x) = 8 y(x): 5 of 10 held-out predictions agreed (too few of its predictions agreed).

| | |
| --- | --- |
| Question | `totient.relations`, ledger entry 117 `a7328413dfe1` |
| Asked | 2026-12-23T22:59:48+00:00 |
| x, y | N; numbers with no factor in common |
| Experiment | `examples/ring-machines/experiments.py:totient`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/totient.relations-117.jsonl` |
| Runs of the experiment | 100 |

## What settles each N asked about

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

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 52, 54, 55, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 80, 82, 84, 85, 86, 87, 88, 90, 91, 92, 93, 94, 95, 96, 98, 100, 104, 105, 108, 110, 111, 112, 115, 116, 119, 120, 123, 124, 126, 128, 129, 130, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(7x) = 6 y(x)` | 4 of 4 | 10 of 12 (not 49, 98) | 17% | 5e-05 |  | rejected: mostly right, and wrong where nothing had said it would be: a guess, no relation |
| `y(5x) = 4 y(x)` | 6 of 7 (not 25) | 13 of 16 (not 50, 75, 100) | 14% | 5e-05 |  | rejected: mostly right, and wrong where nothing had said it would be: a guess, no relation |
| `y(3x) = 2 y(x)` | 9 of 14 (not 9, 18, 27, 36, 45) | 14 of 18 (not 63, 72, 90, 126) | 9% | 5e-05 |  | rejected: too few of its predictions agreed |
| `y(2x) = y(x)` | 11 of 22 (not 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48) | 11 of 17 (not 52, 60, 68, 76, 84, 92) | 8% | 5e-05 |  | rejected: too few of its predictions agreed |
| `y(4x) = 4 y(x)` | 5 of 10 (not 12, 20, 28, 36, 44) | 8 of 18 (not 52, 60, 68, 76, 84, 92, 100, 108, 116, 124) | 10% | 0.0001 |  | rejected: too few of its predictions agreed |
| `y(8x) = 8 y(x)` | 2 of 4 (not 24, 40) | 5 of 10 (not 56, 72, 88, 104, 120) | 20% | 0.018 |  | rejected: too few of its predictions agreed |
| `y(6x) = 4 y(x)` | 2 of 6 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| N | Runs | numbers with no factor in common (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 2 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 4 | - | 0 |  |
| 6 | 1 | 2 | - | 0 |  |
| 7 | 1 | 6 | - | 0 |  |
| 8 | 1 | 4 | - | 0 |  |
| 9 | 1 | 6 | - | 0 |  |
| 10 | 1 | 4 | - | 0 |  |
| 11 | 1 | 10 | - | 0 |  |
| 12 | 1 | 4 | - | 0 |  |
| 13 | 1 | 12 | - | 0 |  |
| 14 | 1 | 6 | - | 0 |  |
| 15 | 1 | 8 | - | 0 |  |
| 16 | 1 | 8 | - | 0 |  |
| 17 | 1 | 16 | - | 0 |  |
| 18 | 1 | 6 | - | 0 |  |
| 19 | 1 | 18 | - | 0 |  |
| 20 | 1 | 8 | - | 0 |  |
| 21 | 1 | 12 | - | 0 |  |
| 22 | 1 | 10 | - | 0 |  |
| 23 | 1 | 22 | - | 0 |  |
| 24 | 1 | 8 | - | 0 |  |
| 25 | 1 | 20 | - | 0 |  |
| 26 | 1 | 12 | - | 0 |  |
| 27 | 1 | 18 | - | 0 |  |
| 28 | 1 | 12 | - | 0 |  |
| 29 | 1 | 28 | - | 0 |  |
| 30 | 1 | 8 | - | 0 |  |
| 31 | 1 | 30 | - | 0 |  |
| 32 | 1 | 16 | - | 0 |  |
| 33 | 1 | 20 | - | 0 |  |
| 34 | 1 | 16 | - | 0 |  |
| 35 | 1 | 24 | - | 0 |  |
| 36 | 1 | 12 | - | 0 |  |
| 37 | 1 | 36 | - | 0 |  |
| 38 | 1 | 18 | - | 0 |  |
| 39 | 1 | 24 | - | 0 |  |
| 40 | 1 | 16 | - | 0 |  |
| 41 | 1 | 40 | - | 0 |  |
| 42 | 1 | 12 | - | 0 |  |
| 43 | 1 | 42 | - | 0 |  |
| 44 | 1 | 20 | - | 0 |  |
| 45 | 1 | 24 | - | 0 |  |
| 46 | 1 | 22 | - | 0 |  |
| 47 | 1 | 46 | - | 0 |  |
| 48 | 1 | 16 | - | 0 |  |

## Held out

| N | Runs | numbers with no factor in common (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 42 | - | 0 |  |
| 50 | 1 | 20 | - | 0 |  |
| 52 | 1 | 24 | - | 0 |  |
| 54 | 1 | 18 | - | 0 |  |
| 55 | 1 | 40 | - | 0 |  |
| 56 | 1 | 24 | - | 0 |  |
| 57 | 1 | 36 | - | 0 |  |
| 58 | 1 | 28 | - | 0 |  |
| 60 | 1 | 16 | - | 0 |  |
| 62 | 1 | 30 | - | 0 |  |
| 63 | 1 | 36 | - | 0 |  |
| 64 | 1 | 32 | - | 0 |  |
| 65 | 1 | 48 | - | 0 |  |
| 66 | 1 | 20 | - | 0 |  |
| 68 | 1 | 32 | - | 0 |  |
| 69 | 1 | 44 | - | 0 |  |
| 70 | 1 | 24 | - | 0 |  |
| 72 | 1 | 24 | - | 0 |  |
| 74 | 1 | 36 | - | 0 |  |
| 75 | 1 | 40 | - | 0 |  |
| 76 | 1 | 36 | - | 0 |  |
| 77 | 1 | 60 | - | 0 |  |
| 80 | 1 | 32 | - | 0 |  |
| 82 | 1 | 40 | - | 0 |  |
| 84 | 1 | 24 | - | 0 |  |
| 85 | 1 | 64 | - | 0 |  |
| 86 | 1 | 42 | - | 0 |  |
| 87 | 1 | 56 | - | 0 |  |
| 88 | 1 | 40 | - | 0 |  |
| 90 | 1 | 24 | - | 0 |  |
| 91 | 1 | 72 | - | 0 |  |
| 92 | 1 | 44 | - | 0 |  |
| 93 | 1 | 60 | - | 0 |  |
| 94 | 1 | 46 | - | 0 |  |
| 95 | 1 | 72 | - | 0 |  |
| 96 | 1 | 32 | - | 0 |  |
| 98 | 1 | 42 | - | 0 |  |
| 100 | 1 | 40 | - | 0 |  |
| 104 | 1 | 48 | - | 0 |  |
| 105 | 1 | 48 | - | 0 |  |
| 108 | 1 | 36 | - | 0 |  |
| 110 | 1 | 40 | - | 0 |  |
| 111 | 1 | 72 | - | 0 |  |
| 112 | 1 | 48 | - | 0 |  |
| 115 | 1 | 88 | - | 0 |  |
| 116 | 1 | 56 | - | 0 |  |
| 119 | 1 | 96 | - | 0 |  |
| 120 | 1 | 32 | - | 0 |  |
| 123 | 1 | 80 | - | 0 |  |
| 124 | 1 | 60 | - | 0 |  |
| 126 | 1 | 36 | - | 0 |  |
| 128 | 1 | 64 | - | 0 |  |
| 129 | 1 | 84 | - | 0 |  |
| 130 | 1 | 48 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
