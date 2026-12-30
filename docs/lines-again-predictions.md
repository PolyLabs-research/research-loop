# The lines study asked again on new questions, counted the strict way from the start. Predictions

study: lines-again
written: 2026-12-28
seen: the 320 answers of the sealed study lines-no-law (docs/lines-predictions.md), counted anew after an independent check: a miss as the answer means it (a factor either way where the loop works with log y), at every whole setting, and beside even settings that get all 1,500 runs. That way of counting was chosen after those answers were seen, so it is not a test of itself. From that count: 156 of 200 "known to 10%", 152 of them so at every setting; y as told within 10% at every setting in 172 of 200 questions, 40 even settings with all the runs 146 (the best of nine numbers of settings); on the 140 smooth curves 115 against 121; 3 of 320 answers say something false of the experiment; of 100 rougher levels that allow for something of each setting's own 79 hold at every setting; the report's band holds at all it names in 181 of 194; the two settings around a jump lie 0.8% of the range apart, those of as many even settings 2.7%; 63.6% of the runs allowed were made. Reviewers asked some 200 more questions on salts of their own (990001 and 4242); I know of the first 64 that 56 of 57 levels held by the kinder count.
searched: no; these are counts of this program on these questions, and nothing in them is claimed as new to the world
runs: again_ask.py smooth.jsonl own.jsonl; again_tell.py smooth.jsonl own.jsonl

The same program (`lab go` as it was asked the first time) and the same twenty kinds of curve, on a salt that nobody has
used (2813): ten questions of each kind, and ten more of the twelve kinds that can have something of each setting's own
(8%). At most 1,500 runs a question. What `lab go` says is judged as in docs/lines-results.md: at every whole setting that
the answer speaks of, by the factor between y as told and the truth.

If A1 fails, the headline of docs/lines-results.md goes; if A2 fails, so does its comparison.

### A1 guess p=85
claim: When it says that it knows y to 10%, it does so at every setting it speaks of, nearly always.
type: rate
test: known_at_every >= 94 %
data: percentage of the answers "known" to the 200 questions without anything of a setting's own in which y is nowhere off by more than 10%
fresh: salt 2813 has not been used by anybody
null: the same answers' questions by 40 even settings with as many runs as the loop took
null_value: 76
new: open
if_fails: drop - the page then says how often it is wrong first, and not that it knows

### A2 guess p=85
claim: Over all the curves it knows y to 10% in more questions than the best even design does with every run that was allowed.
type: count
test: over_even >= 10
data: of the 200 questions, those in which y as told is within 10% at every setting, less those in which 40 even settings with all 1,500 runs are
fresh: as A1
null: the same for 30 even settings less 40
null_value: -9
new: open
if_fails: drop - a plain design does as well, and the page has to say so

### A3 guess p=75
claim: On smooth curves it does not: there the gain is in the runs not made and in knowing.
type: count
test: over_even_smooth <= 5
data: as A2, of the 140 questions about smooth curves
fresh: as A1
null: the same of the 60 questions with a jump or something narrow
null_value: 32
new: open
if_fails: amend - look at which smooth curves it gains, and say so

### A4 guess p=85
claim: It seldom says something false about the experiment itself (that the misses go with odd and even, that y changes with time, that something changed between rounds).
type: count
test: false_words <= 8
data: of all 320 answers, those whose answer says so as a finding; here nothing of the kind is so
fresh: as A1
null: answers with the caveat that says the same with "that may be chance" beside it
null_value: 10
new: open
if_fails: fix - the tests behind those words are too eager at that many looks

### A5 guess p=75
claim: Where each setting has something of its own, the rougher level that it gives holds at every setting in most answers, not in all.
type: rate
test: own_every >= 70 %
data: percentage of the answers that give a rougher level than 10%, in the part with 8% of its own, in which y is nowhere off by more than that level
fresh: as A1
null: the same with 10% for the level
null_value: 2
new: open
if_fails: amend - the page says "at all but a few settings" and no more

### A6 guess p=85
claim: The report's band, which claims every setting at once with 95% confidence, comes close to that.
type: rate
test: band_holds >= 90 %
data: percentage of the answers that tell y in the 200 questions without anything of a setting's own whose band holds y at every setting that the report names
fresh: as A1
null: the same with the band three quarters as wide
null_value: 48
new: open
if_fails: amend - the report's words about the band have to say how often it held

### A7 guess p=85
claim: It closes in on a jump.
type: rate
test: around <= 1.4 %
data: how far apart the two measured settings around a jump lie, in percent of the range, middle case of the answers "known"
fresh: as A1
null: as many even settings
null_value: 2.7
new: open
if_fails: amend - the gain at jumps is told by the answers alone

### A8 guess p=85
claim: It leaves about a third of the runs unspent.
type: count
test: runs_share <= 72
data: runs made in the 200 questions, in percent of those allowed
fresh: as A1
null: an even design, which makes them all
null_value: 100
new: known
if_fails: none - the price is told
