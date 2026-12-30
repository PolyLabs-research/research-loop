# The last step of `lab go`: predictions

study: findings-check
written: 2026-12-25
seen: a look at an earlier version of the step on salts 121 and 122 (188 questions: 0 of 25 right answers and 0 of 42 good ones stopped, 8 of 9 bad ones; no controls), and ten questions of salt 120 on this version to see that the script runs
searched: no: these are measures of this program and of nothing else
runs: scripts/findings_check.py --salts 123,124,125,126,127,128 --per-salt 2, then --salts 129,130 --per-salt 10 with the five truths that have a feature; scripts/findings_check.py --judge on both

704 questions whose truths the loop is not told (what is counted: scripts/findings_check.py). The code was frozen before
the first of them.

### D1 derived
claim: the ledger of every question passes the checks of `lab verify`
type: exact
test: problems = 0
data: all 704 ledgers
checked_on_seen: no problem in the ten questions of salt 120
new: implicit (the tests of the package say so)
if_fails: fix - a fault in the step or in the checks

### G1 guess p=85
claim: an answer that names the truth is seldom stopped by its fresh runs: its own test says once in a hundred
type: rate
test: percent_of_right_answers_stopped <= 3
data: first answers that name the truth
fresh: no question of these salts was asked before
null: the same trials of the same answers, of an experiment that gives a tenth more in the fresh runs: a test that stops nothing would pass as well
null_value: 60
new: implicit (the level of the test)
if_fails: amend - the test of the fresh runs is not at its level, and the text must say which it is

### G2 guess p=85
claim: nor is an answer whose y is within 10% of the truth everywhere, whether or not it names a law
type: rate
test: percent_of_good_answers_stopped <= 3
data: first answers within 10% of the truth at every whole number of the range
fresh: no question of these salts was asked before
null: the same trials of the same answers, of an experiment that gives a tenth more in the fresh runs
null_value: 45
new: open
if_fails: amend - the rule for y that is known to so much stops too many

### G3 guess p=75
claim: most answers that are wrong by more than 10% somewhere are stopped
type: rate
test: percent_of_bad_answers_stopped >= 60
data: first answers more than 10% from the truth at some whole number of the range
fresh: no question of these salts was asked before
null: as many fresh runs, judged the same way, at settings that had been measured before: keeps the runs and the rule, and takes away that the settings are new
null_value: 10
new: open
if_fails: drop - that the step is worth its runs

### G4 guess p=75
claim: where the truth has no feature, y is nowhere further from it than the finding says that it is known to
type: rate
test: percent_of_findings_that_keep_their_word >= 90
data: findings about the 16 truths without a feature
fresh: no question of these salts was asked before
null: the same findings, had they said half as much ("known to 3%" for 6%): a claim so wide that anything keeps it would pass as well
null_value: 75
new: open
if_fails: amend - what a finding says that y is known to

### G5 guess p=65
claim: few findings are wrong by more than 10% somewhere
type: rate
test: percent_of_findings_that_are_bad <= 3
data: all findings; 320 of the 704 questions have a hidden feature
fresh: no question of these salts was asked before
null: the answers before the step
null_value: 5
new: open
if_fails: amend - how sure a reader may be of a finding
