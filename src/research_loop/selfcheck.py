"""The self-check: the loop must recover laws it was not told.

Synthetic questions are generated from every law in the growth library. Each run's value is
the law's value at that setting times a log-normal spread, and the runs go through the same
`observe`, the same fits, the same planner and the same judge as a real experiment's: only the
experiment is replaced.

The loop then answers each question, and the self-check counts how often it names the true law
(correct), names another (wrong), or answers fragile, inconclusive or none fits. The pass marks
come from `thresholds.toml` beside this file: on average over the laws it must name the true
law at least `min_correct_rate` of the time, for every law name a wrong one at most
`max_wrong_rate` of the time, and on thin data (few runs, a wide spread) still name a wrong law
at most `thin.max_wrong_rate` of the time.

A third part, which lattice-lab had no need of, checks the path a table with one run per
setting takes: no errors of its own, so the points' scatter about each law stands for them.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import numpy as np
import sympy
from kepler import LAWS

from research_loop.experiment import Measurement, observe
from research_loop.ledger import Ledger
from research_loop.loop import ask
from research_loop.question import Question

# True constants and settings: lattice-lab's, kept so that the two self-checks can be compared
# (the power law is the case where logarithmic and power laws are hardest to tell apart).
TRUE_LAWS: dict[str, dict[str, float]] = {
    "constant": {"a": 60.0},
    "logarithmic": {"a": 25.0, "b": -20.0},
    "linear": {"a": 2.5, "b": 10.0},
    "power": {"a": 27.0, "b": 0.35},
    "exponential": {"a": 20.0, "b": 0.05},
    "exponential_area": {"a": 30.0, "b": 0.0004},
}

FIT_AT = (8, 10, 12, 16, 20, 24, 32)
HELDOUT_POOL = (40, 48, 64, 96, 128)


def synthetic_question(name: str, repeats: int) -> Question:
    return Question(
        id=f"selfcheck-{name}",
        fit_at=FIT_AT,
        heldout_pool=HELDOUT_POOL,
        experiment={"kind": "function", "function": "synthetic:law"},
        repeats=repeats,
    )


class SyntheticExperimenter:
    """Values drawn from a known law (module docstring)."""

    def __init__(
        self,
        law: str,
        params: dict[str, float],
        question: Question,
        spread: float,
        rng: np.random.Generator,
    ) -> None:
        expr, symbols = LAWS[law].parametrized()
        self._f = sympy.lambdify([sympy.Symbol("x"), *symbols], expr, "numpy")
        self._args = [params[p] for p in LAWS[law].params]
        self.question = question
        self.spread = spread
        self.rng = rng

    def offset(self) -> int:
        return 0

    def truth(self, x: float) -> float:
        return float(np.broadcast_to(self._f(np.asarray(x, dtype=float), *self._args), ()))

    def measure(self, labels, since: int) -> Measurement:
        q = self.question
        observations = []
        for label in sorted(labels):
            centre = self.truth(label)
            records = [
                {"x": label, "seed": seed, "y": centre * math.exp(self.spread * self.rng.normal())}
                for seed in range(1, q.repeats + 1)
            ]
            observations.append(observe(label, records, q.statistic))
        return Measurement(observations, runs=q.repeats * len(observations))


@dataclass
class LawResult:
    law: str
    replicates: int
    correct: int = 0
    wrong: int = 0
    fragile: int = 0
    inconclusive: int = 0
    none_fits: int = 0
    wrong_laws: dict | None = None

    @property
    def correct_rate(self) -> float:
        return self.correct / self.replicates

    @property
    def wrong_rate(self) -> float:
        return self.wrong / self.replicates

    def to_json(self) -> dict:
        return {
            "law": self.law,
            "replicates": self.replicates,
            "correct": self.correct,
            "wrong": self.wrong,
            "fragile": self.fragile,
            "inconclusive": self.inconclusive,
            "none_fits": self.none_fits,
            "wrong_laws": self.wrong_laws or {},
            "correct_rate": self.correct_rate,
            "wrong_rate": self.wrong_rate,
        }


def run_law(law: str, replicates: int, repeats: int, spread: float, salt: int = 0) -> LawResult:
    result = LawResult(law, replicates, wrong_laws={})
    question = synthetic_question(law, repeats)
    law_index = list(TRUE_LAWS).index(law)
    for replicate in range(replicates):
        rng = np.random.default_rng([law_index, replicate, repeats, salt])
        experimenter = SyntheticExperimenter(law, TRUE_LAWS[law], question, spread, rng)
        outcome = ask(question, experimenter, Ledger(None))
        if outcome.verdict == "found":
            if outcome.law == law:
                result.correct += 1
            else:
                result.wrong += 1
                result.wrong_laws[outcome.law] = result.wrong_laws.get(outcome.law, 0) + 1
        elif outcome.verdict == "fragile":
            result.fragile += 1
        elif outcome.verdict == "none fits":
            result.none_fits += 1
        else:
            result.inconclusive += 1
    return result


def load_thresholds(path: str | Path | None = None) -> dict:
    if path is None:
        return tomllib.loads(
            resources.files("research_loop").joinpath("thresholds.toml").read_text()
        )
    return tomllib.loads(Path(path).read_text())


def run_selfcheck(thresholds: dict, replicates: int | None = None, progress=None) -> dict:
    """Run the three parts of the self-check and compare them with the pass marks."""
    progress = progress or (lambda message: None)
    marks = thresholds["selfcheck"]
    thin, single = marks["thin"], marks["single"]
    reps = replicates or int(marks["replicates"])
    normal, sparse, alone = [], [], []
    for law in TRUE_LAWS:
        progress(f"{law}: {reps} questions with {marks['repeats']} runs per setting")
        normal.append(run_law(law, reps, int(marks["repeats"]), float(marks["spread"])))
        progress(f"{law}: {reps} thin questions with {thin['repeats']} runs per setting")
        sparse.append(run_law(law, reps, int(thin["repeats"]), float(thin["spread"]), salt=1))
        progress(f"{law}: {reps} questions with one run per setting")
        alone.append(run_law(law, reps, 1, float(single["spread"]), salt=2))
    mean_correct = float(np.mean([r.correct_rate for r in normal]))
    checks = {
        "mean_correct_rate": {
            "value": mean_correct,
            "mark": marks["min_correct_rate"],
            "passed": mean_correct >= marks["min_correct_rate"],
        },
    }
    for name, results, mark in (
        ("max_wrong_rate", normal, marks["max_wrong_rate"]),
        ("thin_max_wrong_rate", sparse, thin["max_wrong_rate"]),
        ("single_max_wrong_rate", alone, single["max_wrong_rate"]),
    ):
        worst = max(r.wrong_rate for r in results)
        checks[name] = {"value": worst, "mark": mark, "passed": worst <= mark}
    return {
        "passed": all(c["passed"] for c in checks.values()),
        "replicates": reps,
        "full_run": reps == int(marks["replicates"]),
        "checks": checks,
        "normal": [r.to_json() for r in normal],
        "thin": [r.to_json() for r in sparse],
        "single": [r.to_json() for r in alone],
    }


def render_selfcheck(result: dict) -> str:
    lines = ["# research-loop self-check", ""]
    verdict = "PASSED" if result["passed"] else "FAILED"
    scope = "" if result["full_run"] else " (reduced run: not the committed replicate count)"
    lines += [f"**{verdict}**{scope}, {result['replicates']} synthetic questions per law.", ""]
    lines += ["| Check | Value | Pass mark | |", "| --- | --- | --- | --- |"]
    for name, check in result["checks"].items():
        op = ">=" if name == "mean_correct_rate" else "<="
        lines.append(
            f"| {name} | {check['value']:.3f} | {op} {check['mark']} | "
            f"{'pass' if check['passed'] else 'FAIL'} |"
        )
    titles = {
        "normal": "Normal data",
        "thin": "Thin data",
        "single": "One run per setting (errors from the points' scatter)",
    }
    for part, title in titles.items():
        lines += [
            "",
            f"## {title}",
            "",
            "| True law | Correct | Wrong | Fragile | Inconclusive | None fits | Wrong laws |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in result[part]:
            wrong = ", ".join(f"{k} x{v}" for k, v in row["wrong_laws"].items()) or ""
            lines.append(
                f"| {row['law']} | {row['correct']} | {row['wrong']} | {row['fragile']} | "
                f"{row['inconclusive']} | {row['none_fits']} | {wrong} |"
            )
    return "\n".join(lines) + "\n"
