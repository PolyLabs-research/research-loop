# How does the time a random soup takes to settle grow with the torus, for eight rules on four lattices?

**Verdict: none fits**

every candidate's held-out predictions were rejected over all the groups (p < 0.01); the closest, logarithmic, came within 22.0% of every held-out setting's true value (95%, every law at once).

| | |
| --- | --- |
| Question | `settling-times`, ledger entry 82 `d891298af743` |
| Asked | 2026-11-30T15:50:13+00:00 |
| Groups | hexagon.B1-S126, hexagon.B134-S01345, square.B3567-S248, square.B358-S034, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12, triangle-edge.B123-S012, triangle-edge.B23-S013, pooled to find the law |
| x, y | L; settling time |
| Experiment | the table `/home/michael/Documents/dev/research-loop/examples/settling-times/settling.csv`; every row at each setting |
| Laws considered | constant, logarithmic, linear, power, exponential, exponential_area |
| Code | commit `52896d6b42`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |
| Records | `records/settling-times.hexagon.B1-S126-82.jsonl`, `records/settling-times.hexagon.B134-S01345-82.jsonl`, `records/settling-times.square.B3567-S248-82.jsonl`, `records/settling-times.square.B358-S034-82.jsonl`, `records/settling-times.triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11-82.jsonl`, `records/settling-times.triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12-82.jsonl`, `records/settling-times.triangle-edge.B123-S012-82.jsonl`, `records/settling-times.triangle-edge.B23-S013-82.jsonl` |
| Questions in this ledger | 3 (this was number 3); every one asked is counted, since asking many questions turns up chance fits |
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

### Each law fitted to every group at once (log space)

best fit by BIC: logarithmic (r2=0.9787). Every group has constants of its own; the errors are made from all the groups' runs.

| Law | ΔBIC | Constants fitted | R² | Eligible |
| --- | --- | --- | --- | --- |
| logarithmic | 0 | 16 | 0.9787 | yes |
| power | 57 | 16 | 0.9499 | yes |
| linear | 290 | 16 | 0.8874 | yes |
| exponential | 420 | 16 | 0.8131 | yes |
| exponential_area | 790 | 16 | 0.6569 | yes |
| constant | 3900 | 8 | 0 | yes |

Scatter of the runs: a level of variance for each group, and a variance that goes as the setting's mean to the power -3.3.

**The log scale may not suit these runs.** The runs' scatter does not keep pace with the value (as a share of it, it falls where the value is large; a power of -2 on this scale is scatter of one fixed size). On the log scale a setting's value is the mean of its runs' logs, which then lies below the log of their mean by more where the values are small than where they are large, and can bend a law. `space = "linear"` in the question fits the plain means instead.

Held-out settings chosen, the same in every group: L = 128, 256, 512, the furthest from anything fitted (logarithmic is the only law in play).

### Predictions, recorded before any group's run (entries from 106) started

| Law | Group | L | Predicted | 95% band | Entry |
| --- | --- | --- | --- | --- | --- |
| logarithmic | hexagon.B1-S126 | 128 | 33.3 | 31.8 to 34.9 | 100 `9fef3abaa16f` |
| logarithmic | hexagon.B1-S126 | 256 | 38.4 | 36.3 to 40.6 | 100 `9fef3abaa16f` |
| logarithmic | hexagon.B1-S126 | 512 | 43.5 | 40.8 to 46.4 | 100 `9fef3abaa16f` |
| logarithmic | hexagon.B134-S01345 | 128 | 27 | 25.3 to 28.9 | 100 `9fef3abaa16f` |
| logarithmic | hexagon.B134-S01345 | 256 | 31.7 | 29.2 to 34.3 | 100 `9fef3abaa16f` |
| logarithmic | hexagon.B134-S01345 | 512 | 36.3 | 33.1 to 39.7 | 100 `9fef3abaa16f` |
| logarithmic | square.B3567-S248 | 128 | 285 | 261 to 311 | 100 `9fef3abaa16f` |
| logarithmic | square.B3567-S248 | 256 | 328 | 295 to 364 | 100 `9fef3abaa16f` |
| logarithmic | square.B3567-S248 | 512 | 370 | 328 to 418 | 100 `9fef3abaa16f` |
| logarithmic | square.B358-S034 | 128 | 166 | 154 to 180 | 100 `9fef3abaa16f` |
| logarithmic | square.B358-S034 | 256 | 193 | 176 to 212 | 100 `9fef3abaa16f` |
| logarithmic | square.B358-S034 | 512 | 220 | 198 to 245 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 42.8 | 40.4 to 45.5 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 47.5 | 44.1 to 51.1 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 52.1 | 47.8 to 56.8 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 143 | 129 to 158 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 171 | 152 to 192 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 199 | 174 to 227 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B123-S012 | 128 | 69.8 | 65.5 to 74.4 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B123-S012 | 256 | 82.5 | 76.4 to 89.1 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B123-S012 | 512 | 95.2 | 87.3 to 104 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B23-S013 | 128 | 42.2 | 40.3 to 44.3 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B23-S013 | 256 | 48.5 | 45.8 to 51.3 | 100 `9fef3abaa16f` |
| logarithmic | triangle-edge.B23-S013 | 512 | 54.7 | 51.2 to 58.4 | 100 `9fef3abaa16f` |
| power | hexagon.B1-S126 | 128 | 37.7 | 35.2 to 40.3 | 101 `a21c90c0233c` |
| power | hexagon.B1-S126 | 256 | 48.6 | 44 to 53.7 | 101 `a21c90c0233c` |
| power | hexagon.B1-S126 | 512 | 62.8 | 55 to 71.7 | 101 `a21c90c0233c` |
| power | hexagon.B134-S01345 | 128 | 33 | 29.8 to 36.5 | 101 `a21c90c0233c` |
| power | hexagon.B134-S01345 | 256 | 45.4 | 38.9 to 52.9 | 101 `a21c90c0233c` |
| power | hexagon.B134-S01345 | 512 | 62.5 | 50.8 to 76.8 | 101 `a21c90c0233c` |
| power | square.B3567-S248 | 128 | 323 | 286 to 365 | 101 `a21c90c0233c` |
| power | square.B3567-S248 | 256 | 415 | 346 to 497 | 101 `a21c90c0233c` |
| power | square.B3567-S248 | 512 | 532 | 418 to 677 | 101 `a21c90c0233c` |
| power | square.B358-S034 | 128 | 192 | 171 to 215 | 101 `a21c90c0233c` |
| power | square.B358-S034 | 256 | 254 | 213 to 302 | 101 `a21c90c0233c` |
| power | square.B358-S034 | 512 | 336 | 266 to 423 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 45.7 | 42.5 to 49.3 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 53.5 | 48.1 to 59.5 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 62.6 | 54.5 to 72 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 189 | 157 to 226 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 287 | 217 to 380 | 101 `a21c90c0233c` |
| power | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 437 | 299 to 638 | 101 `a21c90c0233c` |
| power | triangle-edge.B123-S012 | 128 | 84.7 | 76.3 to 94.1 | 101 `a21c90c0233c` |
| power | triangle-edge.B123-S012 | 256 | 120 | 102 to 140 | 101 `a21c90c0233c` |
| power | triangle-edge.B123-S012 | 512 | 169 | 136 to 209 | 101 `a21c90c0233c` |
| power | triangle-edge.B23-S013 | 128 | 46.5 | 43.5 to 49.6 | 101 `a21c90c0233c` |
| power | triangle-edge.B23-S013 | 256 | 58.7 | 53.2 to 64.7 | 101 `a21c90c0233c` |
| power | triangle-edge.B23-S013 | 512 | 74.2 | 65.1 to 84.5 | 101 `a21c90c0233c` |
| linear | hexagon.B1-S126 | 128 | 49.3 | 46.3 to 52.6 | 102 `32ba5afabe5a` |
| linear | hexagon.B1-S126 | 256 | 86.4 | 79.2 to 94.1 | 102 `32ba5afabe5a` |
| linear | hexagon.B1-S126 | 512 | 160 | 145 to 177 | 102 `32ba5afabe5a` |
| linear | hexagon.B134-S01345 | 128 | 43.4 | 39.8 to 47.4 | 102 `32ba5afabe5a` |
| linear | hexagon.B134-S01345 | 256 | 79.2 | 70.9 to 88.6 | 102 `32ba5afabe5a` |
| linear | hexagon.B134-S01345 | 512 | 151 | 133 to 171 | 102 `32ba5afabe5a` |
| linear | square.B3567-S248 | 128 | 425 | 377 to 479 | 102 `32ba5afabe5a` |
| linear | square.B3567-S248 | 256 | 741 | 632 to 869 | 102 `32ba5afabe5a` |
| linear | square.B3567-S248 | 512 | 1370 | 1140 to 1650 | 102 `32ba5afabe5a` |
| linear | square.B358-S034 | 128 | 251 | 226 to 279 | 102 `32ba5afabe5a` |
| linear | square.B358-S034 | 256 | 448 | 389 to 515 | 102 `32ba5afabe5a` |
| linear | square.B358-S034 | 512 | 840 | 716 to 986 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 59 | 54 to 64.6 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 94.7 | 83.3 to 108 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 166 | 142 to 194 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 244 | 214 to 278 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 464 | 394 to 546 | 102 `32ba5afabe5a` |
| linear | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 904 | 756 to 1080 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B123-S012 | 128 | 111 | 102 to 121 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B123-S012 | 256 | 205 | 184 to 228 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B123-S012 | 512 | 392 | 347 to 443 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B23-S013 | 128 | 60.1 | 56.2 to 64.2 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B23-S013 | 256 | 103 | 94.1 to 113 | 102 `32ba5afabe5a` |
| linear | triangle-edge.B23-S013 | 512 | 189 | 170 to 211 | 102 `32ba5afabe5a` |
| exponential | hexagon.B1-S126 | 128 | 69.4 | 61.1 to 78.7 | 103 `7ed0a625daed` |
| exponential | hexagon.B1-S126 | 256 | 346 | 253 to 472 | 103 `7ed0a625daed` |
| exponential | hexagon.B1-S126 | 512 | 8580 | 4320 to 17100 | 103 `7ed0a625daed` |
| exponential | hexagon.B134-S01345 | 128 | 73.7 | 60.9 to 89.1 | 103 `7ed0a625daed` |
| exponential | hexagon.B134-S01345 | 256 | 579 | 359 to 935 | 103 `7ed0a625daed` |
| exponential | hexagon.B134-S01345 | 512 | 35800 | 12400 to 103000 | 103 `7ed0a625daed` |
| exponential | square.B3567-S248 | 128 | 608 | 483 to 765 | 103 `7ed0a625daed` |
| exponential | square.B3567-S248 | 256 | 3050 | 1730 to 5380 | 103 `7ed0a625daed` |
| exponential | square.B3567-S248 | 512 | 76700 | 22000 to 268000 | 103 `7ed0a625daed` |
| exponential | square.B358-S034 | 128 | 371 | 299 to 460 | 103 `7ed0a625daed` |
| exponential | square.B358-S034 | 256 | 2140 | 1250 to 3660 | 103 `7ed0a625daed` |
| exponential | square.B358-S034 | 512 | 70900 | 21800 to 231000 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 71.5 | 61.7 to 83 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 211 | 148 to 301 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 1830 | 842 to 3970 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 485 | 350 to 673 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 6290 | 2730 to 14500 | 103 `7ed0a625daed` |
| exponential | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 1.05e+06 | 166000 to 6.7e+06 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B123-S012 | 128 | 183 | 151 to 221 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B123-S012 | 256 | 1480 | 916 to 2400 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B123-S012 | 512 | 97500 | 33600 to 283000 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B23-S013 | 128 | 78.3 | 69.1 to 88.6 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B23-S013 | 256 | 324 | 238 to 440 | 103 `7ed0a625daed` |
| exponential | triangle-edge.B23-S013 | 512 | 5550 | 2830 to 10900 | 103 `7ed0a625daed` |
| exponential_area | hexagon.B1-S126 | 128 | 213 | 168 to 271 | 104 `0dae995856ee` |
| exponential_area | hexagon.B1-S126 | 256 | 448000 | 152000 to 1.32e+06 | 104 `0dae995856ee` |
| exponential_area | hexagon.B1-S126 | 512 | 8.79e+18 | 1.04e+17 to 7.43e+20 | 104 `0dae995856ee` |
| exponential_area | hexagon.B134-S01345 | 128 | 329 | 230 to 470 | 104 `0dae995856ee` |
| exponential_area | hexagon.B134-S01345 | 256 | 7.25e+06 | 1.43e+06 to 3.68e+07 | 104 `0dae995856ee` |
| exponential_area | hexagon.B134-S01345 | 512 | 1.72e+24 | 2.12e+21 to 1.39e+27 | 104 `0dae995856ee` |
| exponential_area | square.B3567-S248 | 128 | 2000 | 1290 to 3100 | 104 `0dae995856ee` |
| exponential_area | square.B3567-S248 | 256 | 5.35e+06 | 747000 to 3.83e+07 | 104 `0dae995856ee` |
| exponential_area | square.B3567-S248 | 512 | 2.74e+20 | 8.37e+16 to 8.95e+23 | 104 `0dae995856ee` |
| exponential_area | square.B358-S034 | 128 | 1250 | 833 to 1870 | 104 `0dae995856ee` |
| exponential_area | square.B358-S034 | 256 | 5.05e+06 | 817000 to 3.12e+07 | 104 `0dae995856ee` |
| exponential_area | square.B358-S034 | 512 | 1.36e+21 | 7.54e+17 to 2.44e+24 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 164 | 122 to 222 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 36200 | 9610 to 137000 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 8.56e+13 | 3.75e+11 to 1.96e+16 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 2680 | 1500 to 4790 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 4.12e+08 | 2.86e+07 to 5.95e+09 | 104 `0dae995856ee` |
| exponential_area | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 2.31e+29 | 3.74e+24 to 1.42e+34 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B123-S012 | 128 | 733 | 519 to 1040 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B123-S012 | 256 | 1.24e+07 | 2.55e+06 to 5.99e+07 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B123-S012 | 512 | 1e+24 | 1.5e+21 to 6.71e+26 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B23-S013 | 128 | 199 | 157 to 253 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B23-S013 | 256 | 143000 | 49300 to 414000 | 104 `0dae995856ee` |
| exponential_area | triangle-edge.B23-S013 | 512 | 3.79e+16 | 4.81e+14 to 2.98e+18 | 104 `0dae995856ee` |
| constant | hexagon.B1-S126 | 128 | 20.1 | 19.5 to 20.7 | 105 `b9829fb7c97f` |
| constant | hexagon.B1-S126 | 256 | 20.1 | 19.5 to 20.7 | 105 `b9829fb7c97f` |
| constant | hexagon.B1-S126 | 512 | 20.1 | 19.5 to 20.7 | 105 `b9829fb7c97f` |
| constant | hexagon.B134-S01345 | 128 | 15 | 14.3 to 15.7 | 105 `b9829fb7c97f` |
| constant | hexagon.B134-S01345 | 256 | 15 | 14.3 to 15.7 | 105 `b9829fb7c97f` |
| constant | hexagon.B134-S01345 | 512 | 15 | 14.3 to 15.7 | 105 `b9829fb7c97f` |
| constant | square.B3567-S248 | 128 | 175 | 166 to 185 | 105 `b9829fb7c97f` |
| constant | square.B3567-S248 | 256 | 175 | 166 to 185 | 105 `b9829fb7c97f` |
| constant | square.B3567-S248 | 512 | 175 | 166 to 185 | 105 `b9829fb7c97f` |
| constant | square.B358-S034 | 128 | 96 | 91.4 to 101 | 105 `b9829fb7c97f` |
| constant | square.B358-S034 | 256 | 96 | 91.4 to 101 | 105 `b9829fb7c97f` |
| constant | square.B358-S034 | 512 | 96 | 91.4 to 101 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 128 | 31.1 | 30 to 32.1 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 256 | 31.1 | 30 to 32.1 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 | 512 | 31.1 | 30 to 32.1 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 128 | 67.2 | 62.5 to 72.2 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 256 | 67.2 | 62.5 to 72.2 | 105 `b9829fb7c97f` |
| constant | triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 | 512 | 67.2 | 62.5 to 72.2 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B123-S012 | 128 | 36.3 | 34.8 to 37.9 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B123-S012 | 256 | 36.3 | 34.8 to 37.9 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B123-S012 | 512 | 36.3 | 34.8 to 37.9 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B23-S013 | 128 | 26.1 | 25.4 to 26.9 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B23-S013 | 256 | 26.1 | 25.4 to 26.9 | 105 `b9829fb7c97f` |
| constant | triangle-edge.B23-S013 | 512 | 26.1 | 25.4 to 26.9 | 105 `b9829fb7c97f` |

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
| logarithmic | rejected | 0.00025 | 19 of 24 | hexagon.B1-S126 0.26, hexagon.B134-S01345 0.16, square.B3567-S248 0.0012, square.B358-S034 0.12, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.014, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.0062, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.19 |
| power | rejected | 0.00025 | 3 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| linear | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| exponential | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| exponential_area | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |
| constant | rejected | 0.00025 | 0 of 24 | hexagon.B1-S126 0.00025, hexagon.B134-S01345 0.00025, square.B3567-S248 0.00025, square.B358-S034 0.00025, triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11 0.00025, triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12 0.00025, triangle-edge.B123-S012 0.00025, triangle-edge.B23-S013 0.00025 |

Each law is judged by one test over every group's held-out settings at once (simulated (4000)), with errors made from the runs of every group. The last column is the same test on each group alone: it is not what decides, and shows where a law fails.

### How close each law came

Each held-out setting's own runs say where its true value lies; with every setting at once (95%: Student's t, the level shared out over the 24 settings), a law's bound is how far its recorded predictions can be from the truth: its miss, plus that. The bounds of every law hold together.

| Law | Largest miss (predicted against measured) | Bound, at every held-out setting |
| --- | --- | --- |
| logarithmic | +19.2% | 22.0% |
| power | +151.4% | 159.5% |
| constant | -61.4% | 167.1% |
| linear | +420.1% | 437.0% |
| exponential | 6,069 times the value | 6,267 times the value |
| exponential_area | 1,327,739,290,960,414,632,946,171,904 times the value | 1,370,856,025,663,781,099,532,189,696 times the value |

### Context: every law refitted to every setting of every group

Not part of the verdict, which rests on the pre-registered predictions.

| Law | ΔBIC | R² | Eligible |
| --- | --- | --- | --- |
| logarithmic | 0 | 0.9893 | yes |
| power | 1300 | 0.9397 | yes |
| linear | 8900 | 0.7031 | yes |
| exponential | 10000 | 0.6013 | yes |
| exponential_area | 15000 | 0.3973 | yes |
| constant | 33000 | 0 | yes |

Verdict entry 122 `4565c014c43d`.

## Checking this report

`lab verify <lab>` checks that no ledger entry was edited, that every prediction was written before the run that tested it and that every held-out record was appended after it, and, for an experiment that gives the same result for the same x and seed, makes sample records again to confirm they come out the same.
