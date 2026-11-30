# Closeness bounds: a check on synthetic questions

Salts [21, 22], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bent2 | precise | with its own law | 40 | 40 | 0.975 | approximate 12, found 28 | 12 | 0 | 4.3% |
| bent5 | precise | with its own law | 40 | 40 | 0.950 | approximate 29, found 3, none fits 8 | 29 | 0 | 8.1% |
| bent8 | precise | with its own law | 40 | 40 | 0.950 | none fits 40 | 0 | 0 | 16.2% |
| bent10 | precise | with its own law | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 24.1% |
| bent2 (3 groups) | precise | with its own law | 20 | 20 | 0.950 | approximate 9, found 11 | 9 | 0 | 5.4% |
| bent5 (3 groups) | precise | with its own law | 20 | 20 | 0.950 | approximate 4, found 2, none fits 14 | 4 | 0 | 10.6% |
| bent8 (3 groups) | precise | with its own law | 20 | 20 | 0.900 | none fits 20 | 0 | 0 | 17.7% |
| bent10 (3 groups) | precise | with its own law | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 25.4% |

All cells: bounds held in 231 of 240 questions (0.963); 54 named approximate, 0 of them in truth beyond the tolerance.

292 s.
