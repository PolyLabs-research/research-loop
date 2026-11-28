# The decision rule, studied on development streams

Salts 7 to 12, 240 questions per law and regime. Written by scripts/decision_rule.py; the variants and the rule for choosing are in its docstring, committed before the run.

**Chosen: V2** (highest normal-data correct rate among those qualifying).

| Variant | alpha | margin | Worst wrong: normal | thin | single | Qualifies | Mean correct, normal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V0 | 0.01 | 6 | 0.029 | 0.008 | 0.021 | no | 0.617 |
| V1 | 0.005 | 6 | 0.025 | 0.008 | 0.021 | no | 0.617 |
| V2 | 0.01 | 10 | 0.017 | 0.004 | 0.008 | yes | 0.549 |
| V3 | 0.005 | 10 | 0.013 | 0.004 | 0.004 | yes | 0.539 |
| V4 | 0.01 | none | 0.013 | 0.000 | 0.000 | yes | 0.535 |

## normal

| Law | V0 right / wrong | V1 right / wrong | V2 right / wrong | V3 right / wrong | V4 right / wrong |
| --- | --- | --- | --- | --- | --- |
| constant | 235 / 0 | 235 / 0 | 235 / 0 | 235 / 0 | 235 / 0 |
| logarithmic | 119 / 2 | 119 / 2 | 60 / 1 | 54 / 1 | 41 / 1 |
| linear | 48 / 0 | 46 / 0 | 19 / 0 | 11 / 0 | 19 / 0 |
| power | 14 / 7 | 12 / 6 | 3 / 4 | 0 / 3 | 3 / 3 |
| exponential | 235 / 0 | 238 / 0 | 235 / 0 | 238 / 0 | 235 / 0 |
| exponential_area | 238 / 0 | 238 / 0 | 238 / 0 | 238 / 0 | 238 / 0 |

## thin

| Law | V0 right / wrong | V1 right / wrong | V2 right / wrong | V3 right / wrong | V4 right / wrong |
| --- | --- | --- | --- | --- | --- |
| constant | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| logarithmic | 1 / 0 | 1 / 0 | 1 / 0 | 0 / 0 | 1 / 0 |
| linear | 0 / 2 | 0 / 2 | 0 / 1 | 0 / 1 | 0 / 0 |
| power | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| exponential | 229 / 1 | 230 / 1 | 224 / 0 | 224 / 0 | 176 / 0 |
| exponential_area | 232 / 0 | 234 / 0 | 229 / 0 | 230 / 0 | 204 / 0 |

## single

| Law | V0 right / wrong | V1 right / wrong | V2 right / wrong | V3 right / wrong | V4 right / wrong |
| --- | --- | --- | --- | --- | --- |
| constant | 222 / 0 | 226 / 0 | 222 / 0 | 226 / 0 | 222 / 0 |
| logarithmic | 120 / 5 | 120 / 5 | 50 / 1 | 49 / 1 | 0 / 0 |
| linear | 46 / 5 | 46 / 4 | 8 / 2 | 8 / 1 | 1 / 0 |
| power | 38 / 4 | 38 / 4 | 7 / 0 | 6 / 0 | 1 / 0 |
| exponential | 236 / 0 | 239 / 0 | 236 / 0 | 239 / 0 | 222 / 0 |
| exponential_area | 238 / 0 | 239 / 0 | 238 / 0 | 239 / 0 | 228 / 0 |

2784 s.
