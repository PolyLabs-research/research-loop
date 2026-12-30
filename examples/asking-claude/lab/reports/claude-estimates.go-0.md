# How many words does Claude Haiku 5.5 say there are, at a glance?

**Verdict: none fits**

No law on the list and none of the stand-in curves fits everything measured, also after measuring again where they missed; shifted_power comes nearest and misses by up to 61% (at 657), and settings next to each other miss the same way: y bends in a way that no curve here does. What the misses suggest asking is below.

- y is the typical value of the runs, their geometric mean. Their plain average is higher, by about 1%, and by up to 3% (at 496): for a law of the average, set space = "linear" in the question.
- 8 runs lie far from all the others at their setting: at 1740 one (seed 124) gave 2e+03 where the 20 there centre on 1e+03. If something went wrong in them, the answer is better without. They count for little in the fits: what is given as y is what an ordinary run gives, and not the average of all.
- y was measured at 36 settings, the furthest neighbours a factor of 1.45 apart (20 and 29). A feature that fits between two of them would not have been seen.

What was expected, and how it came out:

| Expected | In numbers | How sure | Came out |  |
| --- | --- | --- | --- | --- |
| as with people, what it says goes as a power of how many there are | the law is `power` | 65% | it is ruled out | **failed** |
| the power is below 1: the more there are, the more it falls short | b: at most 0.97 | 75% | no law is named | **not tested** |
| it is not far out at 100 | at 100: 70 to 130 | 65% | the answer says nothing of y there | **not tested** |

![What was measured, and what is said of y over the range](claude-estimates.go-0.svg)

## What to test next

- **To see how y goes where shifted_power misses most**: about 40 runs, at words in the list = 35 × 10, 46 × 10, 123 × 10, 561 × 10.
- **Where shifted_power misses most**: words in the list = 41, 124, 655, 656, 657, 1741.

The numbers are expectations, for the case that the leading law is right. This experiment is said not to repeat (`reproducible = false`). Asked again, `lab go` uses the runs already made only while the experiment's files stay as they are.

| | |
| --- | --- |
| Question | `claude-estimates.go`, ledger entry 0 `529e8547e523` |
| Asked | 2026-12-26T10:16:00+00:00 |
| x, y | words in the list; words it says there are |
| Experiment | `examples/asking-claude/estimate.py:run`; 10 runs per setting at first |
| Could choose from | 42 settings: 10, 11, 13, 14, 15, 17, 20, 23, 27, 29, 31, 35, 41, 46, 53, 59, 70, 83, 93, 107, 123, 141, 157, 187, 215, 247, 297, 326, 375, 431, 496, 561, 656, 754, 866, 996, 1059, 1145, 1316, 1513, 1740, 2000 |
| Kept aside for the last test | 2000 |
| Could spend | 1,500 runs and $1.00 |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `claude.py`, `estimate.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `589d0c8948`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/claude-estimates.go-0.jsonl` |
| Spent | 430 runs, $0.047; 1,070 were not used, since more runs of the same kind would not make a law fit |

## What it did

| Round | Step | Why | words in the list × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 0 | first settings | to have something to fit | 10 × 10, 14 × 10, 20 × 10, 29 × 10, 41 × 10, 59 × 10, 83 × 10 | |
| 1 | first look | what do the fitted settings say of the rest of the range? | 215 × 10, 656 × 10, 1740 × 10 | nothing stands |
| 2 | look again | no law or curve fits everything measured; is it a low draw at the settings where the best of them misses most? | 83 × 10, 656 × 10, 1740 × 10 | nothing stands |
| 3 | look beside it | do the settings right beside 656 miss with it? | 655 × 10, 657 × 10 | nothing stands |
| 4 | look beside it | do the settings right beside 1740 miss with it? | 1739 × 10, 1741 × 10 | nothing stands |
| 5 | check the range | no law or curve fits; measure across the range, to see how y goes and where they miss | 107 × 10, 157 × 10, 297 × 10, 375 × 10, 496 × 20, 754 × 20, 996 × 20, 1316 × 20 | nothing stands |
| 6 | look closer | no law fits; where exactly does broken_power miss? | 70 × 10, 94 × 10, 130 × 10, 184 × 10 | nothing stands |
| 7 | look closer | no law fits; where exactly does broken_power miss? | 76 × 10, 88 × 10, 100 × 10, 118 × 10 | nothing stands |
| 8 | look closer | no law fits; where exactly does broken_power miss? | 91 × 10, 97 × 10, 103 × 10, 112 × 10, 124 × 10, 143 × 10 | nothing stands |

## What was measured, and y over the range

| words in the list | Measured (geometric mean) | Standard error | Plain mean | Runs | shifted_power says |
| --- | --- | --- | --- | --- | --- |
| 10 | 10.28 | 0.19 | 10.3 | 10 | 10.96 |
| 11 | - | - | - | none | 11.76 |
| 13 | - | - | - | none | 13.37 |
| 14 | 14.38 | 0.25 | 14.4 | 10 | 14.18 |
| 15 | - | - | - | none | 14.99 |
| 17 | - | - | - | none | 16.61 |
| 20 | 19.68 | 0.35 | 19.7 | 10 | 19.07 |
| 23 | - | - | - | none | 21.54 |
| 27 | - | - | - | none | 24.86 |
| 29 | 32.49 | 1.1 | 32.7 | 10 | 26.52 |
| 31 | - | - | - | none | 28.19 |
| 35 | - | - | - | none | 31.55 |
| 41 | 42.91 | 0.99 | 43 | 10 | 36.61 |
| 46 | - | - | - | none | 40.85 |
| 53 | - | - | - | none | 46.82 |
| 59 | 57.86 | 1.5 | 58 | 10 | 51.96 |
| 70 | 65.41 | 1.8 | 65.6 | 10 | 61.44 |
| 76 | 66.43 | 1.7 | 66.6 | 10 | 66.64 |
| 83 | 72.64 | 1.2 | 72.8 | 20 | 72.72 |
| 88 | 75.22 | 2 | 75.4 | 10 | 77.08 |
| 91 | 79.1 | 2.1 | 79.3 | 10 | 79.7 |
| 93 | - | - | - | none | 81.45 |
| 94 | 76.79 | 1.8 | 76.9 | 10 | 82.33 |
| 97 | 81.89 | 1.9 | 82 | 10 | 84.95 |
| 100 | 82.83 | 2.4 | 83.1 | 10 | 87.59 |
| 103 | 85.09 | 2 | 85.2 | 10 | 90.22 |
| 107 | 85.38 | 2.3 | 85.6 | 10 | 93.74 |
| 112 | 89.05 | 2.2 | 89.2 | 10 | 98.14 |
| 118 | 94.92 | 2.9 | 95.3 | 10 | 103.4 |
| 123 | - | - | - | none | 107.9 |
| 124 | 91.63 | 2 | 91.7 | 10 | 108.7 |
| 130 | 97.57 | 2.9 | 97.9 | 10 | 114.1 |
| 141 | - | - | - | none | 123.8 |
| 143 | 110.4 | 4 | 111.1 | 10 | 125.6 |
| 157 | 134.3 | 7.6 | 137.2 | 10 | 138.1 |
| 184 | 169.4 | 12 | 175.2 | 10 | 162.3 |
| 187 | - | - | - | none | 165 |
| 215 | 222.4 | 13 | 226.7 | 10 | 190.3 |
| 247 | - | - | - | none | 219.4 |
| 297 | 336.6 | 16 | 340 | 10 | 265.1 |
| 326 | - | - | - | none | 291.8 |
| 375 | 467.5 | 24 | 473 | 10 | 337 |
| 431 | - | - | - | none | 389.1 |
| 496 | 594.2 | 32 | 615 | 20 | 449.8 |
| 561 | - | - | - | none | 510.9 |
| 655 | 929.5 | 51 | 939 | 10 | 599.7 |
| 656 | 914.5 | 38 | 927.5 | 20 | 600.7 |
| 657 | 969.5 | 43 | 973 | 10 | 601.6 |
| 754 | 925.8 | 39 | 940 | 20 | 693.9 |
| 866 | - | - | - | none | 801 |
| 996 | 1034 | 30 | 1040 | 20 | 926 |
| 1059 | - | - | - | none | 986.9 |
| 1145 | - | - | - | none | 1070 |
| 1316 | 1064 | 31 | 1070 | 20 | 1237 |
| 1513 | - | - | - | none | 1429 |
| 1739 | 1144 | 67 | 1160 | 10 | 1652 |
| 1740 | 1189 | 62 | 1225 | 20 | 1653 |
| 1741 | 1041 | 52 | 1050 | 10 | 1654 |
| 2000 | - | - | - | none | 1910 |

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
|  | shifted_power | a power of x added to a level | - | 0 | 0.00075 | rejected (p = 0.00025) |
|  | drifting_power | a power of x whose exponent drifts with x | - | 16.9 | 0.00075 | - |
|  | exp_power_up | log y a straight line in some power of x above 0 | - | 20.7 | 0.00075 | - |
|  | linear (listed) | a straight line in x | - | 32.5 | - | rejected (p = 0.00025) |
|  | power (listed) | a power of x | - | 129 | - | - |
|  | logarithmic (listed) | a straight line in log x | - | 18700 | - | - |
|  | exponential (listed) | an exponential in x | - | 23500 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 39400 | - | - |
|  | constant (listed) | y does not depend on x | - | 67700 | - | - |

13 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: first look

What broken_power predicted (entries 6 to 10 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 215 | 138 | 99.6 to 190 | 222 | 10 |
| 656 | 286 | 148 to 555 | 963 | 10 |
| 1740 | 543 | 208 to 1420 | 1090 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: broken_power, power_times_exp, relaxation, power and linear.

### Round 2: look again

What power_times_exp predicted (entries 15 to 18 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 83 | 87.6 | 85.2 to 90.1 | 71.7 | 10 |
| 656 | 663 | 634 to 694 | 868 | 10 |
| 1740 | 1450 | 1300 to 1610 | 1290 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: power_times_exp, saturating, linear and power.

### Round 3: look beside it

What relaxation predicted (entries 23 to 27 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 655 | 606 | 583 to 630 | 929 | 10 |
| 657 | 608 | 585 to 632 | 969 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: relaxation, power_times_exp, saturating, power and linear.

### Round 4: look beside it

What shifted_power predicted (entries 32 to 36 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 1739 | 1960 | 1840 to 2080 | 1140 | 10 |
| 1741 | 1960 | 1840 to 2090 | 1040 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: shifted_power, drifting_power, exp_power_up, power and linear.

### Round 5: check the range

What power_times_exp predicted (entries 41 to 43 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 107 | 115 | 112 to 118 | 85.4 | 10 |
| 157 | 169 | 164 to 175 | 134 | 10 |
| 297 | 317 | 306 to 328 | 337 | 10 |
| 375 | 395 | 381 to 409 | 468 | 10 |
| 496 | 510 | 492 to 528 | 594 | 20 |
| 754 | 730 | 706 to 756 | 926 | 20 |
| 996 | 907 | 875 to 940 | 1030 | 20 |
| 1316 | 1100 | 1050 to 1150 | 1060 | 20 |

Predictions that agreed with the new runs (p): none. Rejected: power_times_exp, relaxation and saturating.

### Round 6: look closer

What broken_power predicted (entries 48 to 50 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 70 | 71.9 | 70.9 to 73 | 65.4 | 10 |
| 94 | 97.7 | 96.1 to 99.2 | 76.8 | 10 |
| 130 | 137 | 134 to 139 | 97.6 | 10 |
| 184 | 196 | 192 to 200 | 169 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: broken_power, power_times_exp and relaxation.

### Round 7: look closer

What broken_power predicted (entries 55 to 57 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 76 | 75.3 | 74.3 to 76.3 | 66.4 | 10 |
| 88 | 87.4 | 86.2 to 88.7 | 75.2 | 10 |
| 100 | 99.6 | 98.2 to 101 | 82.8 | 10 |
| 118 | 118 | 116 to 120 | 94.9 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: broken_power, saturating and shifted_power.

### Round 8: look closer

What broken_power predicted (entries 62 to 64 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 91 | 87.8 | 86.7 to 88.9 | 79.1 | 10 |
| 97 | 93.7 | 92.5 to 94.8 | 81.9 | 10 |
| 103 | 99.5 | 98.3 to 101 | 85.1 | 10 |
| 112 | 108 | 107 to 110 | 89 | 10 |
| 124 | 120 | 118 to 122 | 91.6 | 10 |
| 143 | 139 | 137 to 141 | 110 | 10 |

Predictions that agreed with the new runs (p): none. Rejected: broken_power, shifted_power and linear.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
