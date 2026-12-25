# The first real experiment put to `lab go`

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
python examples/settling-times-go/key.py      # afterwards: what is true, and how far off the answers are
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
