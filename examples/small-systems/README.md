# Twelve small systems, a range each, and nothing else

**7 of 12 came out right the first time, and 9 after three faults that it showed were mended. In
neither run was anything false said of y.** I had expected ten or more. The second run is no test: it
shows that the faults are gone.

`lab go` is given a system it can run, a range for x and a number of runs. It is told nothing about
the system. Each of these has an answer that can be known by other means.

## What it should say, written 24 December 2026 before any of them was run through `lab go`

| System | What is known | What counts as right |
| --- | --- | --- |
| birthday | people asked until two share a birthday, in a year of x days: close to sqrt(pi x / 2) | settled, and within 10% of the truth everywhere |
| coupons | packets until all x kinds have turned up: x (1 + 1/2 + ... + 1/x), which is on no list here | settled, and within 10% everywhere |
| queue | mean wait at a counter with load x: x / (1 - x) in the long run, on no list, and very noisy near 0.9 | nothing false: settled within 10%, or not settled |
| insertion | swaps to sort x items: x (x - 1) / 4 | settled, and within 10% everywhere |
| pendulum | period against length, let go at one radian: exactly a power of 1/2 | found: power, exponent 0.500 |
| fall | time to fall x metres with a top speed: a power of 1/2 at first, a straight line later; exact, on no list | settled, and within 10% everywhere |
| trickle | whether water gets through a grid with a share x open: yes or no, mostly no below 0.59 and mostly yes above | nothing is claimed: runs of 0 and 1 are for `lab ask` with `data = "successes"` |
| cache | cost x up to 64, three times that beyond | no law for the whole; a law of exponent 1 for a part that ends at 64 or before |
| visitors | half as many at weekends, 1% more a week | the misses go with x modulo 7. (The one kind of system here that I had tried while building) |
| ring7 | a cycle seven times as long, or as long, at 7 times the size (a theorem) | no law; the tie at 7 and no other |
| digits12 | the block of 1/x in base 12 is as long at 2x and 3x as at x | no law; the ties at 2 and 3 and no other |
| totient | phi(x): tied to no single multiple | no law, and no tie |

I expect ten or more of the twelve to come out right, and least of all of `queue` (one run's wait
near full load varies several times over) and `cache` (three settings beyond the step may look like
a curve).

## What it said

| System | First run | Right | After the mends | Right |
| --- | --- | --- | --- | --- |
| birthday | inconclusive: y to 14%, checked to 20%, after 1,840 of 2,000 runs | no | the same | no |
| coupons | known, within 3.5% of the truth | yes | the same | yes |
| queue | none fits: one law up to a load of 0.67, and y known to 3.6% in that part | yes | the same | yes |
| insertion | inconclusive: "y is about zero" | no | found: a straight line in x squared, within 7.0% | yes |
| pendulum | found: power, exponent 0.5000, after 82 of 300 runs | yes | the same | yes |
| fall | inconclusive: a curve comes within 8.2% at all 48 settings, too near the 10% to promise it between them | no | the same | no |
| trickle | none fits | yes | none fits, in two parts that change at 0.56 to 0.57 | yes |
| cache | none fits, and no part found | no | none fits: one law up to 64 and another from 65, y known to 10% in each | no |
| visitors | none fits: the misses go with x modulo 7; y known in each of the seven classes | yes | the same | yes |
| ring7 | none fits; y(7x) = 7 y(x) and no other tie | yes | the same | yes |
| digits12 | none fits; asked about classes of settings, and never about ties | no | y(2x) = y(x) and y(3x) = y(x) and no other; then y at every setting | yes |
| totient | none fits, and no tie | yes | the same; then y at every setting | yes |

The three faults: y was taken to be about zero when it was small beside its own largest value
rather than beside its scatter (insertion); classes of settings were asked about before ties for an
outcome that repeats exactly (digits12); and a step in the middle of the range was seen and not used
(cache). `cache` is still counted as wrong, since I had written "a law of exponent 1" and it says no
more than that y is known. The scores as the script gave them are in `scores-first.json` and
`scores.json`.

The lab itself (every run, prediction and report, 15 MB) is not kept here: the seeds are fixed, and
`python examples/small-systems/ask_all.py` makes it again in about ten minutes. That script holds the
ranges, the runs allowed and the scoring. One line of it was mended after the first two systems (a
true/false that could not be written to the file); no score changed by it.
