# Settling times on four lattices: a real question with a known answer

The first real data put through a question asked of several groups. The data are
lattice-lab's, from its registered study `examples/settling-universality` (registered and
pushed there in 48176fd on 2026-10-17, before any run at its test sizes): eight life-like
rules, two drawn at random on each of four lattices (square, hexagon, triangles by edge, and
triangles by edge and vertex), each run from random soups on L x L tori, 40 seeds at L = 8 to
64 and 100 seeds at L = 128, 256 and 512. A run's settling time is the generation at which its
final cycle begins, or at which the grid empties. `build_table.py` turns those records into
`settling.csv`, one row per run (4,640 runs, none unsettled); `sources.json` has the source
files' checksums and which group is which rule.

```bash
python examples/settling-times/build_table.py ~/Documents/dev/lattice-lab   # settling.csv
lab ask examples/settling-times/settling-times.toml                        # the question
```

The question (`settling-times.toml`) is the study's own design: the six library laws, fitted at
L = 8 to 64, held out at 128, 256 and 512, with the eight rules as groups. The loop pools the
rules to find the law, then compares which of its constants the rules share. The table was on
the disk throughout, so the ledger shows the order the loop kept and cannot show that nobody
had looked; here somebody had, which is the point: the answer is known.

## What is known, and what is expected (written 2026-11-30, before the question was asked)

lattice-lab's result (docs/settling-time.md there): for every one of the eight rules the
logarithmic law passed its held-out test and the power law failed. That analysis took each rule
on its own, with the median over seeds and an error for it from the seeds' spread.

Here the summary is the mean on the fit scale and not the median, the errors are made from the
runs of every rule at once, and the eight rules are judged together.

- **P1.** The loop names `logarithmic` for the eight rules.
- **P2.** The power law's held-out test, over all eight rules at once, rejects it (p < 0.01).

What could make P1 fail without anything being wrong: the pooled test has all eight rules'
held-out settings, 2,400 runs, behind it and is far sharper than the eight tests that passed
there. lattice-lab's follow-up on one rule found the logarithm's slope easing a little at large
L (a correction that fades); a departure that small, let through by each rule's own test, could
be caught by the pooled one. If no law passes, the test given rule by rule will show whether it
is one rule or all of them.

Not predicted, a first look: which constants the rules share. lattice-lab found that the rules
share the ratio of the seed-to-seed spread to the logarithm's slope, which is a statement about
the scatter and not about either constant of the law.

## What happened

Not asked yet.
