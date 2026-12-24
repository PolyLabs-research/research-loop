"""When no law fits: how the best of them misses, and what that suggests asking next.

`how_they_miss` names a pattern, and says no more than the runs show:

    visits        runs of one setting made at different times differ by more than runs made
                  together: a drift, or an error that each visit has to itself
    classes       the misses go with what is left when x is divided by a small whole number (odd
                  and even, for 2)
    one setting   a law fits everything else
    end           a law fits up to some setting (or from one), and y leaves it beyond
    smooth        settings next to each other miss the same way: a bend that no curve here has
    fast          they do not, but right beside the setting that misses most y misses the same way:
                  y changes with x faster than settings this far apart can show
    jumpy         right beside it y is back where it was: something besides the size of x matters
    unclear       neighbours do not miss together, and nobody looked right beside one

`follow_ups` turns an answer into questions that the loop can ask by itself: each class on its own;
the part of the range where a law fits; and for an outcome that repeats exactly, and that no law
gives exactly, which setting tells about which other (`lab relate`), and then y at every setting
there is, when that can be paid for.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

import numpy as np
from kepler import lack_of_fit, predict_covariance, rank
from scipy import stats

from research_loop.analysis import fit_laws, runs_of
from research_loop.menu import MOST, whole
from research_loop.picture import Picture
from research_loop.question import Question, QuestionError

STANDS_OUT = 2.5  # standard errors from the best law at which a miss is told
FITS = 0.05  # a law fits "everything else" when its lack of fit there is no worse than this
ALIKE = 0.25  # neighbours miss together when this share of the misses' squares says so
DRIFT = 0.001  # how sure to be before saying that visits differ
SHUFFLES = 4000
MOST_CLASSES = 12  # x modulo m is looked at for m up to this
A_CLASS = 30  # runs that must be left for each class, for each to be asked on its own


def _screen(picture: Picture, sets: Sequence[Sequence[float]]) -> list[list[tuple[float, str]]]:
    """For each set of settings: how well each law would fit the others, best first, as (the
    chance of misses as bad, law). Worked out from the fits to everything: for a law linear in its
    constants, leaving settings out takes u' (1 - H)^-1 u off its sum of squares, with u their
    misses and H their block of the hat matrix. A guide to what is worth fitting again."""
    n = len(picture.rows)
    counts = np.array([o.n for o in picture.rows], dtype=float)
    dof = max(picture.runs.error_dof, 1.0)
    out: list[list[tuple[float, str]]] = [[] for _ in sets]
    for e in picture.eligible:
        k = e.n_constants
        centre, cov = predict_covariance(e.fit, picture.xs)
        centre, cov = np.asarray(centre, dtype=float), np.asarray(cov, dtype=float)
        if not (np.all(np.isfinite(centre)) and np.all(np.isfinite(cov))):
            continue
        root = np.sqrt(counts)
        span = np.linalg.eigh(cov)[1][:, -k:] * root[:, None]
        hat = span @ np.linalg.pinv(span)
        off = picture.seen - centre
        size = np.ones(n) if picture.exact else np.sqrt(picture._spread(e.fit, centre))
        u = off * root / np.where(size > 0, size, 1.0)
        for i, left_out in enumerate(sets):
            at = [j for j, x in enumerate(picture.xs) if x in left_out]
            df = n - len(at) - k
            if df < 1:
                continue
            block = np.eye(len(at)) - hat[np.ix_(at, at)]
            rest = float(u @ u - u[at] @ np.linalg.pinv(block) @ u[at])
            if picture.exact:
                out[i].append((-math.log(max(rest, 1e-300) / df), e.name))
            else:
                out[i].append((float(stats.f.sf(max(rest, 0.0) / df, df, dof)), e.name))
    return [sorted(found, reverse=True) for found in out]


def without(picture: Picture, sets: Sequence[Sequence[float]]) -> list[tuple | None]:
    """For each set of settings: (a law, how well it fits everything else, its fit), when one
    does; None when none does or too little is left."""
    out: list[tuple | None] = [None] * len(sets)
    told = _screen(picture, sets)
    for i, left_out in enumerate(sets):
        rest = [o for o in picture.rows if o.x not in left_out]
        names = _promising(picture, told[i])
        if len(rest) < 6 or not names:
            continue
        ranked = rank(fit_laws(picture.question, names, rest, picture.space)).entries
        fitting = [e for e in ranked if e.eligible and _fits(picture, e.fit, rest) is not None]
        if fitting:  # the simplest that does
            best = min(fitting, key=lambda e: (e.n_constants, e.bic))
            out[i] = (best.name, _fits(picture, best.fit, rest), best.fit)
    return out


def _promising(picture: Picture, told: list[tuple[float, str]]) -> list[str]:
    """The laws worth fitting again: for each number of constants, the two that should do best."""
    many = {e.name: e.n_constants for e in picture.eligible}
    out: dict[int, list[str]] = {}
    for p, name in told:
        if picture.exact or p > FITS / 10:
            out.setdefault(many[name], []).append(name)
    return [name for names in out.values() for name in names[:2]]


def _fits(picture: Picture, fit, rest: list) -> float | None:
    """How well a law fits some of the settings, when it does: the chance of misses as bad, or for
    an exact outcome one less its largest miss."""
    if picture.exact:
        told = np.asarray(predict_covariance(fit, [o.x for o in rest])[0], dtype=float)
        seen = np.array([o.centre(picture.space) for o in rest], dtype=float)
        size = 1.0 if picture.space == "log" else np.maximum(np.abs(seen), 0.1 * picture.largest)
        worst = float(np.max(np.abs((told - seen) / size)))
        return 1.0 - worst if worst <= picture.tolerance else None
    test = lack_of_fit(fit, runs_of(rest, picture.space))
    return test.p if test is not None and test.p >= FITS else None


def odd_one(
    picture: Picture, looked: Sequence[float] = ()
) -> tuple[float, str, float] | None:  # fmt: skip
    """(the one setting without which a law fits everything else, that law, how far y lies from it
    there as a share of it). Each setting but the first and the last is left out in turn, since
    the odd one can pull a fit to itself and make the others miss. One that was measured again
    before (`looked`) comes first; then the one without which the best fit is best."""
    inner = picture.xs[1:-1]
    found = [
        (x not in looked, -told[1], x, told[0], told[2])
        for x, told in zip(inner, without(picture, [[x] for x in inner]), strict=True) if told
    ]  # fmt: skip
    if not found:
        return None
    _, _, x, law, fit = min(found, key=lambda f: f[:4])
    return x, law, float(picture._share(-picture._off(fit))[picture.xs.index(x)])


def one_end(picture: Picture) -> tuple[list[float], str] | None:
    """(the settings at one end without which a law fits the rest, that law): at most a quarter of
    them, and as few as will do, where each setting left out counts as much as a constant more."""
    xs = picture.xs
    many = range(1, max(1, len(xs) // 4) + 1)
    sets = [end for k in many for end in (xs[-k:], xs[:k])]
    found = [
        (len(end) + told[2].n_constants, -told[1], end, told[0])
        for end, told in zip(sets, without(picture, sets), strict=True) if told
    ]  # fmt: skip
    return min(found)[2:] if found else None


def classes(misses: Sequence[tuple[float, float]]) -> tuple[int, float] | None:
    """(m, p) when the misses at whole-number settings go with x modulo m, for m from 2 to
    `MOST_CLASSES` (7 for days of the week, 12 for months or hours): how much of their spread lies
    between the classes, against the same misses dealt out to the settings at random, with the
    level shared out over the m tried. Each of two classes at least has to have three settings.
    The smallest m that shows it is the one told: what 2 explains, 4 and 6 explain as well."""
    if len(misses) < 8 or not whole([x for x, _ in misses]):
        return None
    x = np.array([int(v) for v, _ in misses])
    z = np.array([v for _, v in misses])
    most = 2 * float(np.median(np.abs(z)))  # so that one far setting does not drown the others
    z = np.clip(z, -most, most) if most > 0 else z
    z = z - np.mean(z)
    dealt = np.random.default_rng([len(z), 7]).permuted(np.tile(z, (SHUFFLES, 1)), axis=1)
    for m in range(2, MOST_CLASSES + 1):
        members = [i for r in range(m) if len(i := np.flatnonzero(x % m == r))]
        if sum(len(i) >= 3 for i in members) < 2:
            continue
        between = sum(float(np.sum(z[i])) ** 2 / len(i) for i in members)
        by_luck = sum(np.sum(dealt[:, i], axis=1) ** 2 / len(i) for i in members)
        p = (1 + int(np.sum(by_luck >= between * (1 - 1e-12)))) / (SHUFFLES + 1)
        p = min(1.0, (MOST_CLASSES - 1) * p)
        if p < 0.01:
            return m, p
    return None


def _odd_and_even(picture: Picture) -> tuple[int, float] | None:
    """The same for odd against even alone, with each miss weighted by how well it was measured:
    an effect that fades as x grows shows here sooner than among ranks. The misses of the odd
    settings have to differ from those of the even ones by more than the runs' scatter allows, and
    by more than the same misses dealt out to the settings at random mostly do."""
    told = [] if picture.exact else picture._patterns(picture.eligible[0].fit)
    if len(told) < 2 or told[1] > 0.002:
        return None
    off, weight = picture._off(picture.eligible[0].fit), 1 / picture._errors(
        picture.eligible[0].fit) ** 2  # fmt: skip
    odd = np.array([x % 2 == 1 for x in picture.xs])
    dealt = np.random.default_rng([len(odd), 13]).permuted(np.tile(odd, (SHUFFLES, 1)), axis=1)

    def apart(kinds: np.ndarray) -> np.ndarray:
        one, two = kinds @ weight, ~kinds @ weight
        return np.abs(kinds @ (weight * off) / one - ~kinds @ (weight * off) / two)

    p = (1 + int(np.sum(apart(dealt) >= apart(odd[None, :])[0]))) / (SHUFFLES + 1)
    return (2, p) if p < 0.02 else None


def drift(picture: Picture, visits: dict[float, list[list[float]]]) -> float | None:
    """The chance, if every run of a setting is drawn alike, of means that differ as much from one
    visit to the next as these do. `visits`: each setting's runs, a list for each round that
    measured it. None when too few settings were visited twice."""
    scale = {o.x: v for o, v in zip(picture.rows, _spreads(picture), strict=True)}
    between = within = 0.0
    first = second = 0
    for x, many in visits.items():
        many = [np.asarray(v, dtype=float) for v in many if len(v) >= 2]
        if len(many) < 2 or not scale.get(x, 0) > 0:
            continue
        if picture.space == "log":
            many = [np.log(v) for v in many]
        mean = np.mean(np.concatenate(many))
        between += sum(len(v) * (np.mean(v) - mean) ** 2 for v in many) / scale[x]
        within += sum(float(np.sum((v - np.mean(v)) ** 2)) for v in many) / scale[x]
        first, second = first + len(many) - 1, second + sum(len(v) - 1 for v in many)
    if first < 2 or second < 4 or not within > 0:
        return None
    return float(stats.f.sf((between / first) / (within / second), first, second))


def _spreads(picture: Picture) -> np.ndarray:
    fit = picture.eligible[0].fit
    return picture._spread(fit, np.asarray(predict_covariance(fit, picture.xs)[0], dtype=float))


def beside(picture: Picture, x: float, near: Sequence[float]) -> float | None:
    """How much of the miss at x its neighbours right beside it share: 1 when they miss as much,
    0 when they do not miss at all. None when they were not measured or x does not miss."""
    told = dict(zip(picture.xs, -picture._off(picture.eligible[0].fit), strict=True))
    there = [told[v] for v in near if v in told]
    if x not in told or not there or told[x] == 0:
        return None
    return float(np.mean(there) / told[x])


def how_they_miss(
    picture: Picture, visits: dict[float, list[list[float]]] | None = None,
    near: Callable[[float, float], list[float]] = lambda x, off: [],
) -> dict:  # fmt: skip
    """The pattern in which the best law or curve misses (module docstring), and what to say of it.
    `near(x, off)`: the settings right beside x that were measured well enough to show a miss of
    `off`, a share of y."""
    best = picture.eligible[0].name
    misses = picture.misses()
    z = np.array([v for _, v in misses])
    size = {x: m for x, m, _ in picture.direct(picture.eligible[0]) or []}
    out_far = sorted(misses, key=lambda t: -abs(t[1]))
    worst = sorted(x for x, v in out_far if abs(v) >= (1.0 if picture.exact else STANDS_OUT))[:6]
    alike = float(np.sum(z[1:] * z[:-1]) / np.sum(z**2)) if len(z) > 2 and np.any(z) else 0.0
    at = max(worst or picture.xs, key=lambda x: abs(size.get(x, 0.0)))
    out = {
        "best": best, "points": [[x, v] for x, v in misses], "worst": worst, "neighbours": alike,
        "largest": [at, size.get(at)],
    }  # fmt: skip
    nearest = f"{best} comes nearest"
    if size:
        nearest += f" and misses by up to {abs(size[at]):.0%} (at {at:.12g})"
    moved = drift(picture, visits or {})
    if moved is not None and moved < DRIFT:
        return out | {"kind": "visits", "p": moved, "note": (
            f"{nearest}; runs of one setting made in different rounds differ by more than runs "
            f"made together (p = {moved:.1g}), so the experiment drifts, or each visit has an "
            "error of its own, and a law cannot be judged against the scatter of one visit"
        )}  # fmt: skip
    split, end = classes(misses) or _odd_and_even(picture), one_end(picture)
    if split is not None and (end is None or split[1] < 0.001):
        m, p = split
        which = "whether x is odd or even" if m == 2 else f"what is left when x is divided by {m}"
        return out | {"kind": "classes", "modulus": m, "p": p, "note": (
            f"{nearest}, and its misses go with {which} (p = {p:.1g}): each of those classes of "
            "settings needs a law of its own"
        )}  # fmt: skip
    alone = odd_one(picture)
    if alone is not None:
        x, law, off = alone
        return out | {"kind": "one setting", "at": x, "law": law, "off": off, "note": (
            f"without the setting {x:.12g} {law} fits everything else, and there y lies "
            f"{abs(off):.0%} {'above' if off > 0 else 'below'} it: that setting is special, or "
            "something went wrong there"
        )}  # fmt: skip
    if end is not None:
        left, law = end
        high = left[-1] == picture.xs[-1]
        kept = [x for x in picture.xs if x not in left]
        where = f"up to {kept[-1]:.12g}" if high else f"from {kept[0]:.12g}"
        return out | {"kind": "end", "law": law, "left_out": left, "kept": [kept[0], kept[-1]],
                      "note": f"{law} fits {where}, and y leaves it "
                              f"{'beyond' if high else 'below'}"}  # fmt: skip
    if alike > ALIKE:
        return out | {"kind": "smooth", "note": (
            f"{nearest}, and settings next to each other miss the same way: y bends in a way that "
            "no curve here does"
        )}  # fmt: skip
    close_by = near(at, size.get(at) or 0.0)
    shared = beside(picture, at, close_by)
    if shared is not None and shared >= 0.5:
        return out | {"kind": "fast", "near": [at, *close_by], "note": (
            f"{nearest}. Right beside {at:.12g} y misses in the same way, while settings further "
            "off do not: y changes with x faster than settings this far apart can show"
        )}  # fmt: skip
    if shared is not None:
        return out | {"kind": "jumpy", "near": [at, *close_by], "note": (
            f"{nearest}, and right beside it (at {' and '.join(f'{v:.12g}' for v in close_by)}) y "
            "does not miss with it: something besides how large x is makes a difference"
        )}  # fmt: skip
    return out | {"kind": "unclear", "note": (
        f"{nearest}, and settings next to each other do not miss together: either y changes with "
        "x faster than these settings can show, or something besides how large x is makes a "
        "difference"
    )}  # fmt: skip


# ---- the questions an answer raises --------------------------------------------------------------


@dataclass(frozen=True)
class FollowUp:
    """A question that an answer raises: `kind` is the command that asks it, "go" or "relate"."""

    kind: str
    question: Question
    why: str


def follow_ups(question: Question, body: dict, left: float) -> list[FollowUp]:
    """What to ask next when a question is not settled (`body`: its final verdict's), with `left`
    runs still to spend. What suggested a question was the runs already made, so it can only
    settle on runs still to come, which is how `go` settles anything."""
    low, high = body.get("from"), body.get("to")
    if body["verdict"] not in ("none fits", "inconclusive") or low is None or (
        question.kind == "table" or question.extra.get("every")):  # fmt: skip
        return []
    misses = body.get("misses") or {"kind": None}
    left, kind, out = min(left, 1e6), misses["kind"], []  # 1e6: only minutes were set
    whole_numbers = question.step == 1.0
    if kind == "classes" and whole_numbers and left >= A_CLASS * misses["modulus"]:
        m = misses["modulus"]
        for r in range(m):
            named = {0: "even", 1: "odd"}[r] if m == 2 else f"{r}-mod-{m}"
            out.append(_narrowed(
                question, named, (low + (r - low) % m, high, float(m)),
                f"{named.replace('-', ' ')} settings", f"the misses go with x modulo {m}",
            ))  # fmt: skip
    elif kind == "end" and question.range is not None:
        kept = misses["kept"]
        span = (*kept, question.range[2]) if len(question.range) == 3 else tuple(kept)
        out.append(_narrowed(
            question, "part", span, f"{question.x} from {kept[0]:.12g} to {kept[1]:.12g}",
            f"{misses['law']} fits this part of the range",
        ))  # fmt: skip
    elif body.get("exact") and whole_numbers and kind != "one setting":
        out.append(_ties(question, low, high, left))
        there, seen = int(high - low) + 1, len(body.get("measured") or [])
        if there <= MOST and 0 < there - seen <= left / 2:
            asked = replace(
                question, id=f"{question.id}.every", extra={**question.extra, "every": True},
                title=f"{question.heading()} (every setting)", range=(low, high),
                confirm_at=(),
            )  # fmt: skip
            out.append(FollowUp("go", asked, (
                "it repeats exactly, and what is left pays for a run at every setting there is"
            )))  # fmt: skip
    return [f for f in out if f is not None]


def _ties(question: Question, low: float, high: float, left: float) -> FollowUp | None:
    """Which setting tells about which other: the first settings of the range, and on them what is
    tied to what at the ones that follow."""
    fit = [low + i for i in range(int(min(46, left // 3, (high - low) // 2)))]
    if low < 1 or len(fit) < 12:
        return None
    pool = [fit[-1] + 1 + i for i in range(int(min(82, left // 2, high - fit[-1])))]
    if len(pool) < 8:
        return None
    asked = replace(
        question, id=f"{question.id}.relations", fit_at=tuple(fit), heldout_pool=tuple(pool),
        confirm_at=(), range=None, repeats=1, max_runs=float(left),
    )  # fmt: skip
    return FollowUp("relate", asked, "it repeats exactly, and no law here gives it exactly")


def _narrowed(
    question: Question, name: str, span: tuple, which: str, why: str
) -> FollowUp | None:  # fmt: skip
    """The question asked of the settings in `span` only (lowest, highest and a step, if any);
    None when they are too few to ask anything of."""
    spec = {k: v for k, v in question.to_dict().items()
            if k not in ("fit_at", "heldout_pool", "confirm_at")}  # fmt: skip
    title = f"{question.heading()} ({which})"
    try:
        asked = Question.from_dict(
            {**spec, "id": f"{question.id}.{name}", "title": title, "range": list(span)}
        )
    except QuestionError:
        return None
    settings = (asked.top() - asked.range[0]) / asked.step if asked.step else math.inf
    return FollowUp("go", asked, why) if settings >= 6 else None
