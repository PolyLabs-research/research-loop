# Which measurement would tell you?

Small machines whose outcome jumps about with their size, and `lab relate`, which is told
nothing about them. Can it work out, from measurements alone, which other size would settle the
answer at a size nobody has run?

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
