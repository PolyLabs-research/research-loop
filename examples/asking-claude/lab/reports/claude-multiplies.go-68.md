# How much does Claude Haiku 5.5 write to multiply two numbers?

**Verdict: none fits**

No law on the list and none of the stand-in curves fits everything measured, also after measuring again where they missed; s_curve fits from 5, and y leaves it below. What the misses suggest asking is below.

- y is the typical value of the runs, their geometric mean. Their plain average is higher, by about 11%, and by up to 20% (at 2): for a law of the average, set space = "linear" in the question.
- y was measured at 15 settings, the furthest neighbours a factor of 1.22 apart (9 and 11). A feature that fits between two of them would not have been seen.

What was expected, and how it came out:

| Expected | In numbers | How sure | Came out |  |
| --- | --- | --- | --- | --- |
| it works as one does on paper, so the tokens go as a power of the length | the law is `power` | 55% | it is ruled out | **failed** |
| the power is about 2, since every digit of one number meets every digit of the other | b: 1.6 to 2.4 | 55% | no law is named | **not tested** |
| some 3,000 tokens for two numbers of 12 digits | at 12: 1,500 to 6,000 | 65% | the answer says nothing of y there | **not tested** |

![What was measured, and what is said of y over the range](claude-multiplies.go-68.svg)

## What it asked next

| Question | Because | It came out |
| --- | --- | --- |
| [claude-multiplies.go.part](claude-multiplies.go.part-163.md) | s_curve fits this part of the range | inconclusive. Y is known to 7.1% from 5 to 23, checked to 30.0%, not to the 10% asked for; it passed the last test at 10; to name a law would take about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test; to check that and test it would take about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test; 0 runs and $7.25 of what was allowed are not used |

## What to test next

- **To see how y goes where power misses most**: about 72 runs, at digits in each number = 10 × 36, 18 × 36.
- **Where power misses most**: digits in each number = 3, 4, 9, 17.

The numbers are expectations, for the case that the leading law is right. This experiment is said not to repeat (`reproducible = false`). Asked again, `lab go` uses the runs already made only while the experiment's files stay as they are.

| | |
| --- | --- |
| Question | `claude-multiplies.go`, ledger entry 68 `3f26242d85e9` |
| Asked | 2026-12-26T10:18:09+00:00 |
| x, y | digits in each number; tokens written |
| Experiment | `examples/asking-claude/multiply.py:run`; 6 runs per setting at first |
| Could choose from | 23 settings: 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24 |
| Kept aside for the last test | 24 |
| Could spend | 1,500 runs and $8.00 |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `claude.py`, `multiply.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `589d0c8948`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/claude-multiplies.go-68.jsonl` |
| Spent | 1,494 runs, $0.75; 6 were not used, since more runs of the same kind would not make a law fit |

## What it did

| Round | Step | Why | digits in each number × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 0 | first settings | to have something to fit | 2 × 6, 3 × 6, 4 × 6, 5 × 6 | |
| 1 | first look | what do the fitted settings say of the rest of the range? | 8 × 6, 14 × 6, 23 × 6 | 11 laws and curves stand, power leads; y known only to within a factor of 4.4 |
| 2 | pin y down | y is known only to within a factor of 4.4 over the range; 30.0% should take about 858 runs | 2 × 18, 6 × 12, 7 × 6, 16 × 6, 17 × 12, 23 × 18 | 7 laws and curves stand, power_times_exp leads; y known only to within a factor of 1.97 |
| 3 | pin y down | y is known only to within a factor of 1.97 over the range; 30.0% should take about 738 runs | 2 × 72, 3 × 18, 6 × 36, 9 × 12, 11 × 12, 19 × 12, 23 × 48 | 5 laws and curves stand, power leads; y known to 23.4% |
| 4 | pin y down | y is known to 23.4% over the range; 15.0% should take about 258 runs | 2 × 192, 6 × 30 | 4 laws and curves stand, power leads; y known to 14.1% |
| 5 | check the range | y is known to 14.1%; is that so across the whole range, measured to 15%? | 3 × 12, 4 × 18, 5 × 18, 8 × 18, 9 × 12, 12 × 12, 17 × 12 | 4 laws and curves stand, power leads; y known to 14.1% |
| 6 | pin y down | y is known to 14.1% over the range; 10.0% should take about 636 runs | 2 × 384, 3 × 84, 4 × 72, 23 × 90 | nothing stands |
| 7 | check the range | no law or curve fits; measure across the range, to see how y goes and where they miss | 5 × 12, 12 × 24, 17 × 36 | nothing stands |
| 8 | look again | no law or curve fits everything measured; is it a low draw at the settings where the best of them misses most? | 3 × 120, 9 × 24 | nothing stands |

## What was measured, and y over the range

| digits in each number | Measured (geometric mean) | Standard error | Plain mean | Runs | power says |
| --- | --- | --- | --- | --- | --- |
| 2 | 63.37 | 1.7 | 76.21 | 672 | 61.27 |
| 3 | 119.8 | 2.3 | 124.2 | 240 | 128.5 |
| 4 | 235.3 | 5.5 | 240.5 | 96 | 217.3 |
| 5 | 340.2 | 13 | 345.8 | 36 | 326.7 |
| 6 | 450 | 13 | 464.3 | 78 | 455.8 |
| 7 | 693.6 | 110 | 738 | 6 | 604.1 |
| 8 | 789.5 | 37 | 803.4 | 24 | 771 |
| 9 | 887.6 | 25 | 899.8 | 48 | 956 |
| 10 | - | - | - | none | 1159 |
| 11 | 1428 | 120 | 1475 | 12 | 1379 |
| 12 | 1770 | 79 | 1835 | 36 | 1617 |
| 13 | - | - | - | none | 1872 |
| 14 | 2540 | 300 | 2642 | 6 | 2143 |
| 15 | - | - | - | none | 2431 |
| 16 | 3237 | 320 | 3296 | 6 | 2735 |
| 17 | 3418 | 150 | 3653 | 60 | 3055 |
| 18 | - | - | - | none | 3391 |
| 19 | 4458 | 530 | 4995 | 12 | 3743 |
| 20 | - | - | - | none | 4111 |
| 21 | - | - | - | none | 4494 |
| 22 | - | - | - | none | 4893 |
| 23 | 5039 | 120 | 5301 | 162 | 5307 |
| 24 | - | - | - | none | 5736 |

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
|  | power (listed) | a power of x | - | 0 | 0.00075 | rejected (p = 0.0055) |
|  | power_times_exp | a power of x times an exponential | - | 0.748 | 0.00075 | rejected (p = 0.004) |
|  | drifting_power | a power of x whose exponent drifts with x | - | 1.81 | 0.00075 | rejected (p = 0.0045) |
|  | linear (listed) | a straight line in x | - | 1620 | - | - |
|  | exponential (listed) | an exponential in x | - | 2580 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 6520 | - | - |
|  | logarithmic (listed) | a straight line in log x | - | 6760 | - | - |
|  | constant (listed) | y does not depend on x | - | 26100 | - | - |

14 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: first look

What exp_inverse_root predicted (entries 74 to 94 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 617 | 465 to 817 | 889 | 6 |
| 14 | 1100 | 707 to 1710 | 2540 | 6 |
| 23 | 1630 | 937 to 2840 | 4930 | 6 |

Predictions that agreed with the new runs (p): exp_inverse_root (0.042), line_in_three_halves (0.16), power (0.25), line_in_square (0.15), power_times_exp (0.58), drifting_power (0.43), exp_power_down (0.54), shifted_power (0.28) and relaxation (0.03). Rejected: linear, exp_inverse, s_curve, exp_root, line_in_root, exponential, logarithmic, line_in_cube, exp_three_halves, line_in_inverse_root, exponential_area and line_in_inverse.

### Round 2: pin y down

What power predicted (entries 99 to 109 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 2 | 62.1 | 50.2 to 76.7 | 48.5 | 18 |
| 6 | 485 | 438 to 536 | 463 | 12 |
| 7 | 647 | 585 to 716 | 694 | 6 |
| 16 | 3040 | 2550 to 3620 | 3240 | 6 |
| 17 | 3400 | 2830 to 4090 | 3680 | 12 |
| 23 | 5990 | 4780 to 7510 | 5260 | 18 |

Predictions that agreed with the new runs (p): power (0.5), power_times_exp (0.88), drifting_power (0.79), exp_power_down (0.78), shifted_power (0.7), line_in_square (0.19), broken_power (0.97), line_in_three_halves (0.015) and relaxation (0.11). Rejected: s_curve and exp_inverse_root.

### Round 3: pin y down

What power_times_exp predicted (entries 114 to 120 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 2 | 49.7 | 38.9 to 63.6 | 66.1 | 72 |
| 3 | 119 | 102 to 139 | 119 | 18 |
| 6 | 504 | 455 to 557 | 461 | 36 |
| 9 | 1120 | 1000 to 1250 | 888 | 12 |
| 11 | 1630 | 1460 to 1810 | 1430 | 12 |
| 19 | 4090 | 3720 to 4500 | 4460 | 12 |
| 23 | 5400 | 4700 to 6210 | 5200 | 48 |

Predictions that agreed with the new runs (p): power_times_exp (0.069), broken_power (0.44), drifting_power (0.082), exp_power_down (0.093), power (0.23), shifted_power (0.13) and line_in_square (0.013). Rejected: none.

### Round 4: pin y down

What power predicted (entries 125 to 129 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 2 | 61 | 55.9 to 66.4 | 64.4 | 192 |
| 6 | 462 | 442 to 483 | 433 | 30 |

Predictions that agreed with the new runs (p): power (0.23), power_times_exp (0.12), drifting_power (0.19), exp_power_down (0.19) and shifted_power (0.35). Rejected: none.

### Round 5: check the range

What power predicted (entries 134 to 137 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 3 | 130 | 124 to 137 | 107 | 12 |
| 4 | 220 | 211 to 230 | 236 | 18 |
| 5 | 332 | 319 to 345 | 357 | 18 |
| 8 | 785 | 758 to 813 | 759 | 18 |
| 9 | 975 | 940 to 1010 | 867 | 12 |
| 12 | 1650 | 1590 to 1720 | 1840 | 12 |
| 17 | 3130 | 2980 to 3280 | 3660 | 12 |

Predictions that agreed with the new runs (p): power (0.17), shifted_power (0.17), drifting_power (0.17) and power_times_exp (0.18). Rejected: none.

### Round 6: pin y down

What power predicted (entries 142 to 145 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 2 | 61.5 | 58.1 to 65 | 63.2 | 384 |
| 3 | 129 | 124 to 135 | 120 | 84 |
| 4 | 220 | 212 to 228 | 235 | 72 |
| 23 | 5460 | 5180 to 5750 | 4920 | 90 |

Predictions that agreed with the new runs (p): none. Rejected: power, shifted_power, drifting_power and power_times_exp.

### Round 7: check the range

What power predicted (entries 150 to 152 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 5 | 331 | 324 to 338 | 324 | 12 |
| 12 | 1620 | 1570 to 1660 | 1740 | 24 |
| 17 | 3040 | 2940 to 3140 | 3260 | 36 |

Predictions that agreed with the new runs (p): power (0.32), power_times_exp (0.46) and drifting_power (0.36). Rejected: none.

### Round 8: look again

What power_times_exp predicted (entries 157 to 159 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 3 | 131 | 127 to 134 | 121 | 120 |
| 9 | 991 | 958 to 1020 | 898 | 24 |

Predictions that agreed with the new runs (p): none. Rejected: power_times_exp, power and drifting_power.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
