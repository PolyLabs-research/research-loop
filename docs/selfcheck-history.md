# Self-check history

The pass marks are in `src/research_loop/thresholds.toml`. Two blocks are lattice-lab's,
unchanged; the third (`single`) was written before this self-check first ran. Each full run is
recorded here, failures included; the latest is in [selfcheck.md](selfcheck.md).

## Run 1, 2026-11-28: FAILED

20 questions per law, the loop as first ported from lattice-lab.

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.567 | >= 0.5 | pass |
| max_wrong_rate | 0.000 | <= 0.05 | pass |
| thin_max_wrong_rate | 0.150 | <= 0.1 | FAIL |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

The failure: on thin data (4 runs per setting, spread 0.6) a linear law was named
logarithmic twice and exponential once in 20 questions. The mark allows two.

What was looked at afterwards (not part of the self-check, and it changes neither the result
nor the marks):

- **The three cases.** In two of them the true law's own held-out test rejected it (p = 0.004
  and below 0.001) while a wrong law passed narrowly; in the third every law passed and BIC on
  all the data preferred an exponential by 7.6 points.
- **Other random streams.** Thin questions from streams the self-check does not use (salts 7
  to 30, 40 questions each): linear was named wrongly 12 times in 960 (1.3%). Over salts 7 to
  12 and all six laws the worst law was wrong 4 times in 240 (1.7%).
- **lattice-lab's own code on the same kind of question** (salts 7 to 12): linear wrong 7
  times in 240 (2.9%), every other law at most once.

So the port behaves as lattice-lab does on thin data, both are well inside the mark on
average, and this run's stream drew three wrong answers where about a quarter of one was
expected. That is an unlikely draw (roughly 1 in 500 for this one cell, among 18 cells
looked at), and it is reported as what it is: a failed run.

One thing the cases point at, not yet acted on: with 4 runs, the scatter of the runs is
estimated from very little (a median absolute deviation of four numbers runs low), so the
error bars are too narrow and a true law is rejected more often than 1% of the time. That is
shared with lattice-lab. A small-sample correction would be a change to the loop, made for a
reason and tested on other streams before the self-check is run again.

The self-check's stream is fixed, so running it again unchanged gives this result again.
