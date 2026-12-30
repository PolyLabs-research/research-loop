# findings-check: results

marked: 2026-12-26 10:13 UTC
predictions: findings-predictions.md sha256 a9c8fc962dd67b6e9365e9dd915d4250805a1323a374a8046db5dcd79be1b87b
outputs: [findings-judged.txt](findings-judged.txt)

## Marks (written by loop.py, do not edit)

### D1 derived
status: held
value: 0   test: problems = 0
cause:

### G1 guess p=85
status: failed
value: 3.053   test: percent_of_right_answers_stopped <= 3   control 80.916
cause: chance - 4 of 131 where a test at 1% stops 1 or 2; the same test on made-up runs where nothing was chosen stops 0.9 to 1.5% (three times 1,500, looked at afterwards), so luck is the likeliest reason and not a proven one

### G2 guess p=85
status: held
value: 1.976   test: percent_of_good_answers_stopped <= 3   control 60.474
cause:

### G3 guess p=75
status: failed
value: 59.524   test: percent_of_bad_answers_stopped >= 60   control 2.381
cause: design - a hidden stretch is seen only by a fresh setting that lies in it: 24 of 29 answers were stopped when one did and 1 of 13 when none did, and five settings cannot lie in all of some fifteen gaps

### G4 guess p=75
status: held
value: 97.638   test: percent_of_findings_that_keep_their_word >= 90   control 73.228
cause:

### G5 guess p=65
status: failed
value: 6.618   test: percent_of_findings_that_are_bad <= 3   control 14.43
cause: design - the same: all 18 are answers about a truth with a hidden stretch, 0 of the other 254 findings are bad

## Looks (optional; a look has no status)

### L1 look
claim: as many fresh runs at more settings would stop more of the answers that are wrong over a stretch, and as few of the right ones
promote: yes

## Prose

Three of the five guesses failed, two of them by one question (3.05 for at most 3; 59.5 for at least 60). The marks stand.

What the step does, as measured on 704 made-up experiments: of 253 answers that were good it stopped 5, of 42 that were
wrong by more than a tenth somewhere it stopped 25 (as many runs at settings measured before stop 1), and findings that
are wrong somewhere went from 14.4% (the answers without the step) to 6.6%. Where the truth has no hidden stretch, none
of 254 findings was wrong by a tenth, and 97.6% were nowhere further off than they said.

To find the cause of G3 and G5 the 42 questions were asked again on 26 December (they came out the same, all 42), with
an eye on where the fresh settings lay (where_bumps.py).
