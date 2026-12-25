# The first real experiment put to `lab go`

**In 14 minutes of one core, choosing every size itself, it told two life-like rules' settling times
from 8 to 512 to within 6% and 7% of the truth. For the second it first said that its runs would not do
and what they would cost, was given them, and then settled. Two of the four expectations below
failed.**

Two of lattice-lab's life-like rules, and one plain question for each: how long does a random soup
take to settle, on average, at every size of torus from 8 to 512? `lab go` chooses the sizes and the
numbers of soups itself, from soups never run before.

The rules are the two of eight in [../settling-times](../settling-times) that departed from the
logarithm whichever scale was used: `triangle-edge.B123-S012` and `square.B3567-S248`. None of the
library's six laws fits either (for the first, a logarithm that eases as ln ln L has passed since;
for the second, nothing has). That is the usual state of a real question, and still the answer can
be checked, against soups run afterwards and the 4,640 on record there. The loop is shown neither.

```bash
lab go examples/settling-times-go/triangle.toml --lab examples/settling-times-go/lab
lab go examples/settling-times-go/square.toml --lab examples/settling-times-go/lab
lab go examples/settling-times-go/square.toml --lab examples/settling-times-go/lab --runs 3200
python examples/settling-times-go/key.py      # afterwards: what is true
python examples/settling-times-go/score.py    # and how far off the answers are
```

(LatticeLife is needed, at the commit that ../settling-times-large/README.md names.)

## What I expect (written 25 December 2026, before either was asked)

What the record says beforehand, 40 to 100 soups at each of ten sizes: the triangle rule's mean goes
from 21 at 8 to 80 at 512, and a logarithm fitted to all of it is 26% too high at 8 and within 5%
elsewhere. The square rule's goes from about 170 to 364, hardly rises up to 32, and scatters by nine
tenths of its value at 8: to know that one mean to 5% takes some 340 soups. (`lab go` measures each
setting it checks until its standard error is half the tolerance of 10%, that is, 5%.)

- **P1.** For neither rule does it name one of the six library laws.
- **P2.** For the triangle rule it settles within its 600 soups, by saying that the mean is known to
  10% at every size (not by a law).
- **P3.** For the square rule it needs more than twice the soups that the triangle rule takes. Whether
  1,500 are enough I do not know; if they are not, it says so and gives a price.
- **P4.** Whatever it says is known to 10% is within 10% of the truth at every size of the key.

The key: fresh soups again, at 15 sizes from 8 to 512, enough at each for a standard error of about 2%
or less, run after both questions are closed (`key.py`).

## What happened (25 December 2026)

Run from commit f2df175; the ledger is in `lab/`, with a report for each answer, and `lab verify`
passes.

| | Triangle rule | Square rule, 1,500 soups allowed | The same, 3,200 more allowed |
| --- | --- | --- | --- |
| Answer | found: logarithmic | inconclusive: known to 14.2%, not to 10% | found: `saturating`, y known to 5.1% if that is right |
| Soups made | 592 | 1,250 | 1,738 more |
| Computing | 0.9 min | 6.1 min | 6.8 min |
| Furthest from the key, at fifteen sizes | 6.0% (at 8) | 9.7% (at 10) | 7.2% (at 8) |

![The triangle rule](lab/reports/settle-triangle.go-0.svg)

![The square rule](lab/reports/settle-square.go-250.svg)

- **P1 failed for the triangle rule**: it named the logarithm. That is not the exact law. With 40 to 100
  soups a size the record rejects it, and the key has it off by 4.0 and 3.4 of its standard errors at 8
  and 46. But it is within 6% everywhere, and 592 soups cannot tell. For the square rule it held:
  `saturating`, y = 145 + 256 L/(L + 88), is a curve that stands in for a law, on no list of mine, and
  the answer says itself that there is no reason behind it.
- **P2 failed as written**: the triangle rule was settled within its 600 soups, but by a name.
- **P3 held**: the square rule took five times as many, 2,988. After 1,250 the loop stopped with 250
  unspent, "because no way to settle it fits in that", and gave two prices: 365 more to name the
  logarithm, 1,330 to know y to 10%. Given more, it began with the cheaper, the new runs spoke for
  another curve, and the logarithm was ruled out.
- **P4 held**: everything it called settled is within 10% of the key at every size, and so is the
  unsettled answer in between, which claimed 14.2%.
- **"Known to 5.1%" was too narrow.** It is the band if `saturating` is right, and at 8 the answer is
  7.2% above the key (1.5% standard error). The means there go 155, 179, 187, 180, 191 at 8, 10, 14, 18
  and 24, which no smooth curve follows. The registered test found the same of truths that are on no
  list: right to 10%, and outside the narrower band ([docs/going-on.md](../../docs/going-on.md)). The
  other figure in the answer, what the runs alone hold whatever the law, 24.6%, is the safe one.
- **What I had overlooked, it found out.** A triangle grid wraps only at even sizes. The question did
  not say so; the odd sizes on its menu gave no number, it left them out, said why, and went on with
  the even ones. (The key's sizes were made even after that, before any of its soups was run.)
