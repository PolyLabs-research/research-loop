# Letting the loop go on by itself

@@HEADLINE@@

`lab ask` answers a question with the settings somebody chose, and stops when they are used up. In
its last registered run ([missing-law.md](missing-law.md)) 424 of 660 questions ended inconclusive,
often with the next measurement plain to see. And what comes after an answer has been a person's
choice nearly every time. The records of two studies run with this loop were read step by step: of
148 next steps the code had chosen 7, and in the reader's judgement a fixed rule could have chosen
84.

`lab go` makes those choices. A person gives an experiment, a range of settings and what may be
spent. The loop decides which data are worth making, makes them, reads everything again, asks the
questions that its answers raise, and leaves the runs, the prices and the open questions in a form
that the next test can start from.

## How it decides

The specification is the docstring of `src/research_loop/go.py`; what follows is the gist.

**It keeps more than your laws in play.** Beside the question's own list it fits twenty plain curves
(Tukey's ladder of powers for y and for log y, and nine with one more bend). They stand in for a law
nobody listed. Only a law that no curve as simple comes near can be named; and what is said
of y holds whichever of those that still stand is right.

**There are two ways to settle a question**: name a law, or know y to within the tolerance everywhere
in the range. Each has a price in three parts. The *route*: the runs that rule out the rivals, or
that narrow what is said of y. It is worked out in advance, without fitting, by taking the leading
law to be right and adding up what each further run would do. The *check*: settings across the whole
range, no further apart than a factor of about 1.5, each measured until its own standard error is
half the tolerance, because runs that tell two laws apart best sit at the ends of the range, where a
ripple in the middle does not show. The *last test*: the furthest setting, kept aside from the start.

**It takes the first way it can pay for in full.** A name; else y to the tolerance; else y as well as
the money allows, checked and tested to that, and said to be no better.

**Nothing is claimed without a passed last test**, and a pass counts only until one of the law's later
predictions fails. When the test fails, what the setting showed is believed: the laws are fitted
again with it, and another setting, beside the miss, is kept for the next one. After three failures
it stops.

**It tries to break its own answer first.** Before an answer is given, the settings whose runs speak
against it, and leave room for a miss larger than the tolerance, are measured as often again.

**When nothing fits it looks again before saying so**, since a low draw can make a true law miss. Then
it finds out how the laws miss. It measures right beside the setting that misses most, and along a
row of whole numbers, which tells apart a y that changes faster than the settings can show, odd
settings from even ones, a single odd setting, and a law that ends somewhere. What it finds becomes
the next question, asked on what is left.

**A law need not be exact to be an answer.** With runs enough every law of a real system fails. When
none fits, but one is shown to be within the tolerance at every setting measured, by that setting's
own runs, and in a last test, y is known all the same, and the law is said not to fit.

**The experiment has to stay the same.** The runs of a step are made in mixed order over its settings,
and the check goes back to two of the first settings. When what a setting gives goes with when it was
measured, the same is measured once more; if that goes on, nothing is claimed. After what looks like
a warm-up the question is asked anew of runs made from then on.

**Runs that repeat exactly** are made once a setting, but not on faith: across the whole range no
setting is further than a step of the check from one that was measured twice and gave the same. A law
is then named only if it gives every value measured. At a setting that was not measured such an
outcome can do anything, and the answer says so.

**Every step is a prediction first**, as in the rest of this package: the plan with its reason and its
price, and every law's prediction, are in the ledger before the runs that test them, and every run
has a seed number that no other run has had.

## Hostile reviews

Before any registered run, three rounds of reviewers (four, four and three) were set on it with the
task of making it say something false, lose or misuse a run, or waste them. They wrote their own
experiments; a finding counted when a script showed it. There were 210 (116, 57 and 37), and most of
what makes this loop careful comes from them. The worst, with the reviewers' own scripts run again on the
version that was registered:

| What it said | Then | Now |
| --- | --- | --- |
| A step of 25 to 80% near the top of the range: "found" or "known" for the whole of it | 11 of 16 settled, all wrong | 12 of 12 none fits |
| An outcome that gives the same every time at small settings only: "it repeats exactly, the table has it" | 10 of 12, all false | 0 of 12 |
| An experiment that warms up while it is measured: a law, and no word of it | 4 of 10 settled, all wrong | 0 of 10 settled, and told |
| A level that drifts steadily | 6 of 12 settled, 3 wrong | 0 of 12 settled |
| A rate that saturates, measured from 0 up: known to 10%, and off by 27 to 49% near 0 | 17 of 22 settled, all wrong | 22 of 22 found, none wrong |
| Runs of one round that share an error (another day): the band misses the truth | 9 of 10 settled | 3 of 9 |
| A smooth truth that is on no list: off by more than the 10% it claims | 1 of 10 settled | 0 of 15 |
| One run in 30 disturbed, 100 runs allowed: stops after some 25 with a hopeless price | 1 of 14 settled | 7 of 20 settled, none wrong, none stuck |

The last row is from a script of my own of the same kind. What is still wrong: of 12 truths with a
narrow bump, 40 to 100% high and a factor of 1.25 to 1.35 wide, one was called known and is 41% off,
since the bump lies between two settings that were measured.

What the reviewers found in the record has a test each: runs of an experiment that had since been
edited, more runs or minutes than were allowed, a run used twice, two commands at once, a power cut
in the middle of a line, a corrected or mistyped row in a person's file.

## The test

`scripts/going_on.py`. Every question is an experiment whose truth is known to the script and not to
the loop: settings from 8 to 256, runs that scatter about the truth on the log scale, in three
regimes:

| Regime | Runs a setting gets at a time | One run's spread | Runs that may be spent |
| --- | --- | --- | --- |
| normal | 20 | 0.35 | 2,000 |
| thin | 4 | 0.60 | 6,000 |
| precise | 3 | 0.05 | 200 |

The same questions are put in three ways:

- **go**: `lab go`
- **planned**: fourteen settings fixed beforehand, 8 to 256, with as many runs as `go` used on the
  same question, shared evenly, then read once by the same analysis and the same rules. It has fewer
  hurdles than `go`: no recorded prediction, no last test, no set accuracy at every setting. So on the
  same data it settles more easily
- **ask**: `lab ask` as it stands, on the same fourteen settings, the furthest kept aside

A question is **settled** when a law is named or y is said to be known to 10% everywhere. What counts
is whether that is true: a settled question is *good* when what was said of y is within 10% of the
truth at every whole number from 8 to 256, and *bad* when it is not.

## The looks (not a result)

On the truths of `scripts/missing_law.py`: five laws on the question's list and six off it, of which
four are among the stand-in curves. Salts 9911 and 9912, on the version before the third review: 112
of 132 questions, since the machine was wanted for other work and the last twenty were left. Salt
9921, on the version that was then registered: 33 questions. Together:

| Noise | Way of asking | Questions | Runs a question | Settled, and right to 10% everywhere | Settled, and off by more | Right name | A wrong law named | None fits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normal | go | 55 | 1,392 | 45 | 0 | 34 | 0 | 6 |
| normal | planned | 55 | 1,392 | 31 | 1 | 28 | 0 | 6 |
| normal | ask | 55 | 233 | 15 | 3 | 15 | 3 | 18 |
| precise | go | 55 | 73 | 48 | 0 | 41 | 1 | 7 |
| precise | planned | 55 | 74 | 45 | 0 | 37 | 1 | 7 |
| precise | ask | 55 | 33 | 20 | 0 | 20 | 0 | 26 |
| thin | go | 35 | 3,904 | 31 | 0 | 23 | 0 | 1 |
| thin | planned | 35 | 3,905 | 24 | 0 | 20 | 0 | 2 |
| thin | ask | 35 | 51 | 2 | 3 | 5 | 0 | 1 |
| **all** | go | 145 | 1,498 | **124** | 0 | 98 | 1 | 14 |
| **all** | planned | 145 | 1,498 | 100 | 1 | 85 | 1 | 15 |
| **all** | ask | 145 | 113 | 37 | 6 | 40 | 3 | 45 |

`lab ask` stops at its fourteen settings and two rounds, and so spends far fewer runs: that column says
what is left on the table, not that it reads its runs worse. The marks in `thresholds.toml`
([going_on]) were written and committed next.

## The registered run

@@REGISTERED@@

## What it cannot see

- **A feature that fits between two measured settings.** Every answer says how far apart they are.
  Narrower things need a finer range, or luck.
- **Small departures.** The check measures each setting to half the tolerance. A broad hump of one
  and a half times the tolerance often passes it. So the answer says beside the headline how close
  the runs alone hold y, whatever the law (when settings were measured more than once): that is the
  number to go by if none of the laws can be trusted, and it is two to three times larger.
- **What happens rarely.** An outcome that is the same in nearly every run, and far off in one of
  several hundred, looks like one that never is. What the runs did show is told (runs far from all
  the others at their setting are pointed out).
- **Beyond the range.** What a named law says further out is an extrapolation, and is given as one.
- **A slow change behind much scatter.** A drift is only found once it stands out from it: a third
  in a hundred runs is found at 5% scatter and mostly missed at 35%.
- **The cause.** A curve that stands in for a law is a description.
- **One x at a time**, plain values only: counts, successes, medians, errors that an experiment
  reports and the constants that groups share are `lab ask`'s.

## Doing it again

```bash
python scripts/going_on.py --salts @@SALTS@@ --per-salt @@PER@@ --out docs/going-on-registered
python scripts/going_on.py --judge docs/going-on-registered.json
```

@@FILES@@
