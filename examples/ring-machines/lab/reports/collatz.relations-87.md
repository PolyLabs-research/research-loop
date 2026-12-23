# Which settings of N tell about which others, for steps down to 1?

**Verdict: relations hold**

y(2x) = 1 y(x) +1 held at 21 of 21 settings held out, so it fails at no more than 13% of settings like them (95%); 9 of the 9 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `collatz.relations`, ledger entry 87 `4c1474048cea` |
| Asked | 2026-12-23T22:59:47+00:00 |
| x, y | N; steps down to 1 |
| Experiment | `examples/ring-machines/experiments.py:collatz`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/collatz.relations-87.jsonl` |
| Runs of the experiment | 98 |

## What settles each N asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | measure 69 | 15 | 15, as predicted |
| 139 | nothing in the pool settles it | - | - |
| 141 | nothing in the pool settles it | - | - |
| 142 | measure 71 | 103 | 103, as predicted |
| 148 | settled by 37, already measured | 23 | 23, as predicted |
| 150 | measure 75 | 15 | 15, as predicted |
| 156 | settled by 78, already measured | 36 | 36, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | nothing in the pool settles it | - | - |
| 173 | nothing in the pool settles it | - | - |
| 201 | nothing in the pool settles it | - | - |
| 205 | nothing in the pool settles it | - | - |
| 207 | nothing in the pool settles it | - | - |
| 218 | measure 109 | 114 | 114, as predicted |
| 256 | settled by 128, already measured | 8 | 8, as predicted |
| 260 | measure 65 (or 130) | 29 | 29, as predicted |
| 261 | nothing in the pool settles it | - | - |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | nothing in the pool settles it | - | - |
| 271 | nothing in the pool settles it | - | - |
| 272 | settled by 68, already measured | 16 | 16, as predicted |
| 273 | nothing in the pool settles it | - | - |
| 290 | nothing in the pool settles it | - | - |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 52, 54, 56, 60, 62, 63, 64, 66, 68, 70, 72, 76, 77, 78, 80, 82, 84, 86, 88, 90, 91, 94, 96, 98, 100, 102, 104, 105, 108, 112, 114, 119, 120, 124, 126, 128, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(2x) = 1 y(x) +1` | 22 of 22 | 21 of 21 | 7% | 5e-05 | 13% | holds |
| `y(4x) = 1 y(x) +2` | 10 of 10 | 18 of 18 | 9% | 5e-05 | 15% | holds |
| `y(8x) = 1 y(x) +3` | 4 of 4 | 10 of 10 | 14% | 5e-05 | 26% | holds |
| `y(6x) = 1 y(x) +13` | 3 of 6 (not 24, 42, 48) | 6 of 13 (not 54, 78, 84, 90, 96, 108, 126) | 6% | 0.0001 |  | rejected: too few of its predictions agreed |
| `y(7x) = 1 y(x)` | 2 of 4 (not 28, 35) | 1 of 12 (not 49, 56, 63, 70, 77, 91, 98, 105, 112, 119, 126) | 4% | 0.36 |  | rejected: too few of its predictions agreed |
| `y(3x) = 1 y(x) +12` | 6 of 14 | not tested | | | | |
| `y(5x) = 2.429 y(x)` | 1 of 7 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| N | Runs | steps down to 1 (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 7 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 5 | - | 0 |  |
| 6 | 1 | 8 | - | 0 |  |
| 7 | 1 | 16 | - | 0 |  |
| 8 | 1 | 3 | - | 0 |  |
| 9 | 1 | 19 | - | 0 |  |
| 10 | 1 | 6 | - | 0 |  |
| 11 | 1 | 14 | - | 0 |  |
| 12 | 1 | 9 | - | 0 |  |
| 13 | 1 | 9 | - | 0 |  |
| 14 | 1 | 17 | - | 0 |  |
| 15 | 1 | 17 | - | 0 |  |
| 16 | 1 | 4 | - | 0 |  |
| 17 | 1 | 12 | - | 0 |  |
| 18 | 1 | 20 | - | 0 |  |
| 19 | 1 | 20 | - | 0 |  |
| 20 | 1 | 7 | - | 0 |  |
| 21 | 1 | 7 | - | 0 |  |
| 22 | 1 | 15 | - | 0 |  |
| 23 | 1 | 15 | - | 0 |  |
| 24 | 1 | 10 | - | 0 |  |
| 25 | 1 | 23 | - | 0 |  |
| 26 | 1 | 10 | - | 0 |  |
| 27 | 1 | 111 | - | 0 |  |
| 28 | 1 | 18 | - | 0 |  |
| 29 | 1 | 18 | - | 0 |  |
| 30 | 1 | 18 | - | 0 |  |
| 31 | 1 | 106 | - | 0 |  |
| 32 | 1 | 5 | - | 0 |  |
| 33 | 1 | 26 | - | 0 |  |
| 34 | 1 | 13 | - | 0 |  |
| 35 | 1 | 13 | - | 0 |  |
| 36 | 1 | 21 | - | 0 |  |
| 37 | 1 | 21 | - | 0 |  |
| 38 | 1 | 21 | - | 0 |  |
| 39 | 1 | 34 | - | 0 |  |
| 40 | 1 | 8 | - | 0 |  |
| 41 | 1 | 109 | - | 0 |  |
| 42 | 1 | 8 | - | 0 |  |
| 43 | 1 | 29 | - | 0 |  |
| 44 | 1 | 16 | - | 0 |  |
| 45 | 1 | 16 | - | 0 |  |
| 46 | 1 | 16 | - | 0 |  |
| 47 | 1 | 104 | - | 0 |  |
| 48 | 1 | 11 | - | 0 |  |

## Held out

| N | Runs | steps down to 1 (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 24 | - | 0 |  |
| 50 | 1 | 24 | - | 0 |  |
| 52 | 1 | 11 | - | 0 |  |
| 54 | 1 | 112 | - | 0 |  |
| 56 | 1 | 19 | - | 0 |  |
| 60 | 1 | 19 | - | 0 |  |
| 62 | 1 | 107 | - | 0 |  |
| 63 | 1 | 107 | - | 0 |  |
| 64 | 1 | 6 | - | 0 |  |
| 66 | 1 | 27 | - | 0 |  |
| 68 | 1 | 14 | - | 0 |  |
| 70 | 1 | 14 | - | 0 |  |
| 72 | 1 | 22 | - | 0 |  |
| 76 | 1 | 22 | - | 0 |  |
| 77 | 1 | 22 | - | 0 |  |
| 78 | 1 | 35 | - | 0 |  |
| 80 | 1 | 9 | - | 0 |  |
| 82 | 1 | 110 | - | 0 |  |
| 84 | 1 | 9 | - | 0 |  |
| 86 | 1 | 30 | - | 0 |  |
| 88 | 1 | 17 | - | 0 |  |
| 90 | 1 | 17 | - | 0 |  |
| 91 | 1 | 92 | - | 0 |  |
| 94 | 1 | 105 | - | 0 |  |
| 96 | 1 | 12 | - | 0 |  |
| 98 | 1 | 25 | - | 0 |  |
| 100 | 1 | 25 | - | 0 |  |
| 102 | 1 | 25 | - | 0 |  |
| 104 | 1 | 12 | - | 0 |  |
| 105 | 1 | 38 | - | 0 |  |
| 108 | 1 | 113 | - | 0 |  |
| 112 | 1 | 20 | - | 0 |  |
| 114 | 1 | 33 | - | 0 |  |
| 119 | 1 | 33 | - | 0 |  |
| 120 | 1 | 20 | - | 0 |  |
| 124 | 1 | 108 | - | 0 |  |
| 126 | 1 | 108 | - | 0 |  |
| 128 | 1 | 7 | - | 0 |  |

## Measured for the targets

| N | Runs | steps down to 1 (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 65 | 1 | 27 | - | 0 |  |
| 69 | 1 | 14 | - | 0 |  |
| 71 | 1 | 102 | - | 0 |  |
| 75 | 1 | 14 | - | 0 |  |
| 109 | 1 | 113 | - | 0 |  |

## The targets, measured last

| N | Runs | steps down to 1 (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 138 | 1 | 15 | - | 0 |  |
| 142 | 1 | 103 | - | 0 |  |
| 148 | 1 | 23 | - | 0 |  |
| 150 | 1 | 15 | - | 0 |  |
| 156 | 1 | 36 | - | 0 |  |
| 218 | 1 | 114 | - | 0 |  |
| 256 | 1 | 8 | - | 0 |  |
| 260 | 1 | 29 | - | 0 |  |
| 272 | 1 | 16 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
