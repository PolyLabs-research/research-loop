# Closeness bounds: a check on synthetic questions

Salts [23, 24], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| constant | normal | with its own law | 40 | 40 | 1.000 | found 39, fragile 1 | 0 | 0 | 34.4% |
| constant | normal | without it | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 31.1% |
| constant | thin | with its own law | 40 | 40 | 1.000 | inconclusive 39, none fits 1 | 0 | 0 | 398.4% |
| constant | thin | without it | 40 | 40 | 1.000 | inconclusive 39, none fits 1 | 0 | 0 | 399.3% |
| constant | many | with its own law | 40 | 40 | 0.950 | found 39, fragile 1 | 0 | 0 | 13.6% |
| constant | many | without it | 40 | 40 | 1.000 | inconclusive 39, none fits 1 | 0 | 0 | 12.5% |
| logarithmic | normal | with its own law | 40 | 40 | 1.000 | found 19, inconclusive 21 | 0 | 0 | 34.1% |
| logarithmic | normal | without it | 40 | 40 | 1.000 | found 26, fragile 1, none fits 13 | 0 | 0 | 79.7% |
| logarithmic | thin | with its own law | 40 | 40 | 0.975 | fragile 1, inconclusive 38, none fits 1 | 0 | 0 | 303.2% |
| logarithmic | thin | without it | 40 | 40 | 0.975 | fragile 2, inconclusive 37, none fits 1 | 0 | 0 | 310.1% |
| logarithmic | many | with its own law | 40 | 40 | 1.000 | found 33, fragile 3, inconclusive 4 | 0 | 0 | 14.3% |
| logarithmic | many | without it | 40 | 40 | 1.000 | found 5, fragile 1, none fits 34 | 0 | 0 | 48.7% |
| linear | normal | with its own law | 40 | 40 | 1.000 | found 2, inconclusive 38 | 0 | 0 | 33.8% |
| linear | normal | without it | 40 | 40 | 0.950 | found 38, none fits 2 | 0 | 0 | 50.7% |
| linear | thin | with its own law | 40 | 40 | 1.000 | inconclusive 39, none fits 1 | 0 | 0 | 382.0% |
| linear | thin | without it | 40 | 40 | 0.950 | found 7, fragile 1, inconclusive 31, none fits 1 | 0 | 0 | 480.7% |
| linear | many | with its own law | 40 | 40 | 0.975 | found 26, fragile 1, inconclusive 13 | 0 | 0 | 14.3% |
| linear | many | without it | 40 | 40 | 1.000 | found 16, none fits 24 | 0 | 0 | 38.8% |
| power | normal | with its own law | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 30.6% |
| power | normal | without it | 40 | 40 | 1.000 | found 24, fragile 3, inconclusive 13 | 0 | 0 | 37.8% |
| power | thin | with its own law | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 351.9% |
| power | thin | without it | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 351.9% |
| power | many | with its own law | 40 | 40 | 0.950 | found 31, inconclusive 8, none fits 1 | 0 | 0 | 15.2% |
| power | many | without it | 40 | 40 | 0.950 | found 10, none fits 30 | 0 | 0 | 32.3% |
| exponential | normal | with its own law | 40 | 40 | 1.000 | found 39, none fits 1 | 0 | 0 | 56.1% |
| exponential | normal | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 4368.9% |
| exponential | thin | with its own law | 40 | 40 | 0.925 | found 37, inconclusive 2, none fits 1 | 0 | 0 | 1171.9% |
| exponential | thin | without it | 40 | 40 | 0.925 | found 7, none fits 33 | 0 | 0 | 11604.2% |
| exponential | many | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 25.7% |
| exponential | many | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 3911.0% |
| exponential_area | normal | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 307.7% |
| exponential_area | normal | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 13620.6% |
| exponential_area | thin | with its own law | 40 | 40 | 0.950 | found 38, fragile 1, inconclusive 1 | 0 | 0 | 3224.1% |
| exponential_area | thin | without it | 40 | 40 | 0.975 | found 5, fragile 3, none fits 32 | 0 | 0 | 15612.5% |
| exponential_area | many | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 52.8% |
| exponential_area | many | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 11558.9% |
| constant (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 48.5% |
| constant (3 groups) | normal | without it | 20 | 20 | 1.000 | inconclusive 20 | 0 | 0 | 46.7% |
| logarithmic (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 15, fragile 1, inconclusive 3, none fits 1 | 0 | 0 | 53.2% |
| logarithmic (3 groups) | normal | without it | 20 | 20 | 1.000 | found 7, none fits 13 | 0 | 0 | 115.3% |
| linear (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 11, inconclusive 9 | 0 | 0 | 45.4% |
| linear (3 groups) | normal | without it | 20 | 20 | 1.000 | found 17, none fits 3 | 0 | 0 | 79.5% |
| power (3 groups) | normal | with its own law | 20 | 20 | 1.000 | found 11, inconclusive 9 | 0 | 0 | 49.0% |
| power (3 groups) | normal | without it | 20 | 20 | 0.950 | found 13, fragile 1, inconclusive 2, none fits 4 | 0 | 0 | 69.5% |
| exponential (3 groups) | normal | with its own law | 20 | 20 | 0.900 | found 20 | 0 | 0 | 99.4% |
| exponential (3 groups) | normal | without it | 20 | 20 | 0.900 | none fits 20 | 0 | 0 | 5120.5% |
| exponential_area (3 groups) | normal | with its own law | 20 | 20 | 0.950 | found 19, none fits 1 | 0 | 0 | 646.2% |
| exponential_area (3 groups) | normal | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 18835.4% |

All cells: bounds held in 1652 of 1680 questions (0.983); 0 named approximate, 0 of them in truth beyond the tolerance.

1364 s.
