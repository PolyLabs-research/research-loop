"""`lab go` from end to end: a question, and then the questions its answer raises, on one budget.

`research_loop.go` settles one question. This module asks it, writes its report, chart and table,
and goes on while something is left to spend:

- When no law fits, what the misses suggest is asked next (`research_loop.misses.follow_ups`): each
  class of settings on its own when they go with odd and even, say; the part of the range where a
  law does fit; or, for an outcome that repeats exactly, which setting tells about which other.
- A question with `groups` is asked of each group in turn.

What one question does not spend, the next may. Every question is an entry of its own in the ledger,
which says what it follows and why.

**Runs already made** are used again when they came from the same experiment. While its files are
the same (`research_loop.provenance.experiment_sha256`) that needs no showing. When they are not, or
cannot be told, one run is made again at every setting, and the old runs are used only if all of
those come out as they did; they are counted and recorded with the question. The rows of a table or
a person's file are compared one by one.

**Asked again**, the chain finds each question where it stands. One that was answered is not asked
twice, unless it may spend another amount, or its experiment has changed. One that was stopped is
carried on, with the limits given now; an experiment that has changed meanwhile has to give the
same numbers first.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from research_loop import go as going
from research_loop import relations
from research_loop.answer import settings as in_words
from research_loop.experiment import RowsExperimenter, experimenter_for
from research_loop.ledger import Ledger, LedgerError, clean, fcntl, record_lines
from research_loop.misses import follow_ups
from research_loop.provenance import experiment_sha256
from research_loop.question import Question, xkey
from research_loop.report import render
from research_loop.report_go import chart_of, render_go, table_of
from research_loop.taken import earlier_observations, runs_in

DEPTH = 3  # how long a chain of questions may get, each raised by the one before
MOST_AGAIN = 0.25  # of the runs allowed, to see that an experiment is still the same
EXACTLY = 1e-6  # ties looked for in an outcome that repeats exactly are exact as well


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
    law: str | None = None
    limits: going.Limits = going.Limits()

    def summary(self) -> dict:
        """What the command prints of it, as JSON."""
        body = self.body
        laws = body.get("laws") or ([body["constants"]] if body.get("constants") else [])
        out = {
            "question": self.question.id, "group": self.question.group, "verdict": self.verdict,
            "law": self.law, "note": self.note, "caveats": body.get("caveats"),
            "constants": body.get("constants"), "known_to": body.get("width"),
            "by_the_runs_alone": body.get("by_the_runs_alone"),
            "from": body.get("from"), "to": body.get("to"),
            "standing": [{k: law[k] for k in ("law", "formula", "params")} for law in laws] or None,
            "misses": (body.get("misses") or {}).get("kind"),
            "relations": [r["formula"] for r in body.get("relations") or []] or None,
            "next": body.get("next") or None, "runs": self.runs,
            "seconds": self.seconds or None, **{k: str(v) for k, v in self.files.items()},
        }  # fmt: skip
        return clean({k: v for k, v in out.items() if v is not None})


class Chain:
    """See the module docstring. `lab`: the directory of the ledger, the records and the reports.
    `again`: leave what was asked before and ask anew (still using its runs); `fresh`: anew and
    from the first run."""

    def __init__(
        self, lab: Path, *, workers: int = 1, log: Callable[[str], None] | None = None,
        provenance: dict | None = None, tolerance: float | None = None, fresh: bool = False,
        again: bool = False,
    ) -> None:  # fmt: skip
        self.lab, self.ledger = lab, Ledger(lab / "ledger.jsonl")
        self.workers, self.log = workers, log or (lambda message: None)
        self.provenance, self.tolerance = provenance or {}, tolerance
        self.fresh, self.again = fresh, again or fresh
        mended = self.ledger.mend()
        if mended:
            self.log(mended)

    # ---- one budget over several questions -------------------------------------------------------

    def run(self, question: Question, limits: going.Limits) -> list[Asked]:
        """The question, or each of its groups, and what their answers raise."""
        parts = [question.for_group(g) for g in question.groups] or [question]
        self._can_begin(question, limits, len(parts))
        done: list[Asked] = []
        for i, part in enumerate(parts):
            if question.groups:
                part = replace(part, title=f"{question.heading()} ({part.group})")
                self.log(f"{part.group}:")
            share = self._share(limits, done, len(parts) - i)
            first = self.ask(replace(part, id=f"{part.id}.go"), share, results=part.id)
            done.append(first)
            if first.verdict != going.AWAITING:
                done += self._what_it_raises(first, share, part.id)
        return done

    def _what_it_raises(
        self, first: Asked, share: going.Limits, results: str, depth: int = 1
    ) -> list[Asked]:  # fmt: skip
        """The questions an answer raises, and those that their answers raise. Whatever goes wrong
        with them, the answer stands."""
        raised = follow_ups(first.question, first.body, share.runs - first.runs)
        out: list[Asked] = []
        for j, follow in enumerate(raised):
            left = self._share(share, [first, *out], len(raised) - j)
            if left.runs < 1 or left.minutes <= 0:
                break
            self.log(f"asking next, because {follow.why}: {follow.question.id}")
            told = {"question": first.hash, "why": follow.why}
            try:
                if follow.kind == "relate":
                    out.append(self.relate(follow.question, left, first, told))
                else:
                    asked = self.ask(follow.question, left, results=results, follows=told)
                    out.append(asked)
                    if asked.verdict != going.AWAITING and depth < DEPTH:
                        out += self._what_it_raises(asked, left, results, depth + 1)
            except (ValueError, OSError, LedgerError) as exc:
                self.log(f"{follow.question.id} could not be asked: {exc}")
        if out:  # its report says what was asked next
            self._write(first)
        return out

    @staticmethod
    def _can_begin(question: Question, limits: going.Limits, parts: int) -> None:
        if parts < 2 or question.kind == "table" or math.isinf(limits.runs):
            return
        each = len(question.fit_at) * (question.repeats if question.kind == "manual" else 2)
        if limits.runs < each * parts:
            raise ValueError(
                f"{parts} groups take at least {each * parts:,} runs to begin ({each} each), and "
                f"{limits.runs:,.0f} may be spent"
            )

    @staticmethod
    def _share(limits: going.Limits, done: list[Asked], among: int) -> going.Limits:
        """An equal share of what is left for each question still to come. One that waits for
        measurements may still spend all it was given."""
        waits = [a for a in done if a.verdict == going.AWAITING]
        others = [a for a in done if a.verdict != going.AWAITING]
        runs = limits.runs - sum(a.runs for a in others) - sum(a.limits.runs for a in waits)
        minutes = limits.minutes - sum(a.seconds for a in others) / 60 - sum(
            a.limits.minutes for a in waits if math.isfinite(limits.minutes))  # fmt: skip
        return going.Limits(
            runs if math.isinf(limits.runs) else max(0, runs) // among,
            minutes if math.isinf(limits.minutes) else max(0.0, minutes) / among,
        )

    # ---- where a question stands -----------------------------------------------------------------

    def _earlier(self, question: Question, follows: dict | None, kind: str) -> dict | None:
        """The last entry of this question (of this follow-up, when it is one)."""
        mine = [
            q for q in self.ledger.questions()
            if q["body"].get("id") == question.id and q["body"].get(kind) is not None
            and (q["body"].get("follows") or {}).get("question") == (follows or {}).get("question")
        ]  # fmt: skip
        return mine[-1] if mine else None

    def _final(self, entry: dict) -> dict | None:
        return next(
            (v for v in self.ledger.of("verdict")
             if v["body"].get("question") == entry["hash"] and v["body"].get("final")), None
        )  # fmt: skip

    def _where_it_stands(
        self, entry: dict | None, question: Question, limits: going.Limits, files: str | None,
        experimenter, follows: dict | None,
    ) -> dict | None:  # fmt: skip
        """The entry to carry on from, or whose answer stands; None when the question is to be
        asked anew."""
        if entry is None:
            return None
        done = self._final(entry)
        if self.again and not follows:
            if done is None:
                self._close(entry, experimenter)
            return None
        same = _as_asked(entry["body"]["spec"]) == _as_asked(clean(question.to_dict()))
        given = self._given(entry)
        wanted = clean({
            "runs": limits.runs, "minutes": limits.minutes,
            "tolerance": self.tolerance or question.tolerance or going.TOLERANCE,
        })  # fmt: skip
        if follows:  # what a follow-up may spend follows from its parent
            wanted = {k: given[k] for k in wanted}
        alike = not given["files"] or not files or given["files"] == files
        if done is not None:
            if done["body"].get("nothing_measured"):
                self.log(f"every run of {question.id} failed when it was asked (entry "
                         f"{entry['seq']}): trying again")  # fmt: skip
            elif not alike:
                self.log(f"the experiment's files have changed since {question.id} was answered "
                         f"(entry {done['seq']}): asking anew")  # fmt: skip
            elif same and all(given[k] == v for k, v in wanted.items()):
                self.log(
                    f"{question.id} was answered with this much to spend (entry {done['seq']}); "
                    "--again, or another limit, goes on from there"
                )
                return entry
            return None
        if not same:
            raise ValueError(
                f"{question.id} has changed since it was asked and is not finished: ask with "
                "--again to leave it and go on from the runs it made"
            )
        self.log(f"carrying on with {question.id} (entry {entry['seq']})")
        body = {}
        if not alike:
            told = self._made_again(experimenter, entry, limits)
            if told["differ"]:
                raise ValueError(
                    f"the experiment has changed since {question.id} was asked, and "
                    f"{_differs(told)}: ask with --again to begin from what it gives now"
                )
            self.log(f"the experiment's files have changed; {told['runs']} runs made again came "
                     "out the same")  # fmt: skip
            body = {"made_again": told, "files": files}
        moved = self._moved(experimenter, entry)
        if moved:
            raise ValueError(f"{moved}: put it back, or ask with --again")
        if body or any(given[k] != v for k, v in wanted.items()):
            if any(given[k] != v for k, v in wanted.items()):
                self.log("it may now spend " + going.answer.budget(limits))
            self.ledger.append("run_resumed", {
                "question": entry["hash"], "going": {**wanted, **body},
            })  # fmt: skip
        return entry

    def _given(self, entry: dict) -> dict:
        """What a question may spend and which files made its runs, as last written down."""
        files = (entry["body"].get("provenance") or {}).get("experiment_sha256")
        out = {**entry["body"]["going"], "files": files}
        for e in self.ledger.of("run_resumed"):
            if e["body"].get("question") == entry["hash"] and e["body"].get("going"):
                out |= {k: v for k, v in e["body"]["going"].items() if k != "made_again"}
        return out

    def _runs_of(self, entry: dict) -> list[tuple[float, int, float | None]]:
        """Every run in a question's observations entries."""
        return [
            t for e in self.ledger.of("observations")
            if e["body"].get("question") == entry["hash"] and e["body"].get("role") != "again"
            for t in runs_in(self.ledger, e, self.lab)
        ]  # fmt: skip

    def _moved(self, experimenter, entry: dict) -> str | None:
        """What is wrong with the rows of a file that a question has already read."""
        if not isinstance(experimenter, RowsExperimenter):
            return None
        moved = experimenter.moved(self._runs_of(entry))
        return None if not moved else (
            f"{experimenter.file()} has changed where it was read before ({moved[0]}"
            + (f", and {len(moved) - 1} more)" if len(moved) > 1 else ")"))  # fmt: skip

    def _made_again(self, experimenter, entry: dict, limits: going.Limits) -> dict:
        """One run made again at every setting a question measured (at the ends and evenly between,
        when that would take more than a quarter of what may be spent)."""
        first: dict[float, tuple[float, int, float]] = {}
        for x, seed, y in self._runs_of(entry):
            if y is not None:
                first.setdefault(x, (x, seed, y))
        pairs = [first[x] for x in sorted(first)]
        most = max(3, int(MOST_AGAIN * limits.runs)) if math.isfinite(limits.runs) else len(pairs)
        if len(pairs) > most:
            pairs = [pairs[i] for i in sorted({round(v) for v in np.linspace(
                0, len(pairs) - 1, most)})]  # fmt: skip
        made = experimenter.again([(x, seed) for x, seed, _ in pairs])
        rows = [[x, seed, y, now] for (x, seed, y), (_, _, now, _) in zip(pairs, made, strict=True)]
        return {
            "of": entry["hash"], "runs": len(rows), "seconds": math.fsum(m[3] for m in made),
            "rows": rows, "differ": sum(y != now for _, _, y, now in rows),
        }  # fmt: skip

    def _close(self, entry: dict, experimenter) -> None:
        """Before a stopped question is left: an observations entry for the runs of its last
        measurement, which was not finished, so that they are not lost."""
        opened = [
            e for e in self.ledger.of("run_started") if e["body"].get("question") == entry["hash"]
        ]
        if not opened or isinstance(experimenter, RowsExperimenter):
            return
        run = opened[-1]
        if any(e["body"].get("run") == run["hash"] for e in self.ledger.of("observations")):
            return
        body = run["body"]
        found = [(at, digest, json.loads(line)) for at, digest, line in record_lines(
            self.lab / body["records_file"]) if at >= body["records_offset"]]  # fmt: skip
        if found:
            self.log(f"keeping the {len(found)} runs of the measurement that was stopped")
            self.ledger.append("observations", {
                "question": entry["hash"], "round": body["round"], "role": "stopped",
                "run": run["hash"], "rows": [], "runs": len(found), "notes": [], "seconds": {},
                "taken": [[float(r["x"]), r["seed"], r["y"]] for _, _, r in found],
                "records": [{"offset": at, "sha256": digest, "x": r["x"], "seed": r["seed"]}
                            for at, digest, r in found],
            })  # fmt: skip

    # ---- runs made before ------------------------------------------------------------------------

    def _take_over(
        self, question: Question, experimenter, files: str | None, limits: going.Limits,
        parent: str | None,
    ) -> tuple[list[str], dict | None]:  # fmt: skip
        """The observations of earlier questions that this one may use, and the runs made again to
        see that it may (module docstring)."""
        found = earlier_observations(self.ledger, question, files)
        if self.fresh:  # a follow-up goes on from the runs that raised it, all the same
            found = [e for e in found if e["body"]["question"] == parent]
        by_question: dict[str, list[dict]] = {}
        for e in found:
            by_question.setdefault(e["body"]["question"], []).append(e)
        kept, again = [], []
        for asked, entries in by_question.items():
            entry = self.ledger.get(asked)
            whose, made = f"the runs of {entry['body']['id']}", self._given_files(entry)
            why = None
            try:
                runs = self._runs_of(entry)
            except (LedgerError, OSError) as exc:
                self.log(f"not taking over {whose}: {exc}")
                continue
            if not runs:
                continue
            if isinstance(experimenter, RowsExperimenter):
                why = self._moved(experimenter, entry)
            elif not (files and made == files):
                if not question.reproducible:
                    why = ("the experiment's files are not the ones that made them, and with "
                           "reproducible = false nothing can show that it is the same")  # fmt: skip
                else:
                    told = self._made_again(experimenter, entry, limits)
                    again.append(told)
                    if told["differ"]:
                        why = _differs(told)
            if why:
                self.log(f"not taking over {whose}: {why}")
            else:
                kept += [e["hash"] for e in entries]
        if kept:
            self.log(f"taking over the runs of {len(kept)} earlier measurement(s)")
        if not again:
            return kept, None
        return kept, {
            "of": [t["of"] for t in again], "runs": sum(t["runs"] for t in again),
            "seconds": math.fsum(t["seconds"] for t in again),
            "rows": [r for t in again for r in t["rows"]],
            "differ": sum(t["differ"] for t in again),
        }  # fmt: skip

    def _given_files(self, entry: dict) -> str | None:
        """The hash of the files that made a question's runs."""
        if entry["body"].get("going"):
            return self._given(entry)["files"]
        return (entry["body"].get("provenance") or {}).get("experiment_sha256")

    def _seeds_after(self, question: Question, files: str | None) -> int:
        """The highest seed that any run of this experiment has had."""
        out = 0
        for e in earlier_observations(self.ledger, question, files):
            refs = e["body"].get("records") or []
            out = max([out, *(int(r["seed"]) for r in refs)])
        return out

    # ---- asking ----------------------------------------------------------------------------------

    def _experimenter(self, question: Question, records: str, results: str):
        out = experimenter_for(
            question, self.lab / records, self.workers, progress=self.log,
            results=self.lab / "results" / f"{results}.csv",
        )  # fmt: skip
        out.forgiving = True
        return out

    def ask(
        self, question: Question, limits: going.Limits, *, results: str,
        follows: dict | None = None,
    ) -> Asked:  # fmt: skip
        """One question, from wherever it stands. `results`: the name of a person's results file,
        the same for every question about the experiment."""
        wrong = going.problems(question)
        if wrong:
            raise ValueError("; ".join(wrong))
        files = experiment_sha256(question.experiment)
        entry = self._earlier(question, follows, "going")
        records = entry["body"]["records_file"] if entry else "records/none.jsonl"
        experimenter = self._experimenter(question, records, results)
        if isinstance(experimenter, RowsExperimenter):
            slips = experimenter.unreadable()
            if slips:
                raise ValueError(
                    f"{experimenter.file()}: {slips[0]}"
                    + (f" (and {len(slips) - 1} more)" if len(slips) > 1 else "")
                    + ". Mend it, or leave it empty for a run that failed"
                )
        entry = self._where_it_stands(entry, question, limits, files, experimenter, follows)
        more: dict = {}
        if entry is None:
            seq = len(self.ledger)
            records = f"records/{question.id}-{seq}.jsonl"
            experimenter = self._experimenter(question, records, results)
            takes, again = self._take_over(
                question, experimenter, files, limits, (follows or {}).get("question")
            )
            more = {
                "takes_over": takes, "made_again": again, "expect": len(self.ledger),
                "seeds_after": 0 if isinstance(experimenter, RowsExperimenter)
                else self._seeds_after(question, files),
            }  # fmt: skip
        else:
            seq = entry["seq"]
            question = Question.from_dict(entry["body"]["spec"])
            experimenter = self._experimenter(question, records, results)
        with self._alone(records):
            out = going.go(
                question, experimenter, self.ledger, runs=limits.runs, minutes=limits.minutes,
                tolerance=self.tolerance, directory=self.lab, follows=follows,
                records_file=records, log=self.log, resume=entry,
                provenance={**self.provenance, "experiment_sha256": files},
                fingerprint=lambda: experiment_sha256(question.experiment), **more,
            )  # fmt: skip
        asked = Asked(
            question, seq, out.question_hash, out.verdict, out.note, out.runs,
            float(out.body.get("seconds") or 0.0), out.body, law=out.law, limits=limits,
        )  # fmt: skip
        self._write(asked)
        return asked

    def relate(
        self, question: Question, limits: going.Limits, parent: Asked, follows: dict
    ) -> Asked:  # fmt: skip
        """`lab relate` as a follow-up. It repeats exactly, so what the parent measured is known,
        and no setting is measured twice."""
        entry = self._earlier(question, follows, "relations")
        known = {}
        if entry is None:
            known = {
                x: y for x, _, y in self._runs_of(self.ledger.get(parent.hash)) if y is not None
            }  # fmt: skip
            for digest in self.ledger.get(parent.hash)["body"]["going"]["takes_over"]:
                for x, _, y in runs_in(self.ledger, self.ledger.get(digest), self.lab):
                    if y is not None:
                        known.setdefault(x, y)
            most = limits.runs
            if math.isfinite(limits.minutes) and parent.seconds and parent.runs:
                most = min(most, int(limits.minutes * 60 / (parent.seconds / parent.runs)))
            question = replace(question, max_runs=float(max(most, 1)))
            seq, records = len(self.ledger), f"records/{question.id}-{len(self.ledger)}.jsonl"
        else:
            question = Question.from_dict(entry["body"]["spec"])
            seq, records = entry["seq"], entry["body"]["records_file"]
        with self._alone(records):
            out = relations.ask_relations(
                question, self._experimenter(question, records, question.id), self.ledger,
                records_file=records, log=self.log, resume=entry, follows=follows, known=known,
                agree=EXACTLY, provenance={
                    **self.provenance, "experiment_sha256": experiment_sha256(question.experiment)},
                expect=None if entry else seq,
            )  # fmt: skip
        body = self.ledger.get(out.verdict_hash)["body"] if out.verdict_hash else {}
        seconds = math.fsum(
            e["body"].get("seconds") or 0.0 for e in self.ledger.of("observations")
            if e["body"].get("question") == out.question_hash)  # fmt: skip
        asked = Asked(
            question, seq, out.question_hash, out.verdict, out.note, out.runs, seconds, body,
            limits=limits,
        )  # fmt: skip
        self._write(asked)
        return asked

    @contextmanager
    def _alone(self, records: str):
        """Only one command at a time may be at work on a question (its records file)."""
        path = self.lab / records
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            if fcntl is not None:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    raise LedgerError("another lab command is at work on this question") from None
            yield

    # ---- the files -------------------------------------------------------------------------------

    def _write(self, asked: Asked) -> None:
        asked.files = write_files(self.ledger, self.lab, self.ledger.get(asked.hash))


def write_files(ledger: Ledger, lab: Path, entry: dict) -> dict[str, Path]:
    """The report of a question, and for one of `lab go` its chart and its table of runs, rebuilt
    from the ledger: {"report", "chart", "table"}, the files written."""
    name = f"{entry['body']['id']}-{entry['seq']}"
    reports, tables = lab / "reports", lab / "tables"
    reports.mkdir(parents=True, exist_ok=True)
    out = {"report": reports / f"{name}.md"}
    if not entry["body"].get("going"):
        out["report"].write_text(render(ledger, entry["hash"]))
        return out
    drawn = chart_of(ledger, entry["hash"], lab)
    if drawn:
        out["chart"] = reports / f"{name}.svg"
        out["chart"].write_text(drawn)
    tables.mkdir(parents=True, exist_ok=True)
    out["table"] = tables / f"{name}.csv"
    out["table"].write_text(table_of(ledger, entry["hash"], lab))
    out["report"].write_text(
        render_go(ledger, entry["hash"], f"{name}.svg" if drawn else None, lab)
    )
    return out


def _as_asked(spec: dict) -> dict:
    """A question as it was asked. The settings that a table question starts from follow from the
    rows the table has, and it has more once those asked for are added."""
    if spec["experiment"]["kind"] == "table":
        return {k: v for k, v in spec.items() if k not in ("fit_at", "heldout_pool")}
    return spec


def _differs(told: dict) -> str:
    rows = [r for r in told["rows"] if r[2] != r[3]]
    x, seed, was, now = rows[0]
    now = "a run that fails" if now is None else f"{now:.6g}"
    at = in_words(sorted({r[0] for r in rows}))
    return (f"made again, the run at {xkey(x).removesuffix('.0')} with seed {seed} gives {now} and "
            f"not {was:.6g} (differs at {at})")  # fmt: skip
