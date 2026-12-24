# Twelve small systems, a range each, and nothing else

@@RESULT@@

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

`ask_all.py` holds the ranges, the runs allowed and the scoring.
