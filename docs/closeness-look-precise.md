# Closeness bounds: a check on synthetic questions

Salts [21, 22], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| constant | precise | with its own law | 40 | 40 | 1.000 | found 39, fragile 1 | 0 | 0 | 2.9% |
| constant | precise | without it | 40 | 40 | 1.000 | fragile 1, inconclusive 39 | 0 | 0 | 2.7% |
| logarithmic | precise | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 3.3% |
| logarithmic | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 44.2% |
| linear | precise | with its own law | 40 | 40 | 0.950 | found 40 | 0 | 0 | 3.5% |
| linear | precise | without it | 40 | 40 | 0.950 | none fits 40 | 0 | 0 | 26.3% |
| power | precise | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 3.7% |
| power | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 22.2% |
| exponential | precise | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 4.8% |
| exponential | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 3668.9% |
| exponential_area | precise | with its own law | 40 | 40 | 1.000 | found 40 | 0 | 0 | 11.8% |
| exponential_area | precise | without it | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 10710.0% |
| constant (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 18, fragile 2 | 0 | 0 | 3.8% |
| constant (3 groups) | precise | without it | 20 | 20 | 1.000 | fragile 1, inconclusive 19 | 0 | 0 | 3.6% |
| logarithmic (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 4.0% |
| logarithmic (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 55.6% |
| linear (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 4.4% |
| linear (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 33.8% |
| power (3 groups) | precise | with its own law | 20 | 20 | 0.950 | found 20 | 0 | 0 | 5.1% |
| power (3 groups) | precise | without it | 20 | 20 | 0.950 | none fits 20 | 0 | 0 | 23.4% |
| exponential (3 groups) | precise | with its own law | 20 | 20 | 0.900 | found 19, none fits 1 | 0 | 0 | 7.5% |
| exponential (3 groups) | precise | without it | 20 | 20 | 0.900 | none fits 20 | 0 | 0 | 3706.4% |
| exponential_area (3 groups) | precise | with its own law | 20 | 20 | 1.000 | found 20 | 0 | 0 | 26.1% |
| exponential_area (3 groups) | precise | without it | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 11221.2% |

All cells: bounds held in 710 of 720 questions (0.986); 0 named approximate, 0 of them in truth beyond the tolerance.

793 s.
