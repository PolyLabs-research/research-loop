# research-loop self-check

**FAILED**, 20 synthetic questions per law.

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.567 | >= 0.5 | pass |
| max_wrong_rate | 0.000 | <= 0.05 | pass |
| thin_max_wrong_rate | 0.150 | <= 0.1 | FAIL |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

## Normal data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 8 | 0 | 0 | 12 | 0 |  |
| linear | 0 | 0 | 0 | 20 | 0 |  |
| power | 0 | 0 | 1 | 19 | 0 |  |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |

## Thin data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 0 | 0 | 0 | 19 | 1 |  |
| logarithmic | 0 | 0 | 0 | 18 | 2 |  |
| linear | 0 | 3 | 1 | 16 | 0 | logarithmic x2, exponential x1 |
| power | 0 | 0 | 0 | 17 | 3 |  |
| exponential | 19 | 0 | 0 | 0 | 1 |  |
| exponential_area | 18 | 1 | 0 | 0 | 1 | exponential x1 |

## One run per setting (errors from the points' scatter)

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 9 | 0 | 1 | 10 | 0 |  |
| linear | 4 | 0 | 0 | 16 | 0 |  |
| power | 1 | 0 | 1 | 18 | 0 |  |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |
