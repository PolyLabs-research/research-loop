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
| One setting's value | the median settling time over seeds, from LatticeLife's observables | the median (or mean) of the runs, with a robust scatter (`observe`) |
| What cannot be measured | seeds that never settle within the cap: the size is left out | a run that returns nothing: the setting is left out. The caps and reruns went with the lattices |
| Cost | cells × generations | runs of the experiment (`max_runs`); a table costs nothing |
| Fit, rank, predict | Kepler | Kepler, unchanged, at the commit lattice-lab pins |
| Planner | sizes where contenders disagree most; with one contender, the largest sizes | the same; with one contender, the settings furthest from anything fitted (`planner.py`) |
| Judge, decide, fragility | joint chi-square, Occam window, equivalence, leave-out variants | the same code, with one addition below (`analysis.py`) |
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

**Points with no error bars.** lattice-lab always had 20 seeds per size, so every median had a
measured error. A table of single measurements has none. For those the fit is unweighted, each
law's residual scatter about its own fit is recorded with its prediction, and the held-out
test uses that scatter with an F distribution in place of chi-square (it is an estimate from
a few points). The self-check's third part tests this path. An experiment may also report its
own standard error (`y_err`), which is used as given.

### What the loop does not do

One x, one y. Laws from Kepler's library only. Gaussian scatter about a centre: Kepler's
binomial, Poisson and censored likelihoods are not used. No plot in the report.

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
   counts, probabilities and bounded times (Kepler has the likelihoods); a `table` question
   that reads through the data ledger's seal; laws of two variables.
4. **The name and where it lives.** `research-loop`, local only, at
   `~/Documents/dev/research-loop`, on `main`, not pushed. A GitHub repository is yours to
   make or to ask for.
