# When no law fits: is y as near the straight lines as `lab go` says? Predictions

study: lines-no-law
written: 2026-12-28
seen: the loop's own tests; curves of my own making on which the rules for lines, jumps and settings with something of their own were tuned (looptry/, look/fair/: 466 designs for the offsets); the six shown kinds of shown_kinds.py (wave, hill, cut) and shown_more.py (bump, two, cross), on which this study's script was tried (27 questions, 24 more with offsets, ten about laws: every "known" right, 12 of 12; 55% known; the plain design right in 25%; all jumps placed, 9 of 9; 5 of 5 narrow bumps right, the plain design 20%; one wave of four named an s_curve; 18 more on 28 December for another purpose, of which only the verdicts were read: 12 known, 6 none fits; this line was wrong by one in a first sealing of this file, minutes before and with nothing run in between); my brief to the author of the hidden file (14 smooth kinds, 3 with one or two jumps of 20 to 100% of y, 3 with one hill or dip 1.1 to 1.4 wide; scatter 5 to 25% of y; ranges of 30 to a few thousand whole settings; no law of the catalogue within 12%). Two details of an EARLIER hidden file (going_on_hidden.py), read in Rowan's notes: one of its sixteen families adds a charge when the setting is not divisible by eight, and its hidden changes span factors from 1.15 up. Nothing of the file used here, whose sha256 is a6cebbcbc3a991ded6410b39831b7c21e0312acc032b3c5f39571bc02978f7e7.
searched: no (a test of a program's own statements, not of a claim about the world)
runs: lines_study.py ask/tell -> lines_new.jsonl, own_new.jsonl, laws_new.jsonl, lines_old.jsonl, laws_old.jsonl

Twenty hidden kinds, ten questions each, 1,500 runs a question; the smooth kinds whose scatter is a share of y are asked
once more with something of each setting's own (8% of y, one standard deviation); five laws of the catalogue, ten questions
each. The version before (5ea3962, with the Kepler that it was used with, b529e36) is asked the same questions with the same runs.
It is asked first, while the last review of the new version is still going on, and nobody looks at its answers until the new
version, as it is then committed, has been asked as well. The salt of all five files is 2812.

An answer counts as right when y is off by more than the level it states at no more than 2% of the settings of the menu
that it speaks of (stretches that it calls open are left out, for the loop and for the plain design alike, and their size is
printed). The plain design: the same number of runs shared over ten evenly spaced settings, and straight lines between.

A kind is asked ten times and its questions are not independent of each other: twenty kinds, and not two hundred questions,
are what the counts below rest on. So the report gives every count by kind as well.

### G1 guess p=75
claim: Where `lab go` says that y is known, on curves that no law describes, it is.
type: rate
test: known_right >= 90
data: every answer "known" to the 17 smooth and jump kinds, new version
fresh: the hidden file has not been opened by me, and nothing has been run on it but its author's check of the laws
null: the plain design with as many runs, held to the 10% asked for at the same settings of the same questions
null_value: 35
new: open
if_fails: amend - the allowance for how far y may leave a line between two settings is too small; find by which kinds

### G2 guess p=65
claim: For most such curves 1,500 runs are enough for the loop to know y to 10%.
type: rate
test: known >= 50
data: all questions of the 17 smooth and jump kinds
fresh: as G1
null: the version before, which could say so only when some law of its list was near enough at every setting measured
null_value: 5
new: open
if_fails: none - the price is what it is; the report gives it

### G3 guess p=65
claim: When every setting has 8% of its own, the answer allows for it.
type: rate
test: own_told >= 70
data: the smooth kinds whose scatter is a share of y, asked with offsets
fresh: as G1
null: all twenty kinds without offsets: how often it is allowed for where there is nothing
null_value: 5
new: open
if_fails: amend - the pairs of settings are too few, or read too strictly, at these scatters

### G4 guess p=85
claim: It is told as a fact next to never where there is nothing of the kind.
type: rate
test: own_fact_where_none <= 5
data: all twenty kinds without offsets
fresh: as G1
null: the same rule where the offsets are there
null_value: 58
new: open
if_fails: fix - a false fact is the worst thing this step can say

### G5 guess p=75
claim: A rougher level is as true as the 10%: where offsets or the price keep the loop from knowing y to 10%, the level it gives instead holds.
type: rate
test: rough_right >= 85
data: the questions with offsets that end with lines and are not "known"
fresh: as G1
null: the same answers held to the 10% that was asked for: were they right to 10% as well, the rougher level would say nothing
null_value: 10
new: open
if_fails: amend - the level leaves out something

### G6 guess p=65
claim: Every jump lies in a stretch that the answer calls open, or else y is right on both sides of it.
type: rate
test: jumps_placed >= 80
data: the three jump kinds
fresh: as G1
null: as many stretches, as wide, laid anywhere in the range (2,000 draws a question), or the plain design right on both sides
null_value: 5
new: open
if_fails: amend - small jumps are taken for scatter or for a steep piece; by size of the jump

### G7 guess p=65
claim: Even with a hill or dip that is narrow for the settings, the answer holds at 98 of 100 settings in most of the questions.
type: rate
test: narrow_right >= 60
data: the three narrow kinds, every answer that says how y goes
fresh: as G1
null: the plain design held to the same level
null_value: 25
new: open
if_fails: none - the answer says that nothing narrower than its gaps would have been seen; the number goes into the documentation

### G8 guess p=85
claim: Where a law of the catalogue stands, the answer is what it was.
type: count
test: laws <= 5
data: fifty questions about five laws; "the same" is the same verdict, the same law, runs and closeness within a tenth
fresh: this salt has not been asked
new: open
if_fails: fix - find what the lines, the open stretches or the new Kepler changed in a question that has a law

### G9 guess p=75
claim: A curve that no law describes is seldom given the name of one.
type: rate
test: named <= 10
data: all questions of the 17 smooth and jump kinds, new version
fresh: as G1
null: how often a law is named where the truth is a law of the catalogue (the fifty questions of G8)
null_value: 80
new: open
if_fails: amend - the law named must be near enough at settings between those it was fitted to; see which kinds, and whether y as told was right all the same
