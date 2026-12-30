# How much does Claude Haiku 5.5 write to multiply two numbers? (digits in each number from 5 to 23)

**Verdict: inconclusive**

Y is known to 7.1% from 5 to 23, checked to 30.0%, not to the 10% asked for; it passed the last test at 10; to name a law would take about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test; to check that and test it would take about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test; 0 runs and $7.25 of what was allowed are not used. The question is not settled.

- y is the typical value of the runs, their geometric mean. Their plain average is higher, by about 4%, and by up to 12% (at 19): for a law of the average, set space = "linear" in the question.
- That takes one of the laws that still stand to be right. The runs alone, whatever the law, put y within 23.2% of s_curve at the 7 settings measured well, all at once with 95% confidence (at 7, 10, 11, 14, 16 and 19 too few runs were made to say as much).
- y was measured at 13 settings, the furthest neighbours a factor of 1.21 apart (19 and 23). A feature that fits between two of them would not have been seen.

![What was measured, and what is said of y over the range](claude-multiplies.go.part-163.svg)

## What to test next

- **To name s_curve**: about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test, at digits in each number = 5 × 2, 7 × 22, 11 × 18, 14 × 32, 19 × 42, 21 × 48.
- **To know y to 10% everywhere in the range**: about 164 runs ($0.23) (an estimate: allow 210): 114 to check the whole range and 50 for the last test, at digits in each number = 5 × 2, 7 × 22, 11 × 18, 14 × 32, 19 × 42, 21 × 48.

The numbers are expectations, for the case that the leading law is right. This experiment is said not to repeat (`reproducible = false`). Asked again, `lab go` uses the runs already made only while the experiment's files stay as they are.

| | |
| --- | --- |
| Question | `claude-multiplies.go.part`, ledger entry 163 `0981e459ca71` |
| Asked | 2026-12-26T10:29:22+00:00 |
| Follows | [claude-multiplies.go](claude-multiplies.go-68.md): s_curve fits this part of the range |
| x, y | digits in each number; tokens written |
| Experiment | `examples/asking-claude/multiply.py:run`; 6 runs per setting at first |
| Could choose from | 19 settings: 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23 |
| Could spend | 6 runs and $7.25 |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `claude.py`, `multiply.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `589d0c8948`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/claude-multiplies.go.part-163.jsonl` |
| Spent | 6 runs, $0.003; all that was allowed |

## What it did

Taken over from earlier questions about the same experiment: 486 runs at 12 settings.

| Round | Step | Why | digits in each number × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 1 | last test | y is known to 7.2%; does it hold at the setting kept aside, 10? | 5 × 2, 10 × 4 | one law stands, s_curve leads; y known to 7.1% |

## What was measured, and y over the range

| digits in each number | Measured (geometric mean) | Standard error | Plain mean | Runs | s_curve says | 95% band |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 343.2 | 11 | 348.8 | 38 | 349.5 | 328.7 to 371.6 |
| 6 | 450 | 12 | 464.3 | 78 | 450.1 | 428.7 to 472.6 |
| 7 | 693.6 | 70 | 738 | 6 | 576.6 | 553 to 601.3 |
| 8 | 789.5 | 36 | 803.4 | 24 | 733.6 | 703.4 to 765 |
| 9 | 887.6 | 27 | 899.8 | 48 | 925.3 | 882.4 to 970.3 |
| 10 | 1252 | 160 | 1258 | 4 | 1155 | 1094 to 1220 |
| 11 | 1428 | 110 | 1475 | 12 | 1425 | 1340 to 1515 |
| 12 | 1770 | 78 | 1835 | 36 | 1732 | 1621 to 1852 |
| 13 | - | - | - | none | 2073 | 1935 to 2221 |
| 14 | 2540 | 300 | 2642 | 6 | 2439 | 2277 to 2613 |
| 15 | - | - | - | none | 2817 | 2636 to 3010 |
| 16 | 3237 | 380 | 3296 | 6 | 3194 | 3001 to 3400 |
| 17 | 3418 | 140 | 3653 | 60 | 3557 | 3356 to 3769 |
| 18 | - | - | - | none | 3893 | 3686 to 4111 |
| 19 | 4458 | 440 | 4995 | 12 | 4195 | 3978 to 4423 |
| 20 | - | - | - | none | 4458 | 4225 to 4705 |
| 21 | - | - | - | none | 4682 | 4425 to 4954 |
| 22 | - | - | - | none | 4868 | 4582 to 5172 |
| 23 | 5039 | 120 | 5301 | 162 | 5020 | 4704 to 5357 |

The band takes in the band of every law and curve that still stands, and holds at every setting at once if one of them is right.

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
| **leads** | s_curve | an S-shaped curve that levels off | a = 0.0001794 ± 6e-06, b = 0.01048 ± 0.00059, k = 0.2726 ± 0.0078 | 0 | 0.36 | consistent (p = 0.5) |
|  | power (listed) | a power of x | - | 21.2 | 0.0015 | consistent (p = 0.36) |
|  | power_times_exp | a power of x times an exponential | - | 21.4 | 0.0022 | consistent (p = 0.31) |
|  | linear (listed) | a straight line in x | - | 217 | - | - |
|  | exponential (listed) | an exponential in x | - | 337 | - | - |
|  | logarithmic (listed) | a straight line in log x | - | 939 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 950 | - | - |
|  | constant (listed) | y does not depend on x | - | 7640 | - | - |

15 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: last test

What s_curve predicted (entries 165 to 167 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 5 | 348 | 333 to 364 | 403 | 2 |
| 10 | 1150 | 1110 to 1200 | 1250 | 4 |

Predictions that agreed with the new runs (p): s_curve (0.5), power_times_exp (0.31) and power (0.36). Rejected: none.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
