# How much does Claude Haiku 5.5 write to multiply two numbers of 5 to 23 digits?

**Verdict: found**: s_curve

s_curve (an S-shaped curve that levels off: a stand-in curve, not on the question's list, so a description with no reason behind it) fits everything measured, and every law or curve as simple is ruled out; it passed the last test at 13. Whichever law or curve that still stands is right, y is known to 5.7% anywhere from 5 to 23. One law is named. It has earned that on the runs below; it is not proved.

**Written up as [F1](../findings/F1-claude-multiplies-long.md)**. 49 fresh runs at 5 settings came out as the answer had said they would (p = 0.51).

- `y = 1/(a + b*exp(-k*x))` (an S-shaped curve that levels off), with a = 0.0001964 ± 4.7e-06, b = 0.01041 ± 0.00051, k = 0.2756 ± 0.0066.
- s_curve fits what was measured only just: a right law would miss by this much or more about once in 89 times (p = 0.011), and below 0.01 it would have been ruled out. Furthest off by their own errors: 21, where what was measured lies 6.6% below what is said here; 23, 8.2% above.
- y is the typical value of the runs, their geometric mean. Their plain average is higher, by about 4%, and by up to 8% (at 19): for a law of the average, set space = "linear" in the question.
- s_curve's own predictions failed in round 4, before the later runs.
- That takes s_curve to be right. The runs alone, whatever the law, put y within 21.8% of s_curve at the 13 settings measured well, all at once with 95% confidence (at 10 and 16 too few runs were made to say as much).
- y was measured at 15 settings, the furthest neighbours a factor of 1.14 apart (14 and 16). A feature that fits between two of them would not have been seen.
- Nothing was measured beyond 23. If s_curve goes on, y at 46 is 5090 (4860 to 5340).

What was expected, and how it came out:

| Expected | In numbers | How sure | Came out |  |
| --- | --- | --- | --- | --- |
| it levels off a little: at 20 digits it is where the S-shaped curve through the runs so far has it | at 20: 4,000 to 4,950 | 75% | 4,200 (4,090 to 4,300), by the law alone: nobody measured there | **held** |

![What was measured, and what is said of y over the range](claude-multiplies-long.go-171.svg)

| | |
| --- | --- |
| Question | `claude-multiplies-long.go`, ledger entry 171 `907763587a24` |
| Asked | 2026-12-26T10:32:55+00:00 |
| x, y | digits in each number; tokens written |
| Experiment | `examples/asking-claude/multiply.py:run`; 6 runs per setting at first |
| Could choose from | 19 settings: 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23 |
| Could spend | 400 runs and $2.00 |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `claude.py`, `multiply.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `756ef30127`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/claude-multiplies-long.go-171.jsonl` |
| Spent | 342 runs, $0.59; 58 were not needed |

## What it did

Taken over from earlier questions about the same experiment: 492 runs at 13 settings.

| Round | Step | Why | digits in each number × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 1 | check the range | s_curve can be named; is that so across the whole range? | 7 × 18, 11 × 18, 14 × 18, 19 × 36 | one law stands, s_curve leads; y known to 6.7% |
| 2 | check the range | s_curve can be named; is that so across the whole range? | 14 × 12 | one law stands, s_curve leads; y known to 6.7% |
| 3 | last test | s_curve can be named; does it hold at the setting kept aside, 21? | 5 × 6, 21 × 48 | one law stands, s_curve leads; y known to 6.1% |
| 4 | try to break it | s_curve can be named; but does s_curve miss by more than 10% at 21, where the runs so far leave the most room for it? | 21 × 48 | one law stands, s_curve leads; y known to 6.0% |
| 5 | last test | s_curve can be named; does it hold at 13, after the last test at 21? | 5 × 6, 13 × 36 | one law stands, s_curve leads; y known to 5.7% |
| 6 | try to break it | s_curve can be named; but does s_curve miss by more than 10% at 21, where the runs so far leave the most room for it? | 21 × 96 | one law stands, s_curve leads; y known to 5.7% |

## What was measured, and y over the range

| digits in each number | Measured (geometric mean) | Standard error | Plain mean | Runs | s_curve says | 95% band |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 355 | 10 | 361.4 | 50 | 354.7 | 335.4 to 375 |
| 6 | 450 | 12 | 464.3 | 78 | 457.1 | 437.1 to 478.1 |
| 7 | 611.9 | 29 | 632.6 | 24 | 585.5 | 563.5 to 608.4 |
| 8 | 789.5 | 36 | 803.4 | 24 | 744.2 | 717.1 to 772.3 |
| 9 | 887.6 | 27 | 899.8 | 48 | 936.9 | 900.2 to 975.2 |
| 10 | 1252 | 160 | 1258 | 4 | 1166 | 1115 to 1220 |
| 11 | 1502 | 71 | 1554 | 30 | 1432 | 1363 to 1504 |
| 12 | 1770 | 78 | 1835 | 36 | 1732 | 1644 to 1825 |
| 13 | 2119 | 100 | 2255 | 36 | 2059 | 1953 to 2172 |
| 14 | 2413 | 110 | 2520 | 36 | 2404 | 2283 to 2532 |
| 15 | - | - | - | none | 2755 | 2624 to 2892 |
| 16 | 3237 | 380 | 3296 | 6 | 3097 | 2962 to 3238 |
| 17 | 3418 | 140 | 3653 | 60 | 3420 | 3285 to 3561 |
| 18 | - | - | - | none | 3714 | 3579 to 3854 |
| 19 | 4064 | 200 | 4390 | 48 | 3973 | 3834 to 4117 |
| 20 | - | - | - | none | 4195 | 4045 to 4350 |
| 21 | 4092 | 82 | 4261 | 192 | 4381 | 4214 to 4554 |
| 22 | - | - | - | none | 4534 | 4346 to 4729 |
| 23 | 5039 | 120 | 5301 | 162 | 4657 | 4448 to 4875 |

The band takes in the band of every law and curve that still stands, and holds at every setting at once if one of them is right.

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
| **leads** | s_curve | an S-shaped curve that levels off | a = 0.0001964 ± 4.7e-06, b = 0.01041 ± 0.00051, k = 0.2756 ± 0.0066 | 0 | 0.011 | consistent (p = 0.012) |
|  | broken_power | a power of x that changes exponent | - | 18 | 0.00075 | consistent (p = 0.054) |
|  | power_times_exp | a power of x times an exponential | - | 23.7 | 0.00075 | consistent (p = 0.046) |
|  | power (listed) | a power of x | - | 30.6 | - | - |
|  | linear (listed) | a straight line in x | - | 246 | - | - |
|  | exponential (listed) | an exponential in x | - | 497 | - | - |
|  | logarithmic (listed) | a straight line in log x | - | 1220 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 1370 | - | - |
|  | constant (listed) | y does not depend on x | - | 11400 | - | - |

15 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: check the range

What s_curve predicted (entries 173 to 175 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 7 | 577 | 560 to 594 | 587 | 18 |
| 11 | 1420 | 1360 to 1490 | 1550 | 18 |
| 14 | 2440 | 2320 to 2560 | 2370 | 18 |
| 19 | 4190 | 4040 to 4350 | 3940 | 36 |

Predictions that agreed with the new runs (p): s_curve (0.47), power (0.17) and power_times_exp (0.38). Rejected: none.

### Round 2: check the range

What s_curve predicted (entries 180 to 183 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 14 | 2450 | 2340 to 2550 | 2420 | 12 |

Predictions that agreed with the new runs (p): s_curve (0.91), power_times_exp (0.41), drifting_power (0.33) and power (0.21). Rejected: none.

### Round 3: last test

What s_curve predicted (entries 188 to 191 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 5 | 351 | 337 to 365 | 418 | 6 |
| 21 | 4640 | 4470 to 4820 | 4190 | 48 |

Predictions that agreed with the new runs (p): s_curve (0.014). Rejected: power_times_exp, drifting_power and power.

### Round 4: try to break it

What s_curve predicted (entries 196 to 199 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 21 | 4570 | 4410 to 4730 | 3990 | 48 |

Predictions that agreed with the new runs (p): broken_power (0.016) and power_times_exp (0.012). Rejected: s_curve and power.

### Round 5: last test

What s_curve predicted (entries 204 to 207 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 5 | 354 | 340 to 369 | 374 | 6 |
| 13 | 2060 | 1970 to 2140 | 2120 | 36 |

Predictions that agreed with the new runs (p): s_curve (0.71), broken_power (0.14), power_times_exp (0.083) and power (0.035). Rejected: none.

### Round 6: try to break it

What s_curve predicted (entries 212 to 214 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 21 | 4460 | 4330 to 4600 | 4090 | 96 |

Predictions that agreed with the new runs (p): s_curve (0.012), broken_power (0.054) and power_times_exp (0.046). Rejected: none.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
