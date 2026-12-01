"""A question asked of several groups, and which of the law's constants the groups share.

    ask_groups(question, make, ledger)

By default the groups are pooled to find the law (research_loop.joint, which this hands over
to). What follows is the other way, `pool_groups = false`, and what counts and robust
summaries get: each group asked on its own.

1. Record the question (`question` entry, its spec naming the groups).
2. Ask it of each group in turn, as a question of its own: `<id>.<group>`, the experiment told
   the group, the whole loop of `research_loop.loop` with its own held-out rounds and verdict.
   Each group's `question` entry names this one as its `parent`.
3. If every group came out with the same law: fit that law across the groups with every
   pattern of shared constants, test each pattern's ties against sharing nothing, and say what
   the tests support (`sharing` entry; kepler.groups).
4. Record the verdict (`verdict` entry, citing each group's verdict and the sharing entry).

What is and is not pre-registered. Each group's law is found by the loop, its predictions
written before its held-out settings were measured. The sharing step is not a prediction: it is
a test, on every complete setting of every group, of ties the question fixed before any data
(every pattern is tested, at the question's alpha, by a procedure that does not look at the
data to choose its hypothesis). Kepler's benchmark measures how often that test rejects a tie
that is true. A tie that is not rejected is reported as "not distinguished", never as shown.

Like the loop it can be asked again: every step looks in the ledger for its own entry first.
While any group is waiting on measurements the outcome is "awaiting", with every group's
request.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from research_loop.analysis import sharing_body
from research_loop.experiment import Experimenter, Observation
from research_loop.ledger import Ledger
from research_loop.loop import AWAITING, Outcome, ask
from research_loop.question import Question


@dataclass
class GroupOutcome:
    question: Question
    question_hash: str
    verdict: str
    law: str | None
    note: str
    rounds: int
    runs: int
    verdict_hash: str | None
    groups: dict[str, Outcome]
    sharing: dict | None  # what the tests support: shared, differ, candidates, note


def pools(question: Question) -> bool:
    """Whether the question's groups are pooled to find the law (research_loop.joint): asked
    for, and possible. The joint fit is for plain values with errors from repeated runs (a
    table's runs are counted when it is read: research_loop.joint says so if it has none)."""
    repeated = question.kind == "table" or question.repeats >= 2
    means = question.summary == "mean"
    return bool(
        question.pool_groups
        and question.data == "values"
        and not question.robust
        and repeated
        and means
    )


def _observations(ledger: Ledger, question_hash: str) -> tuple[list[Observation], list[str]]:
    """Every complete setting a question measured, fit and held out, and the entries they are in."""
    rows, entries = [], []
    for entry in ledger.of("observations"):
        if entry["body"].get("question") == question_hash:
            entries.append(entry["hash"])
            rows += [Observation.from_json(r) for r in entry["body"]["rows"]]
    return [o for o in rows if o.complete], entries


def ask_groups(
    question: Question,
    make: Callable[[Question, int], tuple[Experimenter, str | None]],
    ledger: Ledger,
    *,
    provenance: dict | None = None,
    log: Callable[[str], None] | None = None,
    resume: dict | None = None,
) -> GroupOutcome:
    """`make(group_question, seq)`: the experimenter for one group's question and where its
    records go, given the number its question entry has or will have. `resume`: the question
    entry of an earlier call to carry on from."""
    log = log or (lambda message: None)
    pooled = resume["body"].get("pooled") if resume else pools(question)
    if pooled:
        from research_loop.joint import ask_joint

        return ask_joint(question, make, ledger, provenance=provenance, log=log, resume=resume)
    if resume is None:
        resume = ledger.append(
            "question",
            {
                "id": question.id,
                "title": question.heading(),
                "spec": question.to_dict(),
                "provenance": provenance or {},
                "records_file": None,
                "questions_asked_before": len(ledger.questions()),
                "groups": list(question.groups),
                "pooled": False,
            },
        )
    qh = resume["hash"]

    outcomes: dict[str, Outcome] = {}
    for group in question.groups:
        earlier = [
            q
            for q in ledger.questions()
            if q["body"].get("parent") == qh and q["body"].get("group") == group
        ]
        entry = earlier[-1] if earlier else None
        part = question.for_group(group)
        experimenter, records_file = make(part, entry["seq"] if entry else len(ledger))
        log(f"group {group}")
        outcomes[group] = ask(
            part, experimenter, ledger, provenance=provenance, records_file=records_file,
            log=log, resume=entry, parent=qh,
        )  # fmt: skip
    rounds = max(o.rounds for o in outcomes.values())
    runs = sum(o.runs for o in outcomes.values())

    def outcome(verdict, law, note, verdict_hash, sharing) -> GroupOutcome:
        return GroupOutcome(
            question, qh, verdict, law, note, rounds, runs, verdict_hash, outcomes, sharing
        )

    for entry in ledger.of("verdict"):
        body = entry["body"]
        if body.get("question") == qh and body.get("final"):
            return outcome(
                body["verdict"], body.get("law"), body["note"], entry["hash"], body.get("sharing")
            )
    waiting = [o.note for o in outcomes.values() if o.verdict == AWAITING]
    if waiting:
        return outcome(AWAITING, None, "\n\n".join(waiting), None, None)

    # Every group is answered. One law for all of them?
    found = {g: o.law for g, o in outcomes.items() if o.verdict == "found"}
    each = "; ".join(
        f"{g}: {o.verdict}" + (f" ({o.law})" if o.law else "") for g, o in outcomes.items()
    )
    cites = {"group_verdicts": [o.verdict_hash for o in outcomes.values()]}
    law = next(iter(found.values())) if len(found) == len(outcomes) else None
    sharing_entry, supported, why_not = None, None, ""
    if law is None or len(set(found.values())) != 1:
        law = None
        if all(o.verdict == "none fits" for o in outcomes.values()):
            verdict, note = "none fits", f"no law fits in any group ({each})"
        else:
            verdict, note = "inconclusive", f"the groups did not all come out with one law ({each})"
    else:
        verdict = "found"
        spaces = {}
        for group, o in outcomes.items():
            spaces[group] = ledger.get(o.verdict_hash)["body"].get("space")
        if question.data != "values":
            why_not = "which constants the groups share is compared for values only"
        elif question.robust:
            why_not = "which constants the groups share is not compared for robust summaries"
        elif question.summary == "median":
            why_not = "which constants the groups share is not compared for medians"
        elif len(set(spaces.values())) != 1:
            why_not = (
                "the groups were fitted on different scales, so their constants are not compared"
            )
        else:
            space = next(iter(spaces.values()))
            by_group, used = {}, []
            for group, o in outcomes.items():
                by_group[group], entries = _observations(ledger, o.question_hash)
                used += entries
            try:
                body = sharing_body(question, law, by_group, space)
            except (ValueError, np.linalg.LinAlgError) as exc:
                why_not = f"the groups' constants could not be compared ({exc})"
            else:
                sharing_entry = ledger.append(
                    "sharing",
                    {"question": qh, **body, "cites": {**cites, "observations": used}},
                )
                supported = body["verdict"]
                log(f"sharing: {supported['note']}")
        note = f"{law} in every group; " + (supported["note"] if supported else why_not)
    entry = ledger.append(
        "verdict",
        {
            "question": qh,
            "round": rounds,
            "verdict": verdict,
            "note": note,
            "law": law,
            "runs": runs,
            "final": True,
            "groups": {
                g: {
                    "question": o.question_hash,
                    "verdict": o.verdict,
                    "law": o.law,
                    "note": o.note,
                    "rounds": o.rounds,
                    "runs": o.runs,
                }
                for g, o in outcomes.items()
            },
            "sharing": supported,
            "sharing_not_compared": why_not or None,
            "cites": {**cites, **({"sharing": sharing_entry["hash"]} if sharing_entry else {})},
        },
    )
    log(f"verdict: {verdict}" + (f" ({law})" if law else ""))
    return outcome(verdict, law, note, entry["hash"], supported)
