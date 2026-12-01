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

## Completion: the three untested rules (2026-12-01, after the verdict)

This was done after the verdict above and does not change it: the ledger stands as it is. It
follows lattice-lab's rule for soups that do not repeat within the cap, which is to run them
again with a longer one. Every one of the 37 unsettled soups was run again from its seed, with a
cap of 256,000 generations, on a rented 32-vCPU CPU pod (`pod/`; 70 minutes, $1.10). The rerun
scripts were committed before the pod was rented (7337310). All 37 entered their final cycle:

- They began it at generation 37 to 66, like the soups that had settled (completed and settled
  soups average 41 and 44.7 for B1, 42.0 and 43.1 for B134, 56.5 and 55.5 for B23).
- Their cycles are 9,240 to 65,520 generations long (14 distinct lengths, products of small
  numbers like 27,720 and 55,440). The 8,000-generation cap could not see them close. Nothing
  was settling late.

Two changes were needed to run them, and each was checked against LatticeLife before it was used:

- **Fingerprints for the repeat check.** LatticeLife's cycle detector keeps every generation's
  grid, 130 KB a generation at this size, so 33 GB per soup at the cap. `pod/complete.py` keeps
  a 128-bit BLAKE2b digest of each generation's grid instead.
- **A lean stepper.** On the pod, LatticeLife's step ran at 0.3 to 0.5 s a generation (8 times
  slower than on the lab's machine), too slow to reach the cap. With one species, its step
  spends most of its time on tie-break keys and per-species bookkeeping that cannot change the
  grid. `complete.Lean` steps the soup LatticeLife seeded with the same adjacency and the same
  birth and survival sets.

The checks:

- Lean's grid is LatticeLife's, cell for cell, after every generation of 22 of 22 soups
  (35,600 generations, including the three rules at L = 1024; `pod/lean-check.json`).
- The whole loop gives LatticeLife's exact period and transient on 120 of 120 soups. Among
  them are lattice-lab's recorded soups with cycles up to 27,720 generations long
  (`pod/digest-check-lean.json`).
- The pod repeated a short form of the second check before it ran the soups.

The soups were first started with LatticeLife's step and restarted with Lean 15 minutes in.

`completion.py` puts the completed settling times in place of the missing ones and runs the
loop's own judging (`decide_joint`) on the predictions recorded before L = 1024 was run, now
over all eight rules (`completion.json`). Given no completed soups, it gives the ledger's
verdict back exactly.

| Rule | Measured at 1024 | Logarithm predicted | Eased law predicted | Eased law alone | Logarithm alone |
| --- | --- | --- | --- | --- | --- |
| hexagon.B1-S126 | 44.6 ± 0.4 | 46.2 | 45.2 | p = 0.28 | p = 0.001 |
| hexagon.B134-S01345 | 42.9 ± 0.6 | 42.1 | 41.9 | p = 0.086 | p = 0.11 |
| triangle-edge.B23-S013 | 55.7 ± 0.5 | 57.5 | 56.0 | p = 0.76 | p = 0.002 |

**The verdict over all eight rules is the same: none fits.** Every law is rejected (p below
0.00025). The logarithm is still the closest: within 7.8% of every setting's true value (95%).
The eased law is within 14.6%, the power law within 19.2%.

**P1 holds as written, exactly at its bar.** In 6 of the 8 rules the mean at 1024 lies below
the logarithm's recorded prediction. The three new rules add two below (B1 by 3.5%, B23 by
3.1%) and one above (B134 by 1.9%), to the earlier five's four below and one above.

**P2 is unchanged (held). P3 still fails.** Over the eight rules at once, both the eased law
and the logarithm are rejected. Rule by rule, the eased law passes in all three new rules, so in
5 of 8: B1, B134, B23, B123 and B3.7.8.9. It fails in both square rules and in B2.5.7.8.10.
The logarithm passes alone in 3 of 8: B134, B2.5.7.8.10, and square.B3567-S248 (p = 0.023).

**A correction to "What happened" above.** It says the logarithm "fails alone in four of the
five and passes only in B2.5.7.8.10". At the question's level (1%), its p of 0.023 in
square.B3567-S248 is a pass, so it failed alone in three of the five and passed in two. The
report's table has the p right (`lab/reports/settling-times-large-0.md`); my sentence did not.

## What this says

About the rules (brought up to date by the completion): out to L = 1024, settling time still
grows like the logarithm of the torus to within about 6%. In six of the eight rules it grows a
little more slowly than the logarithm fitted to 8 to 512 says, so the easing seen at 128 to 512
goes on. The ln ln form lattice-lab's reasoning suggests describes that easing in five rules:
both hexagon rules and three triangle rules. It does not describe the square ones, where it
bends the wrong way when extrapolated, or B2.5.7.8.10. No single form of the seven covers every
rule. This is one registered question with one prediction held at its bar, one held and one
failed. It says what the next one should ask, not what the law is.

About the loop:

1. **A run that times out should be run again with a longer cap, as lattice-lab does.** Here a
   cap set without looking at the earlier records cost three of eight rules their test, until
   the completion above. The loop has no way to ask for that; an experiment can (this one
   could have raised its cap until the soup repeated). The completion also showed how long the
   cap had to be: cycles of up to 65,520 generations, against at most 47,880 at L = 512.
2. **The closeness bound earned its place:** "none fits" alone would have hidden that the
   logarithm is within 7.6% everywhere it was tested.
3. **Time:** a hexagon soup at L = 1024 takes about two and a half minutes to run, against
   seconds for the other lattices, and a soup that never repeats runs the full cap. The
   question took 14 hours of wall time on a shared machine.
