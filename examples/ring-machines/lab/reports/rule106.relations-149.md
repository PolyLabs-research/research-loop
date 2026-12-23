# Which settings of cells tell about which others, for cycle length?

**Verdict: relations hold**

y(2x) = 2 y(x) held at 21 of 21 settings held out, so it fails at no more than 13% of settings like them (95%); y(3x) = 3 y(x) held at 22 of 22 settings held out, so it fails at no more than 13% of settings like them (95%); y(5x) = 5 y(x) held at 16 of 16 settings held out, so it fails at no more than 17% of settings like them (95%); y(7x) = 7 y(x) held at 12 of 12 settings held out, so it fails at no more than 22% of settings like them (95%); 18 of the 18 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `rule106.relations`, ledger entry 149 `39923a2a7b19` |
| Asked | 2026-12-23T23:00:34+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:rule106`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/rule106.relations-149.jsonl` |
| Runs of the experiment | 119 |

## What settles each cells asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | settled by 46, already measured | 138 | 138, as predicted |
| 139 | nothing in the pool settles it | - | - |
| 141 | settled by 47, already measured | 141 | 141, as predicted |
| 142 | measure 71 | 142 | 142, as predicted |
| 148 | settled by 74, already measured | 148 | 148, as predicted |
| 150 | settled by 30, already measured | 150 | 150, as predicted |
| 156 | settled by 52, already measured | 156 | 156, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | settled by 23, already measured | 161 | 161, as predicted |
| 173 | nothing in the pool settles it | - | - |
| 201 | measure 67 | 201 | 201, as predicted |
| 205 | settled by 41, already measured | 205 | 205, as predicted |
| 207 | settled by 69, already measured | 207 | 207, as predicted |
| 218 | measure 109 | 218 | 218, as predicted |
| 256 | settled by 128, already measured | 256 | 256, as predicted |
| 260 | settled by 52, already measured | 260 | 260, as predicted |
| 261 | settled by 87, already measured | 261 | 261, as predicted |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | measure 89 | 267 | 267, as predicted |
| 271 | nothing in the pool settles it | - | - |
| 272 | settled by 68, already measured | 272 | 272, as predicted |
| 273 | settled by 39, already measured | 273 | 273, as predicted |
| 290 | settled by 58, already measured | 290 | 290, as predicted |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 51, 52, 54, 55, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 78, 80, 81, 84, 85, 87, 88, 90, 91, 92, 93, 95, 96, 98, 100, 102, 104, 105, 108, 110, 112, 114, 115, 119, 120, 125, 126, 128, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(2x) = 2 y(x)` | 22 of 22 | 21 of 21 | 5% | 5e-05 | 13% | holds |
| `y(3x) = 3 y(x)` | 14 of 14 | 22 of 22 | 5% | 5e-05 | 13% | holds |
| `y(4x) = 4 y(x)` | 10 of 10 | 18 of 18 | 6% | 5e-05 | 15% | holds |
| `y(5x) = 5 y(x)` | 7 of 7 | 16 of 16 | 6% | 5e-05 | 17% | holds |
| `y(6x) = 6 y(x)` | 6 of 6 | 13 of 13 | 8% | 5e-05 | 21% | holds |
| `y(7x) = 7 y(x)` | 4 of 4 | 12 of 12 | 8% | 5e-05 | 22% | holds |
| `y(8x) = 8 y(x)` | 4 of 4 | 10 of 10 | 10% | 5e-05 | 26% | holds |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 3 | - | 0 |  |
| 4 | 1 | 4 | - | 0 |  |
| 5 | 1 | 5 | - | 0 |  |
| 6 | 1 | 6 | - | 0 |  |
| 7 | 1 | 7 | - | 0 |  |
| 8 | 1 | 8 | - | 0 |  |
| 9 | 1 | 9 | - | 0 |  |
| 10 | 1 | 10 | - | 0 |  |
| 11 | 1 | 11 | - | 0 |  |
| 12 | 1 | 12 | - | 0 |  |
| 13 | 1 | 13 | - | 0 |  |
| 14 | 1 | 14 | - | 0 |  |
| 15 | 1 | 15 | - | 0 |  |
| 16 | 1 | 16 | - | 0 |  |
| 17 | 1 | 17 | - | 0 |  |
| 18 | 1 | 18 | - | 0 |  |
| 19 | 1 | 19 | - | 0 |  |
| 20 | 1 | 20 | - | 0 |  |
| 21 | 1 | 21 | - | 0 |  |
| 22 | 1 | 22 | - | 0 |  |
| 23 | 1 | 23 | - | 0 |  |
| 24 | 1 | 24 | - | 0 |  |
| 25 | 1 | 25 | - | 0 |  |
| 26 | 1 | 26 | - | 0 |  |
| 27 | 1 | 27 | - | 0 |  |
| 28 | 1 | 28 | - | 0 |  |
| 29 | 1 | 29 | - | 0 |  |
| 30 | 1 | 30 | - | 0 |  |
| 31 | 1 | 31 | - | 0 |  |
| 32 | 1 | 32 | - | 0 |  |
| 33 | 1 | 33 | - | 0 |  |
| 34 | 1 | 34 | - | 0 |  |
| 35 | 1 | 35 | - | 0 |  |
| 36 | 1 | 36 | - | 0 |  |
| 37 | 1 | 37 | - | 0 |  |
| 38 | 1 | 38 | - | 0 |  |
| 39 | 1 | 39 | - | 0 |  |
| 40 | 1 | 40 | - | 0 |  |
| 41 | 1 | 41 | - | 0 |  |
| 42 | 1 | 42 | - | 0 |  |
| 43 | 1 | 43 | - | 0 |  |
| 44 | 1 | 44 | - | 0 |  |
| 45 | 1 | 45 | - | 0 |  |
| 46 | 1 | 46 | - | 0 |  |
| 47 | 1 | 47 | - | 0 |  |
| 48 | 1 | 48 | - | 0 |  |

## Held out

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 49 | - | 0 |  |
| 50 | 1 | 50 | - | 0 |  |
| 51 | 1 | 51 | - | 0 |  |
| 52 | 1 | 52 | - | 0 |  |
| 54 | 1 | 54 | - | 0 |  |
| 55 | 1 | 55 | - | 0 |  |
| 56 | 1 | 56 | - | 0 |  |
| 57 | 1 | 57 | - | 0 |  |
| 58 | 1 | 58 | - | 0 |  |
| 60 | 1 | 60 | - | 0 |  |
| 62 | 1 | 62 | - | 0 |  |
| 63 | 1 | 63 | - | 0 |  |
| 64 | 1 | 64 | - | 0 |  |
| 65 | 1 | 65 | - | 0 |  |
| 66 | 1 | 66 | - | 0 |  |
| 68 | 1 | 68 | - | 0 |  |
| 69 | 1 | 69 | - | 0 |  |
| 70 | 1 | 70 | - | 0 |  |
| 72 | 1 | 72 | - | 0 |  |
| 74 | 1 | 74 | - | 0 |  |
| 75 | 1 | 75 | - | 0 |  |
| 76 | 1 | 76 | - | 0 |  |
| 77 | 1 | 77 | - | 0 |  |
| 78 | 1 | 78 | - | 0 |  |
| 80 | 1 | 80 | - | 0 |  |
| 81 | 1 | 81 | - | 0 |  |
| 84 | 1 | 84 | - | 0 |  |
| 85 | 1 | 85 | - | 0 |  |
| 87 | 1 | 87 | - | 0 |  |
| 88 | 1 | 88 | - | 0 |  |
| 90 | 1 | 90 | - | 0 |  |
| 91 | 1 | 91 | - | 0 |  |
| 92 | 1 | 92 | - | 0 |  |
| 93 | 1 | 93 | - | 0 |  |
| 95 | 1 | 95 | - | 0 |  |
| 96 | 1 | 96 | - | 0 |  |
| 98 | 1 | 98 | - | 0 |  |
| 100 | 1 | 100 | - | 0 |  |
| 102 | 1 | 102 | - | 0 |  |
| 104 | 1 | 104 | - | 0 |  |
| 105 | 1 | 105 | - | 0 |  |
| 108 | 1 | 108 | - | 0 |  |
| 110 | 1 | 110 | - | 0 |  |
| 112 | 1 | 112 | - | 0 |  |
| 114 | 1 | 114 | - | 0 |  |
| 115 | 1 | 115 | - | 0 |  |
| 119 | 1 | 119 | - | 0 |  |
| 120 | 1 | 120 | - | 0 |  |
| 125 | 1 | 125 | - | 0 |  |
| 126 | 1 | 126 | - | 0 |  |
| 128 | 1 | 128 | - | 0 |  |

## Measured for the targets

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 67 | 1 | 67 | - | 0 |  |
| 71 | 1 | 71 | - | 0 |  |
| 89 | 1 | 89 | - | 0 |  |
| 109 | 1 | 109 | - | 0 |  |

## The targets, measured last

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 138 | 1 | 138 | - | 0 |  |
| 141 | 1 | 141 | - | 0 |  |
| 142 | 1 | 142 | - | 0 |  |
| 148 | 1 | 148 | - | 0 |  |
| 150 | 1 | 150 | - | 0 |  |
| 156 | 1 | 156 | - | 0 |  |
| 161 | 1 | 161 | - | 0 |  |
| 201 | 1 | 201 | - | 0 |  |
| 205 | 1 | 205 | - | 0 |  |
| 207 | 1 | 207 | - | 0 |  |
| 218 | 1 | 218 | - | 0 |  |
| 256 | 1 | 256 | - | 0 |  |
| 260 | 1 | 260 | - | 0 |  |
| 261 | 1 | 261 | - | 0 |  |
| 267 | 1 | 267 | - | 0 |  |
| 272 | 1 | 272 | - | 0 |  |
| 273 | 1 | 273 | - | 0 |  |
| 290 | 1 | 290 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
