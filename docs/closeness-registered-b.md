# Closeness bounds: a check on synthetic questions

Salts [23, 24], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| constant | precise | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 3.0% |
| constant | precise | without it | 40 | 40 | 1.000 | inconclusive 40 | 0 | 0 | 2.8% |
| logarithmic | precise | with its own law | 40 | 40 | 1.000 | approximate 1, found 39 | 1 | 0 | 3.2% |
| logarithmic | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 43.3% |
| linear | precise | with its own law | 40 | 40 | 0.975 | found 40 | 0 | 0 | 3.2% |
| linear | precise | without it | 40 | 40 | 0.975 | none fits 40 | 0 | 0 | 27.2% |
| power | precise | with its own law | 40 | 40 | 1.000 | approximate 1, found 39 | 1 | 0 | 3.4% |
| power | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 22.5% |
| exponential | precise | with its own law | 40 | 40 | 0.975 | found 39, none fits 1 | 0 | 0 | 5.5% |
| exponential | precise | without it | 40 | 40 | 0.975 | none fits 40 | 0 | 0 | 3658.4% |
| exponential_area | precise | with its own law | 40 | 40 | 0.975 | found 40 | 0 | 0 | 11.8% |
| exponential_area | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 10811.4% |
| constant (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 19, fragile 1 | 0 | 0 | 4.0% |
| constant (3 groups) | precise | without it | 20 | 20 | 1.000 | inconclusive 20 | 0 | 0 | 3.9% |
| logarithmic (3 groups) | precise | with its own law | 20 | 20 | 0.950 | found 20 | 0 | 0 | 4.3% |
| logarithmic (3 groups) | precise | without it | 20 | 20 | 0.950 | none fits 20 | 0 | 0 | 54.2% |
| linear (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 4.1% |
| linear (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 32.5% |
| power (3 groups) | precise | with its own law | 20 | 20 | 0.950 | found 20 | 0 | 0 | 4.9% |
| power (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 23.6% |
| exponential (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 8.6% |
| exponential (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 3713.1% |
| exponential_area (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 23.5% |
| exponential_area (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 11208.1% |

All cells: bounds held in 712 of 720 questions (0.989); 2 named approximate, 0 of them in truth beyond the tolerance.

1004 s.
