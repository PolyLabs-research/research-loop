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

**It keeps more than your laws in play.** Beside the question's own list it fits some two dozen plain
curves (Tukey's ladder of powers for y and for log y, and seven with one more bend). They stand in
for a law nobody listed. Only a law that no curve as simple comes near can be named; and what is said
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

Before any registered run, two rounds of four reviewers each were set on it with the task of making
it say something false, lose or misuse a run, or waste them. They wrote their own experiments; a
finding counted when a script showed it. Most of what makes this loop careful comes from them.

@@REVIEWS@@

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

## The look (@@LOOKSALTS@@; not a result)

@@LOOK@@

So the marks in `thresholds.toml` ([going_on]) were written and committed.

## The registered run

@@REGISTERED@@

## What it cannot see

- **A feature that fits between two measured settings.** Every answer says how far apart they are.
  Narrower things need a finer range, or luck.
- **Small departures.** The check measures each setting to half the tolerance. A broad hump of one
  and a half times the tolerance often passes it. So every answer says beside the headline how
  close the runs alone hold y, whatever the law: that is the number to go by if none of the laws can
  be trusted, and it is two to three times larger.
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
