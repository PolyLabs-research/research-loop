# Settling times out to L = 1024: does the slope keep easing?

A follow-up to [../settling-times](../settling-times). There, eight life-like rules on four
lattices were asked how their settling time grows with the torus, pooled. No law fitted
exactly: the logarithm was far the best, but fitted at L = 8 to 64 it overshot at 128 to 512,
in two rules on both scales, as if its slope eased at large L. lattice-lab saw the same easing
in its own follow-up on one rule (docs/settling-time.md there), and offered a reason: if
settling is the largest of about L^2 local settling times whose tail has a power-law prefactor,
t^k e^(-t/tau), the largest lies at tau ln N + k tau ln ln N, and its slope in ln L eases as
1/ln L.

This question tests that on soups never run before: every size the earlier question used is
the fit (L = 8 to 512, 100 seeds each), and L = 1024 is held out, 100 new soups per rule. The
library's six laws are asked, and one of the question's own, the logarithm with that easing:

    log_loglog:   T = a ln L + c ln ln L + b

The experiment (`experiment.py`, `settle_lib.py`) is LatticeLife at the commit lattice-lab
uses. Its runs are deterministic, so a run lattice-lab already recorded is read from
../settling-times/settling.csv and any other is simulated: seeds 41 to 100 at L = 8 to 64 and
every run at 1024. Twelve recorded runs, simulated again before this was written, came out
identical. The loop writes every law's predictions for L = 1024 to the ledger before any soup
of that size is run, so the order is the ledger's to show.

```bash
uv pip install "latticelife @ git+https://github.com/PolyLabs-research/gameoflife_advanced@f0ee136e7bae1b0508c76279f7aeb7c6b445a5a0"
lab ask examples/settling-times-large/settling-times-large.toml
```

## What I expect (written 2026-11-30, before the question was asked)

One look came first, at the fit sizes only (L = 8 to 512, the runs already recorded), with
each rule fitted on its own by weighted least squares: the eased logarithm fits markedly better
than the plain one in two rules (triangle-edge.B123-S012: chi-square 4.5 against 28.7 on 7 and
8 degrees of freedom; triangle-edge-vertex.B3.7.8.9: 7.3 against 14.4), a little better or the
same in the others, and neither fits square.B3567-S248 well (27 and 30). Their predictions at
1024 differ by 0% to 4%. Nothing at L = 1024 has been run.

- **P1, the easing goes on.** At L = 1024 the mean settling time is below the plain
  logarithm's recorded prediction in at least 6 of the 8 rules.
- **P2, it is the ln ln kind where it shows most.** For triangle-edge.B123-S012 the mean at
  1024 is nearer log_loglog's recorded prediction than the plain logarithm's.
- **P3.** Over the eight rules at once, log_loglog's held-out test passes (p >= 0.01) and the
  plain logarithm's fails.

What would count against: the plain logarithm passing at 1024 (the easing stopped, or was
never more than the log scale's bias, which this question avoids by fitting plain means), or
both failing, which the closeness table would then measure.

## What happened (asked 2026-11-30 18:07, verdict 2026-12-01 08:34)

`lab/reports/settling-times-large-0.md`; `lab verify lab` passes (42 entries; every law's
predictions, entries 18 to 24, were written before the first run at L = 1024, entry 25). The
question ran on research-loop 65e02dd with a clean tree.

**Verdict: none fits.** Every law's predictions for L = 1024 were rejected over the rules
tested (p below 0.00025 for each). The closest is the plain logarithm: its predictions came
within 7.6% of every tested setting's true value (95%), the eased law within 14.4%, the power
law within 19.1%.

**Three rules were not tested at L = 1024.** Some of their soups did not reach their final
cycle within the cap of 8,000 generations: 2 of 100 for hexagon.B1-S126, 11 for
hexagon.B134-S01345 and 24 for triangle-edge.B23-S013. The loop leaves out any setting where a
run failed, so these three settings are in the ledger and out of every test. This was
foreseeable and I did not see it: lattice-lab's own records at L = 512 already held 22 reruns
of unsettled soups for B134 and 4 for B23, run again there with longer caps. A soup that does
not repeat within the cap has not been shown to settle late; its cycle may just be long (a
pattern that travels round the torus returns only after thousands of generations at this
size). The five rules tested are both square rules, triangle-edge.B123-S012 and both
edge-and-vertex triangle rules, all complete.

| Rule | Measured at 1024 | Logarithm predicted | Eased law predicted | Tested |
| --- | --- | --- | --- | --- |
| square.B3567-S248 | 385.9 ± 2.0 | 402.0 | 415.2 | yes |
| square.B358-S034 | 214.4 ± 1.4 | 226.8 | 226.0 | yes |
| triangle-edge.B123-S012 | 88.8 ± 0.6 | 92.5 | 87.8 | yes |
| triangle-edge-vertex.B2.5.7.8.10 | 59.8 ± 0.4 | 57.1 | 67.3 | yes |
| triangle-edge-vertex.B3.7.8.9 | 193.9 ± 1.7 | 201.0 | 192.9 | yes |
| hexagon.B1-S126 | 44.7 (98 settled) | 46.2 | 45.2 | no |
| hexagon.B134-S01345 | 43.1 (89 settled) | 42.1 | 41.9 | no |
| triangle-edge.B23-S013 | 55.5 (76 settled) | 57.5 | 56.0 | no |

(The means over the settled soups of the three untested rules leave out the soups that did not
repeat, so they are shown for reference only.)

**P1, the easing goes on: not judged as written.** It asked for at least 6 of the 8 rules below
the logarithm's prediction, and only 5 rules could be measured. Of those five, 4 lie below it:
both square rules by 4% and 5.5%, B123 by 4%, B3.7.8.9 by 3.5%; B2.5.7.8.10 lies 5% above.

**P2 held.** For triangle-edge.B123-S012 the measured 88.8 is 1.0 from the eased law's 87.8 and
3.7 from the logarithm's 92.5. Rule by rule, the eased law passes there (p = 0.35) and the
logarithm fails (p = 0.0002).

**P3 failed.** Over the five rules at once both are rejected. The eased law passes alone in two
rules (B123, p = 0.35; B3.7.8.9, p = 0.75) and fails badly in three: it overshoots both square
rules (B3567: 415 predicted, 386 measured) and B2.5.7.8.10 (67 against 60). The logarithm fails
alone in four of the five and passes only in B2.5.7.8.10 (p = 0.09).

## What this says

About the rules: out to L = 1024, settling time still grows like the logarithm of the torus to
within about 6%, and in four of the five rules measured it grows a little more slowly than the
logarithm fitted to 8 to 512 says, so the easing seen at 128 to 512 goes on. The ln ln form
lattice-lab's reasoning suggests describes that easing in two triangle rules and not in the
square ones, where it bends the wrong way when extrapolated; no single form of the seven
covers every rule. This is one registered question with one failed prediction and one not
judged; it says what the next one should ask, not what the law is.

About the loop:

1. **A run that times out should be run again with a longer cap, as lattice-lab does.** Here a
   cap set without looking at the earlier records cost three of eight rules their test. The
   loop has no way to ask for that; an experiment can (this one could have raised its cap
   until the soup repeated).
2. **The closeness bound earned its place:** "none fits" alone would have hidden that the
   logarithm is within 7.6% everywhere it was tested.
3. **Time:** a hexagon soup at L = 1024 takes about two and a half minutes to run, against
   seconds for the other lattices, and a soup that never repeats runs the full cap. The
   question took 14 hours of wall time on a shared machine.
