# `lab relate`: how far it can be trusted

`research_loop/relations.py` says what a relation between settings is and how one is judged.
This page is what has been measured about it.

## On real systems: the registered run

Eleven small machines whose outcome jumps about with their size
([examples/ring-machines](../examples/ring-machines/README.md)). Exactly the right multipliers in
the seven that have a relation, none claimed in the other four, and 66 of 66 predictions right
at sizes nobody had run. Five of six registered predictions held.

## On constructed worlds: the registered run

`scripts/relations_check.py --salts 93,94 --per-salt 100 --judge`, 3,000 questions, run on
2026-12-23 from commit dbba327, whose `thresholds.toml` holds the marks. The full table is
[relations-registered.json](relations-registered.json).

| Mark | Measured | Required | |
| --- | --- | --- | --- |
| questions in which a multiplier that does not hold was named | 0.0030 | <= 0.01 | passed |
| right advice, exact outcomes, worst world and target | 0.9700 | >= 0.95 | passed |
| right advice, normal noise, worst world and target | 0.6600 | >= 0.6 | passed |
| bands that held the truth, exact and normal | 0.9600 | >= 0.9 | passed |
| median error over the nearest setting's, normal noise, worst world | 0.1018 | <= 0.25 | passed |

- **It does not invent relations.** None was named in the 1,200 worlds that have none.
- **The nine wrong names were all in noisy worlds with a true relation**, where a second
  multiplier passed beside the true one or, twice, in its place: 9 of 400.
- **Noise costs answers more than it costs truth.** With 20 runs a setting of spread 0.35 the
  relation is found in 88% of doubling worlds and 67% of tripling ones, and otherwise the answer is
  that it cannot tell. With 4 runs of spread 0.6 it is found in 6 of 400.
- **The bands are a little narrow under noise.** Meant to hold the truth 95% of the time, they
  held it 91% of the time (283 of 310); with exact outcomes the 1% reach held 389 of 390.

## Where it cannot work

A relation is found only if it shows in the measurements. `scripts/relations_hidden.py` asks about
the systems of the study that prompted this module: smooth growth, plus a hidden change that obeys
a doubling rule and is zero at every setting measured first. There the rule and the setting to
measure, 88 for a target of 176, had been supplied. Asked without them, `lab relate` said "measure
88" in 34 of 360 systems with a hidden change, 9%; I had expected at least 60%, before running it.

It could hardly be otherwise. Every reading it has agrees with smooth growth, for which 96 would
serve as well as 88, and nothing in the data says that the settings fall into classes. (Where the
growth was steep enough for the rule to be seen, and it did say 88, the prediction for 176 was
closer than the best law's in 34 of 34: a median error of 0.32 against 1.88.) Three things
follow:

- The counting result, that a target in an unmeasured class needs a measurement in that class,
  is about what a known relation implies. It does not say how to know the relation.
- If you suspect that size matters by its factors (cells on a ring, periods, anything that
  repeats), measure sizes from several classes at first. Sizes such as 8, 16, 32, 64, 128 are
  all of one.
- If you care about one setting and cannot measure it, the best guard is a last test in its own
  class, or as near to it as you can get: `confirm_at` in the question
  ([missing-law.md](missing-law.md)).

## What is known mathematics

That an outcome with y(2x) = A y(x) for every x is fixed by one value in each class, and free from
class to class, is a standard fact: the general solution is a power of x times any function of
log2 x that repeats with period one (for instance Gluzman and Sornette, *Log-periodic route to
fractal functions*, arXiv cond-mat/0106316). With a slope q other than 1 the same holds of log y
after a constant is taken off. Multipliers that hold together tie x to every x times a
product of their powers, and the classes are the cosets of that group. Nothing here adds to that.
What the module adds is finding the multipliers from measurements, and testing them.

## Changes made on the way

- The first version called a relation held when 80% of its held-out predictions agreed. It then
  accepted "the repeating digits of 1/3N are as many as those of 1/N", which is right 9 times in
  10 and wrong whenever 9 divides N. A relation may now miss only in classes where the fit
  settings had already shown it to fail.
- A second round for relations that missed in one new class was tried and taken out: within a
  small pool it let the same false relation back in.
- A map's error was first added up as if it were independent at each step. It is the same error
  every time, and the bands held 77% of the time until that was put right.
