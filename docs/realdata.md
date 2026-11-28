# The loop on Kepler's real tables

Right 4, wrong 0, no answer 3 of 7. The scoring and the questions are in scripts/realdata.py, written before the first run.

| Table | Known law | Verdict | Law found | Score | Note |
| --- | --- | --- | --- | --- | --- |
| planets | power | found | power | right | power passed its held-out test; logistic also passed but fits all the data 89.0 BIC points worse; exponential also passed but fits all the data 100.7 BIC points worse; exponential_area also passed but fits all the data 107.0 BIC points worse; constant also passed but fits all the data 113.0 BIC points worse; shifted_power also passed but does not fit all the data (the fitted law is not finite at every x (or not positive)) |
| jupiter_regular | power | found | power | right | power passed its held-out test; logistic also passed but fits all the data 69.7 BIC points worse; exponential also passed but fits all the data 81.8 BIC points worse; exponential_area also passed but fits all the data 89.5 BIC points worse; constant also passed but fits all the data 96.7 BIC points worse; linear also passed but does not fit all the data (the fitted law is not finite at every x (or not positive)); logarithmic also passed but does not fit all the data (the fitted law is not finite at every x (or not positive)) |
| jupiter_irregular | power | found | power | right | power passed its held-out test; linear also passed but fits all the data 805.8 BIC points worse; exponential also passed but fits all the data 851.5 BIC points worse; constant also passed but fits all the data 1117.8 BIC points worse |
| capacitor | exponential, relaxation | none fits | - | no answer | every candidate's held-out predictions were rejected (p < 0.01) |
| cooling | relaxation | found | relaxation | right | relaxation passed its held-out test; exponential also passed but fits all the data 343.4 BIC points worse; linear also passed but fits all the data 441.6 BIC points worse; exponential_area also passed but fits all the data 500.6 BIC points worse; constant also passed but fits all the data 640.8 BIC points worse |
| puromycin_treated | michaelis_menten (not in the library) | inconclusive | - | no answer | no held-out setting is left in the pool, or none fits within max_runs |
| puromycin_untreated | michaelis_menten (not in the library) | inconclusive | - | no answer | no held-out setting is left in the pool, or none fits within max_runs |
