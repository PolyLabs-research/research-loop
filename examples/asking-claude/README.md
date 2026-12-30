# Two questions about Claude, asked by `lab go`

**We made 2,321 calls to Claude Haiku 5.5 on 26 December 2026 at an estimated cost of $1.50.
Neither proposed power law fit the full set of measurements. The model’s guess at the length
of a list is about right up to some 60 words, falls short by a quarter at 124, overshoots by half at 657, and from
600 words on is "1000" two times in three. To multiply two numbers of 5 to 23 digits it writes from some 350 tokens to
some 5,000, along a curve that starts out as a power of about 1.8 and then flattens: that is the first
[finding](lab/findings/F1-claude-multiplies-long.md) that `lab go` has written up about a real question.**

Here a run of the experiment is one call of Claude, and it costs money: `lab go --spend 8` plans by what a
run has cost at each setting and begins none once the 8 dollars are spent.

1. **How much does it write to multiply two numbers?** (`multiply.toml`) Two random numbers of so many
   digits, from 2 to 24, and no tools. y is the number of tokens it writes, its thinking among them, until
   it gives the product. Whether the product is right is kept in the records, and is not what is asked.
2. **How many words does it say are in a list, when it may not count them?** (`estimate.toml`) From 10 to
   2,000 words drawn from the same 54, with its thinking turned off and one number for an answer. y is the
   number it gives.

## What I expect (written 25 December 2026, before any call)

It stands in the question files as `[[expect]]`, with how sure I am of each, so the loop scores it itself,
whichever way it comes out. I am not very sure: 55 to 75%.

- **Multiplying.** On paper every digit of one number meets every digit of the other, so the work goes as
  the square of the length. If it works like that, the tokens go as a power of the number of digits, and
  the power is about 2 (between 1.6 and 2.4), with some 3,000 tokens (1,500 to 6,000) for two numbers of
  12 digits. It could be otherwise in two ways that would be worth knowing: a power near 1, if it writes
  each line of the sum out in one go however long it is; or a bend, where the numbers become so long that
  it starts to check itself, or gives up and guesses.
- **Estimating.** When people say how many dots they see without counting them, the number goes as a power of
  how many there are, and the power is below 1: they fall short, and the more so the more there are. Krueger
  found 0.72 and 0.78 ([1972](https://doi.org/10.3758/BF03212674)), and 0.83 when 800 people gave one
  estimate each ([1982](https://doi.org/10.3758/BF03206218)). Claude has no glance to give. It has read lists
  and their lengths, though. I expect a power here too, below 1 (at most 0.97), and between 70 and 130 for a
  list of 100.

I have not found either measured in this way. That does not mean that nobody has.

## What came out (26 December 2026)

What was measured is said first, what I make of it is marked as such. "Typical" is the geometric mean, and ± one
standard error. Every run is in [`lab/tables`](lab/tables), and what the loop did and why in
[`lab/reports`](lab/reports).

### How many words are in a list, at a glance?

430 calls at 36 lengths, $0.05. The loop's verdict is [none fits](lab/reports/claude-estimates.go-0.md): the best of
22 laws and curves is off by up to 61%. It stopped there, with 1,070 of its runs left.

| Words in the list | It says (typical), as a share of the truth |
| --- | --- |
| 10 to 59 | 0.98 to 1.12 |
| 70 to 118 | 0.80 to 0.93 |
| 124 to 143 | 0.74 to 0.77 |
| 157 to 215 | 0.86 to 1.03 |
| 297 to 496 | 1.13 to 1.25 |
| 655 to 657 | 1.39 to 1.48 |
| 754 | 1.23 |
| 996 | 1.04 |
| 1,316 | 0.81 |
| 1,739 to 1,741 | 0.60 to 0.68 |

Of the 140 answers about lists of 600 words or more, 92 were exactly 1000, and 136 a multiple of 100. So the last
five rows are mostly one and the same number, held against lists that grow. *What I make of it:* it has a fair idea
of the size up to some 60 words, and beyond some 600 it says a round number that means "very many". Nothing here
says why it falls short in between. A power law, as in people, would have been a straight line on the chart.

### How much does it write to multiply two numbers?

We allowed 2 to 24 digits and measured lengths between 2 and 23. The initial 1,494 calls and six
follow-up calls cost about $0.75. [No candidate fit the full range](lab/reports/claude-multiplies.go-68.md).
One curve did fit from 5 digits up.

- In 179 of the 672 two-digit calls, the API reported zero thinking tokens. Those calls averaged 26
  output tokens. The others averaged 94. The same zero count occurred in 16 of 240 three-digit calls
  and in none of the longer ones. The [exploratory analysis](../../docs/kinds-of-run.md) describes
  the variation within each group and why this split alone cannot explain the failed fit.
- The growth slows down. As a power of the number of digits it is 1.76 ± 0.03 from 4 to 12 digits, and 1.48 ± 0.06
  from 12 to 23. On paper it would be near 2.

It was right 1,481 times out of 1,500: always up to 8 digits, and 151 times of 162 at 23.

So I asked for 5 to 23 digits alone ([`multiply-long.toml`](multiply-long.toml)), which takes over the 492 runs made
there: 342 more calls and 49 fresh ones, $0.70. That gave [F1](lab/findings/F1-claude-multiplies-long.md), an S-shaped
curve, known to 5.7% if one goes by the curve. **It fits only just** (p = 0.011, where 0.01 would have ruled it out):
at 21 digits what was measured lies 6.6% below it and at 23 digits 8.2% above, and both came out so in every round.
I take it for a description that is good to about a tenth, and no more than that. The five fresh settings could not
have shown so small a miss.

Where to measure next: from 19 to 21 digits it hardly writes more (4,060, 4,090 and 4,090 tokens), and at 23 it is
5,070. Whether that is a step or luck, some 100 runs at each length from 18 to 25 would show, for about $2.

### What I had expected

| | Sure | Came out |
| --- | --- | --- |
| Multiplying goes as a power of the length | 55% | **failed**: it is ruled out |
| The power is 1.6 to 2.4 | 55% | not tested, since no law was named; the best power has 1.83 |
| 1,500 to 6,000 tokens at 12 digits | 65% | not tested by the loop; measured there: 1,770 ± 80 |
| Estimating goes as a power of the length | 65% | **failed**: it is ruled out |
| The power is at most 0.97 | 75% | not tested, since no law was named |
| 70 to 130 for a list of 100 | 65% | not tested by the loop; measured there: 82.8 ± 2.4 |
| 4,000 to 4,950 tokens at 20 digits (said after 1,500 runs) | 75% | held: 4,200 by the curve, 4,090 ± 410 in fresh runs |

Four were not tested, and what two of those are about had been measured: the loop judged y by its law or not at all.
It now goes by the runs made at that setting when no law speaks for it.

### What it showed about the loop

- "None fits" was the end of both first questions, with most of the money left and a clear curve in the data that
  nobody was told. An answer that names no law and still says how y goes is what is missing most.
- F1's first text did not say that its curve fits only just. Now a finding says so in its first paragraph.
- Runs of two kinds at one setting look like very large scatter, and draw runs that teach nothing.

## Checking the published copy

From the repository root, these commands check the saved files and reproduce the table of token
counts without making any model calls.

```bash
uv run lab verify examples/asking-claude/lab --rerun 0
uv run python scripts/kinds_look.py
```

The [published ledger](lab/ledger.jsonl) is a separate export of the 226 entries. We replaced
machine-specific paths with repository-relative paths and recalculated the chain, the references
in the reports and the digest of the current finding. The order, timestamps, measurements,
predictions and verdicts are unchanged. The five [record files](lab/records) are byte-for-byte
copies. The original ledger file had SHA-256
`d5f55f00636a7722fd94710357cb230626a5b7b90ee4e6ed0f2f5814d303dbdc`.

The commit IDs in the reports refer to the original local runs. The public repository combines
that work into one change. Verification checks the consistency of the published copy. It cannot
independently establish when the original predictions were made or reproduce the model's replies.

## Running your own experiment

It signs in as [`ant`](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) does. (Or with a
key from a file made for this and for nothing else, `~/.config/research-loop/claude-key`; never with one that
happens to be in the environment.)

```bash
cd examples/asking-claude
PRETEND=1 uv run lab go multiply.toml --lab "$(mktemp -d)" --runs 1500 --spend 8 --workers 12
```

The commands below make paid calls. They write to a new folder so the published files remain intact.

```bash
ant auth login
run_dir=$(mktemp -d)
uv run --with anthropic lab go estimate.toml --lab "$run_dir" --runs 1500 --spend 1 --workers 12
uv run --with anthropic lab go multiply.toml --lab "$run_dir" --runs 1500 --spend 8 --workers 12
uv run --with anthropic lab go multiply-long.toml --lab "$run_dir" --runs 400 --spend 2 --workers 12
```

With `PRETEND=1` a stand-in answers in Claude's place, which knows nothing and costs nothing: that is how the
whole of it was tried out. The prices are written into `claude.py` as they stood in December 2026. A key with a
spending limit of its own is one guard more. A key that is refused, or an account without credit, ends the
command; asked again it goes on from the runs that were made. An answer that was cut off or refused is a run that
failed, and is told as one.

The same call does not give the same answer twice, so the questions say `reproducible = false`: `lab verify`
checks the ledger and its order, and cannot make a run again to see whether it comes out the same.
