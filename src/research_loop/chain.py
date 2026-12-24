"""`lab go` from end to end: a question, and then the questions its answer raises, on one budget.

`research_loop.go` settles one question. This module asks it, writes its report, chart and table,
and goes on while something is left to spend:

- When no law fits and the misses go with a class of settings (odd and even, say), each class is
  asked on its own; when the outcome repeats exactly and neighbouring settings disagree, `lab
  relate` looks for ties between settings (`research_loop.go.follow_ups`).
- A question with `groups` is asked of each group in turn.

What one question does not spend, the next may. Every question is an entry of its own in the ledger,
which says what it follows and why, and each starts from the runs already made: those of the same
experiment, after one run of each earlier question has been made again and come out the same.

Asked again, the chain finds each question where it stands: answered ones are not asked twice, and
one that was stopped is carried on.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path

from research_loop import go as going
from research_loop import relations
from research_loop.experiment import RowsExperimenter, experimenter_for
from research_loop.ledger import Ledger, clean
from research_loop.question import Question, xkey
from research_loop.report import render
from research_loop.report_go import chart_of, render_go, table_of


@dataclass
class Asked:
    """One question of the chain: where its entry is, how it came out, and its files."""

    question: Question
    seq: int
    hash: str
    verdict: str
    note: str
    runs: int
    seconds: float
    body: dict
    files: dict[str, Path] = field(default_factory=dict)
    outcome: going.Outcome | None = None  # for a question asked by `go`

    def summary(self) -> dict:
        out = {
            "question": self.question.id, "verdict": self.verdict, "law": self.body.get("law"),
            "note": self.note, "known_to": self.body.get("width"),
            "standing": self.body.get("standing"), "next": self.body.get("next"),
            "runs": self.runs, **{k: str(v) for k, v in self.files.items()},
        }  # fmt: skip
        if self.outcome is None:
            out["relations"] = [r["formula"] for r in self.body.get("relations") or []]
        return clean({k: v for k, v in out.items() if v is not None})


class Chain:
    """See the module docstring. `lab`: the directory of the ledger, the records and the reports."""

    def __init__(
        self, lab: Path, *, workers: int = 1, log: Callable[[str], None] | None = None,
        provenance: dict | None = None, tolerance: float | None = None, fresh: bool = False,
    ) -> None:  # fmt: skip
        self.lab, self.ledger = lab, Ledger(lab / "ledger.jsonl")
        self.workers, self.log = workers, log or (lambda message: None)
        self.provenance, self.tolerance, self.fresh = provenance, tolerance, fresh

    # -- one budget over several questions

    def run(self, question: Question, limits: going.Limits, again: bool = False) -> list[Asked]:
        """The question, or each of its groups, and what their answers raise."""
        parts = [question.for_group(g) for g in question.groups] or [question]
        done: list[Asked] = []
        for i, part in enumerate(parts):
            share = self._share(limits, done, len(parts) - i)
            first = self.ask(replace(part, id=f"{part.id}.go"), share, again=again)
            done.append(first)
            if first.verdict == going.AWAITING:
                return done
            raised = going.follow_ups(first.question, first.outcome, share.runs - first.runs)
            for j, follow in enumerate(raised):
                left = self._share(share, done[done.index(first) :], len(raised) - j)
                if left.runs < 1 or left.minutes <= 0:
                    break
                self.log(f"asking next, because {follow.why}: {follow.question.id}")
                told = {"question": first.hash, "why": follow.why}
                kind = self.relate if follow.kind == "relate" else self.ask
                done.append(kind(follow.question, left, follows=told, targets=follow.targets))
            if raised:  # its report says what was asked next
                self._write(first)
        return done

    @staticmethod
    def _share(limits: going.Limits, done: list[Asked], among: int) -> going.Limits:
        """An equal share of what is left for each question still to come."""
        runs = limits.runs - sum(a.runs for a in done)
        minutes = limits.minutes - sum(a.seconds for a in done) / 60
        return going.Limits(
            runs if math.isinf(runs) else max(0, runs) // among,
            minutes if math.isinf(minutes) else max(0.0, minutes) / among,
        )

    # -- finding a question where it stands

    def _entry(self, question: Question, follows: dict | None) -> dict | None:
        """The last entry of this question (of this follow-up, when it is one)."""
        mine = [
            q for q in self.ledger.questions()
            if q["body"].get("id") == question.id
            and (q["body"].get("follows") or {}).get("question") == (follows or {}).get("question")
        ]  # fmt: skip
        return mine[-1] if mine else None

    def _final(self, entry: dict) -> dict | None:
        return next(
            (v for v in self.ledger.of("verdict")
             if v["body"].get("question") == entry["hash"] and v["body"].get("final")), None
        )  # fmt: skip

    def _resume(self, question: Question, limits, follows, again: bool) -> dict | None:
        entry = self._entry(question, follows)
        if entry is None or again:
            return None
        done, given = self._final(entry), entry["body"]["going"]
        same = entry["body"].get("spec") == clean(question.to_dict())
        if done is None:
            if not same:
                raise ValueError(
                    f"{question.id} has changed since it was asked and is not finished: ask with "
                    "--again to leave it and go on from the runs it made"
                )
            self.log(f"carrying on with {question.id} (entry {entry['seq']})")
            return entry
        wanted = clean({
            "runs": limits.runs, "minutes": limits.minutes,
            "tolerance": self.tolerance or question.tolerance or going.TOLERANCE,
        })  # fmt: skip
        if same and (follows or all(given[k] == v for k, v in wanted.items())):
            self.log(
                f"{question.id} was answered with this much to spend (entry {done['seq']}); "
                "--again, or another limit, goes on from there"
            )
            return entry
        return None

    def _experimenter(self, question: Question, records: str):
        out = experimenter_for(
            question, self.lab / records, self.workers, progress=self.log,
            results=self.lab / "results" / f"{question.id}.csv",
        )  # fmt: skip
        out.forgiving = True
        return out

    # -- asking

    def ask(
        self, question: Question, limits: going.Limits, *, follows: dict | None = None,
        targets: tuple = (), again: bool = False,
    ) -> Asked:  # fmt: skip
        resume = self._resume(question, limits, follows, again)
        seq = resume["seq"] if resume else len(self.ledger)
        records = f"records/{question.id}-{seq}.jsonl"
        experimenter = self._experimenter(question, records)
        takes = []
        if resume is None and not self.fresh:
            takes, dropped = self.still_the_same(question, experimenter)
            if takes:
                self.log(f"taking over the runs of {len(takes)} earlier measurement(s)")
            for why in dropped:
                self.log(f"not taking over {why}")
        out = going.go(
            question, experimenter, self.ledger, runs=limits.runs, minutes=limits.minutes,
            tolerance=self.tolerance, takes_over=takes, directory=self.lab, follows=follows,
            records_file=records, log=self.log, resume=resume, provenance=self.provenance,
        )  # fmt: skip
        asked = Asked(
            question, seq, out.question_hash, out.verdict, out.note, out.runs,
            float(out.body.get("seconds") or 0.0), out.body, outcome=out,
        )  # fmt: skip
        self._write(asked)
        return asked

    def relate(
        self, question: Question, limits: going.Limits, *, follows: dict | None = None,
        targets: tuple = (), again: bool = False,
    ) -> Asked:  # fmt: skip
        """`lab relate` as a follow-up: the targets it predicts are measured last."""
        entry = None if again else self._entry(question, follows)
        if entry is not None:  # with the limits it was first given
            question = Question.from_dict(entry["body"]["spec"])
        seq = entry["seq"] if entry else len(self.ledger)
        records = f"records/{question.id}-{seq}.jsonl"
        out = relations.ask_relations(
            question, self._experimenter(question, records), self.ledger, targets=targets,
            check=True, records_file=records, log=self.log, resume=entry, follows=follows,
            provenance=self.provenance,
        )  # fmt: skip
        body = {}
        if out.verdict_hash:
            body = self.ledger.get(out.verdict_hash)["body"]
        asked = Asked(question, seq, out.question_hash, out.verdict, out.note, out.runs, 0.0, body)
        self._write(asked)
        return asked

    def still_the_same(self, question: Question, experimenter) -> tuple[list[str], list[str]]:
        """The observations of earlier questions whose experiment still gives the same numbers:
        (their hashes, what was left out and why). One run of each question, at its smallest
        setting, is made again; for a table or a person's file, every row is compared."""
        found = going.earlier_observations(self.ledger, question)
        told: dict[str, str | None] = {}
        for entry in found:
            asked = entry["body"]["question"]
            if asked in told:
                continue
            whose = f"the runs of {self.ledger.get(asked)['body']['id']}"
            taken = going.runs_in(self.ledger, entry, self.lab)
            if not taken:
                told[asked] = f"{whose}: their records are not here"
            elif isinstance(experimenter, RowsExperimenter):
                rows = experimenter._numbered()
                same = all(
                    (row := rows.get((xkey(x), seed))) is not None and row["y"] == r["y"]
                    for x, seed, r in taken
                )
                told[asked] = None if same else f"{whose}: the file has changed"
            elif not question.reproducible:
                told[asked] = (
                    f"{whose}: with reproducible = false nothing can show that they came from this "
                    "same experiment"
                )
            else:
                x, seed, r = min(taken, key=lambda t: (t[0], t[1]))
                again = clean(experimenter.rerun({"x": x, "seed": seed, **_note(r)})["y"])
                told[asked] = None if again == r["y"] else (
                    f"{whose}: made again, the one at {x:g} with seed {seed} gives {again} and not "
                    f"{r['y']}"
                )  # fmt: skip
        kept = [e["hash"] for e in found if told[e["body"]["question"]] is None]
        return kept, [why for why in told.values() if why]

    # -- the files

    def _write(self, asked: Asked) -> None:
        name = f"{asked.question.id}-{asked.seq}"
        reports, tables = self.lab / "reports", self.lab / "tables"
        reports.mkdir(parents=True, exist_ok=True)
        asked.files = {"report": reports / f"{name}.md"}
        if asked.outcome is None:
            asked.files["report"].write_text(render(self.ledger, asked.hash))
            return
        drawn = chart_of(self.ledger, asked.hash)
        if drawn:
            asked.files["chart"] = reports / f"{name}.svg"
            asked.files["chart"].write_text(drawn)
        tables.mkdir(parents=True, exist_ok=True)
        asked.files["table"] = tables / f"{name}.csv"
        asked.files["table"].write_text(table_of(self.ledger, asked.hash))
        asked.files["report"].write_text(
            render_go(self.ledger, asked.hash, f"{name}.svg" if drawn else None)
        )


def _note(record: dict) -> dict:
    """A run that failed because the experiment raised is made again the same way."""
    return {"note": "raised "} if record["y"] is None else {}
