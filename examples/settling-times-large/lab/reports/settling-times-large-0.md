# Does the settling time keep growing like the logarithm of the torus, out to L = 1024?

**Verdict: none fits**

every candidate's held-out predictions were rejected over all the groups (p < 0.01); the closest, logarithmic, came within 7.6% of every held-out setting's true value (95%, every law at once).

| | |
| --- | --- |
| Question | `settling-times-large`, ledger entry 0 `9eeb8eacf0e9` |
| Asked | 2026-11-30T18:07:00+00:00 |
| Groups | hexagon.B1-S126, hexagon.B134-S01345, square.B3567-S248, square.B358-S034, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12, triangle-edge.B123-S012, triangle-edge.B23-S013, pooled to find the law |
| x, y | L; settling time |
| Experiment | `/home/michael/rl-runs/frozen-65e02dd/examples/settling-times-large/experiment.py:run`; 100 runs per setting |
| Laws considered | constant, logarithmic, linear, power, exponential, exponential_area, log_loglog |
| Own laws | log_loglog: `y = a*log(x) + c*log(log(x)) + b` |
| Code | commit `65e02dd569`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settling-times-large.hexagon.B1-S126-0.jsonl`, `records/settling-times-large.hexagon.B134-S01345-0.jsonl`, `records/settling-times-large.square.B3567-S248-0.jsonl`, `records/settling-times-large.square.B358-S034-0.jsonl`, `records/settling-times-large.triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11-0.jsonl`, `records/settling-times-large.triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12-0.jsonl`, `records/settling-times-large.triangle-edge.B123-S012-0.jsonl`, `records/settling-times-large.triangle-edge.B23-S013-0.jsonl` |
| Questions in this ledger | 1 (this was number 1); every one asked is counted, since asking many questions turns up chance fits |
| Runs of the experiment | 8,800 |

## The fit settings

Group hexagon.B1-S126:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 13.5 | 5.6 | 0 |  |
| 12 | 100 | 16.4 | 4.57 | 0 |  |
| 16 | 100 | 18.9 | 4.72 | 0 |  |
| 24 | 100 | 21.1 | 4.43 | 0 |  |
| 32 | 100 | 23.4 | 4.21 | 0 |  |
| 48 | 100 | 26.2 | 3.74 | 0 |  |
| 64 | 100 | 28.9 | 4.38 | 0 |  |
| 128 | 100 | 32.5 | 3.93 | 0 |  |
| 256 | 100 | 36.5 | 3.85 | 0 |  |
| 512 | 100 | 41.3 | 3.77 | 0 |  |

Group hexagon.B134-S01345:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 8.93 | 3.99 | 0 |  |
| 12 | 100 | 12.4 | 4.92 | 0 |  |
| 16 | 100 | 13.8 | 4.32 | 0 |  |
| 24 | 100 | 16.6 | 4.12 | 0 |  |
| 32 | 100 | 18.4 | 4.44 | 0 |  |
| 48 | 100 | 21.8 | 4.38 | 0 |  |
| 64 | 100 | 24.1 | 5.31 | 0 |  |
| 128 | 100 | 27.9 | 4.51 | 0 |  |
| 256 | 100 | 31.9 | 3.64 | 0 |  |
| 512 | 100 | 37.8 | 4.34 | 0 |  |

Group square.B3567-S248:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 143 | 145 | 0 |  |
| 12 | 100 | 206 | 153 | 0 |  |
| 16 | 100 | 171 | 75.9 | 0 |  |
| 24 | 100 | 188 | 65.4 | 0 |  |
| 32 | 100 | 201 | 46.5 | 0 |  |
| 48 | 100 | 232 | 43.1 | 0 |  |
| 64 | 100 | 261 | 43.2 | 0 |  |
| 128 | 100 | 299 | 34.9 | 0 |  |
| 256 | 100 | 337 | 27.4 | 0 |  |
| 512 | 100 | 364 | 28 | 0 |  |

Group square.B358-S034:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 71.9 | 56.8 | 0 |  |
| 12 | 100 | 80.4 | 44.1 | 0 |  |
| 16 | 100 | 95.4 | 42 | 0 |  |
| 24 | 100 | 99.5 | 28.4 | 0 |  |
| 32 | 100 | 114 | 25.9 | 0 |  |
| 48 | 100 | 131 | 21.8 | 0 |  |
| 64 | 100 | 140 | 21.5 | 0 |  |
| 128 | 100 | 162 | 18.3 | 0 |  |
| 256 | 100 | 181 | 15.3 | 0 |  |
| 512 | 100 | 203 | 16.1 | 0 |  |

Group triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 41.3 | 40.9 | 0 |  |
| 12 | 100 | 31.4 | 21 | 0 |  |
| 16 | 100 | 26.7 | 7.78 | 0 |  |
| 24 | 100 | 31.2 | 6.73 | 0 |  |
| 32 | 100 | 33.8 | 5.47 | 0 |  |
| 48 | 100 | 37.9 | 5.48 | 0 |  |
| 64 | 100 | 40.5 | 4.89 | 0 |  |
| 128 | 100 | 46.4 | 4.35 | 0 |  |
| 256 | 100 | 50.8 | 3.92 | 0 |  |
| 512 | 100 | 55.5 | 4.17 | 0 |  |

Group triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 36.1 | 23.2 | 0 |  |
| 12 | 100 | 56.1 | 29 | 0 |  |
| 16 | 100 | 68.3 | 30.1 | 0 |  |
| 24 | 100 | 80.2 | 26.3 | 0 |  |
| 32 | 100 | 89.7 | 24 | 0 |  |
| 48 | 100 | 104 | 23 | 0 |  |
| 64 | 100 | 113 | 19 | 0 |  |
| 128 | 100 | 136 | 20.8 | 0 |  |
| 256 | 100 | 154 | 18.2 | 0 |  |
| 512 | 100 | 175 | 18.5 | 0 |  |

Group triangle-edge.B123-S012:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 21.5 | 10.7 | 0 |  |
| 12 | 100 | 31.1 | 11 | 0 |  |
| 16 | 100 | 34 | 8.07 | 0 |  |
| 24 | 100 | 41.5 | 10.3 | 0 |  |
| 32 | 100 | 45.4 | 8.96 | 0 |  |
| 48 | 100 | 51.9 | 8.63 | 0 |  |
| 64 | 100 | 55.1 | 7.1 | 0 |  |
| 128 | 100 | 65 | 8.1 | 0 |  |
| 256 | 100 | 73.1 | 7.93 | 0 |  |
| 512 | 100 | 80 | 5.97 | 0 |  |

Group triangle-edge.B23-S013:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 8 | 100 | 17 | 6.77 | 0 |  |
| 12 | 100 | 22 | 6.32 | 0 |  |
| 16 | 100 | 25.5 | 6.95 | 0 |  |
| 24 | 100 | 28.3 | 5.04 | 0 |  |
| 32 | 100 | 30 | 4.52 | 0 |  |
| 48 | 100 | 33.7 | 4.41 | 0 |  |
| 64 | 100 | 35 | 4.3 | 0 |  |
| 128 | 100 | 41.1 | 4.93 | 0 |  |
| 256 | 100 | 46.6 | 5.35 | 0 |  |
| 512 | 100 | 51.3 | 5.22 | 0 |  |

## Round 1: none fits

### Each law fitted to every group at once (linear space)

best fit by BIC: log_loglog (r2=0.9732). Every group has constants of its own; the errors are made from all the groups' runs.

| Law | ΔBIC | Constants fitted | R² | Eligible |
| --- | --- | --- | --- | --- |
| log_loglog | 0 | 24 | 0.9732 | yes |
| logarithmic | 87 | 16 | 0.9682 | yes |
| power | 760 | 16 | 0.9506 | yes |
| linear | 5600 | 16 | 0.745 | yes |
| exponential | 7100 | 16 | 0.6771 | yes |
| exponential_area | 11000 | 16 | 0.4927 | yes |
| constant | 26000 | 8 | 0 | yes |

Scatter of the runs: a level of variance for each group, and a variance that goes as the setting's mean to the power -0.97.

Held-out settings chosen, the same in every group: L = 1020, the furthest from anything fitted (log_loglog is the only law in play).

### Predictions, recorded before any group's run (entries from 25) started

| Law | Group | L | Predicted | 95% band | Entry |
| --- | --- | --- | --- | --- | --- |
| log_loglog | hexagon.B1-S126 | 1020 | 45.2 | 44.3 to 46.1 | 18 `ff4ab68e113c` |
| log_loglog | hexagon.B134-S01345 | 1020 | 41.9 | 40.9 to 42.8 | 18 `ff4ab68e113c` |
| log_loglog | square.B3567-S248 | 1020 | 415 | 400 to 430 | 18 `ff4ab68e113c` |
| log_loglog | square.B358-S034 | 1020 | 226 | 220 to 232 | 18 `ff4ab68e113c` |
| log_loglog | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 67.3 | 64 to 70.5 | 18 `ff4ab68e113c` |
| log_loglog | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 193 | 188 to 198 | 18 `ff4ab68e113c` |
| log_loglog | triangle-edge.B123-S012 | 1020 | 87.8 | 86 to 89.6 | 18 `ff4ab68e113c` |
| log_loglog | triangle-edge.B23-S013 | 1020 | 56 | 54.8 to 57.1 | 18 `ff4ab68e113c` |
| logarithmic | hexagon.B1-S126 | 1020 | 46.2 | 45.6 to 46.8 | 19 `1234178173b0` |
| logarithmic | hexagon.B134-S01345 | 1020 | 42.1 | 41.5 to 42.8 | 19 `1234178173b0` |
| logarithmic | square.B3567-S248 | 1020 | 402 | 392 to 412 | 19 `1234178173b0` |
| logarithmic | square.B358-S034 | 1020 | 227 | 223 to 231 | 19 `1234178173b0` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 57.1 | 54.9 to 59.3 | 19 `1234178173b0` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 201 | 198 to 204 | 19 `1234178173b0` |
| logarithmic | triangle-edge.B123-S012 | 1020 | 92.5 | 91.3 to 93.8 | 19 `1234178173b0` |
| logarithmic | triangle-edge.B23-S013 | 1020 | 57.5 | 56.8 to 58.3 | 19 `1234178173b0` |
| power | hexagon.B1-S126 | 1020 | 50.5 | 49.7 to 51.4 | 20 `f96f2ad0c541` |
| power | hexagon.B134-S01345 | 1020 | 47.7 | 46.8 to 48.7 | 20 `f96f2ad0c541` |
| power | square.B3567-S248 | 1020 | 437 | 423 to 451 | 20 `f96f2ad0c541` |
| power | square.B358-S034 | 1020 | 248 | 243 to 254 | 20 `f96f2ad0c541` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 60.8 | 58.1 to 63.6 | 20 `f96f2ad0c541` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 226 | 221 to 231 | 20 `f96f2ad0c541` |
| power | triangle-edge.B123-S012 | 1020 | 101 | 99.6 to 103 | 20 `f96f2ad0c541` |
| power | triangle-edge.B23-S013 | 1020 | 62.4 | 61.4 to 63.5 | 20 `f96f2ad0c541` |
| linear | hexagon.B1-S126 | 1020 | 69.9 | 68.5 to 71.2 | 21 `081030fcfe74` |
| linear | hexagon.B134-S01345 | 1020 | 67.2 | 65.8 to 68.6 | 21 `081030fcfe74` |
| linear | square.B3567-S248 | 1020 | 602 | 579 to 625 | 21 `081030fcfe74` |
| linear | square.B358-S034 | 1020 | 344 | 335 to 353 | 21 `081030fcfe74` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 83.8 | 78.8 to 88.9 | 21 `081030fcfe74` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 315 | 307 to 322 | 21 `081030fcfe74` |
| linear | triangle-edge.B123-S012 | 1020 | 140 | 137 to 142 | 21 `081030fcfe74` |
| linear | triangle-edge.B23-S013 | 1020 | 86 | 84.3 to 87.7 | 21 `081030fcfe74` |
| exponential | hexagon.B1-S126 | 1020 | 91.2 | 88 to 94.4 | 22 `ffff443c9274` |
| exponential | hexagon.B134-S01345 | 1020 | 96.5 | 92.6 to 100 | 22 `ffff443c9274` |
| exponential | square.B3567-S248 | 1020 | 755 | 705 to 804 | 22 `ffff443c9274` |
| exponential | square.B358-S034 | 1020 | 447 | 426 to 468 | 22 `ffff443c9274` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 98.4 | 89.1 to 108 | 22 `ffff443c9274` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 442 | 422 to 461 | 22 `ffff443c9274` |
| exponential | triangle-edge.B123-S012 | 1020 | 184 | 177 to 190 | 22 `ffff443c9274` |
| exponential | triangle-edge.B23-S013 | 1020 | 110 | 106 to 114 | 22 `ffff443c9274` |
| exponential_area | hexagon.B1-S126 | 1020 | 268 | 252 to 284 | 23 `525a74527e1a` |
| exponential_area | hexagon.B134-S01345 | 1020 | 361 | 338 to 385 | 23 `525a74527e1a` |
| exponential_area | square.B3567-S248 | 1020 | 1980 | 1750 to 2210 | 23 `525a74527e1a` |
| exponential_area | square.B358-S034 | 1020 | 1300 | 1190 to 1410 | 23 `525a74527e1a` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 218 | 180 to 256 | 23 `525a74527e1a` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 1550 | 1440 to 1660 | 23 `525a74527e1a` |
| exponential_area | triangle-edge.B123-S012 | 1020 | 545 | 512 to 579 | 23 `525a74527e1a` |
| exponential_area | triangle-edge.B23-S013 | 1020 | 303 | 284 to 322 | 23 `525a74527e1a` |
| constant | hexagon.B1-S126 | 1020 | 25.9 | 25.6 to 26.1 | 24 `68e47a170df3` |
| constant | hexagon.B134-S01345 | 1020 | 21.4 | 21.1 to 21.7 | 24 `68e47a170df3` |
| constant | square.B3567-S248 | 1020 | 240 | 236 to 245 | 24 `68e47a170df3` |
| constant | square.B358-S034 | 1020 | 128 | 126 to 130 | 24 `68e47a170df3` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 1020 | 39.6 | 38.6 to 40.5 | 24 `68e47a170df3` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 1020 | 101 | 99.7 to 103 | 24 `68e47a170df3` |
| constant | triangle-edge.B123-S012 | 1020 | 49.9 | 49.3 to 50.4 | 24 `68e47a170df3` |
| constant | triangle-edge.B23-S013 | 1020 | 33 | 32.7 to 33.4 | 24 `68e47a170df3` |

### Held-out measurements

Group hexagon.B1-S126:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 98 | 44.7 | 3.67 | 2 | 2 of 100 runs gave no number |

Group hexagon.B134-S01345:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 89 | 43.1 | 5.76 | 11 | 11 of 100 runs gave no number |

Group square.B3567-S248:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 100 | 386 | 20 | 0 |  |

Group square.B358-S034:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 100 | 214 | 14 | 0 |  |

Group triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 100 | 59.8 | 3.92 | 0 |  |

Group triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 100 | 194 | 16.7 | 0 |  |

Group triangle-edge.B123-S012:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 100 | 88.8 | 6.36 | 0 |  |

Group triangle-edge.B23-S013:

| L | Runs | settling time (mean) | Scatter of the runs (sd) | Failed | Note |
| --- | --- | --- | --- | --- | --- |
| 1020 | 76 | 55.5 | 5.09 | 24 | 24 of 100 runs gave no number |

### Held-out tests

| Law | Result | p (every group at once) | Inside 95% band | p, each group alone |
| --- | --- | --- | --- | --- |
| log_loglog | rejected | 0.00025 | 2 of 5 | square.B3567-S248 0.001, square.B358-S034 0.00075, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.75, triangle-edge.B123-S012 0.35 |
| logarithmic | rejected | 0.00025 | 1 of 5 | square.B3567-S248 0.023, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.088, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.0032, triangle-edge.B123-S012 0.00025 |
| power | rejected | 0.00025 | 1 of 5 | square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.57, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025 |
| linear | rejected | 0.00025 | 0 of 5 | square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025 |
| exponential | rejected | 0.00025 | 0 of 5 | square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025 |
| exponential_area | rejected | 0.00025 | 0 of 5 | square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025 |
| constant | rejected | 0.00025 | 0 of 5 | square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025 |

Each law is judged by one test over every group's held-out settings at once (simulated (4000)), with errors made from the runs of every group. The last column is the same test on each group alone: it is not what decides, and shows where a law fails.

Not tested (a run failed there): hexagon.B1-S126: 1024, hexagon.B134-S01345: 1024, triangle-edge.B23-S013: 1024.

### How close each law came

Each held-out setting's own runs say where its true value lies; with every setting at once (95%: Student's t, the level shared out over the 5 settings), a law's bound is how far its recorded predictions can be from the truth: its miss, plus that. The bounds of every law hold together.

| Law | Largest miss (predicted against measured) | Bound, at every held-out setting |
| --- | --- | --- |
| logarithmic | +5.8% | 7.6% |
| log_loglog | +12.5% | 14.4% |
| power | +16.4% | 19.1% |
| constant | -47.8% | 51.2% |
| linear | +62.3% | 66.0% |
| exponential | +127.8% | 133.0% |
| exponential_area | +700.4% | 719.0% |

### Context: every law refitted to every setting of every group

Not part of the verdict, which rests on the pre-registered predictions.

| Law | ΔBIC | R² | Eligible |
| --- | --- | --- | --- |
| log_loglog | 0 | 0.9775 | yes |
| logarithmic | 100 | 0.9749 | yes |
| power | 1000 | 0.9476 | yes |
| linear | 8300 | 0.6797 | yes |
| exponential | 10000 | 0.6088 | yes |
| exponential_area | 16000 | 0.421 | yes |
| constant | 34000 | 0 | yes |

Verdict entry 41 `994a5196b791`.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
