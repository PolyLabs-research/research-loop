"""Laws a question brings with it.

The loop's laws come from Kepler's library. A question may also offer a form of its own:

    laws = ["shifted_power", "edge"]          # library names and names defined below

    [own_laws.edge]
    formula = "c + a*x**(-2/3) + d/x"         # in x and the constants named in `start`
    start = { c = 2.0, a = -4.0, d = 1.0 }    # the constants, and about where to look for them
    positive_x = true                         # optional: the form needs every x above 0
    description = "a limit approached as x**(-2/3), then 1/x"     # optional

Two things this is for. **A constant held at a known value**: a number written into the
formula stays as it is (the -2/3 above), where the library's `shifted_power` would fit it.
**A form the library does not have**, in x or in any expression of x:
"c + a*(2*sqrt(x)/(1 + x))**b" is a law in 2*sqrt(x)/(1 + x).

An own law is fitted, ranked, tested on held-out settings and reported exactly as a library
law is. It is recorded with the question, so a report can be rebuilt from the ledger alone,
and the same name cannot stand for two different forms in one ledger entry's lifetime.

What it takes on trust: about where to start. A library law works its starting constants out
from the data; an own law is looked for from where `start` says and from a few places beside
that. (Kepler takes the one or two constants that it is not linear in some times larger and
smaller, and one that is a place in x, as that of a step or a peak, or a scale of it, as how long
a decay takes, across the settings, to twenty of them at the most. With three such constants or
more it goes by `start` alone.) So give values of about the right size, and of the right sign.
And the loop's self-check says nothing about own laws: how often the loop names the right law
was measured for the library's laws only.
"""

from __future__ import annotations

import math
import re

import sympy
from kepler import LAWS, Law

LIBRARY = frozenset(LAWS)  # the laws Kepler ships, read before any question adds its own
MOST = 6  # constants in one own law
_NAME = re.compile(r"[a-z][a-z0-9_]*")
_KEYS = {"formula", "start", "positive_x", "description"}


class _Start:
    """A law's starting constants, as the question gave them (Kepler calls this with the
    data, which it does not use). Two with the same values are the same."""

    def __init__(self, values) -> None:
        self.values = tuple(float(v) for v in values)

    def __call__(self, x, y) -> list[float]:
        return list(self.values)

    def __eq__(self, other) -> bool:
        return isinstance(other, _Start) and other.values == self.values

    def __hash__(self) -> int:
        return hash(self.values)


def _parse(formula: str, constants: tuple[str, ...]):
    x = sympy.Symbol("x")
    local = {"x": x, **{c: sympy.Symbol(c) for c in constants}}
    return sympy.sympify(formula, locals=local), x, [local[c] for c in constants]


def _needs_positive_x(expr, x, symbols, start) -> bool:
    """Whether the form fails at x = 0 or just below it with its starting constants: a logarithm, a
    division by x, a power of x that is not a whole number. (Just below, and not at -1: how far off
    that is hangs on the unit, and log(x + 0.4) in metres is log(x + 400) in millimetres.)"""
    at_start = expr.subs(dict(zip(symbols, start, strict=True)))
    for value in (sympy.Integer(0), -sympy.Rational(1, 10**30)):
        try:
            real, imaginary = at_start.subs(x, value).evalf(60).as_real_imag()
            real, imaginary = abs(real), abs(imaginary)
            fine = math.isfinite(float(real)) and bool(imaginary <= 1e-40 * (real + imaginary))
        except (TypeError, ValueError, ZeroDivisionError, OverflowError):
            return True
        if not fine:
            return True
    return False


def problems(own: dict) -> list[str]:
    """What is wrong with a question's `own_laws` table, in words; empty when nothing is."""
    out: list[str] = []
    if not isinstance(own, dict):
        return ["own_laws is a table of laws, each with a formula and its start"]
    for name, spec in own.items():
        where = f"own law {name!r}"
        if not _NAME.fullmatch(str(name)):
            out.append(f"{where}: a name is lower-case letters, digits and '_'")
            continue
        if name in LIBRARY:
            out.append(f"{where}: Kepler's library already has a law of that name")
            continue
        if not isinstance(spec, dict) or not isinstance(spec.get("formula"), str):
            out.append(f"{where} needs a formula")
            continue
        unknown = sorted(set(spec) - _KEYS)
        if unknown:
            out.append(f"{where}: unknown keys {unknown}; known: {sorted(_KEYS)}")
        start = spec.get("start")
        if not isinstance(start, dict) or not start:
            out.append(f"{where} needs `start`: its constants and where the fit starts")
            continue
        if len(start) > MOST:
            out.append(f"{where} has {len(start)} constants; at most {MOST}")
        bad = [c for c in start if not _NAME.fullmatch(str(c)) or c == "x"]
        if bad:
            out.append(f"{where}: constants are named like a, b, tau, not {bad}")
            continue
        values = list(start.values())
        if not all(
            isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v) and v != 0
            for v in values
        ):
            out.append(f"{where}: every starting value is a finite number other than 0")
            continue
        try:
            expr, x, symbols = _parse(spec["formula"], tuple(start))
        except (sympy.SympifyError, SyntaxError, TypeError, AttributeError) as exc:
            out.append(f"{where}: the formula cannot be read ({exc})")
            continue
        if not isinstance(expr, sympy.Expr):
            out.append(f"{where}: the formula is not an expression")
            continue
        free = {str(s) for s in expr.free_symbols}
        extra = sorted(free - {"x"} - set(start))
        if extra:
            out.append(f"{where}: {extra} are neither x nor constants named in `start`")
        unused = [c for c in start if c not in free]
        if unused:
            out.append(f"{where}: `start` names {unused}, which the formula does not use")
    return out


def constants_of(spec: dict) -> tuple[str, ...]:
    """A law's constants in the order they first appear in its formula. The order is taken
    from the formula and not from `start`, because a table read back from a ledger does not
    keep the order it was written in."""
    names = set(spec["start"])
    seen = [m for m in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", spec["formula"]) if m in names]
    return tuple(dict.fromkeys(seen))


def build(name: str, spec: dict) -> Law:
    """The Kepler law for one entry of `own_laws` (which `problems` has passed)."""
    constants = constants_of(spec)
    start = [float(spec["start"][c]) for c in constants]
    expr, x, symbols = _parse(spec["formula"], constants)
    positive = spec.get("positive_x")
    if positive is None:
        positive = _needs_positive_x(expr, x, symbols, start)
    return Law(
        name,
        spec["formula"],
        constants,
        spec.get("description") or "a law of the question's own",
        _Start(start),
        positive_x=bool(positive),
    )


_LAST: dict[str, tuple[Law, dict]] = {}  # each name's law, and what it was made from


def register(own: dict | None) -> None:
    """Make a question's own laws known to Kepler by name, so that everything that looks a
    law up (fits, plans, reports) finds them. A name already standing for another form is refused.
    The same form may come with other starting values, as when a ledger is read whose questions
    began elsewhere: it is looked for from those that came last. (So this is done again whenever
    a question's laws are fitted.)"""
    for name, spec in (own or {}).items():
        have = LAWS.get(name)
        if have is not None and _LAST.get(name) == (have, spec):
            continue
        law = build(name, spec)
        # (whether x has to be above 0 can hang on where it begins: x**p at p = 2, and at 0.5)
        form = lambda one: (one.formula, one.params)  # noqa: E731
        if have is not None and form(have) != form(law):
            raise ValueError(
                f"own law {name!r} is already defined as y = {have.formula}; give this one "
                "another name"
            )
        LAWS[name], _LAST[name] = law, (law, spec)
