# How does the time a random soup takes to settle grow with the torus, for eight rules on four lattices?

**Verdict: none fits**

every candidate's held-out predictions were rejected over all the groups (p < 0.01); the closest, logarithmic, came within 18.9% of every held-out setting's true value (95%, every law at once).

| | |
| --- | --- |
| Question | `settling-times-linear`, ledger entry 123 `6c733d17610e` |
| Asked | 2026-11-30T15:50:16+00:00 |
| Groups | hexagon.B1-S126, hexagon.B134-S01345, square.B3567-S248, square.B358-S034, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12, triangle-edge.B123-S012, triangle-edge.B23-S013, pooled to find the law |
| x, y | L; settling time |
| Experiment | the table `/home/michael/Documents/dev/research-loop/examples/settling-times/settling.csv`; every row at each setting |
| Laws considered | constant, logarithmic, linear, power, exponential, exponential_area |
| Code | commit `52896d6b42` (with uncommitted changes); Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settling-times-linear.hexagon.B1-S126-123.jsonl`, `records/settling-times-linear.hexagon.B134-S01345-123.jsonl`, `records/settling-times-linear.square.B3567-S248-123.jsonl`, `records/settling-times-linear.square.B358-S034-123.jsonl`, `records/settling-times-linear.triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11-123.jsonl`, `records/settling-times-linear.triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12-123.jsonl`, `records/settling-times-linear.triangle-edge.B123-S012-123.jsonl`, `records/settling-times-linear.triangle-edge.B23-S013-123.jsonl` |
| Questions in this ledger | 4 (this was number 4); every one asked is counted, since asking many questions turns up chance fits |
| Runs of the experiment | 0 |

## The fit settings

Group hexagon.B1-S126:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 13.8 | 5.46 | 0 |  |
| 12 | 40 | 16.2 | 4.33 | 0 |  |
| 16 | 40 | 19.3 | 4.54 | 0 |  |
| 24 | 40 | 21.4 | 4.28 | 0 |  |
| 32 | 40 | 22.9 | 4.24 | 0 |  |
| 48 | 40 | 25.9 | 3.41 | 0 |  |
| 64 | 40 | 28.8 | 4.28 | 0 |  |

Group hexagon.B134-S01345:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 9.57 | 4.08 | 0 |  |
| 12 | 40 | 12.6 | 5.32 | 0 |  |
| 16 | 40 | 13.1 | 3.97 | 0 |  |
| 24 | 40 | 16.3 | 4.03 | 0 |  |
| 32 | 40 | 17.3 | 3.88 | 0 |  |
| 48 | 40 | 21.1 | 4.68 | 0 |  |
| 64 | 40 | 24.5 | 5.28 | 0 |  |

Group square.B3567-S248:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 173 | 159 | 0 |  |
| 12 | 40 | 190 | 138 | 0 |  |
| 16 | 40 | 168 | 72.8 | 0 |  |
| 24 | 40 | 195 | 66.1 | 0 |  |
| 32 | 40 | 195 | 52 | 0 |  |
| 48 | 40 | 223 | 42 | 0 |  |
| 64 | 40 | 262 | 39.7 | 0 |  |

Group square.B358-S034:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 81.3 | 67.7 | 0 |  |
| 12 | 40 | 89.2 | 53 | 0 |  |
| 16 | 40 | 102 | 43.8 | 0 |  |
| 24 | 40 | 100 | 29.2 | 0 |  |
| 32 | 40 | 110 | 23.3 | 0 |  |
| 48 | 40 | 132 | 22.4 | 0 |  |
| 64 | 40 | 139 | 16.5 | 0 |  |

Group triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 35.7 | 31.9 | 0 |  |
| 12 | 40 | 26.8 | 8.4 | 0 |  |
| 16 | 40 | 27 | 6.45 | 0 |  |
| 24 | 40 | 31.5 | 5.53 | 0 |  |
| 32 | 40 | 33.6 | 5.94 | 0 |  |
| 48 | 40 | 38.1 | 5.67 | 0 |  |
| 64 | 40 | 40 | 3.49 | 0 |  |

Group triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 36.5 | 24.7 | 0 |  |
| 12 | 40 | 61.4 | 33.3 | 0 |  |
| 16 | 40 | 61.6 | 29.9 | 0 |  |
| 24 | 40 | 80.8 | 25.5 | 0 |  |
| 32 | 40 | 88.2 | 20.4 | 0 |  |
| 48 | 40 | 99.2 | 19.1 | 0 |  |
| 64 | 40 | 116 | 18.8 | 0 |  |

Group triangle-edge.B123-S012:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 20.7 | 11.2 | 0 |  |
| 12 | 40 | 30.6 | 12.8 | 0 |  |
| 16 | 40 | 34.4 | 8.37 | 0 |  |
| 24 | 40 | 40.6 | 9.74 | 0 |  |
| 32 | 40 | 45.5 | 8.98 | 0 |  |
| 48 | 40 | 49.9 | 6.85 | 0 |  |
| 64 | 40 | 56.3 | 6.96 | 0 |  |

Group triangle-edge.B23-S013:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 40 | 17.9 | 7.85 | 0 |  |
| 12 | 40 | 22.7 | 7.03 | 0 |  |
| 16 | 40 | 25.6 | 6.33 | 0 |  |
| 24 | 40 | 27.9 | 5.57 | 0 |  |
| 32 | 40 | 30.5 | 4.11 | 0 |  |
| 48 | 40 | 33 | 3.59 | 0 |  |
| 64 | 40 | 34.8 | 3.72 | 0 |  |

## Round 1: none fits

### Each law fitted to every group at once (linear space)

best fit by BIC: logarithmic (r2=0.8653). Every group has constants of its own; the errors are made from all the groups' runs.

| Law | ΔBIC | Constants fitted | R² | Eligible |
| --- | --- | --- | --- | --- |
| logarithmic | 0 | 16 | 0.8653 | yes |
| power | 6.8 | 16 | 0.8785 | yes |
| linear | 85 | 16 | 0.9072 | yes |
| exponential | 140 | 16 | 0.8919 | yes |
| exponential_area | 340 | 16 | 0.8327 | yes |
| constant | 1800 | 8 | 0 | yes |

Scatter of the runs: a level of variance for each group, and a variance that goes as the setting's mean to the power -1.1.

Held-out settings chosen, the same in every group: L = 128, 256, 512, where logarithmic, power disagree most over the groups.

Can these settings decide between logarithmic and power? Yes, in expectation: a BIC difference of 12 over every group's settings, against a margin of 10.

### Predictions, recorded before any group's run (entries from 147) started

| Law | Group | L | Predicted | 95% band | Entry |
| --- | --- | --- | --- | --- | --- |
| logarithmic | hexagon.B1-S126 | 128 | 33.1 | 31.8 to 34.4 | 141 `21ed0792f686` |
| logarithmic | hexagon.B1-S126 | 256 | 38 | 36.2 to 39.8 | 141 `21ed0792f686` |
| logarithmic | hexagon.B1-S126 | 512 | 42.9 | 40.5 to 45.2 | 141 `21ed0792f686` |
| logarithmic | hexagon.B134-S01345 | 128 | 28 | 26.6 to 29.4 | 141 `21ed0792f686` |
| logarithmic | hexagon.B134-S01345 | 256 | 32.7 | 30.8 to 34.6 | 141 `21ed0792f686` |
| logarithmic | hexagon.B134-S01345 | 512 | 37.4 | 34.9 to 39.9 | 141 `21ed0792f686` |
| logarithmic | square.B3567-S248 | 128 | 264 | 238 to 290 | 141 `21ed0792f686` |
| logarithmic | square.B3567-S248 | 256 | 290 | 254 to 325 | 141 `21ed0792f686` |
| logarithmic | square.B3567-S248 | 512 | 315 | 269 to 361 | 141 `21ed0792f686` |
| logarithmic | square.B358-S034 | 128 | 155 | 144 to 166 | 141 `21ed0792f686` |
| logarithmic | square.B358-S034 | 256 | 174 | 159 to 189 | 141 `21ed0792f686` |
| logarithmic | square.B358-S034 | 512 | 193 | 173 to 213 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 40.6 | 36.6 to 44.6 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 43.6 | 38.1 to 49.1 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 46.6 | 39.6 to 53.5 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 138 | 130 to 145 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 162 | 152 to 173 | 141 `21ed0792f686` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 186 | 173 to 200 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B123-S012 | 128 | 67.3 | 64.5 to 70 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B123-S012 | 256 | 78.4 | 74.5 to 82.3 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B123-S012 | 512 | 89.6 | 84.5 to 94.7 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B23-S013 | 128 | 40.9 | 39.3 to 42.5 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B23-S013 | 256 | 46.3 | 44.1 to 48.6 | 141 `21ed0792f686` |
| logarithmic | triangle-edge.B23-S013 | 512 | 51.8 | 48.9 to 54.7 | 141 `21ed0792f686` |
| power | hexagon.B1-S126 | 128 | 36.3 | 34.4 to 38.3 | 142 `3aa266b55d92` |
| power | hexagon.B1-S126 | 256 | 45.7 | 42.1 to 49.3 | 142 `3aa266b55d92` |
| power | hexagon.B1-S126 | 512 | 57.4 | 51.4 to 63.4 | 142 `3aa266b55d92` |
| power | hexagon.B134-S01345 | 128 | 32.5 | 30.2 to 34.8 | 142 `3aa266b55d92` |
| power | hexagon.B134-S01345 | 256 | 43.7 | 39 to 48.5 | 142 `3aa266b55d92` |
| power | hexagon.B134-S01345 | 512 | 58.8 | 50.2 to 67.4 | 142 `3aa266b55d92` |
| power | square.B3567-S248 | 128 | 277 | 244 to 310 | 142 `3aa266b55d92` |
| power | square.B3567-S248 | 256 | 318 | 264 to 371 | 142 `3aa266b55d92` |
| power | square.B3567-S248 | 512 | 364 | 284 to 443 | 142 `3aa266b55d92` |
| power | square.B358-S034 | 128 | 166 | 150 to 181 | 142 `3aa266b55d92` |
| power | square.B358-S034 | 256 | 199 | 172 to 225 | 142 `3aa266b55d92` |
| power | square.B358-S034 | 512 | 238 | 197 to 280 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 42.1 | 37.3 to 46.8 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 46.4 | 39 to 53.7 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 51.1 | 40.7 to 61.6 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 159 | 146 to 172 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 217 | 190 to 244 | 142 `3aa266b55d92` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 296 | 246 to 345 | 142 `3aa266b55d92` |
| power | triangle-edge.B123-S012 | 128 | 75.6 | 71 to 80.1 | 142 `3aa266b55d92` |
| power | triangle-edge.B123-S012 | 256 | 99.5 | 90.6 to 109 | 142 `3aa266b55d92` |
| power | triangle-edge.B123-S012 | 512 | 131 | 115 to 147 | 142 `3aa266b55d92` |
| power | triangle-edge.B23-S013 | 128 | 43.5 | 41.2 to 45.8 | 142 `3aa266b55d92` |
| power | triangle-edge.B23-S013 | 256 | 52.8 | 48.8 to 56.8 | 142 `3aa266b55d92` |
| power | triangle-edge.B23-S013 | 512 | 64.1 | 57.6 to 70.6 | 142 `3aa266b55d92` |
| linear | hexagon.B1-S126 | 128 | 45.7 | 43.2 to 48.3 | 143 `5528c0c67080` |
| linear | hexagon.B1-S126 | 256 | 77.5 | 71.6 to 83.4 | 143 `5528c0c67080` |
| linear | hexagon.B1-S126 | 512 | 141 | 128 to 154 | 143 `5528c0c67080` |
| linear | hexagon.B134-S01345 | 128 | 41 | 38.3 to 43.7 | 143 `5528c0c67080` |
| linear | hexagon.B134-S01345 | 256 | 72.9 | 66.6 to 79.2 | 143 `5528c0c67080` |
| linear | hexagon.B134-S01345 | 512 | 137 | 123 to 150 | 143 `5528c0c67080` |
| linear | square.B3567-S248 | 128 | 348 | 297 to 399 | 143 `5528c0c67080` |
| linear | square.B3567-S248 | 256 | 539 | 422 to 657 | 143 `5528c0c67080` |
| linear | square.B3567-S248 | 512 | 921 | 670 to 1170 | 143 `5528c0c67080` |
| linear | square.B358-S034 | 128 | 208 | 186 to 230 | 143 `5528c0c67080` |
| linear | square.B358-S034 | 256 | 338 | 288 to 388 | 143 `5528c0c67080` |
| linear | square.B358-S034 | 512 | 598 | 490 to 706 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 52.1 | 44.1 to 60.1 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 76.6 | 58.2 to 94.9 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 125 | 86.2 to 165 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 200 | 185 to 214 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 358 | 324 to 392 | 143 `5528c0c67080` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 675 | 601 to 748 | 143 `5528c0c67080` |
| linear | triangle-edge.B123-S012 | 128 | 95 | 89.6 to 100 | 143 `5528c0c67080` |
| linear | triangle-edge.B123-S012 | 256 | 167 | 154 to 179 | 143 `5528c0c67080` |
| linear | triangle-edge.B123-S012 | 512 | 310 | 283 to 337 | 143 `5528c0c67080` |
| linear | triangle-edge.B23-S013 | 128 | 53.9 | 50.7 to 57.1 | 143 `5528c0c67080` |
| linear | triangle-edge.B23-S013 | 256 | 88.2 | 80.8 to 95.6 | 143 `5528c0c67080` |
| linear | triangle-edge.B23-S013 | 512 | 157 | 141 to 173 | 143 `5528c0c67080` |
| exponential | hexagon.B1-S126 | 128 | 58.8 | 52.9 to 64.8 | 144 `65dca3037c7c` |
| exponential | hexagon.B1-S126 | 256 | 227 | 170 to 283 | 144 `65dca3037c7c` |
| exponential | hexagon.B1-S126 | 512 | 3360 | 1530 to 5190 | 144 `65dca3037c7c` |
| exponential | hexagon.B134-S01345 | 128 | 60.5 | 52.3 to 68.7 | 144 `65dca3037c7c` |
| exponential | hexagon.B134-S01345 | 256 | 344 | 227 to 460 | 144 `65dca3037c7c` |
| exponential | hexagon.B134-S01345 | 512 | 11100 | 2760 to 19400 | 144 `65dca3037c7c` |
| exponential | square.B3567-S248 | 128 | 407 | 315 to 499 | 144 `65dca3037c7c` |
| exponential | square.B3567-S248 | 256 | 1030 | 480 to 1580 | 144 `65dca3037c7c` |
| exponential | square.B3567-S248 | 512 | 6610 | -1050 to 14300 | 144 `65dca3037c7c` |
| exponential | square.B358-S034 | 128 | 252 | 208 to 297 | 144 `65dca3037c7c` |
| exponential | square.B358-S034 | 256 | 773 | 447 to 1100 | 144 `65dca3037c7c` |
| exponential | square.B358-S034 | 512 | 7250 | 586 to 13900 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 57.8 | 45.1 to 70.4 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 119 | 57.8 to 180 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 505 | -55.5 to 1070 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 294 | 249 to 338 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 1720 | 1060 to 2380 | 144 `65dca3037c7c` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 58800 | 8850 to 109000 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B123-S012 | 128 | 130 | 116 to 145 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B123-S012 | 256 | 628 | 451 to 804 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B123-S012 | 512 | 14600 | 5540 to 23600 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B23-S013 | 128 | 64.4 | 57.9 to 70.9 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B23-S013 | 256 | 197 | 149 to 245 | 144 `65dca3037c7c` |
| exponential | triangle-edge.B23-S013 | 512 | 1850 | 873 to 2830 | 144 `65dca3037c7c` |
| exponential_area | hexagon.B1-S126 | 128 | 147 | 117 to 176 | 145 `301e7049f4a6` |
| exponential_area | hexagon.B1-S126 | 256 | 81500 | 8390 to 155000 | 145 `301e7049f4a6` |
| exponential_area | hexagon.B1-S126 | 512 | 7.75e+15 | -2.08e+16 to 3.63e+16 | 145 `301e7049f4a6` |
| exponential_area | hexagon.B134-S01345 | 128 | 198 | 145 to 251 | 145 `301e7049f4a6` |
| exponential_area | hexagon.B134-S01345 | 256 | 696000 | -144000 to 1.54e+06 | 145 `301e7049f4a6` |
| exponential_area | hexagon.B134-S01345 | 512 | 1.06e+20 | -4.21e+20 to 6.33e+20 | 145 `301e7049f4a6` |
| exponential_area | square.B3567-S248 | 128 | 862 | 475 to 1250 | 145 `301e7049f4a6` |
| exponential_area | square.B3567-S248 | 256 | 99900 | -96300 to 296000 | 145 `301e7049f4a6` |
| exponential_area | square.B3567-S248 | 512 | 1.8e+13 | -1.27e+14 to 1.63e+14 | 145 `301e7049f4a6` |
| exponential_area | square.B358-S034 | 128 | 557 | 361 to 753 | 145 `301e7049f4a6` |
| exponential_area | square.B358-S034 | 256 | 118000 | -64600 to 301000 | 145 `301e7049f4a6` |
| exponential_area | square.B358-S034 | 512 | 2.39e+14 | -1.27e+15 to 1.75e+15 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 104 | 57.9 to 150 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 4280 | -3950 to 12500 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 1.22e+10 | -8.36e+10 to 1.08e+11 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 948 | 664 to 1230 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 3.41e+06 | -1.2e+06 to 8.02e+06 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 5.7e+20 | -2.61e+21 to 3.75e+21 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B123-S012 | 128 | 366 | 284 to 447 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B123-S012 | 256 | 519000 | -559 to 1.04e+06 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B123-S012 | 512 | 2.1e+18 | -6.56e+18 to 1.08e+19 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B23-S013 | 128 | 133 | 106 to 160 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B23-S013 | 256 | 23000 | 2590 to 43500 | 145 `301e7049f4a6` |
| exponential_area | triangle-edge.B23-S013 | 512 | 2.04e+13 | -5.38e+13 to 9.46e+13 | 145 `301e7049f4a6` |
| constant | hexagon.B1-S126 | 128 | 21.2 | 20.7 to 21.7 | 146 `99b20b6a1548` |
| constant | hexagon.B1-S126 | 256 | 21.2 | 20.7 to 21.7 | 146 `99b20b6a1548` |
| constant | hexagon.B1-S126 | 512 | 21.2 | 20.7 to 21.7 | 146 `99b20b6a1548` |
| constant | hexagon.B134-S01345 | 128 | 16.4 | 15.8 to 16.9 | 146 `99b20b6a1548` |
| constant | hexagon.B134-S01345 | 256 | 16.4 | 15.8 to 16.9 | 146 `99b20b6a1548` |
| constant | hexagon.B134-S01345 | 512 | 16.4 | 15.8 to 16.9 | 146 `99b20b6a1548` |
| constant | square.B3567-S248 | 128 | 201 | 190 to 211 | 146 `99b20b6a1548` |
| constant | square.B3567-S248 | 256 | 201 | 190 to 211 | 146 `99b20b6a1548` |
| constant | square.B3567-S248 | 512 | 201 | 190 to 211 | 146 `99b20b6a1548` |
| constant | square.B358-S034 | 128 | 108 | 103 to 112 | 146 `99b20b6a1548` |
| constant | square.B358-S034 | 256 | 108 | 103 to 112 | 146 `99b20b6a1548` |
| constant | square.B358-S034 | 512 | 108 | 103 to 112 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 33.2 | 31.6 to 34.9 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 33.2 | 31.6 to 34.9 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 33.2 | 31.6 to 34.9 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 77.7 | 74.6 to 80.7 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 77.7 | 74.6 to 80.7 | 146 `99b20b6a1548` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 77.7 | 74.6 to 80.7 | 146 `99b20b6a1548` |
| constant | triangle-edge.B123-S012 | 128 | 39.7 | 38.6 to 40.8 | 146 `99b20b6a1548` |
| constant | triangle-edge.B123-S012 | 256 | 39.7 | 38.6 to 40.8 | 146 `99b20b6a1548` |
| constant | triangle-edge.B123-S012 | 512 | 39.7 | 38.6 to 40.8 | 146 `99b20b6a1548` |
| constant | triangle-edge.B23-S013 | 128 | 27.5 | 26.8 to 28.1 | 146 `99b20b6a1548` |
| constant | triangle-edge.B23-S013 | 256 | 27.5 | 26.8 to 28.1 | 146 `99b20b6a1548` |
| constant | triangle-edge.B23-S013 | 512 | 27.5 | 26.8 to 28.1 | 146 `99b20b6a1548` |

### Held-out measurements

Group hexagon.B1-S126:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 32.5 | 3.93 | 0 |  |
| 256 | 100 | 36.5 | 3.85 | 0 |  |
| 512 | 100 | 41.3 | 3.77 | 0 |  |

Group hexagon.B134-S01345:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 27.9 | 4.51 | 0 |  |
| 256 | 100 | 31.9 | 3.64 | 0 |  |
| 512 | 100 | 37.8 | 4.34 | 0 |  |

Group square.B3567-S248:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 299 | 34.9 | 0 |  |
| 256 | 100 | 337 | 27.4 | 0 |  |
| 512 | 100 | 364 | 28 | 0 |  |

Group square.B358-S034:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 162 | 18.3 | 0 |  |
| 256 | 100 | 181 | 15.3 | 0 |  |
| 512 | 100 | 203 | 16.1 | 0 |  |

Group triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 46.4 | 4.35 | 0 |  |
| 256 | 100 | 50.8 | 3.92 | 0 |  |
| 512 | 100 | 55.5 | 4.17 | 0 |  |

Group triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 136 | 20.8 | 0 |  |
| 256 | 100 | 154 | 18.2 | 0 |  |
| 512 | 100 | 175 | 18.5 | 0 |  |

Group triangle-edge.B123-S012:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 65 | 8.1 | 0 |  |
| 256 | 100 | 73.1 | 7.93 | 0 |  |
| 512 | 100 | 80 | 5.97 | 0 |  |

Group triangle-edge.B23-S013:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 128 | 100 | 41.1 | 4.93 | 0 |  |
| 256 | 100 | 46.6 | 5.35 | 0 |  |
| 512 | 100 | 51.3 | 5.22 | 0 |  |

### Held-out tests

| Law | Result | p (every group at once) | Inside 95% band | p, each group alone |
| --- | --- | --- | --- | --- |
| logarithmic | rejected | 0.00025 | 16 of 24 | hexagon.B1-S126 0.44, hexagon.B134-S01345 0.15, square.B3567-S248 0.0047, square.B358-S034 0.59, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.0045, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.069, triangle-edge.B123-S012 0.0005, triangle-edge.B23-S013 0.71 |
| power | rejected | 0.00025 | 8 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.0022, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.026, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| linear | rejected | 0.00025 | 1 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| exponential | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| exponential_area | rejected | 0.00025 | 16 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| constant | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |

Each law is judged by one test over every group's held-out settings at once (simulated (4000)), with errors made from the runs of every group. The last column is the same test on each group alone: it is not what decides, and shows where a law fails.

### How close each law came

Each held-out setting's own runs say where its true value lies; with every setting at once (95%: Student's t, the level shared out over the 24 settings), a law's bound is how far its recorded predictions can be from the truth: its miss, plus that. The bounds of every law hold together.

| Law | Largest miss (predicted against measured) | Bound, at every held-out setting |
| --- | --- | --- |
| logarithmic | -16.1% | 18.9% |
| constant | -56.8% | 62.7% |
| power | +69.4% | 75.2% |
| linear | +287.2% | 299.6% |
| exponential | 337 times the value | 348 times the value |
| exponential_area | 3,265,909,850,294,201,856 times the value | 3,379,035,415,034,514,432 times the value |

### Context: every law refitted to every setting of every group

Not part of the verdict, which rests on the pre-registered predictions.

| Law | ΔBIC | R² | Eligible |
| --- | --- | --- | --- |
| logarithmic | 0 | 0.9763 | yes |
| power | 320 | 0.966 | yes |
| linear | 3300 | 0.7731 | yes |
| exponential | 4100 | 0.7097 | yes |
| exponential_area | 6700 | 0.5183 | yes |
| constant | 16000 | 0 | yes |

Verdict entry 163 `d619f022babb`.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
