# How long does a soup of square.B3567-S248 take to settle, at every size of torus from 8 to 512?

**Verdict: found**: saturating

saturating (a level approached as x/(x + k): a stand-in curve, not on the question's list, so a description with no reason behind it) fits everything measured, and every law or curve as simple is ruled out; it passed the last test at 294. Whichever law or curve that still stands is right, y is known to 5.1% anywhere from 8 to 512. One law is named. It has earned that on the runs below; it is not proved.

- `y = c + a*x/(x + k**2)` (a level approached as x/(x + k)), with a = 255.8 ± 4.3, c = 145.4 ± 4.4, k = 9.383 ± 0.39.
- That takes saturating to be right. The runs alone, whatever the law, put y within 24.6% of saturating at the 21 settings measured well, all at once with 95% confidence (at 12, 21, 37, 56 and 64 too few runs were made to say as much).
- y was measured at 26 settings, the furthest neighbours a factor of 1.38 apart (8 and 11). A feature that fits between two of them would not have been seen.
- Nothing was measured beyond 512. If saturating goes on, y at 1024 is 381 (375 to 387).

![What was measured, and what is said of y over the range](settle-square.go-250.svg)

| | |
| --- | --- |
| Question | `settle-square.go`, ledger entry 250 `976b2fb6989b` |
| Asked | 2026-12-25T02:35:44+00:00 |
| x, y | L; settling time |
| Experiment | `/tmp/research-loop/examples/settling-times-go/experiment.py:square`; 5 runs per setting at first |
| Could choose from | 33 settings: 8, 9, 11, 12, 14, 16, 18, 21, 24, 28, 32, 37, 42, 49, 56, 64, 70, 74, 84, 97, 115, 128, 147, 169, 189, 223, 256, 294, 311, 338, 388, 446, 512 |
| Could spend | 3,200 runs |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `experiment.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `f2df175351`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settle-square.go-250.jsonl` |
| Spent | 1,738 runs, 6.84 minutes of the experiment; 1,462 were not needed |

## What it did

Taken over from earlier questions about the same experiment: 1,250 runs at 22 settings.

To see that it is still the same experiment, 3 runs were made again: all came out as before.

| Round | Step | Why | L × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 1 | check the range | logarithmic can be named; is that so across the whole range? | 11 × 210, 14 × 50, 21 × 10, 32 × 15, 70 × 5, 97 × 5 | 4 laws and curves stand, saturating leads; y known to 12.6% |
| 2 | tell the laws apart | saturating leads; ruling out logarithmic, shifted_power and relaxation should take about 335 runs | 37 × 10, 42 × 20, 223 × 10, 256 × 15, 512 × 15 | 3 laws and curves stand, saturating leads; y known to 12.9% |
| 3 | tell the laws apart | saturating leads; ruling out logarithmic and shifted_power should take about 390 runs | 42 × 90, 223 × 30, 512 × 40 | 2 laws and curves stand, saturating leads; y known to 13.1% |
| 4 | tell the laws apart | saturating leads; ruling out logarithmic should take about 160 runs | 42 × 35, 256 × 45 | one law stands, saturating leads; y known to 6.6% |
| 5 | check the range | saturating can be named; is that so across the whole range? | 14 × 40, 18 × 40 | one law stands, saturating leads; y known to 6.4% |
| 6 | last test | saturating can be named; does it hold at the setting kept aside, 294? | 8 × 5, 42 × 5, 294 × 5 | one law stands, saturating leads; y known to 6.4% |
| 7 | try to break it | saturating can be named; but does saturating miss by more than 10% at 11 and 49, where the runs so far leave the most room for it? | 11 × 335, 49 × 30 | one law stands, saturating leads; y known to 5.9% |
| 8 | try to break it | saturating can be named; but does saturating miss by more than 10% at 11, where the runs so far leave the most room for it? | 11 × 670 | one law stands, saturating leads; y known to 5.1% |

## What was measured, and y over the range

| L | Measured | Standard error | Runs | saturating says | 95% band |
| --- | --- | --- | --- | --- | --- |
| 8 | 155.9 | 5.5 | 500 | 166.7 | 158.1 to 175.2 |
| 9 | - | - | none | 169.1 | 160.9 to 177.2 |
| 11 | 182.6 | 4.1 | 1,340 | 173.8 | 166.3 to 181.3 |
| 12 | 143 | 51 | 10 | 176 | 168.8 to 183.2 |
| 14 | 182.3 | 8.9 | 150 | 180.4 | 173.8 to 187.1 |
| 16 | - | - | none | 184.7 | 178.5 to 190.9 |
| 18 | 180.5 | 9.4 | 85 | 188.8 | 182.9 to 194.6 |
| 21 | 206.8 | 33 | 10 | 194.6 | 189.2 to 200 |
| 24 | 195 | 6.5 | 120 | 200.1 | 195 to 205.3 |
| 28 | - | - | none | 207.1 | 202.1 to 212 |
| 32 | 201.9 | 9.6 | 35 | 213.5 | 208.7 to 218.4 |
| 37 | 226.7 | 20 | 10 | 221 | 216.2 to 225.9 |
| 42 | 227.2 | 3.4 | 180 | 228 | 223 to 232.9 |
| 49 | 248.2 | 7 | 60 | 236.8 | 231.7 to 241.9 |
| 56 | 231.6 | 26 | 5 | 244.8 | 239.6 to 250.1 |
| 64 | 236.6 | 25 | 5 | 253 | 247.7 to 258.4 |
| 70 | 248.6 | 13 | 15 | 258.7 | 253.3 to 264.1 |
| 74 | 273.3 | 7.9 | 20 | 262.2 | 256.8 to 267.6 |
| 84 | - | - | none | 270.3 | 264.9 to 275.7 |
| 97 | 278.4 | 11 | 10 | 279.4 | 274.2 to 284.7 |
| 115 | - | - | none | 290.2 | 285.2 to 295.3 |
| 128 | 297.5 | 2.7 | 165 | 296.9 | 292.1 to 301.8 |
| 147 | 294.4 | 10 | 10 | 305.3 | 300.8 to 309.9 |
| 169 | - | - | none | 313.5 | 309.3 to 317.8 |
| 189 | 305.2 | 15 | 5 | 319.9 | 315.8 to 323.9 |
| 223 | 326.6 | 4.7 | 40 | 328.8 | 324.9 to 332.6 |
| 256 | 336.1 | 3.3 | 65 | 335.7 | 331.8 to 339.6 |
| 294 | 347.4 | 12 | 5 | 342.2 | 338.1 to 346.3 |
| 311 | - | - | none | 344.7 | 340.5 to 348.9 |
| 338 | 347.3 | 7.4 | 10 | 348.3 | 343.9 to 352.7 |
| 388 | 356.2 | 8.3 | 10 | 353.9 | 348.9 to 358.8 |
| 446 | 354.6 | 3.6 | 60 | 359 | 353.5 to 364.5 |
| 512 | 367.5 | 3.3 | 60 | 363.6 | 357.6 to 369.7 |

The band takes in the band of every law and curve that still stands, and holds at every setting at once if one of them is right.

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
| **leads** | saturating | a level approached as x/(x + k) | a = 255.8 ± 4.3, c = 145.4 ± 4.4, k = 9.383 ± 0.39 | 0 | 0.41 | consistent (p = 0.14) |
|  | shifted_power | a power of x added to a level | - | 17.6 | 0.028 | consistent (p = 0.05) |
|  | relaxation | a level approached exponentially | - | 17.7 | 0.025 | - |
|  | logarithmic (listed) | a straight line in log x | - | 18.6 | 0.013 | consistent (p = 0.015) |
|  | power (listed) | a power of x | - | 36.9 | - | - |
|  | linear (listed) | a straight line in x | - | 718 | - | - |
|  | exponential (listed) | an exponential in x | - | 909 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 1620 | - | - |
|  | constant (listed) | y does not depend on x | - | 3540 | - | - |

6 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: check the range

What logarithmic predicted (entries 252 to 255 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 167 | 160 to 173 | 199 | 210 |
| 14 | 179 | 173 to 185 | 175 | 50 |
| 21 | 200 | 195 to 205 | 207 | 10 |
| 32 | 222 | 218 to 227 | 194 | 15 |
| 70 | 263 | 260 to 266 | 258 | 5 |
| 97 | 280 | 277 to 283 | 288 | 5 |

Predictions that agreed with the new runs (p): saturating (0.16), logarithmic (0.084), relaxation (0.28) and power (0.36). Rejected: none.

### Round 2: tell the laws apart

What saturating predicted (entries 260 to 264 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 37 | 220 | 215 to 224 | 227 | 10 |
| 42 | 227 | 222 to 231 | 233 | 20 |
| 223 | 329 | 325 to 332 | 315 | 10 |
| 256 | 335 | 332 to 339 | 331 | 15 |
| 512 | 363 | 356 to 369 | 371 | 15 |

Predictions that agreed with the new runs (p): saturating (0.38), logarithmic (0.88), shifted_power (0.94), relaxation (0.023) and power (0.96). Rejected: none.

### Round 3: tell the laws apart

What saturating predicted (entries 269 to 272 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 42 | 227 | 223 to 231 | 227 | 90 |
| 223 | 328 | 325 to 331 | 330 | 30 |
| 512 | 362 | 356 to 367 | 364 | 40 |

Predictions that agreed with the new runs (p): saturating (0.95), logarithmic (0.15), shifted_power (0.15) and power (0.015). Rejected: none.

### Round 4: tell the laws apart

What saturating predicted (entries 277 to 279 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 42 | 227 | 223 to 231 | 226 | 35 |
| 256 | 335 | 332 to 338 | 338 | 45 |

Predictions that agreed with the new runs (p): saturating (0.81), logarithmic (0.067) and shifted_power (0.065). Rejected: none.

### Round 5: check the range

What saturating predicted (entries 284 to 286 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 14 | 177 | 171 to 183 | 191 | 40 |
| 18 | 186 | 181 to 191 | 178 | 40 |

Predictions that agreed with the new runs (p): saturating (0.63), logarithmic (0.49) and shifted_power (0.5). Rejected: none.

### Round 6: last test

What saturating predicted (entries 291 to 293 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 163 | 155 to 170 | 196 | 5 |
| 42 | 227 | 223 to 230 | 245 | 5 |
| 294 | 342 | 339 to 345 | 347 | 5 |

Predictions that agreed with the new runs (p): saturating (0.71), logarithmic (0.58) and shifted_power (0.61). Rejected: none.

### Round 7: try to break it

What saturating predicted (entries 298 to 300 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 170 | 164 to 177 | 176 | 335 |
| 49 | 236 | 232 to 240 | 245 | 30 |

Predictions that agreed with the new runs (p): saturating (0.59), logarithmic (0.41) and shifted_power (0.57). Rejected: none.

### Round 8: try to break it

What saturating predicted (entries 305 to 307 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 171 | 166 to 177 | 181 | 670 |

Predictions that agreed with the new runs (p): saturating (0.14), logarithmic (0.015) and shifted_power (0.05). Rejected: none.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
