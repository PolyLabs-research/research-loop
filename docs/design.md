# Design: what came from lattice-lab, what is new, what was left behind

Written 2026-11-28, with the first version.

## What "the loop" is taken to be

lattice-lab holds two loops. One is code: `lattice-lab ask`, which fits Kepler's laws to
LatticeLife's settling times, picks held-out sizes and judges. The other is the way of working
that nearly all of lattice-lab's findings came from: an LLM takes a first look, writes
predictions to a ledger, pushes them, runs once on data nobody has seen, judges by a rule fixed
beforehand, writes it up, and puts the next decision to the owner. That second loop is the one
made generic here. It was already being copied by hand (protocell, cmb_analysis), each time
with the same parts rebuilt: a preregistration, a seed ledger, a decisions log.

The first loop is not here, and the reason is in the data. It works by asking for a new
measurement wherever its candidate laws disagree, which needs an experiment that can be run on
demand. A project that starts from a fixed set of data cannot do that. Where a project *can*
generate data, Kepler already fits any (x, y), and a study can call it.

## The parts

| Part | In lattice-lab | Here |
| --- | --- | --- |
| Hash-chained ledger, order check | `ledger.py` | `ledger.py`: the same format, so lattice-lab's ledgers verify here (46 ledgers, 2,552 entries, checked on 2026-11-28). numpy is no longer needed. Kinds can be set, so the data ledger is the same kind of file |
| Registered studies | `study.py`: question, predictions, execute, decide, rerun; register, run, resume | `study.py`: the same, plus `uses` (the sealed tranches the run reads) and a refusal to run from a tree with uncommitted changes |
| Provenance | commits of lattice-lab, LatticeLife, Kepler | the project's commit and dirty flag, research-loop's, and the version of every package imported when the entry was written |
| Verify | chain, order, records rerun | the same, plus: the sources are still the files that were taken in, and every tranche a study read was sealed until that study claimed it and was spent by its run alone |
| Predictions | free-form bodies; the later studies converged on "a number inside a bound: held, failed, not tested" | that form as `claims.claim` and `claims.judge`. Free-form bodies still work |
| Where unseen data comes from | fresh seeds, tracked by hand ("starts used up to 20904") | **the data ledger**, new: `data.py` |
| How the LLM works | nowhere in one place: in the plans, the study docstrings and the owner's habits | `templates/CLAUDE.md.tmpl`, written into every project |
| Plan, decisions log, status, findings table | grown by hand in `docs/` and the README | templates, written by `lab init` |

## The data ledger

This is the one new piece of machinery, and it exists because of the words "any starting
data". In lattice-lab unseen data was free: run another seed. Handed a table, there is no
other seed. Whatever is to test a prediction has to be set aside before anyone looks, and
there is only so much of it.

So intake does three things, each an entry in `data/ledger.jsonl`:

1. **`source`**: every file's size and sha256, a note on where it came from, and what was
   already known of its contents. The last matters most and is easiest to leave out. An owner
   who has charted the data for a year has, in effect, already looked at the held-out part.
2. **`split`**: a rule, made once, that puts each unit in the open part or in one of several
   sealed tranches. By row, by a key (so that one patient's rows stay together), by file, or
   by order (so that the test is later than the look). The rule is a hash of a recorded salt
   and the unit's name, or a cut in the order, so anyone can recompute it.
3. **`claim`** and **`spend`**: a registration claims a tranche; its run spends it. A tranche
   can be claimed once. After its run it is open to everyone and never counts as unseen again.

Several tranches, because a programme of work is several registered tests, and because the
owner's rule for a run that misses for a diagnosable reason is to amend and repeat once on
fresh data. With one tranche there is no repeat.

Generated data keeps lattice-lab's way: `seeds` entries hand out ranges that never overlap.

### What the seal is worth

Reading a sealed tranche through `research_loop.data` raises `Sealed`. That stops the mistake
that is otherwise nearly certain over a long project: a look that quietly loads everything.
It does not stop anything that opens the file directly, and `verify` cannot know that
happened. So the seal is a guard against accident and a record of what was meant, held up by
a rule in the protocol (data is read only through the module).

Two things would make it a lock, neither built:

- the owner keeps the sealed rows somewhere the LLM's session cannot read, and hands a
  tranche over when its registration is pushed;
- the sealed rows are encrypted at intake with a key the owner holds.

Either is a small addition to `split` and `spend`. Whether it is wanted is the owner's call
(decision 3 below).

## Left behind, on purpose

- **The law-fitting loop** (`loop.py`, `planner.py`, `analysis.py`, `question.py`) and the
  **self-check** against synthetic laws. Both are about fitting laws to a sweep. The
  principle of the self-check is kept as step 3 of the protocol: check the instrument where
  the answer is known, with pass marks written first.
- **Consultations** (`consult.py`: a question put to other models, answers kept verbatim).
  Generic already, and worth bringing over next; left out of the first version to keep it to
  what could be tested end to end here without calling an API.
- **The LLM pilots** (a fresh agent given a problem card, judged by Lean). A way of working
  for mathematics, not for data in general.
- **Pods.** Each project's heavy runs have had their own launcher. The protocol says only
  that the cost is agreed before each launch.
- **The website.**

lattice-lab itself is untouched. It could later import `research_loop.ledger` and
`research_loop.study` in place of its own copies; nothing requires it.

## Not yet tried

The machinery is tested (28 tests) and has run a generated project from `lab init` to a
verified verdict. The protocol has not yet been followed by an LLM on a real question with
real data. That first project is the real test of `CLAUDE.md.tmpl`, and it will change it.

## Decisions for you

1. **A first real project.** Which data should it be tried on first? The protocol is the
   half that matters and it is untested. I recommend something small you have already,
   where you do not know the answer, so the first project costs an afternoon.
2. **The name and where it lives.** It is `research-loop`, local only, at
   `~/Documents/dev/research-loop`, committed on `main` and not pushed. A GitHub repository
   (PolyLabs-research, private or public) is yours to make or to ask for.
3. **How strong the seal should be** (above): a guard and a record, as built, or a lock.
   I recommend leaving it as built until the first project shows whether it is ever tested.
4. **Consultations**: bring `consult.py` over now, or when a project first wants one. I
   recommend when one wants it.
