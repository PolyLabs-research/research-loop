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

## What happened

Not asked yet.
