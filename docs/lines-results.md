# When no law fits: how near is y to what `lab go` says?

`lab go` is given something to measure: a number y that depends on a setting x. It chooses where to measure and how often, and looks for
the formula (the law) that y follows. When none of those that it knows fits, it says what y is. This page is about that second case.

**It was asked 400 questions, twenty about each of twenty kinds of made-up curve that none of its laws describes. In 308 it said that it knew
y to 10%, and in 302 of these that was so at every setting that it spoke of.** (A run is one measurement. It scatters about y, mostly by 5 to
25%, and a question might take 1,500. 0.5% of the settings were left open on average, 9% at most.) In five of the other six answers y was off by
10.6% to 12.7%, at about 2 in 100 settings at most. In the sixth a thin layer lay between two settings, and y was off by a factor of 1.84
there. In 83 more questions it said that it knew y less well, to 19% in the middle one (the median), and in 81 of these that was so. In
nine it said nothing of y. Before this was built it could say how y goes in one of the first 200.

**We found no clear advantage over a well-chosen fixed design.** As many runs on thirty or forty evenly spaced settings, with a gap left open
where y steps out of line, come as near to y: within 10% wherever they speak in 343 and 340 of the 400 questions, `lab go` in 346 (those 302,
and 44 in which it had promised less). We also compared fixed designs that stop when their error bars are small.
One with forty settings claimed 10% accuracy on 306 questions and was right on 293, using 10% fewer runs.
We chose this comparison after seeing the results ([below](#beside-a-plain-design)).

**Where each setting had an offset of its own it did worse.** In 240 further questions each setting was off by 8% (one standard deviation),
as another day or batch can make it. In 35 of them it said nothing of y. In the other 205 it was rough, 46% in the middle one, and in 47 of
these y was further off somewhere than it said.

How this page counts was chosen after the answers to the first 200 questions had been seen. So it was laid down and sealed, and the other 200
were asked. They came out the same ([below](#asked-again)). The tables are of the first 200, unless they say otherwise.

## What was asked

Twenty kinds of curve that people meet when they measure something, ten questions of each with other numbers (and ten more in the
second run). The curves are formulas ([scripts/lines_hidden.py](../scripts/lines_hidden.py)), and a run is what the formula gives
with a scatter that the computer draws: 5 to 25% of y for eighteen kinds, 3 to 11% of the largest y for the tide and for the faintest
tone. Another AI agent wrote them, to our brief: 14 smooth kinds, three with one or two jumps and three with a narrow hill or dip,
none of them within 12% of a law of the library. Nobody who works on the program opened the file until the answers had been scored.

- **Settings are whole numbers, and a question may take 1,500 runs.** `lab go` chooses where they go and when to stop.
- **"Within 10%" is what the answer means by it**: for those eighteen kinds a factor of 1.1 at most between y as it is told and
  y as it is, however small y is; for the other two 10% of y, or of a tenth of the largest y where y is smaller.
- **It is judged at every whole setting from the first measured to the last**, but for what the answer leaves open itself:
  "between 90 and 94 it goes from 0.02782 to 0.04799, and whether it climbs or jumps there is not known". That is 0.5% of the
  settings on average, and 9% at most.
- **These are the answers before the last step**, in which `lab go` tries an answer on fresh runs and writes it up
  ([findings.md](findings.md)).

## What it said, and whether it was so

| What it said of y | The curve | Questions | So at every setting | So at 98% of them or more | How near it said: best, middle, worst | Largest miss: middle question, nine in ten below, worst | Runs | Settings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| known to 10% | smooth | 101 | 99 | 101 | 6.7%, 9.5%, 10% | 6.1%, 8.0%, 10.6% | 890 | 38 |
| known to 10% | one or two jumps | 28 | 28 | 28 | 5.3%, 8.0%, 10% | 5.4%, 7.1%, 7.8% | 545 | 31 |
| known to 10% | one narrow hill or dip | 27 | 25 | 25 | 7.5%, 9.4%, 10% | 6.1%, 8.0%, 84% | 840 | 47 |
| known less well | any | 38 | 38 | 38 | 10%, 18%, 100% | 9.3%, 26%, 47% | 1,450 | 46 |
| nothing | any | 6 | | | | | 1,445 | |

These are the first 200 questions. Runs and settings are those of the middle question (the median). (98% is of all the whole numbers in
the range, and most of those lie towards its upper end.) "Known" is held to the 10% that was asked for. An answer names a level of its own, often a lower one. Held to that,
one more was not so somewhere: 8.1% said, 8.6% off at one setting. The band that the report draws around y claims every setting at
once, with 95% confidence. It held at every setting that the report names in 181 of the 194 answers that tell y (93%).

## Beside a plain design

In how many of the first 200 questions was y within 10% at every setting that is spoken of? The plain designs spend as many runs as `lab go`
took on that question, shared over evenly spaced settings, with straight lines between them. (Evenly spaced on a logarithmic
scale of x, but for the five kinds whose range begins at 0.) Where y steps out of line between two settings, by more than 10%
and three standard errors from what the slopes on both sides make of it, the gap is left open, as `lab go` leaves it open.

| | 140 smooth | 30 with jumps | 30 with a narrow hill or dip | all 200 | Left open where y jumps |
| --- | --- | --- | --- | --- | --- |
| `lab go` | 115 | 30 | 27 | **172** | 0.7% of the settings |
| 10 even settings | 56 | 29 | 14 | 99 | 14% |
| 20 | 111 | 30 | 20 | 161 | 4.3% |
| 30 | 121 | 30 | 17 | 168 | 2.7% |
| 40 | 118 | 29 | 25 | **172** | 2.0% |
| 50 | 108 | 29 | 27 | 164 | 1.5% |
| 60 | 92 | 28 | 28 | 148 | 1.3% |
| `lab go`, with a line across every gap | 115 | 1 | 27 | 143 | nothing |
| 40, with a line across every gap | 118 | 0 | 24 | 142 | nothing |
| 40, with all 1,500 runs every time | 121 | 30 | 26 | 177 | 2.0% |

- **To choose the settings as it goes brings `lab go` no nearer to y.** It and 40 even settings each manage ten questions that the other
  does not. 30 and 50 are not far behind.
- **It closes in on a jump.** What it leaves open there is about a third of what 40 even settings leave open. A line drawn across a
  jump is wrong for either: off by 31% somewhere in the middle question of `lab go`, by 36% in that of the 40.
- Part of its runs had gone into looking for a law; those of the plain designs had not.

**And who knows when y is known?** A plain design can tell from the scatter of its own runs. Here all its settings are measured once more,
round after round, until so many standard errors of a setting's mean come to no more than 10%, or 1,500 runs are made. Then it says that y
is known, but for the gaps that it leaves open. Of all 400 questions, `lab go` said so in 308: **302 right, 6 wrong, 374,630 runs**. The plain
designs:

| | until 3 standard errors are within 10% | until 3.5 are | until 4 are |
| --- | --- | --- | --- |
| 10 even settings | 162 right, 205 wrong, 112,950 runs | 181 right, 183 wrong, 134,820 runs | 184 right, 177 wrong, 158,380 runs |
| 20 | 276 right, 84 wrong, 172,760 runs | 295 right, 63 wrong, 212,200 runs | 301 right, 53 wrong, 255,700 runs |
| 30 | 311 right, 46 wrong, 229,440 runs | 310 right, 30 wrong, 284,160 runs | 286 right, 24 wrong, 335,220 runs |
| 40 | 303 right, 40 wrong, 280,640 runs | **293 right, 13 wrong, 338,760 runs** | 261 right, 9 wrong, 390,680 runs |
| 50 | 283 right, 36 wrong, 326,850 runs | 265 right, 9 wrong, 387,300 runs | 230 right, 4 wrong, 437,350 runs |
| 60 | 262 right, 33 wrong, 362,275 runs | 241 right, 8 wrong, 421,657 runs | 208 right, 1 wrong, 468,925 runs |

- **Forty settings and 3.5 standard errors gave a similar result with 10% fewer runs.** The loop alone was right in 38
  questions and the fixed design alone in 29 (p = 0.33). The loop gave 6 wrong answers and the fixed design gave 13 (p = 0.17).
  Neither comparison establishes that the methods are equivalent.
- With ten settings, all three stopping rules missed too much between measurements. With sixty, many questions
  ran out of measurements before the plan could claim 10% accuracy.

These rivals were thought of when the page was checked, after the answers had been seen, and which of them is best was seen here too. Forty
is the best of the six numbers in the first table; in the next 200 questions it was thirty.

## What it got wrong

- **Four times "known to 10%" was not so somewhere.** A thin layer of plankton lay between two settings, 123 and 177, and was not
  seen: y is off by a factor of 1.84 there. (Every such answer says "if nothing sudden happens between two of them".) A dip in a
  wall's sound insulation was seen, but the line between two of its settings cuts off its lowest part: 12.7% off, 9.8% said. Two
  smooth curves were off by 10.6% between two settings, where they bend; 9.4% was said.
- **Three times it said something of the experiment that is not so**, among these 200 and the 120 further down. Twice the misses of the
  nearest law "go with whether x is odd or even" (p = 0.001 and 0.006). Once "the experiment does not stay the same"
  (p = 0.0008): the last runs were to be 77% lower than the first, where settings that were measured again had changed by 2%. (p
  is how often chance alone gives so strong a sign in one look, and here are hundreds of looks.) In all three nothing was said of y.
- **Twice it told of a step that was only scatter**, a jump from one setting to the next and a dip at a single one. The other nine such
  steps were real. y as told was within the level that it gave all the same.
- **Once the answer was a curve and not lines**, for the flow of a river: a power of x that changes its exponent, "a stand-in curve, not on
  the question's list, so a description with no reason behind it". y was off by 9.0% at most, and 10.1% was said.

**Fifty more questions do have a law of the library**, ten each of five laws. In 37 it named that law. In one it named a near relation,
a + b/x where the true power of x is -1.09. In 12 it named none and said that y is known. y was within 5% at every setting in all
fifty. The version before gave the same answer in 49; in the other it had named the law, and this one says that y is known to 5%.

## By what the curve is

| What y is | Known to 10% | So at every setting | To a rougher level | So at every setting | Nothing said | Within 10% wherever it speaks: `lab go` | 40 even settings | Largest miss, middle case | Runs | Settings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| growth against the dose of a poison (a little helps) (k01) | 9 | 9 | 0 | 0 | 1 | 9 | 9 | 6% | 900 | 31 |
| height of the tide over a day (k03) | 0 | 0 | 7 | 7 | 3 | 1 | 2 | 27% | 1,470 | 52 |
| time of a memory access against the size of the data (k04) | 10 | 10 | 0 | 0 | 0 | 10 | 10 | 6% | 870 | 47 |
| friction of an oiled bearing against its speed (k06) | 10 | 10 | 0 | 0 | 0 | 10 | 10 | 7% | 595 | 38 |
| stiffness of a plastic against temperature (k07) | 4 | 4 | 6 | 6 | 0 | 9 | 10 | 7% | 1,415 | 49 |
| takings against the price (two humps) (k09) | 9 | 9 | 1 | 1 | 0 | 10 | 10 | 6% | 850 | 33 |
| heat into boiling water against how hot the wall is (k10) | 5 | 5 | 4 | 4 | 1 | 8 | 10 | 7% | 1,225 | 49 |
| demand for electricity over a day (k12) | 10 | 10 | 0 | 0 | 0 | 10 | 10 | 6% | 795 | 49 |
| flow of a river against its level (k13) | 9 | 8 | 1 | 1 | 0 | 9 | 8 | 6% | 1,005 | 30 |
| the faintest tone heard, by its frequency (k14) | 0 | 0 | 10 | 10 | 0 | 0 | 1 | 17% | 1,460 | 32 |
| error on new data against the size of a model (k16) | 6 | 6 | 4 | 4 | 0 | 10 | 10 | 6% | 1,235 | 43 |
| the faintest light seen, by the time in the dark (k17) | 10 | 9 | 0 | 0 | 0 | 9 | 8 | 7% | 1,100 | 30 |
| creep of a hot metal over time (k19) | 9 | 9 | 1 | 1 | 0 | 10 | 10 | 6% | 1,225 | 32 |
| heat conductivity of a metal against temperature (k20) | 10 | 10 | 0 | 0 | 0 | 10 | 10 | 6% | 705 | 36 |
| friction in a pipe against flow: one jump (k02) | 9 | 9 | 1 | 1 | 0 | 10 | 9 | 6% | 395 | 30 |
| price of a piece against the number ordered: two jumps (k08) | 9 | 9 | 1 | 1 | 0 | 10 | 10 | 6% | 880 | 48 |
| speed of sound in a planet by depth: one jump (k15) | 10 | 10 | 0 | 0 | 0 | 10 | 10 | 5% | 590 | 30 |
| heat capacity of a crystal: a narrow hill (k05) | 9 | 9 | 0 | 0 | 1 | 9 | 7 | 7% | 985 | 46 |
| sound insulation of a wall: a narrow dip (k11) | 10 | 9 | 0 | 0 | 0 | 9 | 9 | 6% | 650 | 42 |
| chlorophyll in the sea by depth: a narrow layer (k18) | 8 | 7 | 2 | 2 | 0 | 9 | 9 | 6% | 1,035 | 52 |
| all | 156 | 152 | 38 | 38 | 6 | 172 | 172 | | | |

(k01 and so on are the names in the file.) The last three have one narrow hill or dip: at half its height, x at its far side is 1.1 to
1.4 times x at its near side. Runs are those of the middle one of all ten questions, settings and the largest miss of those in
which y was told.

Where y goes through zero (the tide) or comes near it (the faintest tone, in decibels), and the scatter does not shrink with it, 1,500
runs did not do for knowing y to 10% in any of the twenty questions. The answers say so, and nearly all say how many more it would take.

## When each setting has an offset of its own

In a real experiment it often has: it was measured on another day, or with another batch or machine. The twelve smooth kinds whose
scatter is a share of y were asked again with an offset at each setting that no number of runs there averages out: 8% of y (one
standard deviation).

- **In 100 of 120 questions the answer left room for such offsets, and in 85 of them it said outright that they are there.** In the 200
  questions without any it said so in none, and left room for them in one.
- **How y goes was said in 103**, and the level held at every setting in 82 of them, at 98% of the settings or more in 100. The levels are
  rough, 47% in the middle question. They have to be: with offsets of 8% some setting lies 29% off even the true curve. But they
  hardly tell easy questions from hard ones: one flat 45% for all would have held in 83. In three y was known to 10%, since every
  whole number in the range had been measured.
- **In 17 nothing was said of y, and that is a gap.** In 14 of them it saw, rightly, that some settings differ from those right beside
  them by more than x explains. It then drew no lines at all, where it should have given a wider level. Eight of the 17 stopped with
  more than half of their runs unspent. To measure more pairs of neighbours before giving up on lines would be the thing to try.
- **The report's band is too narrow there.** It claims 95%, and held at all the settings that it names in 87 of the 103 (84%). Without
  offsets it is a little too narrow as well: 92% of 391 over both runs.

| What y is | Allowed for | Told as a fact | y told | So at every setting | At all but 2% | Level, middle case | Runs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| growth against the dose of a poison (a little helps) (k01) | 7 | 6 | 9 | 5 | 8 | 48% | 750 |
| time of a memory access against the size of the data (k04) | 7 | 6 | 7 | 3 | 7 | 43% | 700 |
| friction of an oiled bearing against its speed (k06) | 9 | 6 | 9 | 4 | 8 | 45% | 815 |
| stiffness of a plastic against temperature (k07) | 10 | 8 | 10 | 10 | 10 | 51% | 710 |
| takings against the price (two humps) (k09) | 8 | 8 | 8 | 7 | 8 | 12% | 1,295 |
| heat into boiling water against how hot the wall is (k10) | 9 | 8 | 8 | 8 | 8 | 65% | 795 |
| demand for electricity over a day (k12) | 9 | 6 | 9 | 9 | 9 | 39% | 655 |
| flow of a river against its level (k13) | 9 | 8 | 9 | 7 | 9 | 52% | 760 |
| error on new data against the size of a model (k16) | 9 | 8 | 10 | 9 | 10 | 47% | 770 |
| the faintest light seen, by the time in the dark (k17) | 8 | 8 | 9 | 8 | 8 | 47% | 945 |
| creep of a hot metal over time (k19) | 7 | 6 | 8 | 7 | 8 | 47% | 705 |
| heat conductivity of a metal against temperature (k20) | 8 | 7 | 7 | 5 | 7 | 45% | 705 |
| all | 100 | 85 | 103 | 82 | 100 | | |

## The guesses written before

[lines-predictions.md](lines-predictions.md) was sealed before the questions were asked. All nine held, by wide margins: they had been
set low.

| Guess | Needed | Came out | For comparison |
| --- | --- | --- | --- |
| G1 "known", without the narrow kinds, is right | ≥ 90% | 100% of 129 | 42%: ten even settings with as many runs |
| G2 y is known to 10% | ≥ 50% | 76% of 170 | 0%: the version before |
| G3 an offset at each setting is allowed for | ≥ 70% | 81% of 120 | 0.5%: where there is none |
| G4 it is told as a fact where there is none | ≤ 5% | 0% of 200 | 71%: where there is one |
| G5 a rougher level, with such offsets, is right | ≥ 85% | 100% of 100 | 6%: the same answers held to 10% |
| G6 each jump is in a stretch left open, or y is right beside it | ≥ 80% | 100% of 30 | 0.7%: stretches as wide laid anywhere |
| G7 an answer about a narrow hill or dip is right | ≥ 60% | 93% of 29 | 10%: ten even settings |
| G8 questions with a law answered otherwise than before | ≤ 5 | 1 of 50 | |
| G9 a law is named where there is none | ≤ 10% | 0.6% of 170 (the river's curve) | 76%: where there is one |

**The guesses were scored more kindly than this page counts.** "Right" there lets y be further off at 2% of the settings (of up to 400,
evenly spaced), and takes a miss as a share of y, or of a tenth of the largest y, where the answer means a factor. That was seen when
the scores were in, and so was that ten even settings, with a line across every gap, are a weak rival. So the same answers were counted
once more, as above. By that count G1 comes to 127 of 129, G5 to 79 of 100 and G7 to 27 of 29, and G5 would have missed its mark.
(G3 left out three answers that allow for an offset and tell nothing of y.)

## Asked again

How this page counts was thought of after the first answers had been seen. So it was laid down, with eight guesses, and sealed; and then the
same program was asked 320 new questions about the same kinds of curve. Two more guesses, about the even settings that leave a gap open, were
sealed while it was being asked, before anybody had read an answer. ([lines-again-predictions.md](lines-again-predictions.md) has the
eight. The two are in a file that is not in this repository.)

| | The first 200 | The next 200 |
| --- | --- | --- |
| y known to 10% | 156 | 152 |
| so at every setting | 152 | 150 |
| y known less well, and so at every setting | 38 of 38 | 43 of 45 |
| nothing said of y | 6 | 3 |
| y within 10% wherever it speaks: `lab go` | 172 | 174 |
| 30 even settings with as many runs | 168 | 175 |
| 40 | 172 | 168 |
| 50 | 164 | 154 |
| left open where y jumps, by `lab go` and by the 40 | 0.7%, 2.0% | 0.5%, 1.7% |
| the report's band held at all the settings that it names | 181 of 194 | 180 of 197 |
| runs made, of those allowed | 64% | 61% |
| **With an offset at each setting** | **120** | **120** |
| room left for the offsets, and said outright that they are there | 100, 85 | 94, 75 |
| the level held at every setting | 82 of 103 | 76 of 102 |
| nothing said of y | 17 | 18 |
| the report's band held | 87 of 103 | 82 of 102 |

All ten guesses held. They left room beside what had come out the first time (A2 asked for 10, and 26 had come out), so they say that it had
not been a stroke of luck, and no more.

| Guess | Needed | Came out | For comparison |
| --- | --- | --- | --- |
| A1 "known" is so at every setting | ≥ 94% | 98.7% of 152 | 75%: 40 even settings, as many runs, a line across every gap |
| A2 questions with y within 10% at every setting: `lab go` less 40 even settings, all 1,500 runs, a line across every gap | ≥ 10 | 32, of which 30 are the questions with jumps, where such a line is always wrong | 0: 30 even settings less 40 |
| A3 the same difference, smooth curves alone | ≤ 5 | 0 | 32: all the others |
| A4 something is said of the experiment that is not so | ≤ 8 | 3 of 320 | 8: the like, with "that may be chance" |
| A5 a rougher level, with offsets, holds at every setting | ≥ 70% | 74% of 100 | 1%: the same answers held to 10% |
| A6 the report's band holds at all the settings that it names | ≥ 90% | 91% of 197 | 54%: a band three quarters as wide |
| A7 the gap between the two settings on either side of a jump, as a share of the range | ≤ 1.4% | 0.7% | 2.6%: as many even settings |
| A8 runs made, of those allowed | ≤ 72% | 61% | 100%: an even design |
| B1 the same difference as in A2, when the 40 have as many runs and leave gaps open | ≤ 8 | 6 | 36: the same 40, a line across every gap |
| B2 what is left open where y jumps, in percent of what those 40 leave open | ≤ 50% | 29% | 79%: where y is smooth |

What was not so this time: two answers "known" were off by 11.0% and 11.7%, each at fewer than 1 in 100 settings. Held to the level that they
name, two more were not so, at one setting each: 9.4% said, 9.5% off, and 8.4% said, 8.6% off. Two rougher levels were exceeded, at 1% and 2%
of the settings. One step of 19 was only scatter. And three times the misses "go with whether x is odd or even" (p = 0.01). That makes five
such false alarms in 640 questions, and each of them left y untold. To make fresh runs before believing it would be the thing to try.

## What this does not show

- **Twenty kinds are twenty.** Twenty questions about one kind are alike, so these are not 400 separate tests. And the curves are
  formulas: a real experiment has habits that nobody wrote into these.
- **Curves that a law nearly fits were not asked**, by the brief.
- The jumps are large: y changes by a factor of 1.3 to 1.8. A smaller one is harder to tell from scatter.
- A hill or dip narrower than these would be missed more often. And settings are whole numbers here: where any number is allowed, more can
  hide between two of them.
- The scatter is of the easy sort: every run by itself, of one size throughout, none gone wild, and nothing that drifts.
- Other ranges may be wider, other runs may scatter more, and 1,500 runs may be out of reach.

## Doing it again

```bash
for part in smooth own laws; do
  python scripts/lines_study.py ask --hidden scripts/lines_hidden.py --part $part --salt 2812 --each 10 --out mine-$part.jsonl
done
python scripts/lines_study.py tell mine-*.jsonl --old docs/lines-registered-before.jsonl
```

That takes about 50 minutes of one core. `lines-registered.jsonl` has the outcome of every question as it came out here; give it to
`tell` in place of `mine-*.jsonl` for the tables of this page. The local study used revision cf0cedd with Kepler b8ae11f,
and the earlier comparison used 5ea3962 with Kepler b529e36. These research-loop revisions are local identifiers.
The public change combines their work. The questions of the second run are those of `--salt 2813`, parts `smooth` and `own`, and their
outcomes are in `lines-registered-again.jsonl`; `tell` prints their tables without `--old`, and those of all 400 when it is given both files.
The ten guesses were scored with scripts that are not in this repository. (By those, with even designs laid out a little otherwise, the
comparison of A1 is 76% and B2 is 28%.)
