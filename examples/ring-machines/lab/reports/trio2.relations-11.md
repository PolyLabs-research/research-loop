# Which settings of cells tell about which others, for cycle length?

**Verdict: relations hold**

y(2x) = 2 y(x) held at 17 of 17 settings held out, so it fails at no more than 16% of settings like them (95%); it is known to fail in the classes of 6; 6 of the 6 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `trio2.relations`, ledger entry 11 `b6714874dbe6` |
| Asked | 2026-12-23T22:58:46+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:trio2`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/trio2.relations-11.jsonl` |
| Runs of the experiment | 83 |

## What settles each cells asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | measure 69; it gave no number | - | - |
| 139 | nothing in the pool settles it | - | - |
| 141 | nothing in the pool settles it | - | - |
| 142 | measure 71; it gave no number | - | - |
| 148 | settled by 74, already measured | 116508 | 116508, as predicted |
| 150 | measure 75 | 2097150 | gave no number |
| 156 | settled by 39, already measured | 16380 | 16380, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | nothing in the pool settles it | - | - |
| 173 | nothing in the pool settles it | - | - |
| 201 | nothing in the pool settles it | - | - |
| 205 | nothing in the pool settles it | - | - |
| 207 | nothing in the pool settles it | - | - |
| 218 | measure 109 | 524286 | 524286, as predicted |
| 256 | settled by 128, already measured | 128 | 128, as predicted |
| 260 | measure 65 (or 130) | 252 | 252, as predicted |
| 261 | nothing in the pool settles it | - | - |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | nothing in the pool settles it | - | - |
| 271 | nothing in the pool settles it | - | - |
| 272 | settled by 34, already measured | 240 | 240, as predicted |
| 273 | nothing in the pool settles it | - | - |
| 290 | nothing in the pool settles it | - | - |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 50, 52, 54, 56, 58, 60, 62, 64, 70, 72, 74, 76, 80, 84, 86, 88, 92, 96, 100, 104, 112, 116, 120, 124, 128, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(2x) = 2 y(x)` | 21 of 22 (not 6) | 17 of 17 | 9% | 5e-05 | 16% | holds |
| `y(4x) = 4 y(x)` | 9 of 10 (not 12) | 18 of 18 | 6% | 5e-05 | 15% | holds |
| `y(8x) = 8 y(x)` | 3 of 4 (not 24) | 10 of 10 | 12% | 5e-05 | 26% | holds |
| `y(6x) = 2 y(x)` | 2 of 6 | not tested | | | | |
| `y(3x) = y(x)` | 4 of 14 | not tested | | | | |
| `y(5x) = 585 y(x)` | 2 of 7 | not tested | | | | |
| `y(7x) = 63 y(x)` | 1 of 4 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 3 | - | 0 |  |
| 6 | 1 | 1 | - | 0 |  |
| 7 | 1 | 7 | - | 0 |  |
| 8 | 1 | 4 | - | 0 |  |
| 9 | 1 | 7 | - | 0 |  |
| 10 | 1 | 6 | - | 0 |  |
| 11 | 1 | 31 | - | 0 |  |
| 12 | 1 | 2 | - | 0 |  |
| 13 | 1 | 21 | - | 0 |  |
| 14 | 1 | 14 | - | 0 |  |
| 15 | 1 | 15 | - | 0 |  |
| 16 | 1 | 8 | - | 0 |  |
| 17 | 1 | 15 | - | 0 |  |
| 18 | 1 | 14 | - | 0 |  |
| 19 | 1 | 511 | - | 0 |  |
| 20 | 1 | 12 | - | 0 |  |
| 21 | 1 | 63 | - | 0 |  |
| 22 | 1 | 62 | - | 0 |  |
| 23 | 1 | 2050 | - | 0 |  |
| 24 | 1 | 4 | - | 0 |  |
| 25 | 1 | 1020 | - | 0 |  |
| 26 | 1 | 42 | - | 0 |  |
| 27 | 1 | 511 | - | 0 |  |
| 28 | 1 | 28 | - | 0 |  |
| 29 | 1 | 16400 | - | 0 |  |
| 30 | 1 | 30 | - | 0 |  |
| 31 | 1 | 31 | - | 0 |  |
| 32 | 1 | 16 | - | 0 |  |
| 33 | 1 | 31 | - | 0 |  |
| 34 | 1 | 30 | - | 0 |  |
| 35 | 1 | 4100 | - | 0 |  |
| 36 | 1 | 28 | - | 0 |  |
| 37 | 1 | 29100 | - | 0 |  |
| 38 | 1 | 1020 | - | 0 |  |
| 39 | 1 | 4100 | - | 0 |  |
| 40 | 1 | 24 | - | 0 |  |
| 41 | 1 | 1020 | - | 0 |  |
| 42 | 1 | 126 | - | 0 |  |
| 43 | 1 | 127 | - | 0 |  |
| 44 | 1 | 124 | - | 0 |  |
| 45 | 1 | 4100 | - | 0 |  |
| 46 | 1 | 4090 | - | 0 |  |
| 47 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 48 | 1 | 8 | - | 0 |  |

## Held out

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 50 | 1 | 2050 | - | 0 |  |
| 52 | 1 | 84 | - | 0 |  |
| 54 | 1 | 1020 | - | 0 |  |
| 56 | 1 | 56 | - | 0 |  |
| 58 | 1 | 32800 | - | 0 |  |
| 60 | 1 | 60 | - | 0 |  |
| 62 | 1 | 62 | - | 0 |  |
| 64 | 1 | 32 | - | 0 |  |
| 70 | 1 | 8190 | - | 0 |  |
| 72 | 1 | 56 | - | 0 |  |
| 74 | 1 | 58300 | - | 0 |  |
| 76 | 1 | 2040 | - | 0 |  |
| 80 | 1 | 48 | - | 0 |  |
| 84 | 1 | 252 | - | 0 |  |
| 86 | 1 | 254 | - | 0 |  |
| 88 | 1 | 248 | - | 0 |  |
| 92 | 1 | 8190 | - | 0 |  |
| 96 | 1 | 16 | - | 0 |  |
| 100 | 1 | 4090 | - | 0 |  |
| 104 | 1 | 168 | - | 0 |  |
| 112 | 1 | 112 | - | 0 |  |
| 116 | 1 | 65500 | - | 0 |  |
| 120 | 1 | 120 | - | 0 |  |
| 124 | 1 | 124 | - | 0 |  |
| 128 | 1 | 64 | - | 0 |  |

## Measured for the targets

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 65 | 1 | 63 | - | 0 |  |
| 69 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 71 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 75 | 1 | 1.05e+06 | - | 0 |  |
| 109 | 1 | 262000 | - | 0 |  |

## The targets, measured last

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 148 | 1 | 117000 | - | 0 |  |
| 150 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 156 | 1 | 16400 | - | 0 |  |
| 218 | 1 | 524000 | - | 0 |  |
| 256 | 1 | 128 | - | 0 |  |
| 260 | 1 | 252 | - | 0 |  |
| 272 | 1 | 240 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
