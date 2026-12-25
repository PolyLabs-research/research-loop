# How long does a soup of square.B3567-S248 take to settle, at every size of torus from 8 to 512?

**Verdict: inconclusive**

Y is known to 14.2% from 8 to 512, checked to 15.0%, not to the 10% asked for; saturating and logarithmic passed the last test at 512; to name a law would take about 365 runs (an estimate: allow 460): 350 to check the whole range and 15 for the last test; to know y to 10% would take about 1,330 runs (an estimate: allow 1,700): 965 to pin y down, 350 to check the whole range and 15 for the last test; 250 runs of what was allowed are not used. The question is not settled.

- That takes one of the laws that still stand to be right. The runs alone, whatever the law, put y within 29.3% of logarithmic at the 18 settings measured well, all at once with 95% confidence (at 11, 12, 56 and 64 too few runs were made to say as much).
- y was measured at 22 settings, the furthest neighbours a factor of 1.38 apart (8 and 11). A feature that fits between two of them would not have been seen.

![What was measured, and what is said of y over the range](settle-square.go-102.svg)

## What to test next

- **To name logarithmic**: about 365 runs (an estimate: allow 460): 350 to check the whole range and 15 for the last test, at L = 8 × 5, 11 × 210, 14 × 50, 21 × 65, 32 × 15, 42 × 5, 70 × 5, 97 × 5, 294 × 5.
- **To know y to 10% everywhere in the range**: about 1,330 runs (an estimate: allow 1,700): 965 to pin y down, 350 to check the whole range and 15 for the last test, at L = 8 × 585, 11 × 210, 14 × 50, 21 × 65, 32 × 15, 42 × 5, 49 × 250, 70 × 5, 97 × 5, 223 × 135, 294 × 5.
- **Further out**, where the laws that stand part company: at 1024 they allow anything from 370 to 409; at 2048 they allow anything from 377 to 447.

The numbers are expectations, for the case that the leading law is right. Asked again with `--again` or another limit, `lab go` goes on from here and uses every run already made.

| | |
| --- | --- |
| Question | `settle-square.go`, ledger entry 102 `20fd8fa3f430` |
| Asked | 2026-12-25T02:29:06+00:00 |
| x, y | L; settling time |
| Experiment | `/tmp/research-loop/examples/settling-times-go/experiment.py:square`; 5 runs per setting at first |
| Could choose from | 33 settings: 8, 9, 11, 12, 14, 16, 18, 21, 24, 28, 32, 37, 42, 49, 56, 64, 70, 74, 84, 97, 115, 128, 147, 169, 189, 223, 256, 294, 311, 338, 388, 446, 512 |
| Kept aside for the last test | 512 |
| Could spend | 1,500 runs |
| Wanted | a law, or y to 10% everywhere in the range |
| Laws on the question's list | constant, logarithmic, linear, power, exponential, exponential_area |
| Files watched | `experiment.py`: a change in one of them makes `lab go` check that the experiment still gives the same |
| Code | commit `f2df175351`; Python 3.12.3; kepler 0.1.0, numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settle-square.go-102.jsonl` |
| Spent | 1,250 runs, 6.11 minutes of the experiment; 250 were not used, because no way to settle it fits in that |

## What it did

| Round | Step | Why | L × runs | Afterwards |
| --- | --- | --- | --- | --- |
| 0 | first settings | to have something to fit | 8 × 5, 11 × 5, 14 × 5, 18 × 5, 24 × 5, 32 × 5, 42 × 5 | |
| 1 | first look | what do the fitted settings say of the rest of the range? | 97 × 5, 189 × 5, 446 × 5 | 13 laws and curves stand, power leads; y known only to within 79% |
| 2 | pin y down | y is known only to within 79% over the range; 15.0% should take about 830 runs | 8 × 15, 14 × 15, 32 × 15, 128 × 10, 147 × 10, 446 × 15 | 4 laws and curves stand, logarithmic leads; y known to 38.0% |
| 3 | tell the laws apart | logarithmic leads; ruling out power should take about 455 runs | 11 × 15, 128 × 30, 446 × 20 | 4 laws and curves stand, logarithmic leads; y known to 39.7% |
| 4 | tell the laws apart | logarithmic leads; ruling out power should take about 390 runs | 8 × 60, 128 × 55 | 5 laws and curves stand, logarithmic leads; y known to 32.0% |
| 5 | tell the laws apart | logarithmic leads; ruling out power should take about 455 runs | 8 × 165, 128 × 70, 446 × 15 | 5 laws and curves stand, logarithmic leads; y known to 26.6% |
| 6 | pin y down | y is known to 26.6% over the range; 20.0% should take about 390 runs | 8 × 125, 18 × 15, 338 × 5 | 5 laws and curves stand, logarithmic leads; y known to 22.4% |
| 7 | pin y down | y is known to 22.4% over the range; 20.0% should take about 215 runs | 8 × 45, 12 × 10, 18 × 25, 49 × 5, 56 × 5, 74 × 5, 388 × 5, 446 × 5 | 5 laws and curves stand, logarithmic leads; y known to 21.3% |
| 8 | pin y down | y is known to 21.3% over the range; 20.0% should take about 160 runs | 8 × 50, 49 × 15, 338 × 5, 388 × 5 | 5 laws and curves stand, logarithmic leads; y known to 19.7% |
| 9 | check the range | y is known to 19.7%; is that so across the whole range, measured to 20%? | 11 × 35, 14 × 10, 24 × 10, 42 × 5, 64 × 5, 256 × 5 | 3 laws and curves stand, saturating leads; y known to 11.2% |
| 10 | check the range | y is known to 11.2%; is that so across the whole range, measured to 15%? | 11 × 70, 14 × 30, 24 × 15, 42 × 5, 70 × 10 | 3 laws and curves stand, saturating leads; y known to 10.4% |
| 11 | last test | y is known to 10.4%; does it hold at the setting kept aside, 512? | 8 × 5, 42 × 5, 512 × 5 | 4 laws and curves stand, logarithmic leads; y known to 15.6% |
| 12 | pin y down | y is known to 15.6% over the range; 15.0% should take about 120 runs | 8 × 25, 42 × 10, 49 × 5, 74 × 15 | 3 laws and curves stand, logarithmic leads; y known to 15.7% |
| 13 | pin y down | y is known to 15.7% over the range; 15.0% should take about 5 runs | 49 × 5 | 2 laws and curves stand, logarithmic leads; y known to 13.0% |
| 14 | try to break it | y is known to 13.0%; but does logarithmic miss by more than 15% at 24, where the runs so far leave the most room for it? | 24 × 30 | 2 laws and curves stand, logarithmic leads; y known to 13.4% |
| 15 | try to break it | y is known to 13.4%; but does logarithmic miss by more than 15% at 24, where the runs so far leave the most room for it? | 24 × 60 | 2 laws and curves stand, logarithmic leads; y known to 14.2% |

## What was measured, and y over the range

| L | Measured | Standard error | Runs | logarithmic says | 95% band |
| --- | --- | --- | --- | --- | --- |
| 8 | 155.5 | 5.5 | 495 | 150 | 141 to 171.3 |
| 9 | - | - | none | 156.1 | 147.5 to 173.5 |
| 11 | 180.4 | 14 | 125 | 166.6 | 156.4 to 177.9 |
| 12 | 143 | 47 | 10 | 171.1 | 159.3 to 180 |
| 14 | 182.7 | 12 | 60 | 179.1 | 165 to 186.6 |
| 16 | - | - | none | 186.1 | 170.3 to 193.2 |
| 18 | 182.8 | 13 | 45 | 192.2 | 175.4 to 199 |
| 21 | - | - | none | 200.2 | 182.4 to 206.7 |
| 24 | 195 | 6.5 | 120 | 207.2 | 188.9 to 213.3 |
| 28 | - | - | none | 215.2 | 196.8 to 221 |
| 32 | 207.7 | 14 | 20 | 222.2 | 204 to 227.6 |
| 37 | - | - | none | 229.7 | 212.1 to 234.9 |
| 42 | 223.5 | 9.6 | 30 | 236.3 | 219.5 to 241.2 |
| 49 | 251.1 | 9 | 30 | 244.4 | 228.8 to 249 |
| 56 | 231.6 | 25 | 5 | 251.3 | 237.2 to 255.7 |
| 64 | 236.6 | 24 | 5 | 258.3 | 245.8 to 262.5 |
| 70 | 243.9 | 16 | 10 | 262.9 | 251.7 to 267 |
| 74 | 273.3 | 8.4 | 20 | 265.8 | 255.3 to 269.9 |
| 84 | - | - | none | 272.4 | 263.7 to 277.6 |
| 97 | 268.6 | 18 | 5 | 279.9 | 273.4 to 286.7 |
| 115 | - | - | none | 288.8 | 284.6 to 297.2 |
| 128 | 297.5 | 2.7 | 165 | 294.4 | 290.6 to 303.6 |
| 147 | 294.4 | 11 | 10 | 301.6 | 297.7 to 311.6 |
| 169 | - | - | none | 308.8 | 304.8 to 319.3 |
| 189 | 305.2 | 15 | 5 | 314.7 | 310.6 to 325.4 |
| 223 | - | - | none | 323.3 | 318.9 to 334 |
| 256 | 332.6 | 13 | 5 | 330.5 | 325.9 to 340.9 |
| 294 | - | - | none | 337.7 | 332.9 to 347.5 |
| 311 | - | - | none | 340.6 | 335.7 to 350.1 |
| 338 | 347.3 | 7.8 | 10 | 344.9 | 339.9 to 353.9 |
| 388 | 356.2 | 7.9 | 10 | 352.1 | 345.7 to 359.8 |
| 446 | 354.6 | 3.5 | 60 | 359.4 | 349.8 to 365.3 |
| 512 | 383.8 | 8.9 | 5 | 366.6 | 353.4 to 372.6 |

The band takes in the band of every law and curve that still stands, and holds at every setting at once if one of them is right.

## The laws and curves

| | Law | In words | Constants | Behind the best (BIC) | Fits everything measured (p) | Last predictions |
| --- | --- | --- | --- | --- | --- | --- |
| **leads** | logarithmic (listed) | a straight line in log x | a = 52.08 ± 1.3, b = 41.7 ± 6.1 | 0.975 | 0.83 | consistent (p = 0.47) |
| stands | saturating | a level approached as x/(x + k) | a = 261.8 ± 6.3, c = 134.6 ± 6.4, k = 8.811 ± 0.46 | 0 | 0.78 | consistent (p = 0.62) |
|  | relaxation | a level approached exponentially | - | 10.7 | 0.16 | consistent (p = 0.37) |
|  | power (listed) | a power of x | - | 23.5 | 0.006 | consistent (p = 0.41) |
|  | linear (listed) | a straight line in x | - | 408 | - | - |
|  | exponential (listed) | an exponential in x | - | 482 | - | - |
|  | exponential_area (listed) | an exponential in x squared | - | 756 | - | - |
|  | constant (listed) | y does not depend on x | - | 1720 | - | - |

6 more curves were fitted and are further behind.

A law stands when it fits everything measured, against the runs' own scatter (p of 0.01 or more, from its lack of fit and from the largest sum of misses over neighbouring settings), and is within 10 BIC points of the best that does. The leader is the simplest of those that do equally well. A curve with more constants than the leader does not keep it from being named when, over the settings measured, the two can no longer differ in practice.

## The rounds

### Round 1: first look

What constant predicted (entries 108 to 119 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 97 | 215 | 182 to 248 | 269 | 5 |
| 189 | 215 | 182 to 248 | 305 | 5 |
| 446 | 215 | 182 to 248 | 343 | 5 |

Predictions that agreed with the new runs (p): power (0.97), logarithmic (0.9), line_in_root (0.95), line_in_inverse_root (0.4), linear (0.64), exponential (0.94), line_in_three_halves (0.36), line_in_inverse (0.11), line_in_square (0.24) and line_in_cube (0.14). Rejected: constant and exponential_area.

### Round 2: pin y down

What power predicted (entries 124 to 137 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 188 | 152 to 224 | 102 | 15 |
| 14 | 205 | 172 to 237 | 179 | 15 |
| 32 | 232 | 205 to 259 | 193 | 15 |
| 128 | 285 | 266 to 303 | 309 | 10 |
| 147 | 291 | 273 to 309 | 294 | 10 |
| 446 | 343 | 314 to 372 | 355 | 15 |

Predictions that agreed with the new runs (p): logarithmic (0.064), relaxation (0.029), saturating (0.053) and shifted_power (0.085). Rejected: power, line_in_root, linear, exponential, line_in_inverse_root, line_in_three_halves, line_in_square, exponential_area, line_in_cube and constant.

### Round 3: tell the laws apart

What logarithmic predicted (entries 142 to 145 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 168 | 148 to 188 | 138 | 15 |
| 128 | 291 | 284 to 298 | 300 | 30 |
| 446 | 354 | 345 to 363 | 371 | 20 |

Predictions that agreed with the new runs (p): logarithmic (0.11), saturating (0.082), relaxation (0.065) and power (0.055). Rejected: none.

### Round 4: tell the laws apart

What logarithmic predicted (entries 150 to 153 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 144 | 124 to 164 | 167 | 60 |
| 128 | 295 | 288 to 301 | 289 | 55 |

Predictions that agreed with the new runs (p): logarithmic (0.22), saturating (0.45), relaxation (0.52) and power (0.94). Rejected: none.

### Round 5: tell the laws apart

What logarithmic predicted (entries 158 to 162 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 148 | 131 to 164 | 156 | 165 |
| 128 | 294 | 289 to 299 | 301 | 70 |
| 446 | 360 | 353 to 367 | 336 | 15 |

Predictions that agreed with the new runs (p): none. Rejected: logarithmic, saturating, shifted_power, relaxation and power.

### Round 6: pin y down

What logarithmic predicted (entries 167 to 171 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 152 | 133 to 172 | 162 | 125 |
| 18 | 193 | 176 to 210 | 195 | 15 |
| 338 | 341 | 326 to 355 | 352 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.94), saturating (0.95), power (0.96), shifted_power (0.95) and relaxation (0.95). Rejected: none.

### Round 7: pin y down

What logarithmic predicted (entries 176 to 180 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 154 | 138 to 170 | 140 | 45 |
| 12 | 174 | 159 to 190 | 143 | 10 |
| 18 | 195 | 180 to 209 | 171 | 25 |
| 49 | 245 | 232 to 257 | 271 | 5 |
| 56 | 252 | 239 to 264 | 232 | 5 |
| 74 | 266 | 254 to 278 | 255 | 5 |
| 388 | 349 | 335 to 362 | 355 | 5 |
| 446 | 356 | 342 to 369 | 354 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.9), saturating (0.87), shifted_power (0.9), power (0.79) and relaxation (0.76). Rejected: none.

### Round 8: pin y down

What logarithmic predicted (entries 185 to 189 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 151 | 137 to 165 | 152 | 50 |
| 49 | 244 | 233 to 255 | 242 | 15 |
| 338 | 342 | 331 to 354 | 342 | 5 |
| 388 | 349 | 338 to 361 | 357 | 5 |

Predictions that agreed with the new runs (p): logarithmic (1), saturating (0.98), shifted_power (1), relaxation (0.9) and power (0.98). Rejected: none.

### Round 9: check the range

What logarithmic predicted (entries 194 to 198 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 167 | 155 to 179 | 116 | 35 |
| 14 | 179 | 168 to 191 | 134 | 10 |
| 24 | 207 | 196 to 218 | 174 | 10 |
| 42 | 236 | 226 to 246 | 220 | 5 |
| 64 | 257 | 248 to 267 | 237 | 5 |
| 256 | 328 | 319 to 338 | 333 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.64), saturating (0.84), shifted_power (0.66), relaxation (0.86) and power (0.63). Rejected: none.

### Round 10: check the range

What saturating predicted (entries 203 to 205 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 11 | 162 | 153 to 170 | 220 | 70 |
| 14 | 170 | 162 to 178 | 201 | 30 |
| 24 | 193 | 187 to 199 | 171 | 15 |
| 42 | 224 | 218 to 230 | 208 | 5 |
| 70 | 257 | 252 to 263 | 244 | 10 |

Predictions that agreed with the new runs (p): saturating (0.02), relaxation (0.03) and logarithmic (0.02). Rejected: none.

### Round 11: last test

What saturating predicted (entries 210 to 213 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 158 | 149 to 168 | 144 | 5 |
| 42 | 225 | 220 to 231 | 250 | 5 |
| 512 | 360 | 354 to 367 | 384 | 5 |

Predictions that agreed with the new runs (p): saturating (0.054), relaxation (0.012), logarithmic (0.2) and power (0.59). Rejected: none.

### Round 12: pin y down

What logarithmic predicted (entries 218 to 222 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 8 | 151 | 143 to 159 | 144 | 25 |
| 42 | 237 | 233 to 241 | 225 | 10 |
| 49 | 245 | 241 to 249 | 262 | 5 |
| 74 | 266 | 263 to 270 | 280 | 15 |

Predictions that agreed with the new runs (p): saturating (0.19), logarithmic (0.52), shifted_power (0.45), relaxation (0.027) and power (0.12). Rejected: none.

### Round 13: pin y down

What logarithmic predicted (entries 227 to 230 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 49 | 245 | 241 to 249 | 246 | 5 |

Predictions that agreed with the new runs (p): logarithmic (0.97), saturating (0.64), relaxation (0.43) and power (0.79). Rejected: none.

### Round 14: try to break it

What logarithmic predicted (entries 235 to 238 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 24 | 208 | 203 to 214 | 199 | 30 |

Predictions that agreed with the new runs (p): logarithmic (0.47), saturating (0.85), relaxation (0.61) and power (0.43). Rejected: none.

### Round 15: try to break it

What logarithmic predicted (entries 243 to 246 hold every law's predictions):

| Setting | Predicted | 95% band | Measured, these runs alone | Runs |
| --- | --- | --- | --- | --- |
| 24 | 208 | 203 to 213 | 201 | 60 |

Predictions that agreed with the new runs (p): saturating (0.62), logarithmic (0.47), relaxation (0.37) and power (0.41). Rejected: none.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
