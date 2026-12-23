# Which settings of cells tell about which others, for cycle length?

**Verdict: relations hold**

y(3x) = 3 y(x) held at 21 of 21 settings held out, so it fails at no more than 13% of settings like them (95%); it is known to fail in the classes of 9, 27; 6 of the 6 targets predicted and measured came out as predicted.

| | |
| --- | --- |
| Question | `trio3.relations`, ledger entry 28 `793484605c44` |
| Asked | 2026-12-23T22:58:51+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:trio3`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/trio3.relations-28.jsonl` |
| Runs of the experiment | 86 |

## What settles each cells asked about

| Target | What settles it | Predicted | Measured |
| --- | --- | --- | --- |
| 138 | settled by 46, already measured | 531438 | 531438, as predicted |
| 139 | nothing in the pool settles it | - | - |
| 141 | nothing in the pool settles it | - | - |
| 142 | nothing in the pool settles it | - | - |
| 148 | nothing in the pool settles it | - | - |
| 150 | measure 50 | 177144 | 177144, as predicted |
| 156 | measure 52 | 1092 | 1092, as predicted |
| 157 | nothing in the pool settles it | - | - |
| 161 | nothing in the pool settles it | - | - |
| 173 | nothing in the pool settles it | - | - |
| 201 | measure 67 | 531438 | 531438, as predicted |
| 205 | nothing in the pool settles it | - | - |
| 207 | settled by 69, already measured | 797157 | 797157, as predicted |
| 218 | nothing in the pool settles it | - | - |
| 256 | nothing in the pool settles it | - | - |
| 260 | nothing in the pool settles it | - | - |
| 261 | measure 87; it gave no number | - | - |
| 262 | nothing in the pool settles it | - | - |
| 263 | nothing in the pool settles it | - | - |
| 267 | measure 89; it gave no number | - | - |
| 271 | nothing in the pool settles it | - | - |
| 272 | nothing in the pool settles it | - | - |
| 273 | settled by 91, already measured | 1092 | 1092, as predicted |
| 290 | nothing in the pool settles it | - | - |

A setting settles a target when the relations lead from one to the other. Every other setting, however near, says nothing about it by these relations.

## The multipliers

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 51, 54, 56, 57, 60, 63, 66, 69, 70, 72, 75, 77, 78, 84, 90, 91, 96, 98, 99, 102, 105, 112, 114, 117, 119, 120, 123, 126, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(3x) = 3 y(x)` | 12 of 14 (not 9, 27) | 21 of 21 | 8% | 5e-05 | 13% | holds |
| `y(6x) = 3 y(x)` | 3 of 6 (not 18, 24, 48) | 6 of 12 (not 54, 60, 66, 72, 78, 96) | 7% | 0.0001 |  | rejected: too few of its predictions agreed |
| `y(7x) = 13 y(x)` | 2 of 4 (not 21, 35) | 2 of 8 (not 56, 63, 70, 91, 105, 112) | 5% | 0.035 |  | rejected: too few of its predictions agreed |
| `y(2x) = y(x)` | 10 of 22 | not tested | | | | |
| `y(8x) = 24 y(x)` | 1 of 4 | not tested | | | | |
| `y(4x) = 5 y(x)` | 2 of 10 | not tested | | | | |
| `y(5x) = 24 y(x)` | 1 of 7 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 8 | - | 0 |  |
| 6 | 1 | 6 | - | 0 |  |
| 7 | 1 | 26 | - | 0 |  |
| 8 | 1 | 8 | - | 0 |  |
| 9 | 1 | 1 | - | 0 |  |
| 10 | 1 | 8 | - | 0 |  |
| 11 | 1 | 121 | - | 0 |  |
| 12 | 1 | 6 | - | 0 |  |
| 13 | 1 | 13 | - | 0 |  |
| 14 | 1 | 26 | - | 0 |  |
| 15 | 1 | 24 | - | 0 |  |
| 16 | 1 | 80 | - | 0 |  |
| 17 | 1 | 6560 | - | 0 |  |
| 18 | 1 | 18 | - | 0 |  |
| 19 | 1 | 19700 | - | 0 |  |
| 20 | 1 | 40 | - | 0 |  |
| 21 | 1 | 78 | - | 0 |  |
| 22 | 1 | 242 | - | 0 |  |
| 23 | 1 | 88600 | - | 0 |  |
| 24 | 1 | 24 | - | 0 |  |
| 25 | 1 | 59000 | - | 0 |  |
| 26 | 1 | 26 | - | 0 |  |
| 27 | 1 | 1 | - | 0 |  |
| 28 | 1 | 26 | - | 0 |  |
| 29 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 30 | 1 | 24 | - | 0 |  |
| 31 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 32 | 1 | 6560 | - | 0 |  |
| 33 | 1 | 363 | - | 0 |  |
| 34 | 1 | 6560 | - | 0 |  |
| 35 | 1 | 266000 | - | 0 |  |
| 36 | 1 | 18 | - | 0 |  |
| 37 | 1 | 19700 | - | 0 |  |
| 38 | 1 | 19700 | - | 0 |  |
| 39 | 1 | 39 | - | 0 |  |
| 40 | 1 | 40 | - | 0 |  |
| 41 | 1 | 80 | - | 0 |  |
| 42 | 1 | 78 | - | 0 |  |
| 43 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 44 | 1 | 14800 | - | 0 |  |
| 45 | 1 | 72 | - | 0 |  |
| 46 | 1 | 177000 | - | 0 |  |
| 47 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 48 | 1 | 240 | - | 0 |  |

## Held out

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 51 | 1 | 19700 | - | 0 |  |
| 54 | 1 | 54 | - | 0 |  |
| 56 | 1 | 728 | - | 0 |  |
| 57 | 1 | 59000 | - | 0 |  |
| 60 | 1 | 120 | - | 0 |  |
| 63 | 1 | 234 | - | 0 |  |
| 66 | 1 | 726 | - | 0 |  |
| 69 | 1 | 266000 | - | 0 |  |
| 70 | 1 | 266000 | - | 0 |  |
| 72 | 1 | 72 | - | 0 |  |
| 75 | 1 | 177000 | - | 0 |  |
| 77 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 78 | 1 | 78 | - | 0 |  |
| 84 | 1 | 78 | - | 0 |  |
| 90 | 1 | 72 | - | 0 |  |
| 91 | 1 | 364 | - | 0 |  |
| 96 | 1 | 19700 | - | 0 |  |
| 98 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 99 | 1 | 1090 | - | 0 |  |
| 102 | 1 | 19700 | - | 0 |  |
| 105 | 1 | 797000 | - | 0 |  |
| 112 | 1 | 531000 | - | 0 |  |
| 114 | 1 | 59000 | - | 0 |  |
| 117 | 1 | 117 | - | 0 |  |
| 119 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 120 | 1 | 120 | - | 0 |  |
| 123 | 1 | 240 | - | 0 |  |
| 126 | 1 | 234 | - | 0 |  |

## Measured for the targets

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 50 | 1 | 59000 | - | 0 |  |
| 52 | 1 | 364 | - | 0 |  |
| 67 | 1 | 177000 | - | 0 |  |
| 87 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 89 | 0 | - | - | 1 | 1 of 1 runs gave no number |

## The targets, measured last

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 138 | 1 | 531000 | - | 0 |  |
| 150 | 1 | 177000 | - | 0 |  |
| 156 | 1 | 1090 | - | 0 |  |
| 201 | 1 | 531000 | - | 0 |  |
| 207 | 1 | 797000 | - | 0 |  |
| 273 | 1 | 1090 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
