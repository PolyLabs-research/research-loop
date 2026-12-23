# Which settings of N tell about which others, for digits that repeat?

**Verdict: relations hold**

y(2x) = y(x) held at 24 of 24 settings held out, so it fails at no more than 12% of settings like them (95%); y(3x) = y(x) held at 24 of 24 settings held out, so it fails at no more than 12% of settings like them (95%); 15 of the 15 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `digits12.relations`, ledger entry 45 `d9fbc93a2ec6` |
| Asked | 2026-12-23T22:59:47+00:00 |
| x, y | N; digits that repeat |
| Experiment | `examples/ring-machines/experiments.py:digits12`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/digits12.relations-45.jsonl` |
| Runs of the experiment | 123 |

## What settles each N asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | settled by 46, already measured | 11 | 11, as predicted |
| 139 | nothing in the pool settles it | - | - |
| 141 | settled by 47, already measured | 23 | 23, as predicted |
| 142 | measure 71 | 35 | 35, as predicted |
| 148 | settled by 74, already measured | 9 | 9, as predicted |
| 150 | settled by 50, already measured | 20 | 20, as predicted |
| 156 | settled by 52, already measured | 2 | 2, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | nothing in the pool settles it | - | - |
| 173 | nothing in the pool settles it | - | - |
| 201 | measure 67 | 66 | 66, as predicted |
| 205 | nothing in the pool settles it | - | - |
| 207 | settled by 69, already measured | 11 | 11, as predicted |
| 218 | measure 109 | 54 | 54, as predicted |
| 256 | settled by 128, already measured | 1 | 1, as predicted |
| 260 | settled by 130, already measured | 4 | 4, as predicted |
| 261 | settled by 87, already measured | 4 | 4, as predicted |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | measure 89 | 8 | 8, as predicted |
| 271 | nothing in the pool settles it | - | - |
| 272 | settled by 68, already measured | 16 | 16, as predicted |
| 273 | settled by 91, already measured | 6 | 6, as predicted |
| 290 | nothing in the pool settles it | - | - |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 51, 52, 54, 55, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 78, 80, 82, 84, 85, 86, 87, 88, 90, 91, 92, 93, 94, 95, 96, 98, 100, 102, 104, 105, 108, 110, 111, 112, 114, 115, 116, 119, 120, 123, 124, 126, 128, 129, 130, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(2x) = y(x)` | 22 of 22 | 24 of 24 | 13% | 5e-05 | 12% | holds |
| `y(3x) = y(x)` | 14 of 14 | 24 of 24 | 14% | 5e-05 | 12% | holds |
| `y(4x) = y(x)` | 10 of 10 | 20 of 20 | 19% | 5e-05 | 14% | holds |
| `y(6x) = y(x)` | 6 of 6 | 13 of 13 | 27% | 5e-05 | 21% | holds |
| `y(8x) = y(x)` | 4 of 4 | 10 of 10 | 34% | 0.00015 | 26% | holds |
| `y(7x) = 6 y(x)` | 3 of 4 (not 35) | 6 of 12 (not 49, 70, 91, 98, 105, 119) | 31% | 0.038 |  | rejected: too few of its predictions agreed |
| `y(5x) = 4 y(x)` | 5 of 7 (not 25, 35) | 7 of 16 (not 50, 65, 70, 75, 85, 95, 100, 105, 130) | 20% | 0.0028 |  | rejected: too few of its predictions agreed |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 1 | - | 0 |  |
| 5 | 1 | 4 | - | 0 |  |
| 6 | 1 | 1 | - | 0 |  |
| 7 | 1 | 6 | - | 0 |  |
| 8 | 1 | 1 | - | 0 |  |
| 9 | 1 | 1 | - | 0 |  |
| 10 | 1 | 4 | - | 0 |  |
| 11 | 1 | 1 | - | 0 |  |
| 12 | 1 | 1 | - | 0 |  |
| 13 | 1 | 2 | - | 0 |  |
| 14 | 1 | 6 | - | 0 |  |
| 15 | 1 | 4 | - | 0 |  |
| 16 | 1 | 1 | - | 0 |  |
| 17 | 1 | 16 | - | 0 |  |
| 18 | 1 | 1 | - | 0 |  |
| 19 | 1 | 6 | - | 0 |  |
| 20 | 1 | 4 | - | 0 |  |
| 21 | 1 | 6 | - | 0 |  |
| 22 | 1 | 1 | - | 0 |  |
| 23 | 1 | 11 | - | 0 |  |
| 24 | 1 | 1 | - | 0 |  |
| 25 | 1 | 20 | - | 0 |  |
| 26 | 1 | 2 | - | 0 |  |
| 27 | 1 | 1 | - | 0 |  |
| 28 | 1 | 6 | - | 0 |  |
| 29 | 1 | 4 | - | 0 |  |
| 30 | 1 | 4 | - | 0 |  |
| 31 | 1 | 30 | - | 0 |  |
| 32 | 1 | 1 | - | 0 |  |
| 33 | 1 | 1 | - | 0 |  |
| 34 | 1 | 16 | - | 0 |  |
| 35 | 1 | 12 | - | 0 |  |
| 36 | 1 | 1 | - | 0 |  |
| 37 | 1 | 9 | - | 0 |  |
| 38 | 1 | 6 | - | 0 |  |
| 39 | 1 | 2 | - | 0 |  |
| 40 | 1 | 4 | - | 0 |  |
| 41 | 1 | 40 | - | 0 |  |
| 42 | 1 | 6 | - | 0 |  |
| 43 | 1 | 42 | - | 0 |  |
| 44 | 1 | 1 | - | 0 |  |
| 45 | 1 | 4 | - | 0 |  |
| 46 | 1 | 11 | - | 0 |  |
| 47 | 1 | 23 | - | 0 |  |
| 48 | 1 | 1 | - | 0 |  |

## Held out

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 42 | - | 0 |  |
| 50 | 1 | 20 | - | 0 |  |
| 51 | 1 | 16 | - | 0 |  |
| 52 | 1 | 2 | - | 0 |  |
| 54 | 1 | 1 | - | 0 |  |
| 55 | 1 | 4 | - | 0 |  |
| 56 | 1 | 6 | - | 0 |  |
| 57 | 1 | 6 | - | 0 |  |
| 58 | 1 | 4 | - | 0 |  |
| 60 | 1 | 4 | - | 0 |  |
| 62 | 1 | 30 | - | 0 |  |
| 63 | 1 | 6 | - | 0 |  |
| 64 | 1 | 1 | - | 0 |  |
| 65 | 1 | 4 | - | 0 |  |
| 66 | 1 | 1 | - | 0 |  |
| 68 | 1 | 16 | - | 0 |  |
| 69 | 1 | 11 | - | 0 |  |
| 70 | 1 | 12 | - | 0 |  |
| 72 | 1 | 1 | - | 0 |  |
| 74 | 1 | 9 | - | 0 |  |
| 75 | 1 | 20 | - | 0 |  |
| 76 | 1 | 6 | - | 0 |  |
| 77 | 1 | 6 | - | 0 |  |
| 78 | 1 | 2 | - | 0 |  |
| 80 | 1 | 4 | - | 0 |  |
| 82 | 1 | 40 | - | 0 |  |
| 84 | 1 | 6 | - | 0 |  |
| 85 | 1 | 16 | - | 0 |  |
| 86 | 1 | 42 | - | 0 |  |
| 87 | 1 | 4 | - | 0 |  |
| 88 | 1 | 1 | - | 0 |  |
| 90 | 1 | 4 | - | 0 |  |
| 91 | 1 | 6 | - | 0 |  |
| 92 | 1 | 11 | - | 0 |  |
| 93 | 1 | 30 | - | 0 |  |
| 94 | 1 | 23 | - | 0 |  |
| 95 | 1 | 12 | - | 0 |  |
| 96 | 1 | 1 | - | 0 |  |
| 98 | 1 | 42 | - | 0 |  |
| 100 | 1 | 20 | - | 0 |  |
| 102 | 1 | 16 | - | 0 |  |
| 104 | 1 | 2 | - | 0 |  |
| 105 | 1 | 12 | - | 0 |  |
| 108 | 1 | 1 | - | 0 |  |
| 110 | 1 | 4 | - | 0 |  |
| 111 | 1 | 9 | - | 0 |  |
| 112 | 1 | 6 | - | 0 |  |
| 114 | 1 | 6 | - | 0 |  |
| 115 | 1 | 44 | - | 0 |  |
| 116 | 1 | 4 | - | 0 |  |
| 119 | 1 | 48 | - | 0 |  |
| 120 | 1 | 4 | - | 0 |  |
| 123 | 1 | 40 | - | 0 |  |
| 124 | 1 | 30 | - | 0 |  |
| 126 | 1 | 6 | - | 0 |  |
| 128 | 1 | 1 | - | 0 |  |
| 129 | 1 | 42 | - | 0 |  |
| 130 | 1 | 4 | - | 0 |  |

## Measured for the targets

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 67 | 1 | 66 | - | 0 |  |
| 71 | 1 | 35 | - | 0 |  |
| 89 | 1 | 8 | - | 0 |  |
| 109 | 1 | 54 | - | 0 |  |

## The targets, measured last

| N | Runs | digits that repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 138 | 1 | 11 | - | 0 |  |
| 141 | 1 | 23 | - | 0 |  |
| 142 | 1 | 35 | - | 0 |  |
| 148 | 1 | 9 | - | 0 |  |
| 150 | 1 | 20 | - | 0 |  |
| 156 | 1 | 2 | - | 0 |  |
| 201 | 1 | 66 | - | 0 |  |
| 207 | 1 | 11 | - | 0 |  |
| 218 | 1 | 54 | - | 0 |  |
| 256 | 1 | 1 | - | 0 |  |
| 260 | 1 | 4 | - | 0 |  |
| 261 | 1 | 4 | - | 0 |  |
| 267 | 1 | 8 | - | 0 |  |
| 272 | 1 | 16 | - | 0 |  |
| 273 | 1 | 6 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
