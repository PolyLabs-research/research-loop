# Which settings of cells tell about which others, for cycle length?

**Verdict: none holds**

no multiplier ties even half of its measured pairs together (pairs that agree, by multiplier: 4: 1 of 5, 2: 2 of 12, 3: 1 of 6).

| | |
| --- | --- |
| Question | `rule45.relations`, ledger entry 130 `36fb649be447` |
| Asked | 2026-12-23T22:59:48+00:00 |
| x, y | cells; cycle length |
| Experiment | `examples/ring-machines/experiments.py:rule45`; 1 runs per setting |
| Multipliers considered | 2 to 12 |
| A prediction agrees | within 1%, or 2.6 standard errors when the runs scatter |
| Code | commit `a9b1cb6436`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/rule45.relations-130.jsonl` |
| Runs of the experiment | 46 |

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

Measured first: 46 settings. For each multiplier, the map the most measured pairs agree with; those that at least half agree with were tested at no setting, their predictions written first.

| Relation | Measured pairs that agree | Held-out predictions that agreed | Agreeing by luck | p | May still fail at | |
| --- | --- | --- | --- | --- | --- | --- |
| `y(4x) = 18 y(x)` | 1 of 5 | not tested | | | | |
| `y(2x) = y(x)` | 2 of 12 | not tested | | | | |
| `y(3x) = 504 y(x)` | 1 of 6 | not tested | | | | |

"Agreeing by luck": how many would have agreed, on average, had the same predictions been dealt out to the settings at random; p is how often that does at least as well. "May still fail at": the largest share of settings like these at which the relation could be failing, given that it failed at none (95%). Settings in a class where it was already known to fail are not counted. A multiplier that is a product of others that hold adds nothing.

## Measured first

| cells | Runs | cycle length (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 3 | 1 | 1 | - | 0 |  |
| 4 | 1 | 2 | - | 0 |  |
| 5 | 1 | 30 | - | 0 |  |
| 6 | 1 | 18 | - | 0 |  |
| 7 | 1 | 126 | - | 0 |  |
| 8 | 1 | 2 | - | 0 |  |
| 9 | 1 | 504 | - | 0 |  |
| 10 | 1 | 430 | - | 0 |  |
| 11 | 1 | 979 | - | 0 |  |
| 12 | 1 | 18 | - | 0 |  |
| 13 | 1 | 676 | - | 0 |  |
| 14 | 1 | 2200 | - | 0 |  |
| 15 | 1 | 2340 | - | 0 |  |
| 16 | 1 | 976 | - | 0 |  |
| 17 | 1 | 78800 | - | 0 |  |
| 18 | 1 | 3760 | - | 0 |  |
| 19 | 1 | 184000 | - | 0 |  |
| 20 | 1 | 143000 | - | 0 |  |
| 21 | 1 | 353000 | - | 0 |  |
| 22 | 1 | 123000 | - | 0 |  |
| 23 | 1 | 1.36e+06 | - | 0 |  |
| 24 | 1 | 56500 | - | 0 |  |
| 25 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 26 | 1 | 4510 | - | 0 |  |
| 27 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 28 | 1 | 305000 | - | 0 |  |
| 29 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 30 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 31 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 32 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 33 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 34 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 35 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 36 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 37 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 38 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 39 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 40 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 41 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 42 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 43 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 44 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 45 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 46 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 47 | 0 | - | - | 1 | 1 of 1 runs gave no number |
| 48 | 0 | - | - | 1 | 1 of 1 runs gave no number |

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
