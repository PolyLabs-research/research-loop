# From an answer to a finding

**Put to 704 made-up experiments whose truth it was not told, the step stopped 25 of the 42 answers that were wrong by
more than a tenth somewhere, and 5 of the 253 that were not. Of what was handed over as a finding 6.6% was wrong
somewhere; of the answers without the step it would have been 14.4%. Every one of those wrong findings had missed a
narrow stretch where y does something else. Five guesses were written down before the run: two held and three failed,
two of these by a single question (26 December 2026).**

`lab go` ends with an answer: a law by name, or y to so much over the range. Before it is handed over as a
finding, one more thing is done with it, by itself and out of what is left to spend.

## Why an answer is not enough

An answer has been through a lot. It fits everything that was measured, every rival as simple is ruled
out, it predicted a setting that was kept aside, and the loop tried to break it where it looked weakest.
But the loop *chose* it, out of more than twenty laws and curves, and it chose the runs as well. Anything
that is chosen for how well it does looks better than it is. Only runs that had no part in the choice can
say how good it is.

Two made-up experiments with a trap in them show what that is worth. In each, y follows a power law but
for a bump: half as much again over a narrow stretch. The loop measured on either side of it, named the
power law, and was sure (every rival at least ten BIC points behind; the setting kept aside predicted).
The fresh runs fell into the bump and gave p = 0.00025. Asked again with them, the loop said that nothing
fits, and at which settings.

## What is done

1. **The record is checked.** `lab verify`'s own checks have to pass. For an experiment that is said to
   repeat, three of the runs that the answer rests on are made again, once, at the lowest, a middle and the
   highest setting, and have to come out as they did.
2. **The answer is tried on fresh runs.** They are made at five settings that nothing was measured at: first
   any that you said you expect something of (`[[expect]]` with `at`), then those furthest from any that was
   measured. There are a quarter as many runs as the answer rests on, shared out as the settings around each
   had theirs. (An outcome that repeats exactly: one run at each of ten.) What the answer says of them is in
   the ledger before they are made. Then what is judged is what was claimed:
   - a law that was *named* has to fit all of them together, at the question's `alpha` (1%);
   - a law for an outcome that repeats exactly has to give every one of them exactly;
   - y that is said to be *known* to 5% may be shown no further off than that at any of them, beyond what
     its own runs leave open;
   - a setting where runs give no number, or values that the answer does not allow for, speaks against it. A
     run that fails now and then does not: when the only run at a setting failed, a few more are made to tell.
3. **When they speak against it there is no finding.** The question is asked again, with those runs among
   the others, and the new answer is tried in the same way. That is done once. The report of the first
   answer says at its top that it did not hold, the second answer says that it is the second, and the list
   of findings has a table of the answers that did not hold.
4. **It is held against earlier findings** about the same experiment: what both say of y, over the settings
   that they share, where one of them leaves a setting out, and then the laws and their constants.
   - The same answer again is no new finding. F1 stands, and notes when it was asked again.
   - One that covers the range of the old one, and is sharper or reaches further or says something else,
     takes its place.
   - One about a part of the range, or about another part, stands beside it. If it says otherwise there,
     the old one is *in doubt*.
   - One that names no law does not take the place of one that does while that law still stands.

   Later runs can put a finding in doubt as well, whether or not they lead to an answer. When runs that it
   rests on are made again and come out otherwise, or rows of its table have been corrected, it is *of an
   earlier version* of the experiment; that a file was touched is not enough. The old text says so in its
   first line, and why. It stands again when the same answer comes back for all of its range and holds.
5. **It is written up**: `findings/F1-<question>.md`, its chart, and a line in `findings/README.md`.

Everything stays within `--runs`, `--minutes` or `--spend`, and the same command given again spends nothing.
When too little is left for a trial, the finding says that it was not tried and `lab writeup F1 --runs 100`
does it later. A trial that the limit cuts short is no failure: it is judged when three settings were
reached, and otherwise made another time.

## What the text says

It is made from the ledger alone, so it can be made again at any time and cannot say what is not there.
In order: the answer in plain words, with where it does not hold, and that it fits only just when it does (p
below 0.05); what was asked, and what was expected,
how sure you were, and how that came out; the chart, the constants and every setting; the fresh runs, with
what had been said of them and how large a miss they would have shown (worked out by simulating the test
that judged them); what was measured, what follows if the law is right,
what else was measured that is no part of it, and what nobody has looked at; what would overturn it, and
what more would cost; the question as a file that asks it again; and where in the ledger all of it stands.

The ledger has an entry for each writing of it, with the sha256 of the text and the chart. `lab verify`
checks that what a finding rests on is there, came before it and says what the finding says, and tells
when a file is not as it was written.

## What was expected

A question file can say beforehand what somebody expects, in a form that cannot be argued with
afterwards: which law, a constant within bounds, or y at a setting within bounds.

```toml
[[expect]]
says = "the exponent is 2: every digit of one number meets every digit of the other"
constant = "b"
at_least = 1.6
at_most = 2.4
sure = 55        # in percent, if you like
```

Each comes out as *held*, *failed* or *not tested*, whatever the answer is, and is told in the report also
when there is no answer. The text says how many runs of the experiment there were when they were first
written down.

## The test

`scripts/findings_check.py` makes experiments whose truth it knows and the loop does not: 16 plain laws and curves, and
five laws with a *feature*, a stretch as wide as a factor of 1.15 to 1.45 where y is 20 to 60% higher or lower. The
loop measures at most a factor of 1.5 apart, so it can miss such a stretch altogether. Of 704 questions, 320 hid one.
The [predictions](findings-predictions.md) were sealed before the first of them, each with a control that shows what
the same number would be if the step did nothing for it; the marks are in
[findings-check-results.md](findings-check-results.md), every question in
[findings-check.jsonl](findings-check.jsonl).

| | Said beforehand | How sure | Came out | Control | |
| --- | --- | --- | --- | --- | --- |
| Right answers (the truth, by name) that it stops | at most 3% | 85% | 3.05%, 4 of 131 | 81%, had the fresh runs given a tenth more | **failed** |
| Good answers (y within 10% of the truth everywhere) that it stops | at most 3% | 85% | 2.0%, 5 of 253 | 60%, the same | held |
| Wrong answers that it stops | at least 60% | 75% | 59.5%, 25 of 42 | 2.4%, with as many fresh runs at settings measured before | **failed** |
| Findings that are nowhere further off than they say, where the truth has no feature | at least 90% | 75% | 97.6%, 248 of 254 | 73%, had they claimed to know y twice as well | held |
| Findings that are wrong somewhere | at most 3% | 65% | 6.6%, 18 of 272 | 14.4%, the answers without the step | **failed** |

All 704 ledgers passed `lab verify`.

**Why the first failed.** Most likely by luck. A test at 1% stops one or two of 131, and it stopped four. The same test
on 4,500 made-up trials with no choosing in them came out below 0.01 in 0.9 to 1.5% (looked at afterwards). All four
were asked again with more runs, and all four came back with the right name.

**Why the other two failed.** Five fresh settings are too few to find a narrow stretch. The 42 questions with a wrong
answer were asked again to see where the fresh settings had fallen ([findings-where.jsonl](findings-where.jsonl)).
When one of them lay inside the stretch, 24 of 29 answers were stopped; when none did, 1 of 13. There are some fifteen
gaps between the settings that an answer rests on, and the step looks into five. What it stood to lose was written
down too: that the step is worth its runs. As it is, with five settings, that is not shown, and it is not claimed
here. As many fresh runs shared out over more settings should do better: that is the next thing to test, and nothing
more than a guess so far.

**What a stopped answer comes to.** Of the 30 answers that were stopped and asked again, 25 ended as "none fits", with
nothing handed over but the runs. That is the honest name for it, and little to go on with: in 417 of the 704 questions
the last word was that no law fits. (The loop has since learned to say what y is there all the same, from the settings
themselves: [going-on.md](going-on.md), *no law is needed to know y*.)

## What it does not do

- It is one more test at five settings, not a proof. A bump narrower than the gaps between all the
  settings measured is still not seen, and the finding says how far apart those are. Of the findings about a
  truth with such a bump in it, all 18 were wrong there.
- A right answer is stopped now and then by the luck of its fresh runs: the test is set to do so once in a
  hundred times, and here it was 4 in 131. It is then asked again with more runs. All four came back.
- It is tried by the same experiment, at the same place, with the same files. That somebody else gets the
  same is another matter, and the text gives them what they need for it.
- What a person measures by hand, or a finished table, gets no fresh runs.
- What `lab ask` and `lab relate` find is not numbered. `lab go` on the same question file takes over the
  runs of `lab ask`.

## How it got here

The first real question it was used on is in [examples/asking-claude](../examples/asking-claude/README.md): a curve
that fits only just, which the text of the finding did not say, and now does.

Its first version was given to four readers whose task was to make it say something false. They came back
with 92 cases, the second round of three with some 55 more, and nearly all of them held when somebody else
tried to repeat them: a finding "replaced" by one about another experiment, because both functions were
called `run`; an exact law that "held" where the fresh runs were 7% off; a right answer that "did not hold"
because the money had run out; the same command spending again each time it was given. Each is mended, and
the cases are the tests in `tests/test_findings.py` and `tests/test_findings_again.py`.

## Doing it again

```bash
python scripts/findings_check.py --salts 123,124,125,126,127,128 --per-salt 2 --out again
python scripts/findings_check.py --salts 129,130 --per-salt 10 --out again-features \
    --truths power+,exponential+,exponential_area+,linear+,logarithmic+
python scripts/findings_check.py --judge again.jsonl again-features.jsonl
```
