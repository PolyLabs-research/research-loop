"""
Can `lab relate` find a relation that the measurements do not show?

    python scripts/relations_hidden.py 60

The systems of the golden-spectrum missing-law study (2026-12-23, its page "Which reading can
expose a hidden change?"): smooth growth on the log scale, plus or minus a bump that obeys the
same doubling rule and is zero at every setting measured at first, at 96 and at 100. There the
rule and the setting to measure (88, for a target of 176) were supplied. Here `lab relate` is told
neither. 20 runs of spread 0.35 a setting; not a registered run. What was expected, written before
the script was first run:

    E1  in at least 6 systems of 10 the relation is found, and the advice for 176 is 88
    E2  where it is, on the hidden changes, the median error at 176 is under half that of the
        best library law refitted with 96 added
    E3  on the smooth systems the best law is closer than the relation

E1 failed, E2 and E3 held (docs/relations.md says why, and what it means).
"""

from __future__ import annotations

import math
import sys

import numpy as np
from kepler import predict_covariance, rank

from research_loop.analysis import fit_laws
from research_loop.experiment import Measurement, observe
from research_loop.ledger import Ledger
from research_loop.question import Question
from research_loop.relations import ask_relations

FIT = (8, 9, 10, 12, 14, 15, 16, 18, 20, 24, 28, 30, 32, 64, 128)
POOL = (36, 40, 48, 56, 60, 88, 96, 100, 112, 120, 144, 160, 192, 256)


def growth(x: float, b: float) -> float:
    if b == 0:
        return math.log(x / 8) / math.log(4)
    return ((x / 8) ** b - 1) / (4.0**b - 1)


def bump(x: float, b: float) -> float:
    d = math.log2(x / 88)
    d = abs(d - round(d))
    return 0.5 * (x / 88) ** b * max(0.0, 1 - (d / 0.10) ** 2) ** 2


class System:
    def __init__(self, level, rng) -> None:
        self.level, self.rng = level, rng

    def offset(self) -> int:
        return 0

    def one(self, x):
        runs = [math.exp(self.level(x) + 0.35 * self.rng.normal()) for _ in range(20)]
        return observe(x, [{"x": x, "seed": k, "y": y} for k, y in enumerate(runs)])

    def measure(self, labels, since) -> Measurement:
        rows = [self.one(x) for x in sorted(labels)]
        return Measurement(rows, runs=20 * len(rows))


def main() -> int:
    rows = {True: [], False: []}
    for replicate in range(int(sys.argv[1]) if len(sys.argv) > 1 else 60):
        for b in (0, 1, 2):
            rng = np.random.default_rng([8800, replicate, b])
            a = rng.uniform(math.log(10), math.log(100))
            h = math.exp(rng.uniform(math.log(0.15), math.log(1.45)))
            for sign in (-1, 0, 1):
                level = lambda x, a=a, h=h, b=b, s=sign: a + h * growth(x, b) + s * bump(x, b)  # noqa: E731
                question = Question(
                    id="hidden", fit_at=FIT, heldout_pool=POOL, repeats=20,
                    experiment={"kind": "function", "function": "synthetic:hidden"},
                )  # fmt: skip
                system = System(level, np.random.default_rng([8801, replicate, b, sign + 1]))
                told = ask_relations(question, system, Ledger(None), targets=[176]).targets[0]
                seen = [*system.measure(FIT, 0).observations, system.one(96)]
                best = rank(fit_laws(question, question.laws, seen, "log")).best
                law = abs(float(predict_covariance(best.fit, [176.0])[0][0]) - level(176))
                z = told.get("centre")
                rows[sign != 0].append((told["by"], z and abs(z - level(176)), law))
    for hidden, mine in rows.items():
        advised = [r for r in mine if r[0] == 88 and r[1] is not None]
        relation, law = (float(np.median([r[i] for r in advised])) for i in (1, 2))
        print(
            f"{'hidden changes' if hidden else 'smooth systems'}: {len(mine)}; told to measure 88 "
            f"in {len(advised)}; there, median error at 176 {relation:.3f} by the relation and "
            f"{law:.3f} by the best law with 96 added; the relation closer in "
            f"{sum(r[1] < r[2] for r in advised)}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
