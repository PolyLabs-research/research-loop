# Letting the loop go on by itself

**Put to 192 questions about truths it had never met, `lab go` settled 125 of them rightly. The same
number of runs, shared evenly over settings fixed beforehand, settled 93, and `lab ask` as it stands
28. It was wrong twice, by 10.04% and by 13.5% where it had promised 10%. All five marks, written
before the run, were passed (25 December 2026).**

**That plan was read once. Fixed settings that are measured until the same analysis is settled do
better: put to the same truths with new numbers on 28 December, the best such plans settled as many
questions rightly as `lab go` does. They were wrong more often, 9 to 29 times in 192 against 4
([below](#beside-plans-that-stop-by-themselves)).**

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
the money allows, checked and tested to that, and said to be no better. When it can pay for none of
them it does not stop before it has measured where it knows least, and at the setting kept aside.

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
own runs, and in a last test, y is known all the same, and the law is said not to fit. If such a law can
go another way between two settings and still come as near to them all, as a step can, the answer names
the two.

**And no law is needed to know y.** When none comes near, settings that reach across the range are
measured until their own runs give y there to the tolerance, whatever any law has to say, and straight
lines are drawn from one to the next (on log-log paper, where everything is above zero). Nothing is
fitted, and the other settings that were measured only have to agree. How far y may leave a line
between two settings is judged by how it bends around them, and twice that is allowed for; where it
comes to more than the tolerance, the setting half-way is measured as well. So it is where a line is
steeper, or less steep, than both beside it: that is how a jump would show. The loop then goes half-way
again and again, until the jump lies between two settings close together, and says that what y does
between those two is not known. The last test is at three settings that nobody has measured, half-way
in the widest gaps that are left (at up to ten for an outcome that repeats exactly, where one run tells
all). If what may be spent pays for all of that, y is "known" and no law is named. If it pays only for
a rougher level, the verdict stays "none fits", with y to that level and the price of the tolerance. A law
or curve that would fit, but whose constants cannot be told from the runs, is named as not judged; and so
is one on the question's list where another law was found.

**A law that fits can leave a stretch open as well.** Where y jumps between two settings, a step passes
both whether it climbs slowly in between or all at once: its constants are at a limit, and the runs only
bound them. Kepler says between which settings that is so. Nothing the law gives there is taken for
known, and no last test and no fresh run is made there, for it would test nothing. The next runs go
half-way across, again and again, as long as what y may do there comes to more than the tolerance: down to
two settings an eighth of a step of the check apart (about 5%), and from there on down to neighbours where
the settings come in steps and no more than eight of those are left. The answer is then given for the rest
of the range and names what is left: y goes from this to that between these two settings, and how is not
known. Where no setting lies in between it says that y goes from one to the other at once. A run made in
such a stretch does speak against a law that can go through all the others in no way that passes it as well.

An outcome that is the same every time is taken as known to a millionth of its size and no better. Two steps
that differ in the last digits alone are one answer then, and the stretch that both leave open is told like any
other. Without that the one that the fit happened to end at, of all the steps that pass, looked like the
only one.

**Where no setting tells how y is at another, a line says nothing.** So it is when the misses go by
classes of settings, when y is back where it was right beside the setting that misses most, or when y
at two settings or more is far from what those right beside them give: y goes by something else than
how large x is. No lines are drawn then. But a range of forty settings or fewer needs none: each of
them is measured, when what may be spent pays for that, and y is known at every one.

**Each setting may have something of its own.** How much a language model writes can hang on the very
number it was asked about, and how long a program takes on how its data happen to lie. From one setting
to the next y then goes up and down by more than its runs explain, it does so for good, and no setting
tells it of another. A y that goes fast, or in many steps, looks the same from afar, but two settings
right beside one another are then all but the same. So when the settings look like that, eight are
chosen for where they lie, and not for what y does there, and one more is measured right beside each.
(Right beside those that stand out most there is a step more often than not.) When the two of a pair
differ as well, the settings that stand out most are visited again, for what all runs of one visit share
does not come back. What is still there then is counted into how far y may lie from the lines, and told
with its size: as a fact when the pairs differ by more than their runs and their visits can explain,
and else as something that is allowed for. No number of runs elsewhere makes such an answer finer, and
the loop does not buy them. It measures every setting there is, when what may be spent pays for that.
Where the runs are used up before y is known to any level, what the pairs showed is told all the same.

**The experiment has to stay the same.** The runs of a step are made in mixed order over its settings,
and the check goes back to two of the first settings. When what a setting gives goes with when it was
measured, the same is measured once more; if that goes on, nothing is claimed. After what looks like
a warm-up the question is asked anew of runs made from then on.

**Runs that repeat exactly** are made once a setting, but not on faith: three settings have to agree
with themselves first and give three different values (or five settings, when there are only two
values), and across the whole range no setting is further than a step of the check from one that was
measured twice and gave the same. A law is then named only if it gives every value measured. At a
setting that was not measured such an outcome can do anything, and the answer says so.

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

192 questions on 24 and 25 December 2026: 16 truths, three regimes, salts 111 and 112, two questions
each, from commit 0c694e9, which holds the marks. The truths were written by another agent, with
orders not to say what they are, and whoever changed the loop first opened the file after the run
had been judged. It is `scripts/going_on_hidden.py` (sha256 55d33805d9c4..., as the marks say), and
worth reading: each truth is something people measure. **All five marks were passed.**

| Mark | Measured | Required |
| --- | --- | --- |
| settled and right to 10% everywhere, over the same for the fixed plan | 1.34 (125 against 93) | at least 1.15 |
| the same, over `lab ask` | 4.46 (125 against 28) | at least 2 |
| off by more than 10% somewhere, of the settled | 1.6% (2 of 127) | at most 10% |
| off by more than 20% somewhere, of the settled | 0 | at most 3% |
| a law on the question's list named that is not the truth, of all names | 4.2% (3 of 71) | at most 10% |

| Noise | Way of asking | Questions | Runs a question | Settled, and right to 10% everywhere | Settled, and off by more | Right name | A wrong law named | None fits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normal | go | 64 | 1,428 | 44 | 1 | 15 | 1 | 19 |
| normal | planned | 64 | 1,428 | 28 | 1 | 15 | 0 | 18 |
| normal | ask | 64 | 230 | 9 | 2 | 9 | 2 | 24 |
| precise | go | 64 | 80 | 43 | 0 | 20 | 1 | 21 |
| precise | planned | 64 | 79 | 37 | 0 | 17 | 1 | 23 |
| precise | ask | 64 | 33 | 17 | 0 | 13 | 4 | 31 |
| thin | go | 64 | 3,896 | 38 | 1 | 13 | 1 | 20 |
| thin | planned | 64 | 3,897 | 28 | 1 | 15 | 1 | 19 |
| thin | ask | 64 | 51 | 2 | 3 | 5 | 0 | 1 |
| **all** | go | 192 | 1,801 | **125** | 2 | 48 | 3 | 60 |
| **all** | planned | 192 | 1,801 | 93 | 2 | 47 | 2 | 60 |
| **all** | ask | 192 | 105 | 28 | 5 | 27 | 6 | 56 |

By what the truth was (settled rightly / settled wrongly / none fits, of the questions):

| The truth | Questions | go | planned | ask |
| --- | --- | --- | --- | --- |
| on the question's list: a power, two exponentials, a line, a logarithm | 60 | 58 / 0 / 0 | 48 / 0 / 0 | 24 / 3 / 0 |
| exactly a stand-in curve: an S-curve, a line in 1/x, a power law with a cut-off | 36 | 35 / 0 / 0 | 23 / 0 / 0 | 3 / 0 / 12 |
| smooth, on no list: two decays at once, a reaction rate against temperature, friction against speed, a dose-response curve | 48 | 32 / 2 / 12 | 22 / 1 / 14 | 1 / 0 / 25 |
| something local, on no list: a spectral line, a jump, a plateau, a cost that depends on multiples of 8 | 48 | 0 / 0 / 48 | 0 / 1 / 46 | 0 / 2 / 19 |

- **Nothing false was said of the 48 with something local in them**: none fits, each time. The same
  number of runs spread evenly once missed a spectral line, named a law and was off by 239%; `lab ask`
  did so once as well, and once called a jump a constant.
- **The two it got wrong** are a reaction rate known "to 10%" and off by 10.04% at its worst, and a
  dose-response curve under an S-curve, off by 13.5%. Of all it settled, what it said of y was off by
  2.6% at its worst setting in the middle case, and by 7.6% or less in 95 of 100.
- **Of 71 names, 48 are the true law.** Three are a logarithm for a power law with a cut-off (within
  3% of it all the same). Twenty are curves standing in for a law that is on no list; the answer calls
  such a curve a description, and so it is: at twice the furthest setting 19 of the 71 names were
  misleading (the truth outside the band they give there), 15 of them of this kind.
- **The band it states depends on the law being on some list.** It is a 95% band if one of the laws
  still standing is right. It held the truth at every setting in 57 of 58 settled questions where the
  law was on the question's list, in 35 of 35 where it was exactly a stand-in, and in only 15 of 34
  where it was neither, although what was said was right to 10% in 32 of these. The other figure that
  every answer gives, how close the runs alone hold y whatever the law, was kept in 127 of 127. It is
  larger, 23% in the middle case, and is the one to go by when nothing says that a law should hold.
- `lab ask` spent 105 runs a question where the others spent 1,801, so its row is no measure of how
  well it reads them.

### Since then

**The day after the run** nothing that decides was changed. What was published then is the version that
was tested, with a shorter line under its charts, one more remark, and one hole closed: an experiment
is now always run from its file as it is. Python's own store of compiled code goes by the second a file
was written in and its length, so an edit right after a run, to a text of the same length, went unseen.

The remark was for a fault found that night. The error of a law's constant comes out too small
beside a constant of a very different size, and so it depends on the unit of y. The same data were
read in fifteen units, 318 fits of 26 laws and curves in each, and compared with y at its own size,
1 to 32. A hundred times smaller or larger, 1% of the fits came out otherwise (an error at least 5%
too small, a score off by half a point, a law refused); a thousand times, 5% to 6%; a million times,
19% and 31%; a thousand million times, six in ten. So `lab go` said when y lay outside 0.02 to
20,000, and by what to divide or multiply it.

**Then the units were put right**, and the remark is gone. The fault was in Kepler, and in many more
places than the one that showed: where a fit starts, when it stops, how its slopes are taken, which
constants are said to be told apart (its benchmark/HISTORY.md, 25 December 2026). The loop had some of
its own: settings are now counted in steps of the range and not in ones, chance picks settings by
their place in it, and a table, a chart or a sentence reads the same in any unit. One experiment told
in seven pairs of units (lengths in thousandths, in a thousand millions and in miles; outcomes in
millionths, thousand millions and feet) is asked for the same runs, in the same order, and answered in
the same words: eleven kinds of truth, run by run. One rule goes by the numbers as they are written,
and is meant to: a range whose two ends are whole numbers means whole settings.

**And an answer is tried on fresh runs before it is written up** ([findings.md](findings.md)). The marks
above are of the loop without that step. It decides nothing about how an answer is reached, but
an answer that fails there is taken back, and the question goes on.

**When no law fits, y is told all the same**, as a rule, since 26 December 2026. In the run above the 60
questions of `lab go` that ended with "none fits" said how the laws miss, and nothing of y. What it does
now is under *How it decides* ("no law is needed to know y"). The marks above are of the loop without it.
It had sealed tests of its own on 28 December: 400 questions about twenty kinds of curve that people meet
and no law of the library describes, with at most 1,500 runs each. In 308 it said that y was known to 10%.
302 of these were good and 6 bad: within a factor of 1.1 at every whole number, but for those that the
answer itself leaves open. (The run above took a share of y, and left nothing out.) In 83 more it gave y to
a rougher level, which held at every setting in 81, and in 9 it said nothing of y. That is as good as the
best plain design, and no better. As many runs on 40 even settings, with a gap left open where y steps out of
line, are within 10% wherever they speak in 340 of the 400, and `lab go` in 346. And 40 even settings that are
measured until their own error bars are small say "known" in 306, which is so in 293, for 10% fewer runs. Of
fourteen other such designs each was clearly wrong more often or right less often, so what `lab go` saves is
picking one ([lines-results.md](lines-results.md)).

**A law at its limit is told as one**, since 27 December 2026 and with the Kepler of that day. Before, a
step whose rise fell between two settings was refused as a law, or was given errors far too small
for what lies between the two, or errors so large that the answer said nothing of y anywhere, whichever
way the scatter of the settings beside it happened to fall.

### Beside plans that stop by themselves

The plan of the registered run had fourteen settings and was read once, at the end. That is a weak
rival. On 28 December ten others were put to the same sixteen truths, with new numbers (192 questions,
salts 2831 and 2832): 7, 10, 14, 20 or 28 evenly spaced settings, all measured round after round and
read after each by the loop's own analysis, until that is settled ("once") or says the same twice
running ("twice"), within the runs that `lab go` may spend. An answer had to speak of nine tenths of
the range to count. Six guesses were written down and sealed first. **Four of them failed**, the main
one among them: that `lab go` would settle at least 20 more questions rightly than seven settings that
stop at the second verdict, the best plan of an earlier look. It settled 7 more, which is no more
than chance (p = 0.3).

| Way | Settled, right to 10% everywhere | Settled, not so | Of these, off by more than 20% | Right name | Wrong name | Runs a question |
| --- | --- | --- | --- | --- | --- | --- |
| **`lab go`** | **132** | **4** | 0 | 52 | 0 | 2,064 |
| 7 settings, once | 125 | 29 | 18 | 42 | 5 | 1,417 |
| 10, once | 137 | 17 | 6 | 48 | 2 | 1,562 |
| 14, once | 116 | 23 | 8 | 48 | 3 | 1,668 |
| 20, once | 110 | 25 | 10 | 51 | 4 | 1,811 |
| 28, once | 110 | 28 | 10 | 52 | 5 | 1,585 |
| 7, twice (named beforehand) | 125 | 17 | 13 | 44 | 2 | 1,838 |
| 10, twice | 126 | 10 | 2 | 50 | 0 | 1,888 |
| 14, twice | 109 | 9 | 1 | 51 | 1 | 1,981 |
| 20, twice | 93 | 14 | 5 | 49 | 1 | 2,066 |
| 28, twice | 74 | 15 | 4 | 45 | 1 | 1,965 |

- **Choosing the settings does not settle more questions.** Ten evenly spaced settings that may stop
  do as well, for a quarter fewer runs. The lead of 125 to 93 above came from the rival's being read once.
- **It makes the answers safer.** Of what `lab go` settled 2.9% was wrong, as had been guessed (at most 5%);
  of what the plan named beforehand settled, 12%. Its four wrong answers are off by 12.5% at most;
  the plans' worst are off by 35% to a factor of 4.4. Eight of the ten plans were wrong more often than
  chance explains. Two were not: ten and fourteen settings that stop at the second verdict (10 and 9 wrong,
  p = 0.07 and 0.27), which settle 126 and 109 rightly. This comparison was looked at afterwards and was no
  guess. The checks across the range, the last test and the try at breaking an answer are what the plans do
  not have. Which of these does it was not looked into.
- Seven settings had looked best before and did not come out so: which number is good is not known
  beforehand.
- The other guesses: at least 10 more right than the best of the ten (5 fewer: failed); where the law is
  known, at most 6 more right than seven settings (7: failed) and at most 5 more right names (8: failed), for at
  least a fifth more runs (22%: held).

So nothing more is spent here on how the loop chooses its settings. `scripts/plans_study.py` is the
program, and `docs/plans-registered.jsonl` has the answers.

## On a real experiment

[examples/settling-times-go](../examples/settling-times-go): how long two life-like rules take to
settle, at every size of torus from 8 to 512, two rules that no law of the library fits. With
expectations written first, and fresh soups run afterwards to check. It was within 6% and 7% of the
truth at fifteen sizes, for 14 minutes of one core. For the second rule it first said that the runs
allowed would not do and what enough of them would cost. Two of the four expectations failed.

[examples/asking-claude](../examples/asking-claude): how much a language model writes to multiply two
numbers, and how many words it says there are in a list. Every run is a call that costs money, and the
loop planned by that: $1.50 of the $9 allowed. No law fits either of them over the whole range, and
that is all it had to say of the second, though the runs show how y goes quite clearly. It is why the
loop now says what y is when no law fits; the two questions have not been put to it again.

## What it cannot see

- **A feature that fits between two measured settings.** Every answer says how far apart they are. The
  fresh runs that an answer is tried on lie in the widest gaps, and find some of these
  ([findings.md](findings.md)). Narrower things need a finer range, or luck. It matters most where
  no law fits and y is read from lines between the settings, since nothing else speaks for what lies
  there. The write-up of such an answer says how large a jump between two settings would have to be for
  the loop to look into it nine times in ten. A bump that is over before the next setting is not seen at
  all, nor is a corner that is sharper than the settings around it show. In the sealed tests one of 60
  narrow hills and dips was missed whole: the answer said "known to within 10%", and y was off by a
  factor of 1.84 there.
- **Small offsets that single settings have.** They show only where they are larger than what the runs
  leave open. The rule was put to invented settings such as the loop measures, 466 sets of each kind, each
  setting's mean known to about 3%. Where every setting had 8% of its own (one standard deviation),
  that was allowed for in 82% of the sets, and told as a fact in 76%; where it was 5%, in 46% and 36%;
  where it was 3%, in 14% and 7%; and where there was none, in none of the 466. With means known ten times
  better, 3% was found in 86%. Where visits to one setting differ by 5% among themselves it is harder: 8%
  was allowed for in 34%, and what was not there was told as a fact in 2 of the 466. A written finding says
  how large it would have had to be to show; when it was that large, it was allowed for in 94%. Offsets in
  only a part of the range can go unseen, since the rest of it shows none.
- **Many small steps** can look like such offsets. Of 50 questions about a y that goes up in seven
  steps, and has nothing else, none was answered so. But a y that takes a step at every third or fourth
  setting all along can be, once every setting of a long range was measured: of 40 tables from 8 to 119
  with means known to 3% that was told as a fact in 22 with a step at every third setting, in 7 and in 16
  of two kinds with one at every fourth, in 1 with one at every fifth, and in 2 of 200 where y was smooth,
  jumped once or went in steps of eight. y itself is known at each setting then, by its own runs.
- **How steep a jump is, when one setting has just caught its edge.** The answer then gives the steepness
  as measured and not as a bound, but its error can be too small by a factor of three, and y close to that
  edge can be off by more than its band says. So it is where the scatter is a tenth of
  the jump and more, and now and then where it is less: of 1,997 true steps with a scatter of a twentieth to
  a sixtieth of the jump, their place and steepness drawn by chance, 32 were rejected at 1% by what came at
  four other settings (20 would be chance), seven of them with p = 0.0001 and less.
- **y itself, in one question of seven where each setting has an offset and no law fits.** Of the 240
  questions of the sealed tests in which each setting had 8% of its own, 35 ended with "none fits" and
  nothing said of y. In 26 of these it saw, rightly, that some settings differ from those right beside them
  by more than x explains, and then drew no lines at all, where it should have given a wider level. 15 of
  the 35 stopped with more than half of their runs unspent. In the other 205 the level was rough (46% in
  the middle case), and in 158 of them y was nowhere further off. The offsets were allowed for in 81% of the
  240, and told as a fact in 67%.
- **What only looks like something about the experiment.** In 6 of the 640 questions of those tests the
  answer said something about the experiment that was not so, and nothing of y: five times that the misses go
  with whether x is odd or even (p = 0.001 to 0.01), once that the experiment does not stay the same
  (p = 0.0008). Such a p is that of one look, and a question has many. The size that is given for a drift
  is that of the trend that was fitted, drawn back to the very first run: it said 77% where settings that
  were measured again had changed by 2% on average.
- **An outcome that a program rounds.** It repeats exactly, and is off the very law it follows by the
  rounding, so no law is named: y is "known", and the answer says so when the nearest law is nowhere off by
  as much as one in the last digit that y has.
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
python scripts/going_on.py --worlds scripts/going_on_hidden.py --salts 111,112 --per-salt 2 --out again
python scripts/going_on.py --judge docs/going-on-registered.json     # the run above
```

The run itself, question by question, is `going-on-registered.json`. It took 23 minutes of one
core.
