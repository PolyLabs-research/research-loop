# research-loop self-check

**PASSED**, 20 synthetic questions per law.

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| mean_correct_rate | 0.567 | >= 0.5 | pass |
| max_wrong_rate | 0.000 | <= 0.05 | pass |
| thin_max_wrong_rate | 0.050 | <= 0.1 | pass |
| single_max_wrong_rate | 0.000 | <= 0.1 | pass |

## Normal data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 8 | 0 | 0 | 12 | 0 |  |
| linear | 0 | 0 | 0 | 19 | 1 |  |
| power | 0 | 0 | 0 | 20 | 0 |  |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |

## Thin data

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 1 | 0 | 1 | 18 | 0 |  |
| logarithmic | 1 | 0 | 0 | 19 | 0 |  |
| linear | 0 | 1 | 0 | 19 | 0 | logarithmic x1 |
| power | 0 | 0 | 0 | 20 | 0 |  |
| exponential | 18 | 0 | 0 | 1 | 1 |  |
| exponential_area | 19 | 0 | 0 | 1 | 0 |  |

## One run per setting (errors from the points' scatter)

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |
| --- | --- | --- | --- | --- | --- | --- |
| constant | 20 | 0 | 0 | 0 | 0 |  |
| logarithmic | 3 | 0 | 1 | 16 | 0 |  |
| linear | 0 | 0 | 0 | 20 | 0 |  |
| power | 0 | 0 | 0 | 20 | 0 |  |
| exponential | 20 | 0 | 0 | 0 | 0 |  |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  |
