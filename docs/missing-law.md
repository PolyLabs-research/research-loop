# When the true law is not on the list

Every check of the loop so far asked about laws that are in its library. This one asks what it
does when the true law is one it has never heard of: how often it names a wrong one, whether that
name does harm, and what prevents it.

It follows the golden-spectrum missing-law study of 2026-12-23, which offered the loop's own judge
two candidate laws with the true one left out, and found that it named a wrong one in 15% to 24%
of questions. Here every question is asked as it would be in practice: the full default library,
the loop's own planner, two rounds, the fragility check.

## The test

`scripts/missing_law.py`. Fit settings 8 to 32, a pool of 40 to 128, 20 runs of spread 0.35 a
setting (normal) or 4 of spread 0.6 (thin): the self-check's. Level and growth are drawn afresh
for each question. Five truths are on the list and six are off it: the logarithm of y straight in
x^0.5 or x^1.5, a constant floor under a square, a rise to a ceiling, an exponential that turns
into a slow power at 32, and a power law with a ripple that repeats at every doubling.

A name **misleads** when the true value at x = 256, twice the furthest setting of the pool, lies
outside the 95% band the named law gives there. For the true law that should happen 1 time in 20.

Three ways of asking, with the same further setting, 192:

- **today**: the pool ends at 128
- **reach**: 192 is in the pool from the start
- **confirm**: 192 is kept aside, and measured only when a law has been named (`confirm_at`)

And two tests that need no further runs, on the data already there: whether all the settings lie
about the named law as closely as their runs' scatter says (*fit*), and whether one more term,
(log x)^2, improves it (*shape*, Ramsey's test for a missing form).

## The look (salts 71 and 72; not a result)

| Arm | Runs per question | Right names, of 300 | Wrong names, on the list | Wrong names, off it, of 360 | Of those, misleading |
| --- | --- | --- | --- | --- | --- |
| today | 134 | 97 | 1 | 72 | 63 |
| reach | 138 | 127 | 2 | 74 | 58 |
| confirm | 138 | 95 | 0 | 22 | 14 |

The same questions in every arm. *fit* and *shape* would have caught 4 and 7 of today's 63
misleading names. So the marks in `thresholds.toml` ([missing_law]) were written, and the
registered run follows on salts 81 and 82.
