"""`confirm_at`: a setting kept aside until a law has been named, and measured only then."""

import json
import math

import numpy as np
import pytest

from research_loop import cli
from research_loop.experiment import Measurement, Pending, observe
from research_loop.ledger import Ledger, check_order
from research_loop.loop import AWAITING, ask
from research_loop.question import Question, QuestionError

FIT, POOL = (8, 10, 12, 16, 20, 24, 32), (40, 48, 64, 96)


def exponential(x):
    return 20.0 * math.exp(0.05 * x)


def bends_at_100(x):
    """An exponential over the whole of the pool, and a straight line beyond it."""
    return exponential(x) if x <= 100 else exponential(100) * (1 + 0.05 * (x - 100))


class Known:
    def __init__(self, truth, repeats=8, spread=0.03, stop_at=None):
        self.truth, self.repeats, self.spread, self.stop_at = truth, repeats, spread, stop_at
        self.asked = []

    def offset(self):
        return 0

    def measure(self, labels, since):
        if self.stop_at is not None and len(self.asked) == self.stop_at:
            raise Pending("by hand, please")
        self.asked.append(tuple(sorted(labels)))
        rows = []
        for x in sorted(labels):
            noise = np.random.default_rng([5, int(x)]).normal(size=self.repeats)
            rows.append(observe(x, [
                {"x": x, "seed": s, "y": self.truth(x) * math.exp(self.spread * noise[s])}
                for s in range(self.repeats)
            ]))  # fmt: skip
        return Measurement(rows, runs=self.repeats * len(rows))


def question(**extra):
    return Question(
        id="aside", fit_at=FIT, heldout_pool=POOL, repeats=8,
        experiment={"kind": "function", "function": "none:run"}, **extra,
    )  # fmt: skip


def test_a_true_law_is_named_and_then_confirmed():
    known, ledger = Known(exponential), Ledger(None)
    out = ask(question(confirm_at=(192,)), known, ledger)
    assert (out.verdict, out.law) == ("found", "exponential")
    assert "confirmed at x = 192, kept aside for it" in out.note
    assert known.asked[-1] == (192,) and all(192 not in a for a in known.asked[:-1])
    first, last = ledger.of("verdict")
    assert (first["body"]["final"], first["body"]["to_confirm"]) == (False, "exponential")
    assert last["body"]["confirms"] == "exponential" and last["body"]["final"]
    # the laws that wrote predictions at 192 did so before it was measured
    run = next(e for e in ledger.of("run_started") if e["body"]["labels"] == [192.0])
    told = [e for e in ledger.of("prediction") if e["body"]["labels"] == [192.0]]
    assert told and all(e["seq"] < run["seq"] for e in told)
    assert check_order(ledger, ".") == []


def test_a_law_that_stops_holding_beyond_the_pool_is_caught():
    plain = ask(question(), Known(bends_at_100), Ledger(None))
    assert (plain.verdict, plain.law) == ("found", "exponential")  # nothing it saw says otherwise
    out = ask(question(confirm_at=(192,)), Known(bends_at_100), Ledger(None))
    assert out.verdict in ("none fits", "inconclusive") and out.law is None
    assert "exponential was found, and then failed at x = 192" in out.note


def test_no_law_named_means_nothing_is_taken_from_the_shelf():
    known = Known(lambda x: exponential(x) * (3.0 if x > 35 else 1.0))
    out = ask(question(confirm_at=(192,)), known, Ledger(None))
    assert out.law is None and all(192 not in a for a in known.asked)


def test_runs_are_kept_for_the_last_test():
    # 7 fit settings and the one kept aside are 64 runs: 80 leaves two held-out settings, not 3
    known = Known(exponential)
    ask(question(confirm_at=(192,), max_runs=80, max_rounds=1), known, Ledger(None))
    assert len(known.asked[1]) == 2


def test_a_question_stopped_at_the_confirmation_carries_on():
    whole = ask(question(confirm_at=(192,)), Known(exponential), Ledger(None))
    rounds = len(Known(exponential).asked) + whole.rounds
    known, ledger = Known(exponential, stop_at=rounds), Ledger(None)
    waiting = ask(question(confirm_at=(192,)), known, ledger)
    assert waiting.verdict == AWAITING and len(ledger.of("verdict")) == whole.rounds - 1
    before = len(ledger)
    ask(question(confirm_at=(192,)), known, ledger, resume=ledger.questions()[0])
    assert len(ledger) == before
    known.stop_at = None
    done = ask(question(confirm_at=(192,)), known, ledger, resume=ledger.questions()[0])
    assert (done.verdict, done.law, done.note) == (whole.verdict, whole.law, whole.note)


def test_a_question_without_it_is_recorded_as_before():
    assert "confirm_at" not in question().to_dict()
    kept = question(confirm_at=(192,)).to_dict()
    assert kept["confirm_at"] == [192] and Question.from_dict(kept).confirm_at == (192.0,)
    ledger = Ledger(None)
    ask(question(), Known(exponential), ledger)
    body = ledger.of("verdict")[-1]["body"]
    assert "to_confirm" not in body and "confirms" not in body


def test_what_cannot_be_kept_aside():
    for bad in ({"confirm_at": (64,)}, {"confirm_at": (8,)}, {"confirm_at": (192, 192)}):
        with pytest.raises(QuestionError, match="settings of its own"):
            question(**bad)
    with pytest.raises(QuestionError, match="one group at a time"):
        question(confirm_at=(192,), groups=("a", "b"))
    assert question(confirm_at=(192,), groups=("a", "b"), pool_groups=False).for_group("a")


def test_the_command_and_the_report(tmp_path, capsys):
    (tmp_path / "e.py").write_text(
        "import math, random\n"
        "def run(x, seed):\n"
        "    y = 20 * math.exp(0.05 * min(x, 100)) * (1 + 0.05 * max(0, x - 100))\n"
        "    return y * math.exp(0.03 * random.Random(f'{x}:{seed}').gauss(0, 1))\n"
    )
    (tmp_path / "q.toml").write_text(
        'id = "aside"\nx = "size"\ny = "time"\nfit_at = [8, 10, 12, 16, 20, 24, 32]\n'
        "heldout_pool = [40, 48, 64, 96]\nconfirm_at = [192]\nrepeats = 8\n"
        '[experiment]\nkind = "function"\nfunction = "e.py:run"\n'
    )
    assert cli.main(["ask", str(tmp_path / "q.toml")]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["law"] is None and "then failed at size = 192" in out["note"]
    text = next((tmp_path / "lab" / "reports").glob("*.md")).read_text()
    assert ", the confirmation of exponential: " in text
    assert "kept aside by the question to confirm exponential" in text
    assert cli.main(["verify", str(tmp_path / "lab")]) == 0


def test_a_table_keeps_its_confirmation_rows_out_of_the_split(tmp_path):
    xs = [8, 10, 12, 16, 20, 24, 32, 40, 48, 64, 96, 192]
    rows = [f"{x},{exponential(x) * f}" for x in xs for f in (0.97, 1.0, 1.02)]
    (tmp_path / "t.csv").write_text("x,y\n" + "\n".join(rows) + "\n")
    q = Question.from_dict(
        {"id": "t", "confirm_at": [192], "experiment": {"kind": "table", "table": "t.csv"}},
        base=tmp_path,
    )
    assert 192 not in (*q.fit_at, *q.heldout_pool) and q.confirm_at == (192.0,)
