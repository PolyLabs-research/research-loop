"""What somebody expects, written in the question file before anything is measured, and how it came
out. Each `[[expect]]` says it in words (`says`) and in a form that nobody can argue with
afterwards:

    law = "power"                        this law is named
    constant = "b", at_least, at_most    a constant of the law that is named lies in these bounds
    at = 50, at_least, at_most           y at this setting does

`sure = 75` beside it says how sure one is of it, in percent (50 is a toss-up), so that one can see
later whether three in four of those did hold.

`score` gives each one of three outcomes: "held", "failed" or "not tested". A bound is judged by the
number that the answer gives, and at a setting that was measured and that no law speaks for by the
runs made there. While the question is not settled it is judged only when everything
that the answer still leaves open lies on one side. An expectation about a constant is only tested
once a law is named, which `law` beside `constant` can ask for by name, and one that the data only
bound by where it may be. A law is only "ruled out" if it was among those that were tried."""

from __future__ import annotations

import math
from collections.abc import Container, Mapping, Sequence

from research_loop.claims import FAILED, HELD, NOT_TESTED

KEYS = {"says", "law", "constant", "at", "at_least", "at_most", "drawn_from", "sure"}


def problems(expect: Sequence[dict], laws: Container[str] = ()) -> list[str]:
    """What is wrong with a question's expectations; empty when nothing is. `laws`: the names there
    are."""
    out = []
    for i, e in enumerate(expect, 1):
        where = f"[[expect]] number {i}"
        if not isinstance(e, dict) or not str(e.get("says") or "").strip():
            out.append(f"{where} has to say what is expected (`says`)")
            continue
        if set(e) - KEYS:
            out.append(f"{where} has {', '.join(sorted(set(e) - KEYS))}: it takes "
                       f"{', '.join(sorted(KEYS))}")  # fmt: skip
        bounds = [e[k] for k in ("at_least", "at_most") if k in e]
        if any(isinstance(b, bool) or not isinstance(b, int | float) for b in bounds):
            out.append(f"{where}: at_least and at_most are numbers")
        elif len(bounds) == 2 and bounds[0] > bounds[1]:
            out.append(f"{where}: at_least is above at_most")
        about = [k for k in ("constant", "at") if k in e]
        if len(about) > 1 or (about and not bounds) or (bounds and not about) or not (
            about or "law" in e):  # fmt: skip
            out.append(f"{where} is about a law, a constant within bounds, or y at a setting "
                       "within bounds (law, constant, at)")  # fmt: skip
        elif "at" in e and (isinstance(e["at"], bool) or not isinstance(e["at"], int | float)):
            out.append(f"{where}: at is a setting")
        sure = e.get("sure", 50)
        if isinstance(sure, bool) or not isinstance(sure, int | float) or not 50 <= sure < 100:
            out.append(f"{where}: sure is a percentage from 50, a toss-up, to 99")
        if e.get("law") is not None and laws and e["law"] not in laws:
            out.append(f"{where}: there is no law called {e['law']!r} (lab laws has the names)")
    return out


def bounds_of(e: dict) -> tuple[float, float]:
    return float(e.get("at_least", -math.inf)), float(e.get("at_most", math.inf))


def in_bounds(e: dict) -> str:
    """The bounds in words: "1.9 to 2.1", "at least 1,000"."""
    low, high = bounds_of(e)
    if math.isfinite(low) and math.isfinite(high):
        return f"{low:,.12g} to {high:,.12g}"
    return f"at least {low:,.12g}" if math.isfinite(low) else f"at most {high:,.12g}"


def score(
    expect: Sequence[dict], *, named: str | None, settled: bool, standing: Sequence[str],
    tried: Container[str], constants: dict, y_at, bounded: Mapping[str, tuple] | None = None,
    exact: bool = False, ways: Sequence[Mapping[str, str]] = (), refused: Container[str] = (),
) -> list[dict]:  # fmt: skip
    """How each came out. `named`: the law the answer names; `settled`: whether there is an answer
    ("found" or "known"); `standing`: the laws and curves not ruled out, among those that were
    `tried`; `constants`: {name: (value, low, high)} of the law that is named, and of those that the
    data only bound from where to where they may be (`bounded`); `y_at(x)`: (y, low,
    high, whether it was measured there, whether that is by the runs made there alone) as the answer
    has it, or as those runs do where no law speaks for them; None where nothing is said of y.
    `exact`: the outcome repeats exactly, and what its law gives is known to about a millionth: a
    bound that lies within that is kept. `ways`: those in which the constants of the law that is
    named can change places (`formula.exchanges`). `refused`: the laws that fit and could not be
    judged (`Picture.refused`), which nothing has ruled out."""
    rest = (named, settled, standing, tried, constants, y_at, bounded or {}, exact, refused)
    return [{**e, **_whichever(e, ways, *rest)} for e in expect]


def _whichever(e: dict, ways: Sequence[Mapping[str, str]], *rest) -> dict:
    """How it came out, if that does not hang on which of two constants is called by its name."""
    came, name = _one(e, *rest), e.get("constant")
    for other in dict.fromkeys(way.get(name, name) for way in ways):
        if other != name and _one({**e, "constant": other}, *rest)["outcome"] != came["outcome"]:
            why = f"{name} and {other} can change places in this law"
            return {"outcome": NOT_TESTED, "came": f"{why}, and it hangs on which is which"}
    return came


def _across(bounds: tuple[float, float], low: float, high: float) -> bool:
    """Whether an interval reaches over a bound."""
    return low < bounds[0] <= high or low <= bounds[1] < high


def figures_apart(low: float, high: float, least: int = 6, part: float = 0.01) -> int:
    """How many figures two numbers are written with: `least`, or as many more (12 at most) as it
    takes for the rounding to be no more than this part of what lies between them."""
    off = lambda n: sum(abs(float(f"{v:.{n}g}") - v) for v in (low, high))  # noqa: E731
    return next((n for n in range(least, 12) if off(n) <= part * abs(high - low)), 12)


def _ends(low: float, high: float) -> str:
    many = figures_apart(low, high)
    return f"between {low:,.{many}g} and {high:,.{many}g}"


def _one(e, named, settled, standing, tried, constants, y_at, bounded, exact, refused) -> dict:
    untested = lambda why: {"outcome": NOT_TESTED, "came": why}  # noqa: E731
    law = e.get("law")
    if "constant" not in e and "at" not in e:
        if named:
            return {"outcome": HELD if law == named else FAILED, "came": f"{named} is named"}
        if law not in tried:
            return untested("it was not among the laws that were tried")
        if law in refused:
            return untested("it fits, but its constants cannot be told from what was measured")
        if law not in standing:
            return {"outcome": FAILED, "came": "it is ruled out"}
        return untested("it stands, and no law is named")
    if "constant" in e:
        if named is None or (law and law != named):
            return untested(f"{named} is named" if named else "no law is named")
        found = constants.get(e["constant"])
        if found is None:
            return untested(f"{named} has no constant {e['constant']}")
        if e["constant"] in bounded:  # (and of where it is between those two they say nothing)
            low, high = bounded[e["constant"]]
            if _across(bounds_of(e), low, high):
                ends = f", {_ends(low, high)}" if math.isfinite(high - low) else ""
                return untested(f"the data only bound it{ends}")
            found = (found[0], low, high)
    else:
        found = y_at(float(e["at"]))
        if found is None:
            return untested("the answer says nothing of y there")
    value, low, high = (float(v) for v in found[:3])
    alone = {"by_the_law": True} if len(found) > 3 and not found[3] else (
        {"by_its_runs": True} if len(found) > 4 and found[4] else {})  # fmt: skip
    least, most = bounds_of(e)
    inside, clear = least <= value <= most, not _across((least, most), low, high)
    if exact and not clear:
        inside = inside or high - low <= 2e-5 * abs(value)
    # (an interval without end: nothing is known of y there, whatever law is named)
    if not clear and not (settled and math.isfinite(low) and math.isfinite(high)):
        return {**untested("it is not known well enough"), "value": value, "low": low, "high": high}
    return {
        "outcome": HELD if inside else FAILED, "value": value, "low": low, "high": high,
        **({} if clear else {"close": True}),  # the interval reaches over a bound
        **alone,  # nobody measured there and it is the answer's word alone, or the runs' alone
    }  # fmt: skip
