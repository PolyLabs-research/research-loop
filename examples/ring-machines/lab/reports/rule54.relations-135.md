# Which settings of cells tell about which others, for cycle length?

**Verdict: inconclusive**

y(2x) = y(x): 20 of 20 held-out predictions agreed (its predictions agreed, but so would the same values dealt out at random); y(3x) = y(x): 22 of 22 held-out predictions agreed (its predictions agreed, but so would the same values dealt out at random); y(4x) = y(x): 18 of 18 held-out predictions agreed (its predictions agreed, but so would the same values dealt out at random); y(5x) = y(x): 15 of 15 held-out predictions agreed (its predictions agreed, but so would the same values dealt out at random); y(6x) = y(x): 12 of 12 held-out predictions agreed (its predictions agreed, but so would the same values dealt out at random); y(7x) = 4 y(x): 0 of 12 held-out predictions agreed (too few of its predictions agreed); y(8x) = 4 y(x): 0 of 10 held-out predictions agreed (too few of its predictions agreed).

| | |
| --- | --- |
| Question | `rule54.relations`, ledger entry 135 `027795565b9f` |
| Asked | 2026-12-23T23:00:34+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:rule54`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/rule54.relations-135.jsonl` |
| Runs of the experiment | 99 |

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

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 51, 52, 54, 55, 56, 57, 58, 60, 62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 78, 80, 82, 84, 85, 87, 88, 90, 91, 92, 93, 95, 96, 98, 99, 100, 102, 104, 105, 108, 110, 112, 114, 115, 116, 119, 120, 126, 128, 130, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(2x) = y(x)` | 20 of 22 (not 6, 10) | 20 of 20 | 100% | 1 |  | undecided: its predictions agreed, but so would the same values dealt out at random |
| `y(3x) = y(x)` | 12 of 14 (not 9, 15) | 22 of 22 | 100% | 1 |  | undecided: its predictions agreed, but so would the same values dealt out at random |
| `y(4x) = y(x)` | 8 of 10 (not 12, 20) | 18 of 18 | 100% | 1 |  | undecided: its predictions agreed, but so would the same values dealt out at random |
| `y(5x) = y(x)` | 5 of 7 (not 15, 25) | 15 of 15 | 100% | 1 |  | undecided: its predictions agreed, but so would the same values dealt out at random |
| `y(6x) = y(x)` | 4 of 6 (not 18, 30) | 12 of 12 | 100% | 1 |  | undecided: its predictions agreed, but so would the same values dealt out at random |
| `y(7x) = 4 y(x)` | 2 of 4 (not 28, 42) | 0 of 12 (not 49, 56, 63, 70, 77, 84, 91, 98, 105, 112, 119, 126) | 0% | 1 |  | rejected: too few of its predictions agreed |
| `y(8x) = 4 y(x)` | 2 of 4 (not 32, 48) | 0 of 10 (not 56, 64, 72, 80, 88, 96, 104, 112, 120, 128) | 0% | 1 |  | rejected: too few of its predictions agreed |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 4 | - | 0 |  |
| 5 | 1 | 1 | - | 0 |  |
| 6 | 1 | 4 | - | 0 |  |
| 7 | 1 | 4 | - | 0 |  |
| 8 | 1 | 4 | - | 0 |  |
| 9 | 1 | 4 | - | 0 |  |
| 10 | 1 | 4 | - | 0 |  |
| 11 | 1 | 4 | - | 0 |  |
| 12 | 1 | 4 | - | 0 |  |
| 13 | 1 | 4 | - | 0 |  |
| 14 | 1 | 4 | - | 0 |  |
| 15 | 1 | 4 | - | 0 |  |
| 16 | 1 | 4 | - | 0 |  |
| 17 | 1 | 4 | - | 0 |  |
| 18 | 1 | 4 | - | 0 |  |
| 19 | 1 | 4 | - | 0 |  |
| 20 | 1 | 4 | - | 0 |  |
| 21 | 1 | 4 | - | 0 |  |
| 22 | 1 | 4 | - | 0 |  |
| 23 | 1 | 4 | - | 0 |  |
| 24 | 1 | 4 | - | 0 |  |
| 25 | 1 | 4 | - | 0 |  |
| 26 | 1 | 4 | - | 0 |  |
| 27 | 1 | 4 | - | 0 |  |
| 28 | 1 | 4 | - | 0 |  |
| 29 | 1 | 4 | - | 0 |  |
| 30 | 1 | 4 | - | 0 |  |
| 31 | 1 | 4 | - | 0 |  |
| 32 | 1 | 4 | - | 0 |  |
| 33 | 1 | 4 | - | 0 |  |
| 34 | 1 | 4 | - | 0 |  |
| 35 | 1 | 4 | - | 0 |  |
| 36 | 1 | 4 | - | 0 |  |
| 37 | 1 | 4 | - | 0 |  |
| 38 | 1 | 4 | - | 0 |  |
| 39 | 1 | 4 | - | 0 |  |
| 40 | 1 | 4 | - | 0 |  |
| 41 | 1 | 4 | - | 0 |  |
| 42 | 1 | 4 | - | 0 |  |
| 43 | 1 | 4 | - | 0 |  |
| 44 | 1 | 4 | - | 0 |  |
| 45 | 1 | 4 | - | 0 |  |
| 46 | 1 | 4 | - | 0 |  |
| 47 | 1 | 4 | - | 0 |  |
| 48 | 1 | 4 | - | 0 |  |

## Held out

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 4 | - | 0 |  |
| 50 | 1 | 4 | - | 0 |  |
| 51 | 1 | 4 | - | 0 |  |
| 52 | 1 | 4 | - | 0 |  |
| 54 | 1 | 4 | - | 0 |  |
| 55 | 1 | 4 | - | 0 |  |
| 56 | 1 | 4 | - | 0 |  |
| 57 | 1 | 4 | - | 0 |  |
| 58 | 1 | 4 | - | 0 |  |
| 60 | 1 | 4 | - | 0 |  |
| 62 | 1 | 4 | - | 0 |  |
| 63 | 1 | 4 | - | 0 |  |
| 64 | 1 | 4 | - | 0 |  |
| 65 | 1 | 4 | - | 0 |  |
| 66 | 1 | 4 | - | 0 |  |
| 68 | 1 | 4 | - | 0 |  |
| 69 | 1 | 4 | - | 0 |  |
| 70 | 1 | 4 | - | 0 |  |
| 72 | 1 | 4 | - | 0 |  |
| 74 | 1 | 4 | - | 0 |  |
| 75 | 1 | 4 | - | 0 |  |
| 76 | 1 | 4 | - | 0 |  |
| 77 | 1 | 4 | - | 0 |  |
| 78 | 1 | 4 | - | 0 |  |
| 80 | 1 | 4 | - | 0 |  |
| 82 | 1 | 4 | - | 0 |  |
| 84 | 1 | 4 | - | 0 |  |
| 85 | 1 | 4 | - | 0 |  |
| 87 | 1 | 4 | - | 0 |  |
| 88 | 1 | 4 | - | 0 |  |
| 90 | 1 | 4 | - | 0 |  |
| 91 | 1 | 4 | - | 0 |  |
| 92 | 1 | 4 | - | 0 |  |
| 93 | 1 | 4 | - | 0 |  |
| 95 | 1 | 4 | - | 0 |  |
| 96 | 1 | 4 | - | 0 |  |
| 98 | 1 | 4 | - | 0 |  |
| 99 | 1 | 4 | - | 0 |  |
| 100 | 1 | 4 | - | 0 |  |
| 102 | 1 | 4 | - | 0 |  |
| 104 | 1 | 4 | - | 0 |  |
| 105 | 1 | 4 | - | 0 |  |
| 108 | 1 | 4 | - | 0 |  |
| 110 | 1 | 4 | - | 0 |  |
| 112 | 1 | 4 | - | 0 |  |
| 114 | 1 | 4 | - | 0 |  |
| 115 | 1 | 4 | - | 0 |  |
| 116 | 1 | 4 | - | 0 |  |
| 119 | 1 | 4 | - | 0 |  |
| 120 | 1 | 4 | - | 0 |  |
| 126 | 1 | 4 | - | 0 |  |
| 128 | 1 | 4 | - | 0 |  |
| 130 | 1 | 4 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
