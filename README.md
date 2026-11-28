# research-loop

The loop lattice-lab was built with, made to start from any data.

In lattice-lab an LLM does the research and a small amount of machinery keeps it honest: a
first look that claims nothing, predictions written to a hash-chained ledger and pushed before
the run that tests them, one run on data nobody has seen, and a verdict by a rule fixed
beforehand. That loop has since been copied by hand into other projects. This package is the
loop on its own, with nothing about lattices in it, so that a project can be started from
whatever data it is handed.

It has two halves:

- **The machinery** (`src/research_loop`, the `lab` command): the ledger, registered studies,
  the order check and `verify`, taken from lattice-lab unchanged in format; and one new part,
  a **data ledger**, which takes the starting data in, seals part of it before anyone looks,
  and keeps the account of what each registered test has spent.
- **The protocol** (`CLAUDE.md` in every project, from
  `src/research_loop/templates/CLAUDE.md.tmpl`): how the LLM works. Intake and audit, a plan
  the owner agrees, the instrument checked where the answer is known, a first look, sizing,
  registration, one run, a verdict, checks, the write-up, and the next decision put to the
  owner with a recommendation and its cost.

[docs/design.md](docs/design.md) says what came from lattice-lab, what is new and why, and
what was left behind.

## Starting a project

```bash
uv tool install --editable ~/Documents/dev/research-loop     # once: gives the `lab` command

lab init ~/Documents/dev/my-question --title "What drives X?"
cd ~/Documents/dev/my-question && uv sync

lab data add trades /path/to/trades.csv \
    --note "exported from the broker, 2019 to 2025" \
    --seen "the owner has charted 2024; nobody has looked at the rest"
lab data split trades --by order --heldout 0.3 --tranches 3
```

Then open Claude Code in the project and say what you want to know. `CLAUDE.md` tells it
the rest: audit the open part, draft the plan and bring you the decisions.

## The loop, one study at a time

```bash
lab new first-question                       # studies/first-question/{look.py, study.py}
python studies/first-question/look.py        # exploratory, open data only
python studies/first-question/study.py register
git add -A && git commit -m "first-question: register the question and N predictions" && git push
python studies/first-question/study.py run   # reads the sealed tranche, once
lab verify                                   # the chain, the order, the data account
lab status
```

`run` refuses unless the registration is committed (and pushed, where there is a remote) and
the tree is clean. Reading a sealed tranche before its registered run raises `Sealed`.

## Where unseen data comes from

A registered test needs data nobody has looked at. There are three places to get it, and the
data ledger covers each:

| The data | Unseen data is | How |
| --- | --- | --- |
| A fixed set somebody hands over | a share sealed at intake, in tranches; each test spends one | `lab data split` |
| Generated (a simulator, a sampler) | fresh seeds, never handed out twice | `lab seeds claim` |
| Still arriving | whatever arrives after the registration | `lab data add`, then `split --heldout 1` |

A fixed set is the hard case, and the one lattice-lab never met: the sealed share is finite,
so how many tranches to cut it into is decided at intake, and a tranche once spent is never
unseen again.

The seal guards against accident and leaves a record. It is not a lock: the files are on the
disk. See [docs/design.md](docs/design.md#what-the-seal-is-worth).

## Developing

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e . pytest ruff
.venv/bin/python -m pytest -q
```

No dependencies beyond Python 3.12. A ledger written by lattice-lab verifies here.
