# Closeness bounds: a check on synthetic questions

Salts [21, 22], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| constant | normal | with its own law | 40 | 40 | 1.000 | found 37, inconclusive 1, none fits 2 | 0 | 0 | 34.9% |
| constant | normal | without it | 40 | 40 | 1.000 | inconclusive 36, none fits 4 | 0 | 0 | 33.1% |
| constant | thin | with its own law | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 468.9% |
| constant | thin | without it | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 468.9% |
| constant | many | with its own law | 40 | 40 | 0.975 | found 39, none fits 1 | 0 | 0 | 13.5% |
| constant | many | without it | 40 | 40 | 0.975 | inconclusive 39, none fits 1 | 0 | 0 | 12.3% |
| logarithmic | normal | with its own law | 40 | 40 | 1.000 | found 9, inconclusive 31 | 0 | 0 | 32.3% |
| logarithmic | normal | without it | 40 | 40 | 0.975 | found 33, fragile 1, none fits 6 | 0 | 0 | 60.3% |
| logarithmic | thin | with its own law | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 376.8% |
| logarithmic | thin | without it | 40 | 40 | 1.000 | found 1, fragile 1, inconclusive 38 | 0 | 0 | 384.7% |
| logarithmic | many | with its own law | 40 | 40 | 1.000 | found 37, fragile 1, inconclusive 2 | 0 | 0 | 14.6% |
| logarithmic | many | without it | 40 | 40 | 1.000 | found 3, none fits 37 | 0 | 0 | 50.9% |
| linear | normal | with its own law | 40 | 40 | 1.000 | found 1, fragile 1, inconclusive 38 | 0 | 0 | 31.2% |
| linear | normal | without it | 40 | 40 | 1.000 | found 39, none fits 1 | 0 | 0 | 46.8% |
| linear | thin | with its own law | 40 | 40 | 1.000 | inconclusive 39, none fits 1 | 0 | 0 | 345.1% |
| linear | thin | without it | 40 | 40 | 1.000 | found 6, fragile 1, inconclusive 32, none fits 1 | 0 | 0 | 374.1% |
| linear | many | with its own law | 40 | 40 | 0.975 | found 24, fragile 1, inconclusive 15 | 0 | 0 | 13.8% |
| linear | many | without it | 40 | 40 | 0.975 | found 20, none fits 20 | 0 | 0 | 34.0% |
| power | normal | with its own law | 40 | 40 | 0.975 | found 1, inconclusive 38, none fits 1 | 0 | 0 | 30.7% |
| power | normal | without it | 40 | 40 | 0.975 | found 17, inconclusive 21, none fits 2 | 0 | 0 | 33.9% |
| power | thin | with its own law | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 418.4% |
| power | thin | without it | 40 | 40 | 1.000 | fragile 1, inconclusive 39 | 0 | 0 | 418.4% |
| power | many | with its own law | 40 | 40 | 0.950 | found 34, inconclusive 5, none fits 1 | 0 | 0 | 15.6% |
| power | many | without it | 40 | 40 | 0.975 | found 8, none fits 32 | 0 | 0 | 29.8% |
| exponential | normal | with its own law | 40 | 40 | 0.975 | found 40 | 0 | 0 | 74.1% |
| exponential | normal | without it | 40 | 40 | 0.975 | none fits 40 | 0 | 0 | 4563.6% |
| exponential | thin | with its own law | 40 | 40 | 1.000 | found 39, inconclusive 1 | 0 | 0 | 1736.0% |
| exponential | thin | without it | 40 | 40 | 0.975 | found 6, inconclusive 1, none fits 33 | 0 | 0 | 12924.7% |
| exponential | many | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 23.9% |
| exponential | many | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 3895.3% |
| exponential_area | normal | with its own law | 40 | 40 | 0.975 | found 39, none fits 1 | 0 | 0 | 229.6% |
| exponential_area | normal | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 13271.7% |
| exponential_area | thin | with its own law | 40 | 40 | 0.975 | found 40 | 0 | 0 | 7074.3% |
| exponential_area | thin | without it | 40 | 40 | 0.975 | found 6, fragile 1, none fits 33 | 0 | 0 | 48811.9% |
| exponential_area | many | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 82.2% |
| exponential_area | many | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 11153.7% |
| constant (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 48.3% |
| constant (3 groups) | normal | without it | 20 | 20 | 1.000 | inconclusive 20 | 0 | 0 | 42.0% |
| logarithmic (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 18, inconclusive 2 | 0 | 0 | 51.2% |
| logarithmic (3 groups) | normal | without it | 20 | 20 | 1.000 | found 5, none fits 15 | 0 | 0 | 108.7% |
| linear (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 6, fragile 3, inconclusive 11 | 0 | 0 | 44.6% |
| linear (3 groups) | normal | without it | 20 | 20 | 0.950 | found 18, none fits 2 | 0 | 0 | 77.6% |
| power (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 14, inconclusive 6 | 0 | 0 | 48.9% |
| power (3 groups) | normal | without it | 20 | 20 | 1.000 | found 16, fragile 1, none fits 3 | 0 | 0 | 62.8% |
| exponential (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 19, none fits 1 | 0 | 0 | 95.2% |
| exponential (3 groups) | normal | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 5159.0% |
| exponential_area (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 754.0% |
| exponential_area (3 groups) | normal | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 17577.3% |

All cells: bounds held in 1663 of 1680 questions (0.990); 0 named approximate, 0 of them in truth beyond the tolerance.

2277 s.
