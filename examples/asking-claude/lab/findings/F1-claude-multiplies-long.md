# F1. How much does Claude Haiku 5.5 write to multiply two numbers of 5 to 23 digits?

***tokens written* is given by `s_curve`, `y = 1/(a + b*exp(-k*x))` (an S-shaped curve that levels off).** That holds for *digits in each number* from 5 to 23, as far as it was measured. `s_curve` is a plain curve that describes *tokens written*: it is not one of the laws that were asked about, and there is no reason behind it. It fits what was measured only just (p = 0.011). Then 49 fresh runs at 5 settings came out as the answer had said they would (p = 0.51).

## What was asked

How much does Claude Haiku 5.5 write to multiply two numbers of 5 to 23 digits?
The loop could choose any *digits in each number* on its menu, from 5 to 23, and was to name a law, or know *tokens written* to 10% everywhere.

What `multiply.toml` left open: no law fitted from 2 to 24 digits, and one curve did from 5 up, where it always thinks before it answers. The runs made there are taken over. The numbers are drawn anew for every run.

What was expected, written down when 1,500 runs of this experiment had been made already:

| Expected | In numbers | How sure | Came out |  |
| --- | --- | --- | --- | --- |
| it levels off a little: at 20 digits it is where the S-shaped curve through the runs so far has it | at 20: 4,000 to 4,950 | 75% | 4,200 (4,090 to 4,300), by the law; the fresh runs gave 4,090 ± 410 there | **held** |

## What was found

![tokens written against digits in each number: what was measured, and what is said of it](F1-claude-multiplies-long.svg)

`y = 1/(a + b*exp(-k*x))` with a = 0.0001964 (0.0001870 to 0.0002057), b = 0.0104 (0.0094 to 0.0115), k = 0.276 (0.263 to 0.289) (95% intervals).
That makes *tokens written* 355 (335 to 375) at 5, 2,400 (2,280 to 2,530) at 14 and 4,660 (4,450 to 4,880) at 23.

| digits in each number | Runs | Measured (geometric mean) | By `s_curve`, with the 95% band of all that stand |
| --- | --- | --- | --- |
| 5 | 50 | 355 ± 10 | 355 (335 to 375) |
| 6 | 78 | 450 ± 12 | 457 (437 to 478) |
| 7 | 24 | 612 ± 29 | 586 (564 to 608) |
| 8 | 24 | 789 ± 36 | 744 (717 to 772) |
| 9 | 48 | 888 ± 27 | 937 (900 to 975) |
| 10 | 4 | 1,250 ± 160 | 1,166 (1,115 to 1,220) |
| 11 | 30 | 1,502 ± 71 | 1,432 (1,363 to 1,504) |
| 12 | 36 | 1,770 ± 78 | 1,732 (1,644 to 1,825) |
| 13 | 36 | 2,120 ± 100 | 2,060 (1,950 to 2,170) |
| 14 | 36 | 2,410 ± 110 | 2,400 (2,280 to 2,530) |
| 16 | 6 | 3,240 ± 380 | 3,100 (2,960 to 3,240) |
| 17 | 60 | 3,420 ± 140 | 3,420 (3,280 to 3,560) |
| 19 | 48 | 4,060 ± 200 | 3,970 (3,830 to 4,120) |
| 21 | 192 | 4,092 ± 82 | 4,380 (4,210 to 4,550) |
| 23 | 162 | 5,040 ± 120 | 4,660 (4,450 to 4,880) |

± is one standard error: a margin of error is about twice that.

## Tried on fresh runs

Once there was an answer, 49 more runs were made at 5 settings (some had been measured before). They took no part in choosing the answer, and what `s_curve` says of them was written in the ledger first.

| Setting | Runs | Said beforehand | Measured |
| --- | --- | --- | --- |
| 5 | 4 | 355 (341 to 369) | 325 ± 34 |
| 18 | 4 | 3,714 (3,619 to 3,811) | 3,910 ± 600 |
| 20 | 10 | 4,200 (4,090 to 4,300) | 4,090 ± 410 |
| 22 | 16 | 4,530 (4,400 to 4,670) | 4,580 ± 350 |
| 23 | 15 | 4,660 (4,510 to 4,810) | 5,440 ± 440 |

49 fresh runs at 5 settings came out as the answer had said they would (p = 0.51).
(p is how often fresh runs would differ from a right answer by this much or more. Below 0.01, the answer is taken to have failed.)
Had *tokens written* been about 89% off at any one of these settings, or 20% off at all of them, they would have shown it four times in five or more.

## How sure it is

**Measured**

- *tokens written* at 15 settings, over 834 runs.
- 22 other laws and curves as simple were tried on the same runs. The nearest, `power_times_exp`, is 24 points behind, where 10 rule one out. (Points say how much worse a law fits, with a charge for each constant: BIC.)

**Follows, if the law is right**

- Between the settings measured, *tokens written* is known to 5.7% at worst.
- The constants lie in the intervals given, each with 95% confidence.

**Measured as well, and not part of this**

- Below 5: 1,008 runs at 2, 3 and 4.

**Nobody has looked at**

- Any *digits in each number* below 2 or above 23.
- A departure too small for these runs to show, or one that happens only between two settings that were measured.
- Whether it holds when anything else about the experiment is changed.

**To be kept in mind**

- `s_curve` fits what was measured only just: a right law would miss by this much or more about once in 89 times (p = 0.011), and below 0.01 it would have been ruled out. Furthest off by their own errors: 21, where what was measured lies 6.6% below what is said here; 23, 8.2% above.
- y is the typical value of the runs, their geometric mean. Their plain average is higher, by about 4%, and by up to 8% (at 19): for a law of the average, set space = "linear" in the question.
- s\_curve's own predictions failed in round 4, before the later runs.
- All of this takes s\_curve to be right. The runs alone, whatever the law, put y within 21.8% of s\_curve at the 13 settings measured well, all at once with 95% confidence (at 10 and 16 too few runs were made to say as much).
- y was measured at 15 settings, the furthest neighbours a factor of 1.14 apart (14 and 16). A feature that fits between two of them would not have been seen.

## What would overturn it, or make it sharper

- If `s_curve` goes on past 23, *tokens written* is 5,090 (4,860 to 5,340) at 46 and 5,090 (4,860 to 5,340) at 92. A reading that clearly differs shows where it ends.

## How to do it again

With this as `claude-multiplies-long.toml` in `asking-claude/`, beside or above the experiment:

```toml
id = "claude-multiplies-long"
title = "How much does Claude Haiku 5.5 write to multiply two numbers of 5 to 23 digits?"
x = "digits in each number"
y = "tokens written"
repeats = 6
reproducible = false
range = [5, 23]
note = "What `multiply.toml` left open: no law fitted from 2 to 24 digits, and one curve did from 5 up, where it always thinks before it answers. The runs made there are taken over. The numbers are drawn anew for every run."

[[expect]]
says = "it levels off a little: at 20 digits it is where the S-shaped curve through the runs so far has it"
at = 20
at_least = 4000
at_most = 4950
sure = 75

[experiment]
kind = "function"
function = "multiply.py:run"
cost = "$"
files = ["claude.py"]
```

```bash
lab go claude-multiplies-long.toml --runs 400 --spend 2 --fresh     # with runs of its own, whatever there is already
lab verify ../../../lab     # this one's own record: its order
```

The experiment was `claude.py` and `multiply.py`; one sha256 over the names and contents: `1f0783d11db4`.

## The record

|  |  |
| --- | --- |
| Asked | 2026-12-26T10:32:55+00:00, ledger entry 171 `907763587a24` |
| Answered | 2026-12-26T10:40:48+00:00, entry 217 `4640b7fe43ae`: found, s_curve |
| In the loop's words | s\_curve (an S-shaped curve that levels off: a stand-in curve, not on the question's list, so a description with no reason behind it) fits everything measured, and every law or curve as simple is ruled out; it passed the last test at 13. Whichever law or curve that still stands is right, y is known to 5.7% anywhere from 5 to 23 |
| It took | 342 runs, $0.59, in 6 rounds, beside 492 runs made for earlier questions |
| Fresh runs | entry 218 `7009780428c1`, 49 runs: held |
| Every step, and why | [the full report](../reports/claude-multiplies-long.go-171.md) |
| Every run | [a table](../tables/claude-multiplies-long.go-171.csv) |
| Code | commit `756ef30127`; Python 3.12.3; numpy 2.5.5, scipy 1.18.1 |

This text is made from the ledger, which has its sha256: `lab verify` says whether it is still as it was written.
