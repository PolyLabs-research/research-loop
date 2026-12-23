# Which settings of N tell about which others, for numbers before they repeat?

**Verdict: none holds**

y(5x) = 5 y(x): 13 of 16 held-out predictions agreed (mostly right, and wrong where nothing had said it would be: a guess, no relation); y(2x) = y(x): 7 of 16 held-out predictions agreed (too few of its predictions agreed); y(7x) = 2 y(x): 5 of 12 held-out predictions agreed (too few of its predictions agreed); y(8x) = 3 y(x): 3 of 10 held-out predictions agreed (too few of its predictions agreed).

| | |
| --- | --- |
| Question | `fibonacci.relations`, ledger entry 106 `3e272c2e7b72` |
| Asked | 2026-12-23T22:59:48+00:00 |
| x, y | N; numbers before they repeat |
| Experiment | `examples/ring-machines/experiments.py:fibonacci`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/fibonacci.relations-106.jsonl` |
| Runs of the experiment | 90 |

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

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at 49, 50, 54, 55, 56, 58, 60, 62, 63, 64, 65, 66, 68, 70, 72, 74, 75, 76, 77, 78, 80, 82, 84, 85, 86, 88, 90, 91, 92, 94, 95, 96, 98, 104, 105, 110, 112, 115, 119, 120, 125, 126, 128, 130, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(5x) = 5 y(x)` | 6 of 7 (not 20) | 13 of 16 (not 55, 95, 110) | 11% | 5e-05 |  | rejected: mostly right, and wrong where nothing had said it would be: a guess, no relation |
| `y(2x) = y(x)` | 12 of 22 (not 6, 8, 10, 14, 16, 22, 26, 30, 32, 42) | 7 of 16 (not 50, 58, 66, 70, 74, 78, 82, 86, 94) | 4% | 5e-05 |  | rejected: too few of its predictions agreed |
| `y(7x) = 2 y(x)` | 2 of 4 (not 28, 35) | 5 of 12 (not 49, 56, 70, 77, 91, 98, 119) | 15% | 0.0025 |  | rejected: too few of its predictions agreed |
| `y(8x) = 3 y(x)` | 2 of 4 (not 32, 48) | 3 of 10 (not 64, 72, 80, 88, 96, 112, 128) | 6% | 0.0082 |  | rejected: too few of its predictions agreed |
| `y(4x) = y(x)` | 4 of 10 | not tested | | | | |
| `y(3x) = y(x)` | 5 of 14 | not tested | | | | |
| `y(6x) = 3 y(x)` | 2 of 6 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| N | Runs | numbers before they repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 8 | - | 0 |  |
| 4 | 1 | 6 | - | 0 |  |
| 5 | 1 | 20 | - | 0 |  |
| 6 | 1 | 24 | - | 0 |  |
| 7 | 1 | 16 | - | 0 |  |
| 8 | 1 | 12 | - | 0 |  |
| 9 | 1 | 24 | - | 0 |  |
| 10 | 1 | 60 | - | 0 |  |
| 11 | 1 | 10 | - | 0 |  |
| 12 | 1 | 24 | - | 0 |  |
| 13 | 1 | 28 | - | 0 |  |
| 14 | 1 | 48 | - | 0 |  |
| 15 | 1 | 40 | - | 0 |  |
| 16 | 1 | 24 | - | 0 |  |
| 17 | 1 | 36 | - | 0 |  |
| 18 | 1 | 24 | - | 0 |  |
| 19 | 1 | 18 | - | 0 |  |
| 20 | 1 | 60 | - | 0 |  |
| 21 | 1 | 16 | - | 0 |  |
| 22 | 1 | 30 | - | 0 |  |
| 23 | 1 | 48 | - | 0 |  |
| 24 | 1 | 24 | - | 0 |  |
| 25 | 1 | 100 | - | 0 |  |
| 26 | 1 | 84 | - | 0 |  |
| 27 | 1 | 72 | - | 0 |  |
| 28 | 1 | 48 | - | 0 |  |
| 29 | 1 | 14 | - | 0 |  |
| 30 | 1 | 120 | - | 0 |  |
| 31 | 1 | 30 | - | 0 |  |
| 32 | 1 | 48 | - | 0 |  |
| 33 | 1 | 40 | - | 0 |  |
| 34 | 1 | 36 | - | 0 |  |
| 35 | 1 | 80 | - | 0 |  |
| 36 | 1 | 24 | - | 0 |  |
| 37 | 1 | 76 | - | 0 |  |
| 38 | 1 | 18 | - | 0 |  |
| 39 | 1 | 56 | - | 0 |  |
| 40 | 1 | 60 | - | 0 |  |
| 41 | 1 | 40 | - | 0 |  |
| 42 | 1 | 48 | - | 0 |  |
| 43 | 1 | 88 | - | 0 |  |
| 44 | 1 | 30 | - | 0 |  |
| 45 | 1 | 120 | - | 0 |  |
| 46 | 1 | 48 | - | 0 |  |
| 47 | 1 | 32 | - | 0 |  |
| 48 | 1 | 24 | - | 0 |  |

## Held out

| N | Runs | numbers before they repeat (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 49 | 1 | 112 | - | 0 |  |
| 50 | 1 | 300 | - | 0 |  |
| 54 | 1 | 72 | - | 0 |  |
| 55 | 1 | 20 | - | 0 |  |
| 56 | 1 | 48 | - | 0 |  |
| 58 | 1 | 42 | - | 0 |  |
| 60 | 1 | 120 | - | 0 |  |
| 62 | 1 | 30 | - | 0 |  |
| 63 | 1 | 48 | - | 0 |  |
| 64 | 1 | 96 | - | 0 |  |
| 65 | 1 | 140 | - | 0 |  |
| 66 | 1 | 120 | - | 0 |  |
| 68 | 1 | 36 | - | 0 |  |
| 70 | 1 | 240 | - | 0 |  |
| 72 | 1 | 24 | - | 0 |  |
| 74 | 1 | 228 | - | 0 |  |
| 75 | 1 | 200 | - | 0 |  |
| 76 | 1 | 18 | - | 0 |  |
| 77 | 1 | 80 | - | 0 |  |
| 78 | 1 | 168 | - | 0 |  |
| 80 | 1 | 120 | - | 0 |  |
| 82 | 1 | 120 | - | 0 |  |
| 84 | 1 | 48 | - | 0 |  |
| 85 | 1 | 180 | - | 0 |  |
| 86 | 1 | 264 | - | 0 |  |
| 88 | 1 | 60 | - | 0 |  |
| 90 | 1 | 120 | - | 0 |  |
| 91 | 1 | 112 | - | 0 |  |
| 92 | 1 | 48 | - | 0 |  |
| 94 | 1 | 96 | - | 0 |  |
| 95 | 1 | 180 | - | 0 |  |
| 96 | 1 | 48 | - | 0 |  |
| 98 | 1 | 336 | - | 0 |  |
| 104 | 1 | 84 | - | 0 |  |
| 105 | 1 | 80 | - | 0 |  |
| 110 | 1 | 60 | - | 0 |  |
| 112 | 1 | 48 | - | 0 |  |
| 115 | 1 | 240 | - | 0 |  |
| 119 | 1 | 144 | - | 0 |  |
| 120 | 1 | 120 | - | 0 |  |
| 125 | 1 | 500 | - | 0 |  |
| 126 | 1 | 48 | - | 0 |  |
| 128 | 1 | 192 | - | 0 |  |
| 130 | 1 | 420 | - | 0 |  |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
