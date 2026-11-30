# research-loop self-check: several groups

**PASSED**, 20 synthetic questions per law, each asked of three groups that follow the law with an `a` of their own and every other constant shared.

| Check | Value | Pass mark | |
| --- | --- | --- | --- |
| pooled_mean_correct_rate | 0.783 | >= 0.6 | pass |
| pooled_max_wrong_rate | 0.000 | <= 0.05 | pass |
| pooled_thin_max_wrong_rate | 0.000 | <= 0.1 | pass |
| false_difference_rate | 0.000 | <= 0.05 | pass |
| thin_false_difference_rate | 0.024 | <= 0.05 | pass |
| gain_over_each_alone | 0.292 | >= 0.15 | pass |

## Normal data, the groups pooled

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws | Constants: right / undecided / hidden / false |
| --- | --- | --- | --- | --- | --- | --- | --- |
| constant | 19 | 0 | 0 | 1 | 0 |  | 19 / 0 / 0 / 0 |
| logarithmic | 18 | 0 | 0 | 2 | 0 |  | 17 / 0 / 1 / 0 |
| linear | 9 | 0 | 0 | 11 | 0 |  | 9 / 0 / 0 / 0 |
| power | 8 | 0 | 1 | 11 | 0 |  | 8 / 0 / 0 / 0 |
| exponential | 20 | 0 | 0 | 0 | 0 |  | 20 / 0 / 0 / 0 |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  | 20 / 0 / 0 / 0 |

## Normal data, each group on its own (the law is found when every group finds it)

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws | Constants: right / undecided / hidden / false |
| --- | --- | --- | --- | --- | --- | --- | --- |
| constant | 19 | 0 | 0 | 1 | 0 |  | 19 / 0 / 0 / 0 |
| logarithmic | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| linear | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| power | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| exponential | 20 | 0 | 0 | 0 | 0 |  | 20 / 0 / 0 / 0 |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  | 20 / 0 / 0 / 0 |

## Thin data, the groups pooled

| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws | Constants: right / undecided / hidden / false |
| --- | --- | --- | --- | --- | --- | --- | --- |
| constant | 1 | 0 | 0 | 19 | 0 |  | 0 / 0 / 1 / 0 |
| logarithmic | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| linear | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| power | 0 | 0 | 0 | 20 | 0 |  | 0 / 0 / 0 / 0 |
| exponential | 20 | 0 | 0 | 0 | 0 |  | 7 / 0 / 12 / 1 |
| exponential_area | 20 | 0 | 0 | 0 | 0 |  | 7 / 1 / 12 / 0 |

Constants, for the questions where the right law was named, with the law written about the middle of the settings: `right`, the verdict says the groups differ in what they differ in (their level there; for a line or a logarithm, the slope too) and are not distinguished in the rest; `undecided`, it names no account; `hidden`, it does not show a difference that is there; `false`, it says the groups differ in a constant they share.
