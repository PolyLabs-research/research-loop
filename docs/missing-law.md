# When the true law is not on the list

**It names a wrong law in about 1 question in 6, and 9 of those 10 names mislead. One setting kept
aside until a law has been named removes three quarters of them, for 3% more runs and 1 right
name in 20. The same setting simply added to the pool does not, and neither do further tests on
the data already there.**

Every check of the loop so far asked about laws that are in its library. This one asks what it
does when the true law is one it has never heard of: how often it names a wrong one, whether that
name does harm, and what prevents it.

It follows the golden-spectrum missing-law study of 2026-12-23, which offered the loop's own judge
two candidate laws with the true one left out, and found that it named a wrong one in 15% to 24%
of questions. Here every question is asked as it would be in practice: the full default library,
the loop's own planner, two rounds, the fragility check.

## The test

`scripts/missing_law.py`. Fit settings 8 to 32, a pool of 40 to 128, 20 runs of spread 0.35 a
setting (normal) or 4 of spread 0.6 (thin): the self-check's. Level and growth are drawn afresh
for each question. Five truths are on the list and six are off it: the logarithm of y straight in
x^0.5 or x^1.5, a constant floor under a square, a rise to a ceiling, an exponential that turns
into a slow power at 32, and a power law with a ripple that repeats at every doubling.

A name **misleads** when the true value at x = 256, twice the furthest setting of the pool, lies
outside the 95% band the named law gives there. For the true law that should happen 1 time in 20.

Three ways of asking, with the same further setting, 192:

- **today**: the pool ends at 128
- **reach**: 192 is in the pool from the start
- **confirm**: 192 is kept aside, and measured only when a law has been named (`confirm_at`)

And two tests that need no further runs, on the data already there: whether all the settings lie
about the named law as closely as their runs' scatter says (*fit*), and whether one more term,
(log x)^2, improves it (*shape*, Ramsey's test for a missing form).

## The look (salts 71 and 72; not a result)

| Arm | Runs per question | Right names, of 300 | Wrong names, on the list | Wrong names, off it, of 360 | Of those, misleading |
| --- | --- | --- | --- | --- | --- |
| today | 134 | 97 | 1 | 72 | 63 |
| reach | 138 | 127 | 2 | 74 | 58 |
| confirm | 138 | 95 | 0 | 22 | 14 |

The same questions in every arm. *fit* and *shape* would have caught 4 and 7 of today's 63
misleading names. So the marks in `thresholds.toml` ([missing_law]) were written, and the
registered run followed on salts 81 and 82.

## The registered run

2026-12-23, from commit dbba327, which holds the marks; 660 questions in each arm. It passed all
six.

| Arm | Runs per question | Right names, of 300 | Wrong names, on the list | Wrong names, off it, of 360 | Of those, misleading |
| --- | --- | --- | --- | --- | --- |
| today | 134 | 102 | 1 | 60 | 53 |
| reach | 138 | 130 | 1 | 58 | 47 |
| confirm | 138 | 97 | 1 | 16 | 14 |

| Mark | Measured | Required | |
| --- | --- | --- | --- |
| misleading names with confirm, as a share of today's | 0.264 | <= 0.4 | passed |
| right names with confirm, as a share of today's | 0.951 | >= 0.9 | passed |
| wrong names on the list with confirm | 0.003 | <= 0.02 | passed |
| misleading names with reach, over those with confirm | 3.357 | >= 2 | passed |
| misleading names the fit test leaves | 0.981 | >= 0.75 | passed |
| misleading names the shape test leaves | 0.925 | >= 0.75 | passed |

Off the list, by the true law (60 questions each; names given, and how many mislead):

| True law | today | reach | confirm |
| --- | --- | --- | --- |
| log y straight in x^0.5 | 5, 5 | 9, 8 | 1, 1 |
| log y straight in x^1.5 | 15, 15 | 11, 10 | 1, 1 |
| a floor under a square | 25, 24 | 19, 17 | 9, 9 |
| a rise to a ceiling | 8, 8 | 7, 6 | 2, 2 |
| an exponential that slows at 32 | 5, 1 | 6, 2 | 3, 1 |
| a power law with a ripple | 2, 0 | 6, 4 | 0, 0 |

## What it says

- **What matters is when the setting is used, not that it is there.** In the pool, the further
  setting is evidence for choosing among the laws: the loop then names more laws, right and wrong
  alike. Kept aside, it is a test of the law chosen, by a prediction made after every other
  setting has had its say. The two cost the same.
- **The tests already in the loop cannot see it.** A misleading law has passed its held-out test,
  beaten its rivals by 10 BIC points and survived every reduced fit. On the data in hand it is
  hard to fault: the lack-of-fit test would have caught 1 of the 53, the added term 4.
- **What still gets through** is mostly the floor under a square (9 of 14), and is mostly mild:
  ten of the fourteen names are off by less than a half at x = 256, where the median of today's
  is off by more than its own size.
- **Reaching further is worth doing for its own sake.** It names 130 true laws in place of 102.
  Put the pool as far out as you can afford, and keep the furthest setting of all aside.
- **Limits.** Six truths off the list, chosen by hand; one design of settings; synthetic runs. The
  share of real questions whose law is off the list is not known. `confirm_at` is not yet offered
  for groups asked together.

`scripts/missing_law.py` makes and judges the runs; every question's outcome is in
`missing-law-registered-*.json`.

## Which settings a round is given

28 December 2026. `lab ask` gives each setting that it could measure next a score: how well it separates
the pair of laws that it separates best. It takes the three with the best scores. In a first round on
this bench those are nearly always the three furthest (in 871 of 880). Would it do better to choose the
three together, each next one with a view to all pairs of laws and to what the ones before it will tell
(*joint*)? And would a rule do as well that does not look at the laws: the furthest setting, one half-way
to it, and the next one beyond those already measured (*spread*)?

`scripts/choosing_together.py`: 880 questions with numbers drawn afresh (salt 2829), a pool of fourteen
settings from 9 to 128, no setting kept aside, the same runs at the same setting in all three.

| Way of choosing | Right names, in 400 questions with the true law on the list | Wrong names, in 480 without it | Wrong names that mislead, in all 880 | Runs a question |
| --- | --- | --- | --- | --- |
| now | 143 | 82 | 74 | 142 |
| joint | 148 | 99 | 88 | 141 |
| spread | 146 | 80 | 75 | 141 |

Five guesses were sealed before the run (their file is not in this repository). Two of them were to decide:
at least 8 more right names with *joint* than now (there were 5), and no more misleading ones (there were
14 more). Both were missed, and the planner stays as it is. The other three held: *joint* named at least
one true law more than *spread* (two), it cost no more runs (99%), and going on, after each setting, to the
pair of laws still undecided that is separated best would have changed 1 first round of 877.

- **Settings that tell the listed laws apart may do less to show that none of them is right.** With the true
  law missing, a wrong one was named with *joint* alone in 34 questions and with the present way alone in 17
  (p = 0.024). Every law was ruled out with the present way alone in 25, with *joint* alone in 13 (p = 0.07).
  Of the wrong names that mislead, 30 came with *joint* alone and 16 with the present way alone (p = 0.054).
  Three counts of the same questions. The third is the guess that was missed, counted question by
  question; the other two were looked at only afterwards. A hint, and no more.
- **A rule that does not look at the laws did no worse** than either. All three ways had the furthest setting
  of the pool in nearly every first round (872, 878 and 880 of 880), so this says nothing about going
  without it.

Every question's outcome is in `choosing-together.jsonl`.
