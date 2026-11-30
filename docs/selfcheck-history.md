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

## Run 2, 2026-11-28: PASSED

The loop with its error bars made by Kepler from the runs (`kepler.fit_runs`, the scatter of the
runs about their own setting's mean pooled over the settings, and the held-out test against F on
its degrees of freedom), research-loop 9363534 with Kepler's branch error-bars-and-benchmark at
679a9f5. Nothing in the loop was tuned to the self-check: the change is the one Kepler's
calibration benchmark measured (a true law failing its held-out test at the 1% level 16% of the
time with 3 runs per setting before it, 1.0% to 1.2% at every count after it). Same stream and
marks as run 1. Full result in [selfcheck.md](selfcheck.md).

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.608 | >= 0.5 | pass |
| max_wrong_rate | 0.050 | <= 0.05 | pass, **at the mark** (a power law named logarithmic once in 20) |
| thin_max_wrong_rate | 0.000 | <= 0.1 | pass (run 1: 0.150) |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

Before the run, on streams the self-check does not use (salts 7 to 12, 240 questions per law),
thin data named a wrong law at most 2 times in 240 (linear; run 1's code: 4 in 240, exponential).

The margin on normal data is thin, and the reason is worth knowing. On the same independent
streams, with 20 runs per setting, the old and new code on identical draws:

| True law | Old: right law named | Old: wrong law named | New: right | New: wrong |
| --- | --- | --- | --- | --- |
| power | 0 | 2 (0.8%) | 14 | 7 (2.9%) |
| logarithmic | 56 | 2 (0.8%) | 119 | 2 (0.8%) |
| linear | 14 | 0 | 48 | 0 |

Honest error bars make the loop far more decisive (two to seven times as many right answers),
and for the hardest pair, a power law against a logarithm, they also let it name the wrong law
more often: 2.9% of the time, a third of the times it names any. The seven cases, looked at one
by one: in three, the true power law failed its held-out test by chance (p = 0.004 to 0.009)
while the wrong law passed; in four, the power law passed (p = 0.011 to 0.12) but BIC on all the
data preferred the wrong law by 6.4 to 11.7 points, past the 6-point margin. So it is the
decision rule, not the calibration: alpha 0.01 over two rounds, and a 6-point margin, were
chosen in lattice-lab with the old, wider error bars and have not been revisited. At
2.9%, a fresh stream of 20 power-law questions would fail the 5% mark about one time in nine.

## Run 3, 2026-11-28: PASSED, no wrong answers

The decision rule's margin raised from 6 to 10 BIC points (research-loop 0b1fa3c, Kepler
9d4931a), the setting chosen by a study on development streams against a rule fixed before it
ran (`scripts/decision_rule.py`, results in [decision-rule.md](decision-rule.md)): of five
settings of alpha and the margin, those that kept every law's wrong rate at or below 2% in every
regime were a margin of 10 (with alpha 0.01 or 0.005) and no margin at all, and of those a margin
of 10 with alpha 0.01 named the right law most often. Same stream and marks as runs 1 and 2. Full
result in [selfcheck.md](selfcheck.md).

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.567 | >= 0.5 | pass |
| max_wrong_rate | 0.000 | <= 0.05 | pass (run 2: 0.050) |
| thin_max_wrong_rate | 0.000 | <= 0.1 | pass |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

What it costs, from the study (240 questions per law on the development streams): with 20 runs
per setting the right law named for a logarithm 60 times instead of 119, for a straight line 19
instead of 48 and for a power law 3 instead of 14, while the wrong one is named for a power law 4
times instead of 7; with one run per setting, for a logarithm 50 instead of 120, with wrong
answers 1 instead of 5. The constant and both exponentials are found as often as before. The
loop now says "inconclusive" where the evidence is a margin of 6 to 10 BIC points, which is where
its wrong answers came from.

## Run 4, 2026-11-29: PASSED, one wrong answer on thin data

A variance that follows the mean made the default for values (research-loop 17ee371, committed
before the run; Kepler b78b569). Same stream and marks as runs 1 to 3, run once. Full result in
[selfcheck.md](selfcheck.md).

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.567 | >= 0.5 | pass (run 3: 0.567) |
| max_wrong_rate | 0.000 | <= 0.05 | pass (run 3: 0.000) |
| thin_max_wrong_rate | 0.050 | <= 0.1 | pass (run 3: 0.000) |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass (run 3: 0.000) |

With 20 runs per setting every count in the table is the same as in run 3: the self-check's runs
scatter alike on the log scale, and with that many of them a variance free to follow the mean
comes out as one variance. With one run per setting nothing changed, as there is no scatter to
follow. With 4 runs per setting and a wide spread, where a variance function rests on three
degrees of freedom a setting, eight of the 120 questions came out differently:

| True law | Run 3 | Run 4 |
| --- | --- | --- |
| constant | 20 inconclusive | 1 right, 1 fragile, 18 inconclusive |
| logarithmic | 20 inconclusive | 1 right, 19 inconclusive |
| linear | 20 inconclusive | **1 wrong (a logarithm named)**, 19 inconclusive |
| power | 19 inconclusive, 1 none fits | 20 inconclusive |
| exponential | 18 right, 2 inconclusive | 18 right, 1 inconclusive, 1 none fits |
| exponential_area | 18 right, 1 fragile, 1 inconclusive | 19 right, 1 inconclusive |

Three more right answers and one wrong one. One wrong answer in 20 is inside the mark (two). It
is still a wrong answer that pooled errors did not give on this stream, and the self-check's
data are the case where pooling is right; twenty questions a law cannot say whether the new
default names wrong laws more often on thin data. What the new default buys is not measured
here: no question in the self-check has runs that scatter differently from setting to setting.
That is Kepler's `benchmark/scatter.py`.

Measured after the run, on the development streams of the decision-rule study (salts 7 to 12,
240 thin questions a law, each put through the loop pooled and varying on the same draws;
`scripts/scatter_default.py`, [scatter-default.md](scatter-default.md)). A measurement with no
marks: the default was already decided. Over the 1,440 questions, pooled / varying: the right
law named 455 / 451 times, a wrong one 1 / 2 times, fragile 7 / 8, inconclusive 958 / 966, none
fits 19 / 13. No law's wrong answers differ by more than one in 240. So on thin data that
scatter alike, where varying has only something to lose, it loses nothing that 1,440 questions
can show, and the wrong answer in run 4 is the draw.

## The group self-check, run 1, 2026-11-30: PASSED

A second self-check, for questions asked of several groups (`lab selfcheck --groups`,
research-loop 62fa154, Kepler 53552e4). Each of the six laws is followed by three groups, with
an `a` of their own (the law's, times 1, 0.8 and 1.25) and every other constant shared, and
asked with the groups pooled on normal and on thin data, and on normal data with each group on
its own. Its marks ([selfcheck.groups] in thresholds.toml) were written after one look on
development streams (salts 7 and 8, 40 questions a law: [group-selfcheck-look.md](group-selfcheck-look.md))
and before this run, the first on the self-check's own stream. Full result in
[selfcheck-groups.md](selfcheck-groups.md).

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| pooled_mean_correct_rate | 0.783 | >= 0.6 | pass |
| pooled_max_wrong_rate | 0.000 | <= 0.05 | pass |
| pooled_thin_max_wrong_rate | 0.000 | <= 0.1 | pass |
| false_difference_rate | 0.000 | <= 0.05 | pass |
| thin_false_difference_rate | 0.024 | <= 0.05 | pass |
| gain_over_each_alone | 0.292 | >= 0.15 | pass |

The true law named, of 20 questions, pooled / each group on its own: constant 19 / 19,
logarithmic 18 / 0, linear 9 / 0, power 8 / 0, both exponentials 20 / 20. So pooling finds the
three laws that one group at this scatter leaves open, about half the time or more, and
changes nothing where one group was already enough. No wrong law was named in any of the 360
questions, nor in the look's 720.

On thin data (4 runs per setting, spread 0.6) pooling three groups does not rescue the slow
laws: the logarithm, the line and the power law are named 0 times in 60, as with one group.
The exponentials are found, and for them the comparison of constants mostly cannot show that
`a` differs between the groups (hidden in 23 of 40, undecided in 8), which it says; once it
claimed a difference in the shared rate (1 in 41 compared, inside the mark).

What this self-check does not cover: groups that do not follow one law (a test,
tests/test_joint.py, has one: the verdict is "none fits" and the group that disagrees shows in
the tests given group by group); more or fewer than three groups; groups with different
numbers of runs.

## The group self-check, run 2, 2026-11-30: PASSED

The comparison of constants now writes the law about the middle of the settings, so that the
groups' level is compared inside the data (research-loop 23cd5df, Kepler ff624d8; Kepler's own
registered run of it passed, benchmark/HISTORY.md there). Finding the law is untouched, so the
first three marks and the gain are run 1's to the digit. What a constant "shared" means changed
with the law's writing, and the grading follows it: the synthetic groups differ in `a` and so
in their level; for a power law or an exponential the level is `a` and the rest is shared, and
for a line or a logarithm, where the level is the other constant, nothing is. Same stream, same
marks, run once. Full result in [selfcheck-groups.md](selfcheck-groups.md).

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| pooled_mean_correct_rate | 0.783 | >= 0.6 | pass |
| pooled_max_wrong_rate | 0.000 | <= 0.05 | pass |
| pooled_thin_max_wrong_rate | 0.000 | <= 0.1 | pass |
| false_difference_rate | 0.000 | <= 0.05 | pass |
| thin_false_difference_rate | 0.024 | <= 0.05 | pass |
| gain_over_each_alone | 0.292 | >= 0.15 | pass |

What the anchor changed, of the questions that named the right law. On normal data the verdict
on the constants is no longer undecided anywhere: for the power law it is right in 8 of 8 (run
1: 6, with 2 undecided), and overall right in 93 of 94 (run 1: 91, with 3 undecided), the other
one a logarithm whose slopes' difference did not show. On thin data it is right in 14 of 41
(run 1: 8) and undecided once (run 1: 8 times); in 25 it still cannot show that the levels
differ, which with 4 runs a setting and scatter of 60% they barely do, and once it claims a
difference in the shared rate, the same question as in run 1.

