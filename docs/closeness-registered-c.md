# Closeness bounds: a check on synthetic questions

Salts [23, 24], 20 questions a cell each; tolerance 10%. `Held`: the questions in which every law's bound held at every held-out setting (it should be at least 95%). `Approximate, beyond`: a law named approximate whose recorded predictions in truth missed by more than the tolerance somewhere.

| Situation | Regime | Library | Questions | Bounds checked | Held | Verdicts | Approximate | Approximate, beyond | Closest bound (median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bent2 | precise | with its own law | 40 | 40 | 1.000 | approximate 10, found 30 | 10 | 0 | 4.5% |
| bent5 | precise | with its own law | 40 | 40 | 0.975 | approximate 20, found 6, fragile 1, none fits 13 | 20 | 0 | 8.5% |
| bent8 | precise | with its own law | 40 | 40 | 1.000 | none fits 40 | 0 | 0 | 16.2% |
| bent10 | precise | with its own law | 40 | 40 | 0.975 | none fits 40 | 0 | 0 | 24.1% |
| bent2 (3 groups) | precise | with its own law | 20 | 20 | 1.000 | approximate 13, found 7 | 13 | 0 | 6.1% |
| bent5 (3 groups) | precise | with its own law | 20 | 20 | 0.950 | approximate 1, found 5, fragile 3, none fits 11 | 1 | 0 | 10.1% |
| bent8 (3 groups) | precise | with its own law | 20 | 20 | 1.000 | none fits 20 | 0 | 0 | 18.0% |
| bent10 (3 groups) | precise | with its own law | 20 | 20 | 0.950 | none fits 20 | 0 | 0 | 25.7% |

All cells: bounds held in 236 of 240 questions (0.983); 44 named approximate, 0 of them in truth beyond the tolerance.

343 s.
