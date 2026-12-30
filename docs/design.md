# Design: what came from lattice-lab, what is new, what was left behind

Written 2026-11-28. The first version of this package ported only lattice-lab's registered
studies; the owner then said the loop he meant was the automatic one ("a framework where
people can run their experiments and auto analyse the results"), and that is now the centre
of it.

## Two loops

lattice-lab holds two, and both are here.

1. **The discovery loop** (`lab ask`): given an experiment and the settings it may try, fit
   every candidate law, choose the held-out settings where the laws disagree most, record each
   law's predictions, measure there, judge. No one writes the predictions; the laws do. This
   is the framework people run their experiments in.
2. **Registered studies** (`lab register`, `lab run`): the predictions are written by a person
   or an LLM after a first look, then tested once on data nobody has seen. For questions that
   are not "how does y depend on x". With it comes the data ledger, which seals part of a
   dataset before anyone looks.

## The discovery loop, part by part

| Part | In lattice-lab | Here |
| --- | --- | --- |
| The question | one rule on one lattice; x is the torus size, y the settling time | any x and y: `fit_at`, `heldout_pool`, `repeats`, and an `[experiment]` (`question.py`) |
| The experiment | LatticeLife sweeps | anything with `offset()` and `measure(settings, since)`. Four come with it: a Python function, any program, a table, a person (`experiment.py`) |
| One setting's value | the median settling time over seeds, from LatticeLife's observables | the mean of the runs on the fit scale (the geometric mean in log space), with the count and the sum of squares that Kepler's pooled scatter needs (`observe`) |
| What cannot be measured | seeds that never settle within the cap: the size is left out | a run that returns nothing: the setting is left out. The caps and reruns went with the lattices |
| Cost | cells × generations | runs of the experiment (`max_runs`); a table costs nothing |
| Fit, rank, predict | Kepler | Kepler, unchanged, at the commit lattice-lab pins |
| Planner | sizes where contenders disagree most; with one contender, the largest sizes | the same; with one contender, the settings furthest from anything fitted (`planner.py`). Choosing a round's settings together was tried and did no better ([missing-law.md](missing-law.md)) |
| Judge, decide, fragility | joint chi-square, Occam window, equivalence, leave-out variants | the same decision code; the errors and the held-out test now from Kepler's runs, below (`analysis.py`) |
| Report | Markdown from the ledger | the same (`report.py`) |
| Self-check | six laws, normal and thin data, marks fixed first | the same laws, settings and marks, plus a third part for the addition below (`selfcheck.py`) |
| Ledger, order check, verify | | unchanged in format: lattice-lab's 46 ledgers verify here |

### Two things that are new

**Carrying on.** lattice-lab's `ask` ran from start to finish in one call. Here every step
first looks in the ledger for its own entry and makes it only if it is missing. So a question
can stop and be asked again: after a crash, or because the experiment is a person at a bench.
That is what makes the `manual` kind possible, and it is the honest form of the loop for
slow experiments: the predictions sit in the ledger, committed and pushed if you like, while
the held-out measurements are made.

**Error bars made by Kepler from the runs** (since 2026-11-28). lattice-lab made each size's
error from that size's own seeds: the median absolute deviation of their log, the larger of it
and the median over sizes, taken as exact, with a chi-square test. With 20 seeds that is fine.
With a handful it is not: Kepler's calibration benchmark measured a true law failing its
held-out test at the 1% level 16% of the time with 3 runs per setting and 5% with 4 or 5. Now
the observations keep each setting's count, mean and sum of squares on both scales, Kepler
pools the scatter of the runs about their own setting's mean over the settings
(`kepler.fit_runs`), and the held-out test uses F on that scatter's degrees of freedom
(`kepler.heldout_statistic`): 1.0% to 1.2% at every count from 1 to 20 runs. Everything the
test uses except the held-out measurements (the predictions, their covariance, the scatter and
its degrees of freedom) is written to the ledger before the run, so the test is a complete
pre-registration. A setting's value is now the mean on the fit scale (the geometric mean in log
space), not the median, and the question's `statistic` and `error_floor` are gone. With one run
per setting the scatter about each law stands in, on K - k degrees of freedom; an experiment
may also report its own standard error (`y_err`), which is then used as exact. Judged by its own
scatter a poor law can pass for expecting so little (one date for what comes back every three and
a half days). So since 2026-12-28 no law is found while another, though it was rejected or could
not be tested, fits all the data ten BIC points better and more (`analysis.outdone`); one with more
constants has to be so far ahead that chance does it in fewer than one table of twenty. Nor is it
said that none fits while one that could not be tested, for the first settings did not tell its
constants, fits everything measured, or may, for with one run a setting nothing says whether it does
(`analysis.refused`): "inconclusive", and the next round has more settings to tell them by.

### Added on 2026-12-23: a last test, and ties between settings

Both follow the golden-spectrum missing-law study of that day, which used the loop as its judge
and found that it names a wrong law in 15% to 24% of questions whose true law was left out.

- **`confirm_at`** (`loop.py`): a setting kept aside until a law has been named, and then one more
  round there, planned and judged like any other. Kept aside rather than added to the pool: the
  same setting in the pool wins more right names and leaves the misleading ones
  ([missing-law.md](missing-law.md)).
- **`lab relate`** (`relations.py`): when no law fits, which setting tells about which other. The
  loop's own steps with relations in place of laws: scan, predict at settings not seen, measure,
  judge. A plain scan and a strict test, no network ([relations.md](relations.md)).

### Added on 2026-12-24: a loop that chooses its own next data

`lab go` ([going-on.md](going-on.md)). `lab ask` is unchanged: on 54 synthetic questions its ledgers
come out the same to the last hash as before.

- **Two ways to settle a question** (`go.py`): a law is named, or y is known to a tolerance whichever
  law is right. The second is what a next experiment usually needs, and it is often had where a name
  is not.
- **Curves that stand in for a law nobody listed** (`curves.py`), so that a law is named only when
  nothing as simple comes near it.
- **Runs planned by what they would do to the answer** (`picture.py`): the leading law is taken to be
  right and each further run's effect on every law's fit added up, which gives a route and its price.
  Without fitting, since a plan is needed at every step. Tried first: choosing the settings that lie
  furthest apart, or where the laws differ most, a batch at a time. They took two to four times the
  runs for the same answers (development only).
- **A check across the range and a last test before anything is claimed.** Without the check, five
  questions in 78 were settled and wrong by more than 10% (development only): the runs that tell laws
  apart sit where a ripple does not show.
- **An answer is tried where it is weakest before it is given.** On truths that are on no list, the
  one wrong answer in ten was off at a setting whose own runs already spoke against it.
- **Laws weighted by the variances they are scored with** (`scatter.py`). Kepler (88974988) takes a
  law's constants from a fit weighted by numbers of runs and scores it there with the variances.
  Where the variances differ a lot between settings those are not the best constants for that score,
  and a law with one constant more can come out ahead of the true one. An early version of this loop
  did the same and ruled a true straight line under a constant error out in 6 of 18 questions.
  `lab ask` did it until Kepler took its score where each law does best (25 December 2026): with
  c + a x^b on the question's list beside such a line it had found the line in 9 of 25 questions (5
  runs at each of ten settings), and then in 25 of 25. The same module lets a setting's own scatter
  have a say where a power of the mean does not describe it (Smyth's moderated variance), gives every
  visit an error of its own when runs made at different times differ, and looks for a drift. Tried and
  dropped: fitting the power to the logs of the variances, as Smyth does. It is less disturbed by one
  wild setting, and far too sure of itself when an outcome is mostly the same and rarely not.
- **Settings are measured in mixed order, and the first ones again at the end** (`experiment.py`).
  Low settings used to come first, so a drift looked like something that x does.
- **How laws miss is looked into, and asked about next** (`misses.py`, `chain.py`).
- **Deciding is kept apart from doing.** `Going.decide` reads the runs and gives the next step, and
  changes nothing; what a step rests on is written in its plan. An earlier version changed its mind
  while deciding, and wrote plans, predictions and verdicts from a reading it had just given up.
- **Runs are made in child processes**, numbered over all settings, and used again later only while the
  experiment's files are the same or give the same numbers (`experiment.py`, `provenance.py`). Even
  then three are made again, since an experiment may read something that nobody watches.

Not taken: a learned policy for choosing the next measurement. A sibling project is looking at those;
in the studies so far simple rules came close to them.

### What the loop does not do

One x, one y. Laws from Kepler's library only. Gaussian scatter about a centre: Kepler's
binomial, Poisson and censored likelihoods are not used. No plot in the report (`lab go` draws one).

## The self-check failed one mark

See [selfcheck-history.md](selfcheck-history.md). In short: normal data and single-run data
passed with no wrong law named; thin data (4 runs per setting) named a wrong law for 3 of 20
linear questions against a limit of 2. On 960 other questions of that kind it is wrong 1.3% of
the time, and lattice-lab's own code 2.9%, so this looks like the fixed stream's draw. The
marks are not changed and the run is recorded as failed.

## Registered studies and the data ledger

Kept from the first version, unchanged.

- `study.py`: lattice-lab's harness (question, predictions, execute, decide, rerun; register,
  run, resume), plus `uses` (the sealed tranches the run reads) and a refusal to run from a
  tree with uncommitted changes.
- `claims.py`: the form the later lattice-lab studies converged on, a number inside a bound,
  judged held, failed or not tested.
- `data.py`: takes starting data in (sizes, hashes, what was already known of it), splits it
  once into an open part and sealed tranches (by row, by key, by file, or by order), and
  records which registered study claimed and spent each tranche. Reading a sealed tranche
  through the module raises `Sealed`. This guards against accident and leaves a record; it is
  not a lock, since the files are on the disk.
- `templates/`: `lab init` writes a project with a `CLAUDE.md` (how an LLM works in it), a
  plan, a decisions log, a status file and an example question.

The two loops share the ledger format and `lab verify`. They do not yet share the data ledger:
a `table` question reads its file directly, without the seal.

## Left behind

Consultations (`consult.py`), the LLM pilots, the Lean proofs, pod launchers, the website.
lattice-lab itself is untouched.

## Not yet tried

- No real experiment of yours has been through `lab ask`. The examples are a random walk, an
  exponential and a straight line with known answers.
  (Since then: the settling times of life-like rules, `examples/settling-times` and
  `examples/settling-times-large`, and through `lab go` `examples/settling-times-go`.)
- The `manual` kind is tested by a script playing the person, not by a person.
- The project protocol (`CLAUDE.md.tmpl`) has not been followed by an LLM on a real question.

## Decisions for you

1. **The failed mark.** (a) Leave it failed and on the record, with the caution in the README
   about few repeats; (b) correct the small-sample scatter estimate (the likely cause of true
   laws being rejected too often at 4 runs), test it on other random streams, then run the
   self-check once more. I recommend (b): it is a real weakness that lattice-lab shares, and
   people's own experiments will often have few repeats. An hour or so, nothing to spend.
2. **A first real experiment.** Which of yours should go through it first? That will show
   what the question file and the report are missing faster than anything I can build blind.
3. **What comes next in the loop.** In the order I would take them: a plot in the report;
   bounded times (Kepler has the likelihood; counts and successes are done, below); a `table` question
   that reads through the data ledger's seal; laws of two variables.
4. **The name and where it lives.** `research-loop`, local only, at
   `~/Documents/dev/research-loop`, on `main`, not pushed. A GitHub repository is yours to
   make or to ask for.
   **Decided 2026-11-30:** the name stays `research-loop` (it is the package's, and other
   projects already depend on it by that name), and it lives at
   `github.com/PolyLabs-research/research-loop`, private.
5. **Whether `scatter = "varying"` should be the default** (2026-11-29). It cost nothing in
   Kepler's benchmark where the runs scatter alike and is the difference between a true law
   found and a true law rejected where they do not, and nobody knows which their experiment is
   before running it. Against: it does not go with `robust`, it changes what every existing
   question does, and the self-check has only been run with pooled errors. I recommend making
   it the default after one self-check run with it, marks unchanged.
   **Decided 2026-11-29: yes.** It is the default for values that are not summarised robustly;
   the self-check run with it is run 4 in [selfcheck-history.md](selfcheck-history.md).


## Counts and successes (2026-11-29)

`data = "counts" | "successes"` on a question. Each setting's observation keeps its tally (the
total, the trials or exposure, and the Pearson chi-square of its runs about their pooled
proportion); laws are fitted with `kepler.fit_tally` (binomial or Poisson maximum likelihood on
the totals, the dispersion from the runs where they tell anything, the covariance multiplied and
the log-likelihood divided by it); each prediction records its centre and covariance on the
logit or log scale, the dispersion and the fit settings' design; and the held-out test is
`kepler.tally_heldout_statistic`, whose p comes from simulating the held-out tallies under the
law. Kepler's `benchmark/tallies.py` measured it (HISTORY.md there): treated as values, counts
made a true law fail at the 1% level 12% to 18% of the time; as tallies, 0.3% to 1.35% wherever
the dispersion is one number for every setting (the registered run). Where the variance grows
faster than the mean the tests ran hot (7.3% to 11.5% in the registered run).

Since 2026-11-29 the dispersion of counts may grow with the count (Kepler's `fit_tally`, D(m) =
phi + psi m for a run's expected count m), which is what runs that each have a rate of their own
give. Nothing in a question changes. Each prediction records the `parts` that rebuild its
covariance under any dispersion, which the held-out test needs, and a fitted dispersion of 0 at
the origin is no longer read as missing. Kepler's second registered run for counts passed every
mark: counts whose variance grows with the square of the mean fail a true law 1.1% to 1.9% of
the time at the 1% level (7.0% to 11.0% with one dispersion), and all eighteen situations of
counts and successes 0.2% to 1.9%. Poisson counts pay a little for the second number (0.8% to
1.7%, against 0.3% to 0.9%). A ledger written before the change is judged as it was: its
predictions carry no `parts`, and the test then uses the one dispersion they recorded.


## Runs that do not scatter alike (2026-11-29)

`scatter = "varying"` on a question; the default for values since the same day, with
`scatter = "pooled"` for the one variance of before (decision 5 above, and self-check run 4).
The laws are fitted with
`kepler.fit_runs(..., varying=True)`: a run's variance on the fit scale is a power of its
setting's mean, fitted to the settings' own variance estimates; the constants are the pooled
fit's, their covariance and the BIC use each setting's variance. Each prediction records, beside
its centre, the fit settings' design (their variance estimates and how the constants move with
each setting's mean) and the `parts` that rebuild the predictions' covariance under any
variances, so the held-out test is still made from the ledger alone:
`kepler.varying_heldout_statistic` fits the variance function again to the fit settings' runs
and the held-out settings' runs together and finds its p by simulating the whole procedure.

Every plan and every verdict records how the runs scatter (`scatter_summary`: the fitted power,
its error, and kepler's `scatter_trend` test that it is 0), the plan over the fit settings and
the verdict over all of them, and the report says in bold when the runs do not scatter alike
and the question pooled them. The plan's look is often blind (five runs at seven settings of a
signal that sinks by a factor of three: the trend is seen 77% of the time at the 5% level, and
by Bartlett's test 56%); the verdict's, with the held-out settings, rarely is.

Kepler's `benchmark/scatter.py` measured it (HISTORY.md there; a registered run that passed
every mark). Pooled, a true law failed its held-out test at the 1% level 43% to 78% of the time
where the scatter grew toward the held-out settings, and 0.0% to 0.2% where it shrank toward
them; varying, 0.6% to 1.8% in all fifteen cells, with each constant's 95% interval holding the
truth 93% to 96% of the time (pooled: down to 85%). Where the runs do scatter alike the two
gave the same false rejections and the same power.

It does not go with `robust` (Kepler has no robust form of it: a question with `robust = true`
is pooled unless it says otherwise, and asking for both is an error), and it is for values:
counts and successes have their own errors, above.


## Several groups (2026-11-29, pooled since 2026-11-30)

`groups = [...]` on a question. The experiment is told the group: a function is called
`run(x, seed, group)`, a command has `{group}`, a table a `group_column`, a person one results
file a group.

**Two ways to find the law.** Pooled, the default (`research_loop.joint`): the unit is the law
across the groups. Each law is fitted to every group at once with constants of its own in each
and errors from all the groups' runs (Kepler's `fit_group_runs`, nothing shared), the laws are
ranked by that fit's BIC, the held-out settings are the same in every group and chosen where
the contenders disagree most with the groups' disagreements added in quadrature, each law's
predictions for every group are written before any group's held-out run starts, and each law
is judged by one test over all of them (`group_heldout_statistic`). The decision is the loop's,
with the joint fit in place of the fit: survivors refitted to all the data, a law named only
when every rival is rejected, decisively worse by BIC or practically the same law in every
group, and a fragility check that leaves the same settings out of every group. It is a
separate loop beside the first, which is unchanged. Each group on its own
(`pool_groups = false`, `research_loop.groups`): each group is asked as a question of its own,
`<id>.<group>`, by the loop as it stands, and the groups are compared only if they all found
the same law.

**Why pool.** The groups' evidence about the form of the law adds: BIC differences sum over
the groups and the held-out test has every group's settings. The self-check's laws with 35%
scatter and 20 runs per setting are mostly left open by one group; with three groups pooled
they are mostly found: in the group self-check (`lab selfcheck --groups`, run 1 in
selfcheck-history.md, all six marks passed) a logarithm is named 18 times in 20 pooled and
never by the three groups one at a time, a straight line 9 and a power law 8, with no wrong law
named. **What pooling assumes** is that the
groups follow one form of law. If they do not, no law passes the joint test and the verdict is
"none fits"; each law's test is also recorded group by group, which shows where it fails.

**The ledger.** A pooled question is one `question` entry (`pooled`, with a records file a
group), and each round has one `run_started` and one `observations` entry a group. A verdict
cites every group's run and observations; the order check requires every prediction to precede
every group's held-out run, and checks each group's records. `lab verify` makes sample records
of each group again.

**The comparison of constants** is Kepler's (`kepler.groups`), the same in both ways: the law
fitted across the groups with every pattern of shared constants, to every complete setting of
every group, with errors made from the runs and the same for every pattern (a level of
variance for each group and a power of the setting's mean, or with `scatter = "pooled"` one
variance for all). Each pattern's ties are tested against sharing nothing by the extra sum of
squares. `sharing_verdict` then says what the tests support at the question's `alpha`: the
patterns whose ties are not rejected, and that are not part of a larger pattern also not
rejected, are the simplest accounts the data allow. One such account: the groups are shown to
differ in every constant outside it and are "not distinguished" in those inside. Several: the
groups differ and the data do not say in which constant, unless BIC separates the accounts by
`decisive_bic`. The `sharing` entry records every pattern with its test, the verdict, and each
group's constants with intervals, under the named pattern and with nothing shared.

**Where the level is compared.** The law is written about a point inside the data before its
constants are compared (`kepler.anchored_law`; the middle of the settings, or the question's
`compare_at`), through whichever constant scales or shifts it: `a*(x/x0)**b` for a power law,
`b + a*(x - x0)` for a line. That constant is then the law's value at x0. The fits are the
same; the tie on it asks whether the groups are level with each other where they were
measured, where before it asked whether their curves meet at x = 1 or x = 0, far outside the
data, and there an amplitude and an exponent trade off: in Kepler's registered run the verdict
could not say which of the two differed 88% to 95% of the time. The `sharing` entry records the
anchor and the law as written, and the report labels the constant ("the level at L = 24 (a)").

Kepler's `benchmark/groups.py` measured the comparison (HISTORY.md there; a registered run that
passed every mark, three groups at 3, 5 and 10 runs per setting): a tie on an exponent the
groups share rejected at the 1% level 0.6% to 1.35% of the time, the shared constant's interval
holding the truth 94.5% to 96%, a difference claimed that is not there at most 1.5% of the time.

**What is and is not pre-registered.** The law is, in both ways: its predictions are in the
ledger before the settings that test them are measured. The comparison of constants is not a
prediction. It is a test of ties fixed by the question before any data, with every pattern
tested and the level set beforehand, on all the data, held-out settings included. That is
sound as a test and is said in the report. A tie not rejected is never reported as true.

**Why not BIC's pick.** Kepler's `compare_sharing` names the pattern with the fewest constants
within an Occam window of the lowest BIC. Two patterns with as many constants each (one
exponent and an amplitude a group, or one amplitude and an exponent a group) are then chosen
between by whichever BIC is lower, and for a power law measured away from x = 1 the data often
cannot tell them apart: on a scratch stream the wrong one of the two was named about three
times in ten.

**What it does not do.** Pooling needs plain values with repeated runs: counts, successes,
robust summaries and single runs are asked group by group, and their constants are not
compared. Pooled, the held-out settings are the same in every group and `max_runs` is for all
the groups together; group by group, `max_runs` is for each. Groups fitted on different scales
(one with values at or below zero) are fitted on the linear scale together when pooled.

## A law of the question's own (2026-11-30)

`[own_laws.NAME]` in a question: a formula in x and named constants, and about where to look
for them (`research_loop.own_laws`). Asked for by grid-paths, the first real project through
the loop, which twice needed a law the library could not express: a level approached as a
power *held at a known value* (the library's `shifted_power` fits the power), and a law in a
variable that is the same for x and 1/x. Both were done outside the loop there.

How it works: the law is built as a Kepler `Law` and registered in Kepler's `LAWS` under its
name when the question is read, so that everything that looks a law up by name (fits, the
planner, the decision, reports, groups) finds it without being changed. It is part of the
question's recorded spec, and a report registers it again from the ledger before rendering.
Its constants are taken in the order they appear in the formula, not in `start`, because a
table read back from the ledger comes back sorted. The same name with another form is
refused within a process.

What it leaves open. Own laws are for values only (counts and successes keep the library's
laws). They have not been tried with groups. The self-check does not cover them, and a
question that offers several own laws close to one another will mostly be told
"inconclusive", as it should. And the loop still has no way to weight each setting by its
own scatter from repeated runs: "pooled" takes one scatter for every setting and "varying"
one that follows the mean, and neither fits readings whose spread changes thirteen-fold
while their mean moves a tenth. An experiment that returns (mean, standard error) for a
batch gets that today; a `scatter = "own"` would be the direct way.


## When no law fits exactly (2026-11-30)

The first real grouped question (examples/settling-times) ended "none fits" with the logarithm
far the best law: with 2,400 held-out runs a law right to within a few percent fails an exact
test, and the verdict said nothing of how near it came.

**What is recorded.** Every verdict on values records `closeness` (`closeness_of`): for every
law, its largest miss against the measured held-out values and a bound on how far its recorded
predictions can be from the true values. Each held-out setting's own runs give an interval for
its true value: the mean plus or minus Student's t on n - 1 times the standard error, with the
level shared out over the m settings (1 - 0.05 / 2m each), so that every setting's true value
lies inside its interval at once with at least 95% confidence. A setting with one run and an
error of its own uses that error, taken as exact; a setting with neither is left out. A law's
bound at a setting is its miss plus the interval's reach, as a share of the value (on the log
scale exp(|miss| + reach) - 1; on the linear scale over the lowest the true value can be); its
bound is the largest over the settings.

**Why every law at once.** The intervals belong to the settings and not to any law, so when
they all hold, every law's bound holds. Choosing the law with the smallest bound after seeing
the data therefore costs nothing: its bound is one of a set that holds together.

**What the bound is about.** The predictions written to the ledger before the held-out runs,
against the true values at those settings: "the logarithm fitted to sizes 8 to 64 predicted
the times at 128 to 512 to within 19%". It is not a statement about the law's form at other
settings, nor about the best a law of that form could do.

**The tolerance.** `tolerance` on a question (a share of the value) is fixed before any data.
When no law passes its held-out test and the closest law's bound is inside the tolerance, the
verdict is "approximate", final, with that law named; it is checked for fragility like a law
found (a variant agrees when it names the same law, found or approximate). The groups' constants
are compared only for a law found exactly. A law named approximate whose recorded predictions in
truth missed by more than the tolerance would need some setting's interval to miss its true
value, which happens at most 5% of the time.

**Measured** by scripts/closeness_check.py (synthetic questions with a known truth, with and
without the true law in the library, normal, thin, many and precise runs, three groups pooled,
and near misses on either side of the tolerance; docs/closeness-history.md). Its registered
run passed every mark: the bounds held in 98.5% of 2,640 questions, and none of the 46 laws
named approximate was in truth beyond the 10% tolerance. Its looks found one fault, since
fixed: a law whose prediction was not finite made `decide` raise.

**What it does not do.** Counts, successes and robust summaries get no bound. The bound is as
wide as the held-out settings' own runs make it: with few runs, or wide scatter, it is wide,
and says so.

