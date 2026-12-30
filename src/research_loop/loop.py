"""The discovery loop: propose, fit, rank, pre-register, choose the next experiment, run, judge,
record.

    ask(question, experimenter, ledger)

1. Record the question, with the code that answers it (`question` entry).
2. Measure the fit settings (`run_started`, `observations`). A setting where a run failed is
   kept in the record and left out of every fit.
3. Each round:
   a. Propose and fit: every law in the question's library, fitted to the complete settings.
   b. Rank by BIC with an Occam window. No eligible law: the verdict is "none fits", unless one
      fits everything measured and only its constants cannot be told ("inconclusive").
   c. Choose the held-out settings where the laws still in play disagree most, within the
      runs allowed (`plan`).
   d. Pre-register: every eligible law's predictions at those settings, with bands and their
      covariance, one `prediction` entry each, before anything is measured there.
   e. Measure the held-out settings (`run_started`, `observations`).
   f. Judge the recorded predictions against the measurements; for a law found, check it is
      not fragile (`verdict`, citing every prediction, the run and the observations).
   g. A law found, or every law rejected, ends the question. Otherwise the held-out settings
      join the fit and, if rounds and runs remain, another round starts.
4. With `confirm_at`, a law found does not end the question yet. The settings kept aside are the
   held-out settings of one more round, planned and predicted in the same way but chosen by the
   question: the law is found when it is found again there. When it is not, the verdict says
   which law was named and where it failed.

This is lattice-lab's loop with one change in how it is driven. There it ran from start to
finish in one call. Here every step first looks in the ledger for its own entry and makes it
only if it is missing, so `ask` can be called again on a question that stopped part-way: a
process that was killed, or an experiment a person has to go and do (`Pending`). A question
waiting on measurements returns an `Outcome` whose verdict is "awaiting" and whose note says
what to measure; nothing is written for that, and asking again carries on from the same place.

`Outcome` is the last verdict, with what is needed to report it. Every number in it is also in
the ledger, so a report can be rebuilt from the ledger alone (`report.render`).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from math import inf

from kepler import rank

from research_loop.analysis import (
    SEPARATED,
    choose_space,
    could_not_ask,
    decide,
    fit_laws,
    fragility,
    outdone,
    prediction_body,
    refused,
    says_nothing,
    scatter_summary,
    with_bounds,
    with_variants,
)
from research_loop.experiment import Experimenter, Observation, Pending
from research_loop.ledger import Ledger
from research_loop.planner import plan_heldout, why_none
from research_loop.question import Question, xkey

FINAL = ("found", "approximate", "none fits")
NAMED = ("found", "approximate")  # verdicts that name a law
PASSED = {"found": "passed", "approximate": "came within the tolerance"}  # for a fragile note
AWAITING = "awaiting"


@dataclass
class Outcome:
    question: Question
    question_hash: str
    verdict: str
    law: str | None
    note: str
    rounds: int
    runs: int
    verdict_hash: str | None


def ask(
    question: Question,
    experimenter: Experimenter,
    ledger: Ledger,
    *,
    provenance: dict | None = None,
    records_file: str | None = None,
    log: Callable[[str], None] | None = None,
    resume: dict | None = None,
    parent: str | None = None,
) -> Outcome:
    """`resume`: the question entry of an earlier call to carry on from (module docstring).
    `parent`: the question this one is one group's part of (research_loop.groups)."""
    log = log or (lambda message: None)
    if resume is None:
        part = {"parent": parent, "group": question.group} if parent else {}
        resume = ledger.append(
            "question",
            {
                "id": question.id,
                "title": question.heading(),
                "spec": question.to_dict(),
                "provenance": provenance or {},
                "records_file": records_file,
                "questions_asked_before": len(ledger.questions()),
                **part,
            },
        )
    qh = resume["hash"]
    records_file = resume["body"].get("records_file")

    def mine(kind: str, **match) -> list[dict]:
        return [
            e
            for e in ledger.of(kind)
            if e["body"].get("question") == qh
            and all(e["body"].get(k) == v for k, v in match.items())
        ]

    def record(kind: str, body: dict) -> dict:
        return ledger.append(kind, {"question": qh, **body})

    def spent() -> int:
        return sum(e["body"].get("runs", 0) for e in mine("observations"))

    def outcome_of(entry: dict) -> Outcome:
        body = entry["body"]
        return Outcome(
            question, qh, body["verdict"], body.get("law"), body["note"], body["round"],
            spent(), entry["hash"],
        )  # fmt: skip

    def finish(round_no: int, verdict: str, note: str, **body) -> Outcome:
        body.setdefault("final", True)
        entry = record(
            "verdict",
            {
                "round": round_no,
                "verdict": verdict,
                "note": note,
                "law": body.pop("law", None),
                "runs": spent(),
                **body,
            },
        )
        log(f"verdict: {verdict}" + (f" ({entry['body']['law']})" if entry["body"]["law"] else ""))
        return outcome_of(entry)

    def awaiting(round_no: int, pending: Pending) -> Outcome:
        log("waiting for measurements")
        return Outcome(question, qh, AWAITING, None, pending.request, round_no, spent(), None)

    def measured(round_no: int, role: str, labels: list[float]) -> tuple[dict, dict]:
        """The run and observations entries for these settings, made if they are not there."""
        found = mine("run_started", round=round_no, role=role)
        run = found[0] if found else record(
            "run_started",
            {
                "round": round_no,
                "role": role,
                "labels": labels,
                "records_file": records_file,
                "records_offset": experimenter.offset(),
            },
        )  # fmt: skip
        seen = mine("observations", run=run["hash"])
        if seen:
            return run, seen[0]
        result = experimenter.measure(run["body"]["labels"], run["body"]["records_offset"])
        return run, record(
            "observations",
            {
                "round": round_no,
                "role": role,
                "run": run["hash"],
                "rows": [o.to_json() for o in result.observations],
                "records": result.records,
                "runs": result.runs,
                "notes": result.notes,
            },
        )

    def rows(entry: dict) -> list[Observation]:
        return [Observation.from_json(r) for r in entry["body"]["rows"]]

    for verdict in mine("verdict", final=True):
        return outcome_of(verdict)

    if not mine("run_started", round=0) and question.cost(question.fit_at) > question.max_runs:
        return finish(0, "inconclusive", "max_runs does not cover one measurement of fit_at")

    # The fit settings.
    log(f"measuring the fit settings {list(question.fit_at)}")
    try:
        _, fit_entry = measured(0, "fit", list(question.fit_at))
    except Pending as pending:
        return awaiting(0, pending)
    fit_obs = [o for o in rows(fit_entry) if o.complete]
    fit_entries = [fit_entry["hash"]]
    pool = list(question.heldout_pool)
    kept_for_last = question.cost(question.confirm_at)
    space = choose_space(question, fit_obs)

    def absorb(held_entry: dict) -> None:
        """A round that settled nothing: its held-out settings join the fit."""
        nonlocal fit_obs, pool
        heldout = rows(held_entry)
        fit_obs = fit_obs + [o for o in heldout if o.complete and o.centre(space) is not None]
        fit_entries.append(held_entry["hash"])
        done = {xkey(o.label) for o in heldout}
        pool = [label for label in pool if xkey(label) not in done]

    outcome, named = None, None  # named: a law found, whose confirmation is still to come
    for round_no in range(1, question.max_rounds + 2):  # the one more is for `confirm_at`
        if round_no > question.max_rounds and named is None:
            break
        earlier = mine("verdict", round=round_no)
        if earlier:  # this round was judged in an earlier call, and was not the last
            outcome = outcome_of(earlier[0])
            named = earlier[0]["body"].get("to_confirm")
            absorb(ledger.get(earlier[0]["body"]["cites"]["heldout_observations"]))
            continue
        if len(fit_obs) < question.min_points:
            return finish(
                round_no,
                "inconclusive",
                f"only {len(fit_obs)} settings were measured completely; {question.min_points} "
                "are needed to fit",
                cites={"fit_observations": fit_entries},
            )

        plans = mine("plan", round=round_no)
        if not mine("run_started", round=round_no, role="heldout"):
            # Propose, fit, rank.
            fits = fit_laws(question, question.laws, fit_obs, space)
            ranking = rank(fits)
            fits_json = {f.name: {**f.to_dict(), **with_bounds(f)} for f in fits}
            if ranking.best is None:
                bounded = [f.name for f in fits if SEPARATED in f.message]
                left = bounded or refused(question, {}, [fit_obs], space)
                return finish(
                    round_no,
                    "inconclusive" if left else "none fits",
                    could_not_ask(left, sharp=bool(bounded)) if left else ranking.note,
                    ranking=ranking.to_dict(),
                    fits=fits_json,
                    cites={"fit_observations": fit_entries},
                )
            # Choose the next experiment.
            if not plans:
                if named is None:
                    left = question.max_runs - spent() - kept_for_last
                    plan = plan_heldout(question, ranking, fit_obs, pool, space, left)
                else:
                    last = replace(question, heldout_per_round=len(question.confirm_at))
                    plan = plan_heldout(last, ranking, fit_obs, question.confirm_at, space, inf)
                    plan |= {"chosen": list(question.confirm_at), "left_out": [], "confirms": named}
                plans = [
                    record(
                        "plan",
                        {
                            "round": round_no,
                            "space": space,
                            "fit_labels": [o.label for o in fit_obs],
                            "scatter": scatter_summary(question, fit_obs, space),
                            "ranking": ranking.to_dict(),
                            "fits": fits_json,
                            **plan,
                        },
                    )
                ]
            labels = plans[0]["body"]["chosen"]
            log(f"round {round_no}: {ranking.note}; held-out settings {labels}")
            if not labels:
                return finish(
                    round_no,
                    "inconclusive",
                    why_none(question, plans[0]["body"], pool, outcome),
                    ranking=ranking.to_dict(),
                    cites={"fit_observations": fit_entries, "plan": plans[0]["hash"]},
                )
            # Pre-register.
            written = {e["body"]["law"] for e in mine("prediction", round=round_no)}
            for entry in ranking.entries:
                if entry.eligible and entry.name not in written:
                    record(
                        "prediction",
                        {
                            "round": round_no,
                            "plan": plans[0]["hash"],
                            **prediction_body(entry.fit, labels, fit_obs, space),
                        },
                    )
        plan_entry = plans[0]
        labels = plan_entry["body"]["chosen"]
        registered = mine("prediction", round=round_no)
        predictions = {e["body"]["law"]: e["body"] for e in registered}

        # Run.
        try:
            run, held_entry = measured(round_no, "heldout", labels)
        except Pending as pending:
            return awaiting(round_no, pending)
        heldout = rows(held_entry)

        # Judge. (Every law, rejected or not, is refitted to every setting, for readers as well: it
        # shows whether a rejection rests on the law's shape or only on its reach beyond the fit.)
        everything = [
            *fit_obs,
            *(o for o in heldout if o.complete and o.centre(space) is not None),
        ]
        context_fits = fit_laws(question, question.laws, everything, space)
        context = rank(context_fits)
        decision = decide(question, fit_obs, heldout, predictions, space)
        decision = outdone(question, decision, context)
        verdict, note = decision["verdict"], decision["note"]
        variants = []
        if verdict in NAMED:
            variants = fragility(question, fit_obs, heldout, decision, space)
            verdict, note = with_variants(decision, variants, PASSED[decision["verdict"]])
        to_confirm = None
        if named is not None:
            verdict, note = _confirmed(question, named, predictions, verdict, note, decision)
        elif verdict in NAMED and question.confirm_at:
            to_confirm = decision["law"]
            at = _settings(question, question.confirm_at)
            note += f"; to be confirmed at {at}, kept aside for it"
        last_round = to_confirm is None and (
            named is not None or round_no == question.max_rounds or verdict in FINAL
        )
        outcome = finish(
            round_no,
            verdict,
            note,
            law=decision["law"] if verdict in NAMED else None,
            leading=decision["leading"],
            tests=decision["tests"],
            survivors=decision["survivors"],
            rivals=decision["rivals"],
            combined_ranking=decision["combined_ranking"],
            combined_fits=decision["combined_fits"],
            closeness=decision.get("closeness"),
            all_data_ranking=context.to_dict(),
            all_data_fits={f.name: {**f.to_dict(), **with_bounds(f)} for f in context_fits},
            fit_ranking=plan_entry["body"]["ranking"],
            fits=plan_entry["body"]["fits"],
            robustness=variants,
            space=space,
            scatter=scatter_summary(question, everything, space),
            final=last_round,
            **({"to_confirm": to_confirm} if to_confirm else {}),
            **({"confirms": named} if named is not None else {}),
            cites={
                "predictions": [e["hash"] for e in registered],
                "run_started": run["hash"],
                "heldout_observations": held_entry["hash"],
                "fit_observations": list(fit_entries),
                "plan": plan_entry["hash"],
            },
        )
        if last_round:
            return outcome
        # Not settled: the held-out settings join the fit, and the next round looks further.
        named = to_confirm
        absorb(held_entry)
    return outcome


def _settings(question: Question, xs: Sequence[float]) -> str:
    return f"{question.x} = " + ", ".join(f"{x:g}" for x in xs)


def _confirmed(
    question: Question, named: str, predictions: dict, verdict: str, note: str, decision: dict
) -> tuple[str, str]:
    """The verdict of a confirmation round. The law named before must be the law named again;
    another law that comes through where it failed had already been ruled out or outweighed, so
    it is not named on the strength of this one test. Only settings that the law had said something
    of have tested it (analysis.says_nothing)."""
    said, asked = predictions.get(named), question.confirm_at
    if said:
        asked = [x for x in asked if not says_nothing(said, x)] or asked
    at = _settings(question, asked)
    if verdict in NAMED and decision["law"] == named:
        return verdict, f"{note}; confirmed at {at}, kept aside for it"
    test = next((t for t in decision["tests"] if t["law"] == named), None)
    if test is None or test["status"] != "rejected":
        return verdict if verdict not in NAMED else "inconclusive", (
            f"{named} was found, and its confirmation at {at} does not settle it: {note}"
        )
    if verdict in NAMED or verdict == "fragile":
        verdict = "inconclusive"
    if test.get("refuted_at"):
        at = f"{question.x} = {', '.join(test['refuted_at'])}"
    return verdict, f"{named} was found, and then failed at {at}, kept aside for it: {note}"
