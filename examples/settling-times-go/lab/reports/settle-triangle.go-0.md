# How long does a soup of triangle-edge.B123-S012 take to settle, at every size of torus from 8 to 512?

**Verdict: found**: logarithmic

logarithmic fits everything measured, and every law or curve as simple is ruled out; it passed the last test at 512. If it is exactly right, it gives y to 6.3% anywhere from 8 to 512, if nothing happens between the settings measured (the widest gap is 128 to 256). One law is named. It has earned that on the runs below; it is not proved.

- `y = a*log(x) + b` (a straight line in log x), with a = 13.85 ± 0.32, b = -3.319 ± 1.2.
- 42 of 592 runs gave no number. Left out for that: 11, 97, 115, 147, 169, 189 and 2 more. The first said: raised ValueError: A wrapped triangle grid needs an even width and height (got 11 x 11): triangles alternate up/down, so an odd size breaks the pattern across the seam.
- That takes logarithmic to be right. The runs alone, whatever the law, put y within 18.9% of logarithmic at the 14 settings measured well, all at once with 95% confidence (at 14 too few runs were made to say as much).
- y was measured at 15 settings, the furthest neighbours a factor of 2 apart (128 and 256). A feature that fits between two of them would not have been seen.
- Nothing was measured beyond 512. If logarithmic goes on, y at 1024 is 92.7 (90.4 to 94.9).

![What was measured, and what is said of y over the range](settle-triangle.go-0.svg)

## What to test next

- **Further out**, where the laws that stand part company: at 1024 they allow anything from 87.1 to 94.9; at 2048 they allow anything from 93.3 to 105.

The numbers are expectations, for the case that the leading law is right. Asked again with `--again` or another limit, `lab go` goes on from here and uses every run already made.

| | |
| --- | --- |
| Question | `settle-triangle.go`, ledger entry 0 `26ceb017c826` |
| Asked | 2026-12-25T02:28:04+00:00 |
| x, y | L; settling time |
| Experiment | `/tmp/research-loop/examples/settling-times-go/experiment.py:triangle`; 5 runs per setting at first |
| Could choose from | 33 settings: 8, 9, 11, 12, 14, 16, 18, 21, 24, 28, 32, 37, 42, 49, 56, 64, 70, 74, 84, 97, 115, 128, 147, 169, 189, 223, 256, 294, 311, 338, 388, 446, 512 |
| Kept aside for the last test | 512 |
| Could spend | 600 runs |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `experiment.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `f2df175351`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settle-triangle.go-0.jsonl` |
| Spent | 592 runs, 52 s of the experiment; 8 were not needed |

## What it did

| Round | Step | Why | L × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 0 | first settings | to have something to fit | 8 × 5, 11 × 2, 14 × 5, 18 × 5, 24 × 5, 32 × 5, 42 × 5 | |
| 1 | first look | what do the fitted settings say of the rest of the range? | 97 × 5, 189 × 5, 446 × 5 | 4 laws and curves stand, logarithmic leads; y known to 36.3% |
| 2 | tell the laws apart | logarithmic leads only because of one setting; ruling out what would lead without it should take about 55 runs | 14 × 5, 388 × 10 | 5 laws and curves stand, logarithmic leads; y known to 43.0% |
| 3 | tell the laws apart | logarithmic leads; ruling out power should take about 25 runs | 8 × 5, 84 × 10 | 3 laws and curves stand, logarithmic leads; y known to 36.8% |
| 4 | check the range | logarithmic can be named; is that so across the whole range? | 8 × 30, 12 × 10, 18 × 15, 24 × 10, 32 × 10, 42 × 5, 56 × 10, 115 × 5, 169 × 5, 223 × 5, 311 × 5 | 2 laws and curves stand, shifted_power leads; y known to 18.0% |
| 5 | tell the laws apart | shifted_power leads; ruling out logarithmic should take about 250 runs | 8 × 30, 56 × 30, 446 × 15 | 3 laws and curves stand, logarithmic leads; y known to 17.2% |
| 6 | check the range | logarithmic can be named; is that so across the whole range? | 12 × 30, 18 × 10, 24 × 10, 32 × 5, 42 × 5, 128 × 10, 147 × 10, 256 × 5, 338 × 5 | 3 laws and curves stand, logarithmic leads; y known to 17.5% |
| 7 | check the range | logarithmic can be named; is that so across the whole range? | 8 × 20, 12 × 15 | 3 laws and curves stand, logarithmic leads; y known to 17.8% |
| 8 | check the range | logarithmic can be named; is that so across the whole range? | 8 × 75, 32 × 10 | 3 laws and curves stand, logarithmic leads; y known to 12.7% |
| 9 | check the range | logarithmic can be named; is that so across the whole range? | 12 × 15 | 3 laws and curves stand, logarithmic leads; y known to 12.4% |
| 10 | last test | logarithmic can be named; does it hold at the setting kept aside, 512? | 8 × 5, 42 × 5, 512 × 5 | 3 laws and curves stand, logarithmic leads; y known to 12.5% |
| 11 | try to break it | logarithmic can be named; but does logarithmic miss by more than 10% at 18, where the runs so far leave the most room for it? | 18 × 30 | 2 laws and curves stand, logarithmic leads; y known to 12.8% |
| 12 | try to break it | logarithmic can be named; but does logarithmic miss by more than 10% at 18, where the runs so far leave the most room for it? | 18 × 60 | 2 laws and curves stand, logarithmic leads; y known to 12.3% |

## What was measured, and y over the range

| L | Measured | Standard error | Runs | logarithmic says | 95% band |
| --- | --- | --- | --- | --- | --- |
| 8 | 25.09 | 1 | 170 | 25.48 | 23.87 to 27.09 |
| 9 | - | - | none | 27.11 | 25.57 to 28.65 |
| 11 | - | - | none | 29.89 | 28.46 to 31.32 |
| 12 | 29.77 | 1.4 | 70 | 31.1 | 29.71 to 32.48 |
| 14 | 29.9 | 3.8 | 10 | 33.23 | 31.92 to 34.54 |
| 16 | - | - | none | 35.08 | 33.83 to 36.33 |
| 18 | 37.45 | 0.96 | 120 | 36.71 | 35.5 to 37.92 |
| 21 | - | - | none | 38.85 | 37.69 to 40 |
| 24 | 39.88 | 2 | 25 | 40.7 | 39.58 to 41.81 |
| 28 | - | - | none | 42.83 | 41.74 to 43.92 |
| 32 | 46.63 | 1.7 | 30 | 44.68 | 43.61 to 45.75 |
| 37 | - | - | none | 46.69 | 45.62 to 47.76 |
| 42 | 48.75 | 2 | 20 | 48.45 | 47.38 to 49.52 |
| 49 | - | - | none | 50.58 | 49.49 to 51.67 |
| 56 | 52.42 | 1.4 | 40 | 52.43 | 51.31 to 53.55 |
| 64 | - | - | none | 54.28 | 53.13 to 55.43 |
| 70 | - | - | none | 55.52 | 54.34 to 56.7 |
| 74 | - | - | none | 56.29 | 55.09 to 57.49 |
| 84 | 59 | 2.5 | 10 | 58.05 | 56.8 to 59.29 |
| 97 | - | - | none | 60.04 | 58.73 to 61.35 |
| 115 | - | - | none | 62.4 | 61 to 63.79 |
| 128 | 66.1 | 2.4 | 10 | 63.88 | 62.43 to 65.33 |
| 147 | - | - | none | 65.8 | 64.27 to 67.32 |
| 169 | - | - | none | 67.73 | 66.12 to 69.33 |
| 189 | - | - | none | 69.28 | 67.61 to 70.95 |
| 223 | - | - | none | 71.57 | 69.8 to 73.34 |
| 256 | 69.8 | 3.2 | 5 | 73.48 | 71.62 to 75.34 |
| 294 | - | - | none | 75.4 | 73.45 to 77.35 |
| 311 | - | - | none | 76.17 | 74.19 to 78.16 |
| 338 | 80 | 3 | 5 | 77.33 | 75.28 to 79.37 |
| 388 | 76.7 | 2.2 | 10 | 79.24 | 77.1 to 81.38 |
| 446 | 81.55 | 1.5 | 20 | 81.17 | 78.93 to 83.4 |
| 512 | 80.8 | 3 | 5 | 83.08 | 80.75 to 85.41 |

The band is logarithmic's own, and holds at every setting at once if it is right.

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
| **leads** | logarithmic (listed) | a straight line in log x | a = 13.85 ± 0.32, b = -3.319 ± 1.2 | 0 | 1 | consistent (p = 0.19) |
| stands | shifted_power | a power of x added to a level | a = -351.2 ± 230, b = -0.04797 ± 0.04, c = 342.6 ± 240 | 1.25 | 1 | consistent (p = 0.13) |
|  | saturating | a level approached as x/(x + k) | - | 10.3 | 0.33 | consistent (p = 0.7) |
|  | power (listed) | a power of x | - | 52.3 | - | - |
|  | linear (listed) | a straight line in x | - | 353 | - | - |
|  | exponential (listed) | an exponential in x | - | 442 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 677 | - | - |
|  | constant (listed) | y does not depend on x | - | 1880 | - | - |

7 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## Runs that failed

| Setting | Failed | Of |
| --- | --- | --- |
| 11 | 2 | 2 |
| 97 | 5 | 5 |
| 115 | 5 | 5 |
| 147 | 10 | 10 |
| 169 | 5 | 5 |
| 189 | 5 | 5 |
| 223 | 5 | 5 |
| 311 | 5 | 5 |

## The rounds

### Round 1: first look

What line_in_inverse_root predicted (entries 6 to 15 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 97 | 53.2 | 47.7 to 58.6 | - | 0 |
| 189 | 57 | 50.9 to 63.1 | - | 0 |
| 446 | 60.4 | 53.6 to 67.1 | 83.6 | 5 |

Predictions that agreed with the new runs (p): shifted_power (0.069), logarithmic (0.54) and exponential (0.35). Rejected: line_in_inverse_root, line_in_inverse, saturating, relaxation, line_in_root, power and linear.

Runs that failed: x = 97: 5 of 5 runs gave no number; x = 189: 5 of 5 runs gave no number (raised ValueError: A wrapped triangle grid needs an even width and height (got 97 x 97): triangles alternate up/down, so an odd size breaks the pattern across the seam.).

### Round 2: tell the laws apart

What logarithmic predicted (entries 20 to 24 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 14 | 29.8 | 27.8 to 31.9 | 29.4 | 5 |
| 388 | 83.5 | 75.7 to 91.3 | 76.7 | 10 |

Predictions that agreed with the new runs (p): logarithmic (0.44), shifted_power (0.79), saturating (0.83), relaxation (0.67) and power (0.28). Rejected: none.

### Round 3: tell the laws apart

What logarithmic predicted (entries 29 to 34 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 23 | 19.7 to 26.3 | 18.6 | 5 |
| 84 | 56.7 | 54.6 to 58.8 | 59 | 10 |

Predictions that agreed with the new runs (p): logarithmic (0.32), shifted_power (0.81), saturating (0.32) and relaxation (0.04). Rejected: power and linear.

### Round 4: check the range

What logarithmic predicted (entries 39 to 42 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 22.5 | 19.6 to 25.4 | 22 | 30 |
| 12 | 28.5 | 25.9 to 31 | 35 | 10 |
| 18 | 34.4 | 32.2 to 36.6 | 39.3 | 15 |
| 24 | 38.6 | 36.6 to 40.6 | 40.7 | 10 |
| 32 | 42.8 | 41 to 44.7 | 50.3 | 10 |
| 42 | 46.8 | 45.1 to 48.6 | 51.2 | 5 |
| 56 | 51 | 49.3 to 52.7 | 50.3 | 10 |
| 115 | 61.6 | 59.6 to 63.5 | - | 0 |
| 169 | 67.2 | 65 to 69.4 | - | 0 |
| 223 | 71.3 | 68.9 to 73.7 | - | 0 |
| 311 | 76.2 | 73.4 to 78.9 | - | 0 |

Predictions that agreed with the new runs (p): shifted_power (0.056) and logarithmic (0.026). Rejected: saturating and power.

Runs that failed: x = 115: 5 of 5 runs gave no number; x = 169: 5 of 5 runs gave no number; x = 223: 5 of 5 runs gave no number; x = 311: 5 of 5 runs gave no number (raised ValueError: A wrapped triangle grid needs an even width and height (got 115 x 115): triangles alternate up/down, so an odd size breaks the pattern across the seam.).

### Round 5: tell the laws apart

What shifted_power predicted (entries 47 to 49 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 22.3 | 19.9 to 24.7 | 27.9 | 30 |
| 56 | 53.6 | 51.5 to 55.7 | 53.1 | 30 |
| 446 | 79.4 | 75.5 to 83.2 | 80.9 | 15 |

Predictions that agreed with the new runs (p): shifted_power (0.19), logarithmic (0.4) and saturating (0.2). Rejected: none.

### Round 6: check the range

What logarithmic predicted (entries 54 to 56 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 12 | 31.3 | 29.6 to 32.9 | 25.6 | 30 |
| 18 | 36.9 | 35.4 to 38.3 | 38.2 | 10 |
| 24 | 40.8 | 39.5 to 42.2 | 40.7 | 10 |
| 32 | 44.8 | 43.6 to 46.1 | 44.6 | 5 |
| 42 | 48.6 | 47.3 to 49.8 | 47.4 | 5 |
| 128 | 64 | 62.4 to 65.6 | 66.1 | 10 |
| 147 | 65.9 | 64.2 to 67.6 | - | 0 |
| 256 | 73.6 | 71.5 to 75.6 | 69.8 | 5 |
| 338 | 77.4 | 75.2 to 79.7 | 80 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.28), shifted_power (0.33) and saturating (0.33). Rejected: none.

Runs that failed: x = 147: 10 of 10 runs gave no number (raised ValueError: A wrapped triangle grid needs an even width and height (got 147 x 147): triangles alternate up/down, so an odd size breaks the pattern across the seam.).

### Round 7: check the range

What logarithmic predicted (entries 61 to 63 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 24.8 | 23.1 to 26.5 | 30.6 | 20 |
| 12 | 30.5 | 29.1 to 32 | 28.9 | 15 |

Predictions that agreed with the new runs (p): logarithmic (0.13), shifted_power (0.075) and saturating (0.22). Rejected: none.

### Round 8: check the range

What logarithmic predicted (entries 68 to 70 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 25.1 | 23.4 to 26.9 | 24.7 | 75 |
| 32 | 44.5 | 43.4 to 45.6 | 46.6 | 10 |

Predictions that agreed with the new runs (p): logarithmic (0.72), shifted_power (0.84) and saturating (0.44). Rejected: none.

### Round 9: check the range

What logarithmic predicted (entries 75 to 77 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 12 | 30.9 | 29.7 to 32.2 | 35.5 | 15 |

Predictions that agreed with the new runs (p): logarithmic (0.12), shifted_power (0.11) and saturating (0.05). Rejected: none.

### Round 10: last test

What logarithmic predicted (entries 82 to 84 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 25.5 | 24 to 26.9 | 23.4 | 5 |
| 42 | 48.5 | 47.6 to 49.5 | 48.6 | 5 |
| 512 | 83.3 | 81.4 to 85.3 | 80.8 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.84), shifted_power (0.94) and saturating (0.98). Rejected: none.

### Round 11: try to break it

What logarithmic predicted (entries 89 to 91 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 18 | 36.7 | 35.6 to 37.8 | 40.1 | 30 |

Predictions that agreed with the new runs (p): logarithmic (0.094), shifted_power (0.12) and saturating (0.014). Rejected: none.

### Round 12: try to break it

What logarithmic predicted (entries 96 to 98 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 18 | 37 | 35.9 to 38 | 35.1 | 60 |

Predictions that agreed with the new runs (p): logarithmic (0.19), shifted_power (0.13) and saturating (0.7). Rejected: none.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
