# Which settings of N tell about which others, for digits that repeat?

**Verdict: relations hold**

y(3x) = y(x) held at 25 of 25 settings held out, so it fails at no more than 11% of settings like them (95%); y(5x) = y(x) held at 16 of 16 settings held out, so it fails at no more than 17% of settings like them (95%); 12 of the 12 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `digits15.relations`, ledger entry 66 `c03ffffbcc5d` |
| Asked | 2026-12-23T22:59:47+00:00 |
| x, y | N; digits that repeat |
| Experiment | `examples/ring-machines/experiments.py:digits15`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/digits15.relations-66.jsonl` |
| Runs of the experiment | 117 |

## What settles each N asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | settled by 46, already measured | 22 | 22, as predicted |
| 139 | nothing in the pool settles it | - | - |
| 141 | settled by 47, already measured | 46 | 46, as predicted |
| 142 | nothing in the pool settles it | - | - |
| 148 | nothing in the pool settles it | - | - |
| 150 | settled by 30, already measured | 1 | 1, as predicted |
| 156 | measure 52 | 12 | 12, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | nothing in the pool settles it | - | - |
| 173 | nothing in the pool settles it | - | - |
| 201 | measure 67 | 11 | 11, as predicted |
| 205 | settled by 41, already measured | 40 | 40, as predicted |
| 207 | settled by 69, already measured | 22 | 22, as predicted |
| 218 | nothing in the pool settles it | - | - |
| 256 | nothing in the pool settles it | - | - |
| 260 | measure 52 | 12 | 12, as predicted |
| 261 | settled by 87, already measured | 28 | 28, as predicted |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | measure 89 | 88 | 88, as predicted |
| 271 | nothing in the pool settles it | - | - |
| 272 | nothing in the pool settles it | - | - |
| 273 | settled by 91, already measured | 12 | 12, as predicted |
| 290 | settled by 58, already measured | 28 | 28, as predicted |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 51, 54, 55, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 78, 80, 82, 84, 85, 86, 87, 88, 90, 91, 92, 93, 95, 96, 98, 99, 100, 102, 104, 105, 108, 110, 111, 112, 114, 115, 116, 119, 120, 123, 126, 128, 129, 130, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(3x) = y(x)` | 14 of 14 | 25 of 25 | 15% | 5e-05 | 11% | holds |
| `y(5x) = y(x)` | 7 of 7 | 16 of 16 | 20% | 5e-05 | 17% | holds |
| `y(7x) = y(x)` | 4 of 4 | 10 of 12 (not 49, 98) | 25% | 5e-05 |  | rejected: mostly right, and wrong where nothing had said it would be: a guess, no relation |
| `y(6x) = y(x)` | 5 of 6 (not 36) | 10 of 13 (not 60, 84, 108) | 24% | 5e-05 |  | rejected: too few of its predictions agreed |
| `y(2x) = y(x)` | 17 of 22 (not 12, 20, 28, 36, 44) | 14 of 17 (not 60, 64, 84) | 12% | 5e-05 |  | rejected: mostly right, and wrong where nothing had said it would be: a guess, no relation |
| `y(8x) = 2 y(x)` | 3 of 4 (not 32) | 7 of 10 (not 96, 104, 128) | 34% | 0.0036 |  | rejected: too few of its predictions agreed |
| `y(4x) = 2 y(x)` | 7 of 10 (not 16, 32, 48) | 8 of 16 (not 68, 76, 80, 92, 96, 104, 112, 116) | 28% | 0.0011 |  | rejected: too few of its predictions agreed |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 1 | - | 0 |  |
| 6 | 1 | 1 | - | 0 |  |
| 7 | 1 | 1 | - | 0 |  |
| 8 | 1 | 2 | - | 0 |  |
| 9 | 1 | 1 | - | 0 |  |
| 10 | 1 | 1 | - | 0 |  |
| 11 | 1 | 5 | - | 0 |  |
| 12 | 1 | 2 | - | 0 |  |
| 13 | 1 | 12 | - | 0 |  |
| 14 | 1 | 1 | - | 0 |  |
| 15 | 1 | 1 | - | 0 |  |
| 16 | 1 | 2 | - | 0 |  |
| 17 | 1 | 8 | - | 0 |  |
| 18 | 1 | 1 | - | 0 |  |
| 19 | 1 | 18 | - | 0 |  |
| 20 | 1 | 2 | - | 0 |  |
| 21 | 1 | 1 | - | 0 |  |
| 22 | 1 | 5 | - | 0 |  |
| 23 | 1 | 22 | - | 0 |  |
| 24 | 1 | 2 | - | 0 |  |
| 25 | 1 | 1 | - | 0 |  |
| 26 | 1 | 12 | - | 0 |  |
| 27 | 1 | 1 | - | 0 |  |
| 28 | 1 | 2 | - | 0 |  |
| 29 | 1 | 28 | - | 0 |  |
| 30 | 1 | 1 | - | 0 |  |
| 31 | 1 | 10 | - | 0 |  |
| 32 | 1 | 2 | - | 0 |  |
| 33 | 1 | 5 | - | 0 |  |
| 34 | 1 | 8 | - | 0 |  |
| 35 | 1 | 1 | - | 0 |  |
| 36 | 1 | 2 | - | 0 |  |
| 37 | 1 | 36 | - | 0 |  |
| 38 | 1 | 18 | - | 0 |  |
| 39 | 1 | 12 | - | 0 |  |
| 40 | 1 | 2 | - | 0 |  |
| 41 | 1 | 40 | - | 0 |  |
| 42 | 1 | 1 | - | 0 |  |
| 43 | 1 | 21 | - | 0 |  |
| 44 | 1 | 10 | - | 0 |  |
| 45 | 1 | 1 | - | 0 |  |
| 46 | 1 | 22 | - | 0 |  |
| 47 | 1 | 46 | - | 0 |  |
| 48 | 1 | 2 | - | 0 |  |

## Held out

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 7 | - | 0 |  |
| 50 | 1 | 1 | - | 0 |  |
| 51 | 1 | 8 | - | 0 |  |
| 54 | 1 | 1 | - | 0 |  |
| 55 | 1 | 5 | - | 0 |  |
| 56 | 1 | 2 | - | 0 |  |
| 57 | 1 | 18 | - | 0 |  |
| 58 | 1 | 28 | - | 0 |  |
| 60 | 1 | 2 | - | 0 |  |
| 62 | 1 | 10 | - | 0 |  |
| 63 | 1 | 1 | - | 0 |  |
| 64 | 1 | 4 | - | 0 |  |
| 65 | 1 | 12 | - | 0 |  |
| 66 | 1 | 5 | - | 0 |  |
| 68 | 1 | 8 | - | 0 |  |
| 69 | 1 | 22 | - | 0 |  |
| 70 | 1 | 1 | - | 0 |  |
| 72 | 1 | 2 | - | 0 |  |
| 74 | 1 | 36 | - | 0 |  |
| 75 | 1 | 1 | - | 0 |  |
| 76 | 1 | 18 | - | 0 |  |
| 77 | 1 | 5 | - | 0 |  |
| 78 | 1 | 12 | - | 0 |  |
| 80 | 1 | 2 | - | 0 |  |
| 82 | 1 | 40 | - | 0 |  |
| 84 | 1 | 2 | - | 0 |  |
| 85 | 1 | 8 | - | 0 |  |
| 86 | 1 | 21 | - | 0 |  |
| 87 | 1 | 28 | - | 0 |  |
| 88 | 1 | 10 | - | 0 |  |
| 90 | 1 | 1 | - | 0 |  |
| 91 | 1 | 12 | - | 0 |  |
| 92 | 1 | 22 | - | 0 |  |
| 93 | 1 | 10 | - | 0 |  |
| 95 | 1 | 18 | - | 0 |  |
| 96 | 1 | 2 | - | 0 |  |
| 98 | 1 | 7 | - | 0 |  |
| 99 | 1 | 5 | - | 0 |  |
| 100 | 1 | 2 | - | 0 |  |
| 102 | 1 | 8 | - | 0 |  |
| 104 | 1 | 12 | - | 0 |  |
| 105 | 1 | 1 | - | 0 |  |
| 108 | 1 | 2 | - | 0 |  |
| 110 | 1 | 5 | - | 0 |  |
| 111 | 1 | 36 | - | 0 |  |
| 112 | 1 | 2 | - | 0 |  |
| 114 | 1 | 18 | - | 0 |  |
| 115 | 1 | 22 | - | 0 |  |
| 116 | 1 | 28 | - | 0 |  |
| 119 | 1 | 8 | - | 0 |  |
| 120 | 1 | 2 | - | 0 |  |
| 123 | 1 | 40 | - | 0 |  |
| 126 | 1 | 1 | - | 0 |  |
| 128 | 1 | 8 | - | 0 |  |
| 129 | 1 | 21 | - | 0 |  |
| 130 | 1 | 12 | - | 0 |  |

## Measured for the targets

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 52 | 1 | 12 | - | 0 |  |
| 67 | 1 | 11 | - | 0 |  |
| 89 | 1 | 88 | - | 0 |  |

## The targets, measured last

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 138 | 1 | 22 | - | 0 |  |
| 141 | 1 | 46 | - | 0 |  |
| 150 | 1 | 1 | - | 0 |  |
| 156 | 1 | 12 | - | 0 |  |
| 201 | 1 | 11 | - | 0 |  |
| 205 | 1 | 40 | - | 0 |  |
| 207 | 1 | 22 | - | 0 |  |
| 260 | 1 | 12 | - | 0 |  |
| 261 | 1 | 28 | - | 0 |  |
| 267 | 1 | 88 | - | 0 |  |
| 273 | 1 | 12 | - | 0 |  |
| 290 | 1 | 28 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
