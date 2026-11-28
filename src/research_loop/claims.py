"""Claims: the plain form of a registered prediction, and the rule that judges it.

A claim says that one number, to be worked out from the run's records, will lie inside a bound
fixed beforehand:

    claim("A1", "young leads change hands at least four times as often as old ones",
          measure="young_over_old", at_least=4.0,
          drawn_from="the look gave 7.9; under 2 would mean nothing")

`judge` gives each claim one of three outcomes, and nothing in between:

    held         the number is inside its bound (the bound itself counts as inside)
    failed       it is outside, by however little
    not tested   the run could not say: the number is missing, or too little data stands
                 behind it (`needs`: another measure that must reach a floor)

A study need not use this form. Its predictions may be any dicts, with a `decide` of its own;
this is the form to reach for first, because a bound written down in advance cannot be argued
with afterwards.
"""

from __future__ import annotations

HELD, FAILED, NOT_TESTED = "held", "failed", "not tested"


def claim(
    id: str,
    says: str,
    measure: str,
    *,
    at_least: float | None = None,
    at_most: float | None = None,
    equals: object = None,
    drawn_from: str,
    needs: dict | None = None,
) -> dict:
    """One prediction body. `says`: the claim in a sentence. `measure`: the name of the number
    `decide` will work out. `drawn_from`: where the bound came from (what the look gave, and
    what would mean nothing). `needs`: {"measure": name, "at_least": n}, the support without
    which the claim is not tested."""
    if at_least is None and at_most is None and equals is None:
        raise ValueError(f"claim {id}: give at_least, at_most or equals")
    if equals is not None and (at_least is not None or at_most is not None):
        raise ValueError(f"claim {id}: equals stands alone")
    if at_least is not None and at_most is not None and at_least > at_most:
        raise ValueError(f"claim {id}: at_least is above at_most")
    if not says.strip() or not drawn_from.strip():
        raise ValueError(f"claim {id}: say what is claimed and where the bound came from")
    body = {"id": id, "says": says, "measure": measure, "drawn_from": drawn_from}
    for name, value in (("at_least", at_least), ("at_most", at_most), ("equals", equals)):
        if value is not None:
            body[name] = value
    if needs is not None:
        body["needs"] = needs
    return body


def judge_one(prediction: dict, numbers: dict) -> dict:
    value = numbers.get(prediction["measure"])
    needs = prediction.get("needs")
    if needs is not None:
        support = numbers.get(needs["measure"])
        if support is None or support < needs["at_least"]:
            return {
                "outcome": NOT_TESTED,
                "value": value,
                "why": f"{needs['measure']} is {support}, under the {needs['at_least']} needed",
            }
    if value is None:
        return {"outcome": NOT_TESTED, "value": None, "why": "the run gave no such number"}
    if "equals" in prediction:
        inside = value == prediction["equals"]
    else:
        inside = (prediction.get("at_least") is None or value >= prediction["at_least"]) and (
            prediction.get("at_most") is None or value <= prediction["at_most"]
        )
    return {"outcome": HELD if inside else FAILED, "value": value}


def judge(predictions: list[dict], numbers: dict) -> dict:
    """A verdict body: every claim's outcome and the counts. `numbers`: {measure: value}, each
    worked out from the run's records."""
    ids = [p["id"] for p in predictions]
    if len(set(ids)) != len(ids):
        raise ValueError("two claims share an id")
    outcomes = {p["id"]: judge_one(p, numbers) for p in predictions}
    count = {
        name: sum(o["outcome"] == name for o in outcomes.values())
        for name in (HELD, FAILED, NOT_TESTED)
    }
    return {
        "predictions": len(predictions),
        "held": count[HELD],
        "failed": count[FAILED],
        "not_tested": count[NOT_TESTED],
        "outcomes": outcomes,
        "numbers": numbers,
    }
