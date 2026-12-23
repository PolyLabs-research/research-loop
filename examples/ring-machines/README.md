# Which measurement would tell you?

Small machines whose outcome jumps about with their size, and `lab relate`, which is told
nothing about them. Can it work out, from measurements alone, which other size would settle the
answer at a size nobody has run?

**Yes, on these. It found the right multipliers in all seven systems that have a relation, and
claimed none in the four that do not. Every prediction it made at a size nobody had run came out
exactly right: 66 of 66. The nearest size measured would have been right at 5 of those 66.** Five
of the six predictions below held; the one that failed is about how many targets it could reach.

## Why these systems

A ring of N cells, one of them switched on, every cell replaced at each step by the sum of its
two neighbours. Sooner or later the ring repeats, and the outcome is the length of that cycle:

| N | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | ... | 22 | 44 | 88 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cycle | 3 | 2 | 7 | 1 | 7 | 6 | 31 | 4 | 63 | 14 | | 62 | 124 | 248 |

No smooth law gives those numbers, and still 44 has twice the cycle of 22, and 88 twice that. To
know the cycle at 176 it is enough to measure 88, or 44, or 22, or 11; measuring 96, or 175, or
every size with another odd part, says nothing. For cells that count modulo 3 the same is true
of 3 in place of 2. Nobody built that in for this test: for sums it is a theorem (Martin, Odlyzko
and Wolfram, 1984), and other systems here have ties of their own or none.

This is a test on real systems of the idea in the golden-spectrum missing-law study
(23 December 2026), which showed on constructed examples that the measurement that settles a
target can be one no smooth law would point to, and supplied the doubling rule and the setting to
measure by hand. The question it left open: can the relation itself be found?

## What was looked at first

`lab relate` was built and corrected on six systems: ring2, ring3, ring5, digits10, rule30 and
rule110, at sizes up to 210. Nothing below uses them. The eleven systems of the registered run had
not been run by me at any size beyond N = 3, and there only to see that the code runs.

## Predictions, written 23 December 2026 at 22:57, before the registered run

Each system is asked with sizes 3 to 48 measured first, 49 to 130 as the pool, multipliers 2 to
12, and the same 24 targets drawn at random from 131 to 300 (`ask_all.py`). A run that has not
finished in 4 million steps gives no number.

| System | What I expect `lab relate` to report | Why |
| --- | --- | --- |
| ring7 | 7, and nothing else | a sum modulo 7: the theorem |
| trio2 | 2, and nothing else | a sum modulo 2 |
| trio3 | 3, and nothing else, with a class known to fail (9, 27) | a sum modulo 3; at powers of 3 the ring goes dark |
| digits12 | 2 and 3 | the primes of the base divide out |
| digits15 | 3 and 5 | the same |
| collatz | 2, as y(2x) = y(x) + 1 | an even number is halved first |
| rule106 | 2, 3, 5 and 7: a smooth law in disguise | one cell just moves round the ring, so the cycle is N |
| fibonacci | none | 5 is right at most sizes, and wrong at 20 and 55 |
| totient | none | its value at 2N depends on whether N is even |
| rule45 | none | nothing known |
| rule54 | none | nothing known; I am least sure of this one |

| | Prediction |
| --- | --- |
| P1 | In each of the seven systems with a relation, exactly the multipliers listed are reported |
| P2 | In each of the four others, none is |
| P3 | Every target that is predicted, and that the system can then be run at, comes out as predicted (within 1%) |
| P4 | At least 40% of the 168 targets of the seven systems are predicted |
| P5 | At those same targets, the reading at the nearest size measured is within 1% of the truth at fewer than one in five |
| P6 | At the targets it says nothing in the pool can settle, in the seven systems, the nearest size measured is within 1% of the truth at fewer than one in five |

P5 and P6 are scored by `score.py`, which runs the systems at every target itself, after the
question is closed.

## Limits, stated before the run

- What is found is one kind of tie: the outcome at a whole number times x from the outcome at x.
  That form is given to the program; which multiplier, and what it does, are not.
- These systems have no noise. `scripts/relations_check.py` tests noisy outcomes, on constructed
  worlds.
- A relation that held at every size tried can fail at one not tried. The report says how often
  it could still be failing.

## Results

Run on 23 December 2026 at 22:58, once, at the commit that holds the predictions (a9b1cb6). The
ledger is in `lab/`, a report for each system in `lab/reports/`, and the scores in `scores.json`;
`lab verify` passes, with 44 of 44 sample runs made again the same.

Before this was published, the folder that the files lay in was taken out of the paths in the ledger
and the reports, which now name `examples/ring-machines/experiments.py` from the root of the
repository (run `lab verify examples/ring-machines/lab` from there), and an e-mail address out of
the commits. The commits since 23 December therefore have new names, and the ledger new hashes;
where one is named, here or in the ledger, it is by its new name. Nothing else was changed: no
prediction, run, verdict, order or date, and `records/` is as it was written.

| System | Multipliers reported | What y does | Known to fail in | Held-out predictions right | Targets predicted, and right of those that ran | Nothing in the pool settles |
| --- | --- | --- | --- | --- | --- | --- |
| ring7 | 7 | 7 times as long | | 11 of 11 | 0 | 24 |
| trio2 | 2 | twice as long | the class of 6 | 17 of 17 | 7: 6 of 6 | 15 |
| trio3 | 3 | 3 times as long | the classes of 9, 27 | 21 of 21 | 6: 6 of 6 | 16 |
| digits12 | 2, 3 | the same | | 24 of 24, 24 of 24 | 15: 15 of 15 | 9 |
| digits15 | 3, 5 | the same | | 25 of 25, 16 of 16 | 12: 12 of 12 | 12 |
| collatz | 2 | one more | | 21 of 21 | 9: 9 of 9 | 15 |
| rule106 | 2, 3, 5, 7 | 2, 3, 5, 7 times | | 21, 22, 16 and 12, all right | 18: 18 of 18 | 6 |
| fibonacci | none | 5 was right at 13 of 16 | | | | 24 |
| totient | none | 7 was right at 10 of 12, 5 at 13 of 16 | | | | 24 |
| rule45 | none | nothing near half its pairs | | | | 24 |
| rule54 | none (inconclusive) | 4 at every size from 6 up | | | | 24 |

| | Prediction | Outcome |
| --- | --- | --- |
| P1 | Exactly the multipliers listed, in seven systems | Held, 7 of 7 |
| P2 | None reported in the other four | Held |
| P3 | Every target predicted and run comes out as predicted | Held: 66 of 66, to the last digit |
| P4 | At least 40% of the 168 targets are predicted | **Failed**: 67, which is 39.9% |
| P5 | The nearest size is right at fewer than one in five of the same targets | Held: 5 of 66 |
| P6 | The nearest size is right at fewer than one in five of the targets out of reach | Held: 1 of 50 |

- **It asked for as few measurements as can be.** Where targets needed a size not yet measured, the
  number it asked for was the smallest possible in every system: one for each class.
- **P4 failed for want of time, not of a relation.** The size that would settle six of the targets
  (23 and 39 cells for ring7, 69 and 71 for trio2, 87 and 89 for trio3) had not repeated within
  the 4 million steps allowed, so there was nothing to predict from.
- **One prediction went further than the experiment could.** trio2 at 150 cells: 2,097,150, from
  75 cells. The machine itself did not finish within its steps.
- **trio2 fails in a class I did not list** (6 cells, where the ring settles at once). It was seen
  while fitting, so the class got no advice, as intended.
- **rule54 is a constant, which I had not expected.** The report says that the same predictions
  dealt out at random would do as well. Asked for the law, a constant is the answer.
- **The near misses are the instructive ones.** For the Fibonacci numbers "5 times as long at 5N"
  is right at 13 of 16 sizes held out. A looser rule would have named it, and targets would have
  been wrong without warning. So would "3" for decimals (`tests/test_relations.py`), which an
  earlier version of this program accepted.

### Asked for a law instead

Not registered, and looked at afterwards: `lab ask` on the same systems and sizes names no law in
ten of the eleven, and for trio2 names a power law. With one run at each size it takes the jumps
for noise about a law. For an outcome that repeats exactly, a scatter that large is itself a
sign that size is not all that matters, and `lab relate` is the next question to ask.

### What this does and does not show

- Fact, on these systems: the relation, the setting to measure and the list of settings that
  cannot help were found from outcomes alone, by a plain scan and a strict test. No network was
  used and none was needed.
- The form was given: y at a whole number times x, from y at x. Relations of another form (between
  x and x + d, or taking two measurements together, as the digits of 1/77 follow from those of
  1/7 and 1/11) would not be found.
- The systems were chosen by me, knowing the theory of most of them. Their outcomes at these
  sizes I had not seen. A system nobody understands would be the better test.
- The source for the ring of 0s and 1s, checked after the run: the cycle at 2N is twice that at N
  when N is not a power of 2 is Lemma 3.6 of Martin, Odlyzko and Wolfram, *Algebraic properties of
  cellular automata* (1984), as quoted by Vadali and Turner (arXiv 2502.10898, appendix B.4). I
  have not read the 1984 paper itself. For sums modulo 3, 5 and 7 the same argument serves with p
  in place of 2 (p steps of a pattern spread p times as wide are one step of the pattern); that
  is my working, and what was measured here agrees with it.
