# research-loop self-check

**PASSED**, 20 synthetic questions per law.

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.608 | >= 0.5 | pass |
| max_wrong_rate | 0.050 | <= 0.05 | pass |
| thin_max_wrong_rate | 0.000 | <= 0.1 | pass |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

## Normal data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 10 | 0 | 0 | 10 | 0 |  |
| linear | 2 | 0 | 0 | 17 | 1 |  |
| power | 1 | 1 | 0 | 18 | 0 | logarithmic x1 |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |

## Thin data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 0 | 0 | 0 | 20 | 0 |  |
| logarithmic | 0 | 0 | 0 | 20 | 0 |  |
| linear | 0 | 0 | 0 | 20 | 0 |  |
| power | 0 | 0 | 0 | 19 | 1 |  |
| exponential | 19 | 0 | 1 | 0 | 0 |  |
| exponential_area | 18 | 0 | 1 | 1 | 0 |  |

## One run per setting (errors from the points' scatter)

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 9 | 0 | 1 | 10 | 0 |  |
| linear | 4 | 0 | 0 | 16 | 0 |  |
| power | 1 | 0 | 1 | 18 | 0 |  |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |
