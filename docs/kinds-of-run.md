# Two kinds of run at one setting

A look at runs that were already stored, 28 December 2026. No prediction was written before it and no call was made for
it. `python scripts/kinds_look.py` prints the table.

In [the question on multiplying](../examples/asking-claude/README.md) every run says how many tokens Claude wrote (y),
and how many of them were thinking. `lab go` keeps both and reads y alone. It made 1,494 runs, 672 of them at two digits,
because y scattered so widely there, and named no law.

| Digits | Runs | Without thinking | Tokens then, mean | Tokens with thinking, mean | Spread of log y: all, with thinking | Of the scatter, between the kinds |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 672 | 179 | 26 | 94 | 0.70, 0.26 | 76% |
| 3 | 240 | 16 | 61 | 129 | 0.29, 0.20 | 45% |
| 4 to 23 | 582 | 0 | | | | |

Two things follow.

- **The average at two digits is the average of two things**, and 26 or 94 tokens describe a run better than anything
  between them. Three quarters of the scatter that the runs were spent on lies between the two kinds. The report does not
  say so, although each run had it written beside it.
- **It is not the reason that no law was found.** Among all 1,891 runs of the lab's questions on multiplying, 1,696 have
  thinking. Asked about these alone, `lab go` says "none fits" again. The nearest curve is `c + a*x**b`, with b = 1.95 ± 0.02,
  about the square of the number of digits, and it is out by more than 10% at 11 of the 20 lengths, by 19% at the worst.

What was right or wrong did not go with the kind: the 19 wrong answers of the 1,494 are all at nine digits and more, where
every run has thinking.

"Goes with" is all that can be said. Whether Claude thinks is its own choice at each run, and not a setting that the
experiment made.
