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

## What happened (2026-11-30)

`lab/reports/settling-times-0.md`; `lab verify lab` passes. **P1 failed, P2 held.**

The verdict is **none fits**: every law's predictions were rejected by the test over all eight
rules' held-out settings (p below 0.00025 for each).

- On the fit settings the logarithm is the best fit of the six by a wide margin (the power law
  57 BIC points behind), and on all the data by a far wider one (1,347 points).
- **The power law is rejected** in every rule on its own as well as together (3 of 24 held-out
  settings inside its 95% band).
- **The logarithm is rejected over the eight rules together** (19 of 24 settings inside its
  band). Rule by rule it passes at the 1% level in five (p = 0.26, 0.19, 0.16, 0.12, 0.014) and
  fails in three: `triangle-edge.B123-S012` (p = 0.0002, all three settings outside),
  `square.B3567-S248` (0.0012) and `triangle-edge-vertex.B3.7.8.9-S0.5.6.9.12` (0.0062).
- The misses are on one side. The observed times lie below the logarithm's predictions at 16 of
  the 24 settings, and further below the larger the torus: by 1.0% on average at L = 128, 3.7%
  at 256 and 5.1% at 512.

So the loop did what the note above said it might: it caught a departure from a pure logarithm
that each rule's own test, in lattice-lab's analysis, let through. A logarithm fitted to tori of
8 to 64 overshoots at 128 to 512 by a few percent, in most of the rules. lattice-lab saw the
same in its follow-up on one rule (the slope easing at large L, every median below the
prediction but inside its band); with eight rules judged at once it is no longer inside the
errors. "None fits" is the honest verdict on "is it exactly one of these six laws": it is the
logarithm to within about 5% over a 64-fold range of sizes, and not exactly.

Because no law was named, the rules' constants were not compared.

## A second question, decided after that verdict

One thing in how the loop put the question may have made the overshoot larger than it is. All
the times are positive, so the loop fitted on the log scale, where a setting's value is the
mean of the logs of its runs. That is the right summary when the scatter is a percentage of the
value. Here it is not: the report gives the runs' variance on the log scale as falling with the
mean to the power -3.3, which is scatter that does not grow with the settling time at all (-2
would be the same absolute scatter at every size). With scatter like that, the mean of the logs
sits below the log of the mean by about half the squared relative scatter, which is largest
where the times are shortest, on the small tori. That pulls the small tori's values down,
steepens a law fitted to them, and makes it overshoot at the large ones: the direction of the
miss seen.

`settling-times-linear.toml` asks the same question with `space = "linear"`, where a setting's
value is the plain mean of its runs and that bias is absent. Written before it was asked:

- **F1.** The power law is still rejected.
- **F2.** The logarithm overshoots less than it did: its mean shortfall at L = 512 is smaller
  than 5.1%.
- Not predicted: whether the logarithm now passes. lattice-lab's medians, which no choice of
  scale touches, showed the slope easing too.

This question was thought of after seeing the first one's answer, and is reported as that.

## What happened to the second question (2026-11-30)

`lab/reports/settling-times-linear-41.md`. **F1 and F2 held; the verdict is again none fits.**

- The power law is rejected again (8 of 24 settings inside its band; p = 0.026 at best for a
  rule on its own, below 0.00025 for all together). On the fit settings alone it is now only 7
  BIC points behind the logarithm, where on the log scale it was 57.
- The one-sided miss is gone. The observed times at L = 128, 256 and 512 lie above the
  logarithm's predictions by 3.3%, 2.4% and 2.4% on average, with 12 of 24 below; on the log
  scale they lay below by 1.0%, 3.7% and 5.1%. So the overshoot that grew with L was the log
  scale's doing, as argued above, and the plain means carry no such trend.
- **The logarithm is still rejected over the eight rules together** (16 of 24 inside its band).
  Rule by rule it passes in five (p = 0.71, 0.59, 0.44, 0.15, 0.07) and fails in three.
  `triangle-edge.B123-S012` (p = 0.0005) and `square.B3567-S248` (0.005) fail on both scales;
  the third is `triangle-edge-vertex.B2.5.7.8.10-S0.2.7.8.9.10.11` (0.005), which passed
  narrowly on the log scale (0.014), while `B3.7.8.9-S0.5.6.9.12` now passes (0.07).

## How close the logarithm came (asked again 2026-11-30, after the loop learned to say)

Both questions were asked again (`--again`, ledger entries 82 and 123) once the loop recorded,
with every verdict, how close each law's recorded predictions came to the held-out settings'
true values (research-loop's "When no law fits exactly"). The data and the verdicts are the
same; this is a reading of the same predictions, added after the answers were known.

| Scale | The logarithm's predictions, fitted at L = 8 to 64, came within ... of every held-out setting (95%) | Largest miss, against the measured value |
| --- | --- | --- |
| log (entry 82) | 22.0% | +19.2% (triangle-edge.B123-S012 at L = 512) |
| linear (entry 123) | 18.9% | -16.1% (triangle-edge-vertex.B2.5.7.8.10 at L = 512) |

Rule by rule, on the linear scale, the largest miss is 1% to 7% in five rules and 12% to 16%
in three. The power law, the next closest, came no nearer than 75%. So the answer the loop can
now give is: no law of the six fits exactly; the logarithm fitted to small tori predicts the
large ones to within about a fifth in every rule, and to within a few percent in most.

## What this says

About the rules: the logarithm is far the best of the six laws on either scale and describes
five of the eight rules within their errors out to L = 512. Two rules, one on triangles and one
on squares, depart from the logarithm fitted to tori of 8 to 64 whichever scale is used: in
both their times at 128 to 512 grow more slowly than it predicts (their medians' slope against
ln L falls by about a fifth between the fit sizes and the test sizes). lattice-lab's analysis
passed all eight; it judged each rule on its own, with the median and a wider error. This is
one table read two ways after the fact, not a registered finding: a registered test of "the
slope eases" at sizes not yet run would be the way to settle it.

About the loop, which is what this example was for:

1. **The fit scale is a statement about the scatter.** The loop takes the log scale whenever
   every value is positive, which suits scatter that is a percentage of the value. With
   scatter that does not grow with the value the mean of the logs is biased, unevenly, and
   bent this law. The report now says so when it sees it (below).
2. **"None fits" needs a second sentence.** With 2,400 held-out runs a law that is right to
   within a few percent is rejected. The loop says which laws are practically the same as one
   another but has no way to say that a law holds to within some tolerance; here that would
   have been the useful answer.
3. **There is no median.** lattice-lab summarised each setting by its median; the loop has
   means, on one scale or the other.
4. **Pooling worked as built.** Eight rules, 4,640 runs, different numbers of runs at the fit
   and the held-out settings, read from a table: one ledger, verified, with the test given
   rule by rule showing at once which rules disagree.
