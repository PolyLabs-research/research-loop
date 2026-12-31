# research-loop

**Where should you measure next?** Give the loop an experiment and a range of settings.
It fits candidate laws, looks for places where their predictions differ most and measures
there. If every law fails, it can still estimate the curve and mark gaps it cannot resolve.

![Three plans tried the same 192 problems. The adaptive loop made four errors. Both fixed plans made seventeen. The ten-setting plan gave the most correct answers.](docs/measurement-plans.svg)

Each panel shows the [same 192 simulated questions](docs/plans-registered.jsonl) in the
same order. The loop chose its own settings. The other plans used evenly spaced settings. A circle means the answer stayed within 10% wherever it made a claim.
A cross means it missed somewhere. A square means the question stayed open.
The loop made fewer mistakes here and used more runs per question on average.

Where possible the loop tries an answer on fresh runs before writing it up as a numbered
finding. An append-only, hash-chained ledger records every prediction before its test.

This is lattice-lab's law-discovery loop with the lattices taken out. There the experiment was
a cellular automaton and the question was always how settling time grows with grid size. Here
the experiment is whatever you can run, and the question is "how does y depend on x".

## What did choosing the next measurement buy us?

The simulations let us check every answer against the hidden curve. The first row below
summarises the comparison above. Two further tests look at what happens when no candidate
fits and how well fresh measurements catch mistakes.

| Test | What happened | Where it fell short |
| --- | --- | --- |
| [Choosing where to measure](docs/going-on.md#beside-plans-that-stop-by-themselves) | The loop settled 132 questions correctly and 4 incorrectly. | Ten evenly spaced settings with an early stop gave 137 correct and 17 incorrect answers in about a quarter fewer runs. Four of six predictions failed. |
| [Estimating a curve when no law fits](docs/lines-results.md) | On 400 questions the loop claimed 10% accuracy 308 times. In 302 of those cases that held at every setting it covered. | One narrow feature fell between measurements. The estimate was off by a factor of 1.84 there. |
| [Checking answers on fresh runs](docs/findings.md) | Fresh measurements caught 25 of 42 wrong answers and stopped 5 of 253 good ones. | Of the final findings, 6.6% were wrong somewhere. Our target was at most 3%. |

The fixed plan above had the most correct answers among ten plans we compared. The plan we chose
before the test had seven settings and gave 125 correct and 17 incorrect answers. The difference
between 132 and 125 was inconclusive. [Check the counts from the saved runs](#checking-the-results).

## Asking a question

```bash
uv tool install --editable .     # from the repository root, gives the `lab` command
```

A question is a small file, beside the experiment it asks about:

```toml
id = "exit-time"
x = "side of the square"
y = "steps a random walk takes to leave it"
fit_at = [4, 6, 8, 10, 12, 16, 20]      # the settings the fit may see
heldout_pool = [28, 40, 56, 80]          # held back; the loop chooses which to test on
repeats = 20                             # runs at each setting

[experiment]
kind = "function"
function = "experiment.py:run"           # run(x, seed) -> a number
```

```bash
lab ask exit-time.toml --workers 4
```

```
lab: measuring the fit settings [4.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0]
lab: round 1: best fit by BIC: power (r2=0.9861); held-out settings [40.0, 56.0, 80.0]
lab: verdict: found (power)
```

The report (`lab/reports/exit-time-0.md`) gives the law, `y = a*x**b` with b = 1.93 ± 0.13
from the fit settings alone, each law's predictions with the ledger entry that recorded them,
the held-out measurements, the tests, and whether the verdict survives leaving settings out.

## Letting it go on by itself

`lab ask` answers with the settings you chose, and stops when they are used up. `lab go` is given a
range and what it may spend, and makes the choices: which settings, how many runs at each, what to
do about what it sees, what to ask next, and when to stop.

```toml
id = "exit-time"
x = "side of the square"
y = "steps to leave"
range = [4, 100]              # whole numbers; [4, 100, 2]: even ones; [4, 100, 0]: any number

[experiment]
kind = "function"
function = "experiment.py:run"
```

```bash
lab go exit-time.toml --runs 6000        # or --minutes 30, of the experiment's own time; or --spend 5
```

This is what it did with that, unasked (shortened):

```
round 1: first look: 26 x 5, 46 x 5, 87 x 5
round 2: tell the laws apart (line_in_square leads; ruling out power ... about 2,070 runs)
round 4: look again (without the setting 5 power fits; is it a low draw there?): 5 x 40
round 7: a row of settings (only 5 is odd so far; does that come back in steps?): 7, 8, 9 ... 17
...
none fits: ... its misses go with whether x is odd or even: each of those classes of settings needs
           a law of its own
asking next, because the misses go with x modulo 2: exit-time.go.even
asking next, because the misses go with x modulo 2: exit-time.go.odd
```

It was right: that walk leaves a square of side 5 where it leaves one of side 6. One run says little
here (they differ by a factor of two), and what was left of the 6,000 gave the steps for even and
for odd sides to 14% and 13%, with the price of 10% in the report.

**How it decides.** Beside your laws it keeps a list of plain curves that stand in for a law nobody
listed. There are two ways to settle a question: name a law, or know y to within the `tolerance`
(10% unless you say) whichever law is right. Each has a price in three parts: the runs that rule
out the rivals or narrow what is said of y; a check across the whole range; and a last test, at the
furthest setting, which is kept aside until then. It takes the first way it can pay for in full,
and when it can pay for neither it aims for as well as it can, checks and tests that, and says
what the rest would cost. Before it gives an answer it tries it where the runs speak most against
it, and goes back to the first settings to see that the experiment has stayed the same. The plan,
its reason, its price and every prediction are in the ledger before the runs.

**When no law and no curve fits**, it measures y all the same: each setting until its own runs give y
there, and straight lines from one to the next, with a closer look wherever y may jump or bend between
two of them. That is a description: it says what y is, and names no law. It was tried on 400 questions
about twenty kinds of made-up curve that no law here describes, with at most 1,500 runs each. In 308 it
said that it knew y to 10%, and in 302 of these that was so at every setting that it spoke of (in 110 of
the 308 it leaves short stretches open, together 9% of the settings at most). Once it was badly wrong: a
narrow layer lay between two settings, and y was off by a factor of 1.84 there. An exploratory comparison
found a similar result with forty evenly spaced settings, measured until their error bars were small.
That plan gave 293 right answers and 13 wrong ones, using 10% fewer runs. Where each setting had an offset of its own,
as another day or batch can give it, it did worse: in 35 of 240 questions it said nothing of y, and in 47 of
the others y was further off somewhere than it said ([docs/lines-results.md](docs/lines-results.md)).

**What you get.** One of four answers: `found` (a law is named), `known` (what y is, to the
tolerance), `inconclusive` or `none fits` (as a rule with y as well as it could be measured); what goes
with it (what was left out, how far apart the settings are, how close the runs alone hold y whatever
the law); and what is there for the next test:

- the report's **What to test next**, with settings, runs and price;
- `lab/tables/`, every run as a row, with what had been predicted for it;
- the questions it has already asked next: each class of settings on its own; the part of the range
  that a law fits; for an outcome that repeats exactly, which setting tells about which other
  (`lab relate`, below) and then y at every setting there is; after a warm-up, the same again.

Asked again it goes on from the runs already made, those of `lab ask` too, as long as the
experiment's files are the same or give the same numbers again. A table of measurements you already
have can be the start: with a `range` it says which rows to add, and without one it reads what is
there and needs no `--runs`. A person can be the one who measures: it says what it needs, and waits.

When every y is above zero it works on the log scale. Then y is the geometric mean of the runs,
their typical value, and errors are shares of it. For the plain average set `space = "linear"`. x and
y may be given in any unit: the same experiment told in others is asked, measured and answered in the
same way.

An experiment whose runs cost money can say how much: with `cost = "$"` in `[experiment]` every run
returns `{"y": ..., "cost": ...}`, and `lab go --spend 5` plans by the price of a run at each setting
and begins none once the 5 are spent.

In a registered test on 192 questions whose truths it had not met it settled 125 rightly and 2 wrongly
(off by 10.04% and 13.5%, where it had said 10%); as many runs shared evenly over settings fixed
beforehand, and read once, settled 93 rightly and 2 wrongly. Fixed settings that are measured until the
same analysis is settled are a stronger comparison. In the [second test](#what-did-choosing-the-next-measurement-buy-us),
`lab go` had no clear advantage in the number of correct answers.
[docs/going-on.md](docs/going-on.md) gives the full comparison.
[examples/settling-times-go](examples/settling-times-go) is the first real question put to it, with
its reports.

### The last step: it is tried once more, and written up

An answer was chosen, out of many, because it fits the runs so well. So when `lab go` has one it makes
more runs, at settings that nothing was measured at, a quarter as many as the answer rests on. What the
answer says of them is in the ledger first. They chose nothing, so they are the one test of the answer
that the search for it cannot have flattered. What was claimed is what is judged: a law that was named
has to fit them, and y that is "known to 5%" may not turn out further off than that.

- If they speak against it, it is no finding. The question goes on with those runs, once, and the
  report of the first answer says at its top that it did not hold.
- If they agree, it becomes a finding: `lab/findings/F1-exit-time.md`, with its chart, and a line in
  `lab/findings/README.md`, the list of them all. It says what was found in plain words and where it
  does not hold, what was expected and how that came out, what the fresh runs showed and how large a
  miss they would have shown; it keeps apart what was measured, what follows if the law is right and
  what nobody has looked at; and it says what would overturn it, what more would cost, and how to do it
  all again.
- It is held against the findings before it about the same experiment. The same again is not a new one.
  One that covers the old one's range and is sharper, reaches further or says something else takes its
  place, and the old one then says so. Later runs that speak against a finding put it in doubt.

Everything in it comes from the ledger, which keeps the sha256 of the text: `lab verify` says when the
file is not what was written.

In a registered test on 704 made-up experiments this step stopped 25 of 42 wrong answers and 5 of 253
good ones. Findings that were wrong somewhere came to 6.6%, where the answers without it came to 14.4%
and at most 3% had been hoped for: a narrow stretch where y does something else can still slip through.
[docs/findings.md](docs/findings.md) has the details, and
[examples/asking-claude](examples/asking-claude) the first questions it was used on that cost money.

**What you expect** can be written in the question before anything is measured, and is scored with the
answer, whichever way it comes out:

```toml
[[expect]]
says = "the exponent is 2"
constant = "b"            # or: law = "power" (this law is named), at = 50 (what y is there)
at_least = 1.9
at_most = 2.1
sure = 75                 # in percent, if you like: do three in four of these hold in the long run?
```

`lab writeup` does this step for answers that were given without it (`lab go --no-writeup`), and
`lab writeup F1 --runs 100` tries a finding on fresh runs that had none.

## Four kinds of experiment

| `kind` | The experiment is | You give |
| --- | --- | --- |
| `function` | a Python function `run(x, seed)` | `function = "file.py:run"` |
| `command` | any program, in any language | `command = "./sim --size {x} --seed {seed}"`; it prints its result (a number, or JSON with `"y"`) as its last line |
| `table` | measurements already made | `table = "data.csv"`, `x_column`, `y_column`, optionally `y_err_column` and `x_err_column` |
| `manual` | something a person does | nothing: the loop says what to measure and waits |

A **manual** experiment is the same loop at a person's pace. `lab ask` prints what to measure
and stops; you add the results to a CSV and ask again; it fits, writes its predictions to the
ledger, and tells you which further settings to measure; you measure those and ask once more
for the verdict. The predictions are on the record before you go back to the bench.

A **table** can be asked without saying which settings to hold out: the largest quarter of its
x values and every fourth of the rest are held back. The table was on the disk throughout, so
the ledger shows the order the loop kept and cannot show that nobody had looked.

An experiment returns a number, `None` for a run that failed, a pair (y, its standard error),
or a dict with `"y"`. A setting where a run failed is reported and left out of every fit and
test: it never counts for or against a law.

A function can import what lies beside its file, as a script can. Name such files under
`[experiment]`, as in `files = ["helper.py"]`: a change in them is then noticed like a change in the
experiment itself.

### Counts and successes

When each run gives a count or a yes/no outcome, say so with `data`:

```toml
data = "successes"   # run(x, seed) returns True/False, or {"y": successes, "trials": n}
data = "counts"      # run(x, seed) returns a count, or {"y": count, "exposure": e}
```

The laws are then for the probability of a success (Kepler's probability laws by default) or for
the rate, fitted by binomial or Poisson likelihood, with the extra variation between runs (seeds
that each have a rate of their own, batches of mixed quality) estimated from the runs. Each
held-out test finds its p by simulating the held-out tallies under the law, which stays honest
where few events are expected, as near a probability of 0 or 1. Taken as plain values instead,
counts made a true law fail its held-out test at the 1% level 12% to 18% of the time in Kepler's
benchmark (a registered run), and proportions never let it fail at all; as tallies, 0.2% to 1.9%.
For counts the extra variation may grow with the count, as it does when each run has a rate of
its own: with one number for every setting such counts made a true law fail 7% to 11% of the
time, and now 1.1% to 1.9% (a second registered run). A table gives them with
`trials_column` or `exposure_column`.

### Runs that go wild

If a run can go wild (a mis-set instrument, a simulation that crashed but still printed a
number), add `robust = true` to the question. Each setting's value is then a Huber location with
one scale shared by every setting, so a wild run neither drags its setting's value nor inflates
the errors, and held-out runs are judged with the fit's own scale, recorded in the ledger
before they are measured. Kepler's benchmark measured what it is worth: with 5% of runs wild,
plain means made a true law fail its held-out test at the 1% level 5.5% to 11% of the time,
and robust summaries 1.1% to 1.9%, with intervals 0.48 to 0.83 as wide (a registered run);
with clean runs both are at the nominal rate and robust intervals are 3% to 5% wider. It
needs repeated runs.

### Runs that do not scatter alike

The errors do not take the runs to scatter alike at every setting. An instrument with constant
absolute noise scatters more, in proportion, wherever the signal is small; counting noise goes
as the square root of the signal; a constant percentage scatters more, in absolute terms,
wherever the signal is large. So a run's variance is a power of its setting's mean, fitted to
the runs, and each test allows for how little a few runs say about it. One variance pooled over
every setting, which the loop used before, is too long where the runs agree closely and too
short where they do not, and a true law then fails its held-out test whenever the new settings
lie at the noisy end. Kepler's benchmark measured it (a registered run): where the scatter grew
toward the held-out settings, pooled errors made a true law fail at the 1% level 43% to 78% of
the time, and these 0.6% to 1.3%; where the settings do scatter alike the two gave the same
results.

After each round the report gives the power of the mean that the runs' variance follows, with
its error and a test that it is 0, first over the fit settings and again with the held-out ones.
`scatter = "pooled"` in the question brings the one variance back, and the report then says in
bold when the runs do not scatter alike. Robust summaries (`robust = true`) are pooled. Runs
that are not repeated have no scatter to follow, and are judged as before.

One case is not covered: y that comes out the very same in one part of the range and scatters in the
other, as when nothing at all happens below a threshold. The scatter of the noisy part is then taken
for less than it is, and `lab ask` refused a true step in 9 of 80 such questions (in 18 with one
variance for all), where one in a hundred is meant. `lab go` refused it in none of 18.

### Several groups

When the same experiment is done on several groups (lattices, materials, instruments,
conditions), name them, and the loop asks two things: what law the groups follow, and which of
the law's constants they share.

```toml
groups = ["square", "hexagon", "triangle"]

[experiment]
kind = "function"
function = "experiment.py:run"     # called as run(x, seed, group)
```

A command gets the group as `{group}`, a table says which column holds it (`group_column`),
and a person is asked for one results file a group.

**The law is found from all the groups at once.** Each law is fitted to every group, with
constants of its own in each; the held-out settings are the same in every group; each law's
predictions for every group are written to the ledger before any of them is measured; and a
law is judged by one test over all the groups' held-out settings. Groups that each leave two
laws standing can then settle it together: a logarithm with 35% scatter in three groups is
found in one round, where each group on its own is still undecided after two (in the group
self-check, below, pooling three groups names the right law in 78% of questions against 49%,
and no wrong law). The report also
gives each law's test group by group, which shows the group that disagrees when the groups do
not follow one law (the verdict is then "none fits"). `pool_groups = false` asks each group as
a question of its own, `<id>.<group>`, and compares them only if they all come out with the
same law; counts, successes, robust summaries and single runs are always asked that way.
Pooled, `max_runs` is for all the groups together.

**Then the constants.** The law found is fitted across the groups with every pattern of shared
constants, with the same errors for every pattern, and each pattern's ties are tested. The
report says only what those tests support. A tie that is rejected shows a difference; a tie
that is not rejected shows nothing, so the groups are called "not distinguished" in a constant,
never "the same" in it:

```
the groups differ in the level at size = 24 (a) and are not distinguished in b (p = 0.387 for
that tie; tying any more was rejected)
```

The groups' level is compared inside the data. A power law's amplitude is its value at x = 1
and an exponential's its value at x = 0, usually far from anything measured, and out there an
amplitude and an exponent trade off: "one exponent, an amplitude for each group" cannot be told
from "one amplitude, an exponent for each". So the law is written about the middle of the
settings (`a*(x/24)**b` for `a*x**b`; `compare_at` names another point), and its first constant
is the law's value there. The fit is the same; the question is now whether the groups are
level with each other where they were measured.

When the data still allow more than one account, the report says so and names neither. Kepler's
benchmark measured why all this needs care (a
registered run): with each setting's own error from three runs taken as exact, groups that
share an exponent were said to differ 32% to 36% of the time at the 1% level; with the errors
used here, 0.6% to 1.35%, and the verdict claimed a difference that was not there at most 1.5%
of the time.

The comparison of constants is a test on every complete setting of every group, not a held-out
prediction: the ties are fixed by the question before any data. It is made for values (not
counts or successes, and not robust summaries).

### A law of your own

The laws on offer come from Kepler's library. A question can add forms of its own:

```toml
laws = ["shifted_power", "edge"]          # library names and names defined below

[own_laws.edge]
formula = "c + a*x**(-2/3) + d/x"         # in x and the constants named in `start`
start = { c = 2.0, a = -4.0, d = 1.0 }    # the constants, and about where to look for them
```

Two uses. **A constant held at a known value**: a number written into the formula stays as it
is (the -2/3 above), where the library's `shifted_power` would fit it. **A form the library
lacks**, in x or in any expression of x: `c + a*(2*sqrt(x)/(1 + x))**b` is a law in a quantity
that is the same for x and 1/x.

An own law is fitted, ranked, tested on held-out settings and reported like any other, and is
recorded with the question, so a report rebuilt from the ledger still says what the name
stands for. Two cautions. A library law works out where to start from the data; an own law is
looked for from where `start` says, and from a few places beside that when no more than two of
its constants sit inside a power, an exponential or the like (one that is a place in x, as where
a step or a peak lies, or a scale of it, as how long a decay takes, across the settings
themselves). So give values of about the right size, and of the right sign. (A law whose
constants cannot be told from the runs is not judged. `lab go` says so of one on your list that
would have fitted, and of the others when no law fits. And where two like parts of a law can
change places, as two steps
can, a fit may call either the first: what you expect of a constant by its name is then only
judged if it comes out the same both ways.) And the self-check
below measured how often the loop names the right law among the library's laws; it says nothing
about a law you add.

Holding a constant sharpens the others only as far as the fit's weights allow. When a
setting's scatter changes a great deal while its value hardly moves, have the experiment
return each setting's mean with its own standard error (a pair, with `repeats = 1`): every
setting is then weighted by how well it is known. On made-up runs like the case this was
built for, a limit approached as x**(-2/3) (tests/test_own_laws.py), the limit's error was
0.0028 with the power fitted and 0.0016 with it held.

## The verdict

| Verdict | Meaning |
| --- | --- |
| found | One law passed its held-out test. No rival as simple comes within 10 BIC points of it on all the data (BIC scores a fit and counts its constants), and no law that failed the test, or could not be tested, fits all the data better by that much. And the verdict survives leaving out the smallest settings, and each setting in turn |
| known | (`lab go`) No single law, but y is known to within the tolerance over the range. Either that is so whichever of the laws and curves still standing is right. Or one law, though it does not fit exactly, is shown to be that close at every setting measured. Or no law fits, and straight lines between the settings give y, if nothing sudden happens between two of them. Where y may jump between two settings the answer names them, and says that what it does in between is not known |
| fragile | A law passed, but the verdict changes when some fitted setting is left out |
| inconclusive | No answer yet. Several laws passed and are too close to call; or nothing could be tested; or the one that passed fits all the data far worse than one that was rejected or could not be tested; or none passed, and one that could not be tested fits everything measured. `lab go` also says so when the experiment does not stay the same, and then says nothing of y |
| approximate | No law passed its held-out test exactly, but one law's recorded predictions came, with 95% confidence, within the question's `tolerance` of every held-out setting (only with a tolerance set) |
| none fits | Every candidate's held-out predictions were rejected, or none fits the data at all. `lab go` also says how they miss and, as a rule, y as well as it could be measured |
| awaiting | Not a verdict: the loop is waiting for measurements. Ask again when they are in |

Inconclusive is the common answer on hard cases, and is meant to be. `lab laws` lists the laws
a question may name; `laws = [...]` in the question chooses among them.

### When no law fits exactly

With many runs a law that is right to within a few percent fails its held-out test, and "none
fits" alone hides how near it came. So every verdict also says how close each law's recorded
predictions came to the held-out settings' true values. Each held-out setting's own runs give
an interval for its true value, with every setting covered at once at 95%; a law's bound is
its miss plus that reach. The intervals do not depend on any law, so all the laws' bounds hold
together and the smallest names the closest law:

```
every candidate's held-out predictions were rejected over all the groups (p < 0.01); the
closest, logarithmic, came within 18.9% of every held-out setting's true value (95%, every law
at once)
```

The report has the table for every law. If you know how close is close enough, say so before
asking: with `tolerance = 0.05`, when no law passes exactly and the closest law's bound is
inside 5%, the verdict is **approximate**, with that law named and checked for fragility like
a law found. A bound needs repeated runs at the held-out settings (or a single run with its own
error); it is for values with plain means.

A registered check on synthetic questions with a known truth (2,640 of them: with and without
the true law in the library, four regimes of runs and scatter, three groups pooled, and near
misses on either side of a 10% tolerance) passed every mark: every law's bound held at every
held-out setting in 98.5% of questions, and of the 46 laws named approximate none was in truth
more than 10% off ([docs/closeness-history.md](docs/closeness-history.md)).

### A last test, kept aside

The loop chooses among the laws you give it. When the true one is not among them, a wrong one
often fits the range it was tested in, passes, and goes wrong soon after. `confirm_at` guards
against that:

```toml
heldout_pool = [28, 40, 56, 80]
confirm_at = [120]                       # touched only once a law has been named
```

The setting is never fitted and never planned with. When a law has been found, every law still
eligible, refitted to all the data, writes its prediction there; then it is measured; and the law
is found only if it is found again. Choose the setting you want to use the law at, or the
furthest you can afford.

In a registered check on 660 synthetic questions, 360 of them with a true law the loop did not
have, it named a wrong law in 60, and 53 of those names misled (the truth at twice the pool's
reach lay outside the named law's own 95% band). With one setting kept aside 14 did, for 3% more
runs and 5 right names fewer in 102. The same setting put in the pool instead left 47
([docs/missing-law.md](docs/missing-law.md)).

### When no law fits: which setting tells you about which

Some outcomes follow no law and are tied together all the same. The cycle a ring of N cells ends
in jumps about with N, and is exactly twice as long at 2N. `lab relate` looks for such ties, one
whole number k at a time, tests them on settings it has not seen, and says what to measure:

```bash
lab relate ring.toml --targets 176,148,175
```

```
y(2x) = 2 y(x) held at 14 of 14 settings held out, so it fails at no more than 19% of settings
like them (95%); it is known to fail in the classes of 8, 16.

| Target | What settles it                 | Predicted |
| 176    | settled by 44, already measured | 496       |
| 148    | measure 37 (or 74)              | 349524    |
| 175    | nothing in the pool settles it  | -         |
```

It takes the same question file. A relation may miss only in classes of settings where the fit
settings had already shown it to fail; one clean miss anywhere else sinks it. On eleven real
systems it had not seen it reported exactly the right multipliers, and none where there is none,
and 66 of its 66 predictions at sizes nobody had run came out right
([examples/ring-machines](examples/ring-machines/README.md)). It can only find what the
measurements show: [docs/relations.md](docs/relations.md) has its error rates, and a case where it
fails.

A question that stops part-way (a killed process, a manual experiment) carries on from the
ledger when asked again. A question that has been answered is not run again; `--again` asks it
anew, and the ledger counts every question asked, since asking many turns up chance fits.

```bash
lab go q.toml --runs 2000   # go on by itself, from whatever has been measured, and write it up
lab writeup         # write up answers that have not been; lab writeup F1 --runs 100 tries one again
lab relate q.toml   # which settings tell about which others (when no law fits)
lab verify lab      # no entry edited; predictions before runs; sample records made again
lab report          # rebuild the last report from the ledger alone
lab selfcheck       # the loop against laws it was not told
```

## How far the verdicts can be trusted

The self-check puts synthetic data from known laws through the whole loop and counts how often
it names the right law, a wrong one, or neither. Its pass marks were fixed before it ran.
[docs/selfcheck.md](docs/selfcheck.md) is the latest run and
[docs/selfcheck-history.md](docs/selfcheck-history.md) every run, failures included.

A second self-check does the same for questions asked of several groups (`lab selfcheck
--groups`, [docs/selfcheck-groups.md](docs/selfcheck-groups.md)): its first run passed all six
of its marks, which were written after a look on other streams and before it.

**The first run failed one of its four marks; the second passed, at its mark; the third passed
with no wrong answers; the fourth, with a variance that follows the mean as the default, passed
with one wrong answer on thin data (the mark allows two in twenty).** Between runs 1 and 2 the error bars changed: they are now made by Kepler
from the runs (`kepler.runs`: the scatter of the runs about their own setting's mean, pooled over
the settings, with the held-out test against F on its degrees of freedom). Kepler's calibration
benchmark measured the old way making a true law fail its held-out test at the 1% level 16% of
the time with 3 runs per setting; the new way gives 0.9% to 1.1% at every count from 1 to 20.

Honest error bars made the loop more decisive, and for the hardest pair, a power law against a
logarithm, it then named the wrong law 2.9% of the time. Between runs 2 and 3 the decision rule
changed: a study on independent streams, against a rule fixed before it ran, raised the margin
a law must win by from 6 BIC points to 10 ([docs/decision-rule.md](docs/decision-rule.md)). That
keeps every law's wrong rate at or below 2% in every regime, at the cost of naming the right law
less often for the hard laws (a logarithm about half as often). See
[docs/selfcheck-history.md](docs/selfcheck-history.md).

The practical reading: inconclusive is the common answer on hard cases, and is meant to be;
with few runs per setting, prefer more repeats to more settings.

All of that is for true laws the loop has on its list. When the true law is not among those
asked about, a law it names is usually wrong in a way that matters further out, and nothing in
the data it has says so: see "A last test, kept aside", above.

### On real data with known answers

`scripts/realdata.py` asks the loop about Kepler's benchmark tables, real measurements whose law
is known from elsewhere, scored by a rule written before the first run
([docs/realdata.md](docs/realdata.md)). First run, 2026-11-28: right 4, wrong 0, no answer 3 of
7. The power law for the planets and for Jupiter's regular and irregular moons, and Newton's
cooling for a mug of water. For a discharging capacitor every law failed its held-out test (the
voltage levels off above zero, which no library law extrapolates), and for an enzyme whose law,
Michaelis and Menten's, is not in the library, inconclusive. It named no wrong law.

## What it does not do yet

- One x and one y. A law of several variables is not asked (Kepler can fit them).
- Errors in x are used when a table reports them with each single measurement (`x_err_column`,
  with `y_err_column`); not yet with repeated runs.
- The laws come from Kepler's library or from the question itself (above). Nothing proposes a new
  form. `lab relate` finds one kind of tie between settings, y at a whole number times x from y at
  x, and no other (not x to x + d, and none that takes two measurements together).
- Counts and successes are handled (`data = "counts"` or `"successes"`). Times that are only
  bounds (a run stopped before its event) are not yet used.
- Groups are pooled to find the law only for values with repeated runs; counts, successes,
  robust summaries and single runs are asked group by group, and their constants are not
  compared. Pooling takes the groups to follow one form of law.
- Only the reports and findings of `lab go` have a plot. What `lab ask` and `lab relate` find is not
  numbered or written up.
- `lab go` reads plain values, one group at a time (it asks each group in turn and does not
  compare their constants): no counts, successes or medians, and errors that an experiment gives
  with its values are kept and not used. It chooses settings of one x: it does not vary a second
  condition, raise a time limit that runs ran into, or think of a mechanism.

## Research that is not "y against x"

The package also keeps the other half of how lattice-lab was worked: registered studies, where
the predictions are written by hand (or by an LLM) from a first look, and a data ledger that
seals part of a dataset before anyone looks so that there is something unseen to test on.
`lab init` sets up a project with both, and a `CLAUDE.md` that tells an LLM how to work in it.

```bash
lab init ~/Documents/dev/my-question --title "What drives X?"
lab data add trades /path/to/trades.csv --note "..." --seen "..."
lab data split trades --by order --heldout 0.3 --tranches 3
lab new first-study && python studies/first-study/study.py register   # then commit, push, run
```

[docs/design.md](docs/design.md) describes both halves and what came from where.

## Checking the results

From the repository root with Python 3.12 and [uv](https://docs.astral.sh/uv/), use the
following commands to score the stored results. These checks make no paid model calls.

```bash
uv sync --python 3.12
uv run python scripts/plans_study.py tell docs/plans-registered.jsonl
uv run python scripts/lines_study.py tell docs/lines-registered.jsonl docs/lines-registered-again.jsonl
uv run python scripts/findings_check.py --judge docs/findings-check.jsonl
uv run python scripts/choosing_together.py tell docs/choosing-together.jsonl
uv run lab verify examples/asking-claude/lab --rerun 0
```

The [880-question comparison](docs/missing-law.md#which-settings-a-round-is-given) explains why
we kept the existing planner. The [Claude example](examples/asking-claude) includes its publication
notes and the limits of checking a record of calls whose answers can change.

## Developing

```bash
uv sync --python 3.12
uv run python -m pytest -q
```

The dependency on [Kepler](https://github.com/PolyLabs-research/kepler/commit/b8ae11f7745e34d97354bf8bdf8e88f209913349)
is pinned to commit `b8ae11f` in [pyproject.toml](pyproject.toml). This revision includes the
changes for measurement units and for fits at the limit of a law. A ledger written by
lattice-lab verifies here.
