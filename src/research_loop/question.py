"""A question the loop answers: "how does y depend on x", for an experiment somebody can run.

A question file names the experiment, the settings x the fit may see, and the pool that
held-out settings are chosen from:

    id = "boil-time"
    x = "volume (ml)"                # names, for the report
    y = "time to boil (s)"
    fit_at = [100, 150, 200, 300, 400, 500, 700]
    heldout_pool = [1000, 1500, 2000, 3000]
    repeats = 5                      # runs at each x

    [experiment]
    kind = "function"                # function | command | table | manual
    function = "experiment.py:run"   # run(x, seed) -> a number

Files that an experiment reads, and that `lab go` cannot see it reading, are named in
`[experiment] files = ["params.json"]`: when one of them changes, runs made before are checked
before they are used again.

The four kinds of experiment (`research_loop.experiment`):

    function   a Python function `run(x, seed)` in a file beside the question
    command    any program: `command = "python sim.py --size {x} --seed {seed}"`, which prints
               the number (or a JSON object with "y") as its last line
    table      measurements already made: `table = "data.csv"`, `x_column`, `y_column`, and
               optionally `y_err_column` and `x_err_column` (errors in x are carried into
               y through each law's slope). Without `fit_at`, the largest quarter of the x
               values and every fourth of the rest are held out
    manual     a person runs it. The loop says what to measure and waits; results go into a
               CSV, and asking again carries on

`data` says what a run gives. "values" (the default): a number. "successes": successes out of
trials, the experiment returning True or False (one trial) or {"y": successes, "trials": n};
the laws are then for the probability of a success (Kepler's probability laws by default).
"counts": events over an exposure, the experiment returning a count or {"y": count,
"exposure": e} (1 by default); the laws are for the rate. Counts and successes are fitted by
binomial or Poisson likelihood, with the extra variation between runs estimated from the runs
(kepler.tallies). A table gives them with `trials_column` or `exposure_column`. A count says how
often only beside what it was counted in: give every run's exposure, or none.

Runs that cost money can say how much: with `cost = "$"` in [experiment] every run has to return
{"y": ..., "cost": ...}, and `lab go --spend 5` then plans by the price of a run at each setting, as
it does by the time a run takes for `--minutes`, and begins none once the 5 are spent.

`robust = true` makes each setting's value a Huber location with one scale shared by every
setting (kepler.runs), so that a run that goes wild does not drag its setting's value or
inflate the errors. It needs repeated runs.

`scatter` says how the runs are taken to scatter. "varying", the default for values, lets them
scatter differently from setting to setting: a run's variance is a power of its setting's mean,
fitted to the runs (kepler.runs, `varying`). "pooled" takes one variance for every setting on
the fit scale; its errors are too long where the runs agree closely and too short where they do
not, and a true law then fails its held-out test at the noisy end. The report says after every
round whether the runs scatter alike. Robust summaries are pooled (Kepler has no varying form
of them), so `robust = true` makes "pooled" the default, and asking for both is an error.

`groups = ["square", "hexagon"]` asks the question of several groups (lattices, materials,
instruments) and then which of the law's constants the groups share. The experiment is told
the group: a function is called as `run(x, seed, group)`, a command has `{group}` in it, a table
has a `group_column`, and a person is asked for one results file per group. Each group is asked
The law is found from all the groups at once: each law is fitted to every group, with
constants of its own in each, and judged by one test over every group's held-out settings, so
that the groups' evidence adds up (`research_loop.joint`). `pool_groups = false` asks each
group as a question of its own instead, `<id>.<group>`. Either way, with one law for every
group, the law is then fitted across the groups with each pattern of shared constants and the
ties are tested (kepler.groups; `research_loop.groups`). Pooled, `max_runs` is for all the
groups together. For that comparison the law is written about a point inside the data, the
middle of the settings unless `compare_at` names another, so that the groups' level is compared
where they were measured and not at x = 1 or x = 0.

`summary = "median"` summarises each setting by the median of its runs, with its own error
from its runs (Maritz and Jarrett), pooled over the settings by a variance that follows the
setting's value, as the scatter of means is (kepler.runs, "Medians"): for skewed runs, runs
with a far tail, or whole-number outcomes such as times counted in steps. The median is the
same on either scale. It needs 10 runs at a setting at least; Kepler's benchmark/medians.py
measured its tests honest from 10 runs up, a little cold. Groups with medians are asked one by
one and their constants not compared.

`tolerance = 0.05` says how close is close enough. A law is named "found" only when it passes
its held-out test exactly; with many runs a law that is right to within a few percent fails
that test, and the verdict is "none fits". Every verdict records how close each law's recorded
predictions came to the held-out settings' true values: each setting's own runs say where its
true value lies, at every setting at once with 95% confidence, and a law's bound is its miss
plus that (research_loop.analysis.closeness_of). With a tolerance set, when no law passes, the
closest law whose bound is inside it is named with the verdict "approximate". It is for values
with plain means.

`confirm_at = [6000]` keeps settings aside for a last test. The loop neither fits them nor plans
with them; when a law has been named, every law still eligible, refitted to all the data, writes
its prediction there, and only then are they measured. The law is "found" when it passes there
too. Choose the setting you want to use the law at, or the furthest you can afford: when the
true law is not among those asked about, a wrong one often passes over the range it was tested
in, and goes wrong soon after (docs/missing-law.md). It costs one setting's runs and applies to
a question asked of one group, or of each group on its own.

`range = [8, 512]` says which settings `lab go` may choose: any between the two, whole numbers when
both ends are. A third number is a step: `range = [4, 100, 2]` allows 4, 6, 8 and so on, and
`range = [1, 20, 0]` any number, as for a length or a time whose ends are whole. `fit_at`
and `heldout_pool` may then be left out: seven settings over the lower part of the range are fitted
first, and five beyond them held out. Without a range `lab go` uses the settings that the question
names, and no others. The setting it keeps for its last test is the furthest there is, or those in
`confirm_at`. (When no law fits, and y is told by straight lines from one setting to the next, these
have to reach the furthest too: it is measured like any other, and the last test lies between them.)

What you expect can be written down before anything is measured. `lab go` then scores it with its
answer, whichever way it comes out (`research_loop.expect`):

    [[expect]]
    says = "it grows with the area: as the square of the side"
    law = "power"

    [[expect]]
    says = "the exponent is 2"
    constant = "b"                       # of the law that is named
    at_least = 1.9
    at_most = 2.1

    [[expect]]
    says = "about 1,500 steps for a side of 50"
    at = 50                              # what y is said to be there
    at_least = 1000
    at_most = 2000

Everything else has a default (see `Question`). Paths are taken from the question file's own
directory. A key that is no part of a question is kept as a note, and said (`Question.astray`),
since it may be a slip of the pen.
"""

from __future__ import annotations

import csv
import difflib
import math
import re
import tomllib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path

from kepler import GROWTH_LAWS, LAWS, PROBABILITY_LAWS

from research_loop import expect
from research_loop import own_laws as own
from research_loop.curves import TAKEN as CURVES

KINDS = ("function", "command", "table", "manual")
SPACES = ("auto", "linear", "log")
DATA = ("values", "successes", "counts")
SCATTER = ("pooled", "varying")
SUMMARY = ("mean", "median")


def scale_of(low: float, high: float, step: float | None = None) -> tuple[Callable, Callable]:
    """(at, back): where a setting lies on the scale that a range is divided on, and the way back.
    The logarithm when the range begins above zero. When it begins at zero, one that is even close
    to it and logarithmic further out, so that settings halve on the way there: much of what a dose
    or a waiting time does, it does early. And x itself when zero lies inside the range."""
    if low > 0:
        return math.log, math.exp
    if low < 0:
        return float, float
    unit = max(step or 0.0, high / 64)
    return (lambda x: math.asinh(x / unit)), (lambda u: unit * math.sinh(u))


def narrow(low: float, high: float) -> bool:
    """Whether a range is narrow beside where it lies, as the years 1950 to 2000 are."""
    near, far = sorted((abs(low), abs(high)))
    return low * high > 0 and far / near <= 1.5


def figures_in(low: float, high: float, parts: int) -> int:
    """How many figures a setting is written with in a range that is divided into so many parts:
    three; or, where the range is narrow beside where it lies, five, or as many as it takes for no
    two of them to come to the same."""
    if not narrow(low, high):
        return 3
    size = lambda v: math.floor(math.log10(v))  # noqa: E731
    return max(5, size(max(abs(low), abs(high))) - size((high - low) / parts) + 1)


def _with_range(values: dict) -> dict:
    """A question's fields with its `range` read, and its first settings chosen from it when it
    names none."""
    try:
        span = tuple(tidy(v) for v in values["range"])
        low, high, *step = span
        if len(step) > 1 or not low < high or (step and not step[0] >= 0):
            raise ValueError
    except (TypeError, ValueError):
        raise QuestionError(
            "range is two numbers, the lowest and the highest setting, or three with a step"
        ) from None
    values = {**values, "range": span}
    named = {"fit_at", "heldout_pool"} & set(values)
    if len(named) == 2:
        return values
    aside = [tidy(v) for v in values.get("confirm_at") or ()]
    if not step and float(low).is_integer() and float(high).is_integer():
        step = [1.0]
    step = [v for v in step if v]
    count = math.floor((high - low) / step[0] + 1e-9) + 1 if step else None
    if count is not None and count <= 1000:
        settings = [on_grid(low, i, step[0]) for i in range(count)]
    else:
        at, back = scale_of(low, high, step[0] if step else None)
        spread = [back(at(low) + (at(high) - at(low)) * i / 200) for i in range(201)]
        if step:
            settings = [on_grid(low, round((x - low) / step[0]), step[0]) for x in spread]
        else:
            figures = figures_in(low, high, 100)
            settings = [low, *(float(f"{x:.{figures}g}") for x in spread[1:-1]), high]
        settings = sorted({x for x in settings if low <= x <= high})
    fit, pool = split_range(settings, aside, scale_of(low, high, step[0] if step else None)[0])
    if named == {"fit_at"}:
        mine = {tidy(v) for v in values["fit_at"]}
        return {**values, "heldout_pool": [x for x in pool if x not in mine]}
    if named == {"heldout_pool"}:
        mine = {tidy(v) for v in values["heldout_pool"]}
        return {**values, "fit_at": [x for x in fit if x not in mine]}
    return {**values, "fit_at": fit, "heldout_pool": pool}


class QuestionError(ValueError):
    """A question file that cannot be asked as written."""


def step_of(spec: dict) -> float | None:
    """The step of a question's range (`Question.step`), from its fields as they were kept."""
    span = spec.get("range")
    if span is None:
        return None
    if len(span) == 3:
        return span[2] or None
    return 1.0 if all(float(v).is_integer() for v in span) else None


def tidy(value) -> float:
    """A setting to twelve figures: 17 steps of 0.1 are 1.7, and not 1.7000000000000002."""
    return float(f"{float(value):.12g}")


def as_asked(spec: dict) -> dict:
    """A question's fields for comparing it with another, its settings to twelve figures: those of
    an older entry may have more."""
    names = [k for k in ("fit_at", "heldout_pool", "confirm_at") if spec.get(k)]
    return {**spec, **{k: [tidy(v) for v in spec[k]] for k in names}}


def on_grid(low: float, steps: int, step: float) -> float:
    """The setting so many steps above the lowest. Six steps of 0.1 above -0.6 are 0, and not the
    1.1e-16 that the arithmetic leaves, which would be measured, or asked for, as a setting."""
    out = tidy(low + steps * step)
    return 0.0 if abs(out) < 1e-6 * step else out


def xkey(value) -> str:
    """One name for a setting however it was written: 40, 40.0 and "40" are the same x."""
    return repr(tidy(value))


def table_rows(
    path: Path,
    x_column: str,
    y_column: str,
    err_column: str | None,
    x_err_column: str | None = None,
    trials_column: str | None = None,
    exposure_column: str | None = None,
    group_column: str | None = None,
    group: str | None = None,
) -> list[dict]:
    """The rows of a table experiment: {"x", "y", "y_err", "x_err"}, in file order. A row whose y is
    empty or not a number is kept with y None (a measurement that failed). With a
    `group_column` every row carries its "group", and `group` keeps that group's rows only."""
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = _reader(f, delimiter)
        wanted = (
            x_column, y_column, err_column, x_err_column, trials_column, exposure_column,
            group_column,
        )  # fmt: skip
        missing = [c for c in wanted if c and c not in (reader.fieldnames or [])]
        if missing:
            there = ", ".join(repr(c) for c in reader.fieldnames or []) or "nothing: it is empty"
            hint = "; is it divided by semicolons?" if ";" in there and delimiter == "," else ""
            raise QuestionError(
                f"{path.name} has no column {', '.join(missing)} (its first line has {there}{hint})"
            )
        for n, row in enumerate(reader, 1):
            wrong = _too_many(row, n)
            if wrong:
                raise QuestionError(f"{path.name}: {wrong}")
            try:
                x = float(row[x_column])
            except (TypeError, ValueError):
                continue
            label = str(row[group_column]).strip() if group_column else None
            if group is not None and label != group:
                continue
            for column in (trials_column, exposure_column):
                if column and _number(row[y_column]) is not None and not _number(row[column]):
                    raise QuestionError(f"{path.name}: row {n} has a {y_column} and no {column}")
            rows.append(
                {
                    "x": x,
                    "group": label,
                    "y": _number(row[y_column]),
                    "y_err": _number(row.get(err_column)),
                    "x_err": _number(row.get(x_err_column)),
                    "trials": _number(row.get(trials_column)),
                    "exposure": _number(row.get(exposure_column)),
                }
            )
    return rows


def _reader(f, delimiter: str) -> csv.DictReader:
    """The rows of a file by the names in its first line, without the spaces around them."""
    reader = csv.DictReader(f, delimiter=delimiter)
    reader.fieldnames = [str(name).strip() for name in reader.fieldnames or []]
    return reader


def _too_many(row: dict, n: int) -> str | None:
    """What is wrong with a row that has more cells than the first line has names, for which
    the reader leaves the rest under None: 18,66 is read as 18."""
    if not any(str(cell).strip() for cell in row.get(None) or []):
        return None
    named = len(row) - 1
    return (f"row {n} has {named + len(row[None])} cells where the first line has {named}; if that "
            "is a decimal comma, write 18.66 for 18,66")  # fmt: skip


NO_NUMBER = ("", "-", "na", "n/a", "nan", "none", "null", "inf", "-inf", "failed", "missing")


def unreadable(path: Path, x_column: str, y_column: str) -> list[str]:
    """The values of a file that are neither numbers nor one of the usual ways to say that there is
    none ("12 cm", "1O"), each with its row."""
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    out = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(_reader(f, delimiter), 1):
            wrong = _too_many(row, n)
            if wrong:
                out.append(wrong)
                continue
            for column in (x_column, y_column):
                value = str(row.get(column) or "").strip()
                if _number(value) is None and value.lower() not in NO_NUMBER:
                    out.append(f"row {n}: {column} is {value!r}, which is not a number")
    return out


def _number(text) -> float | None:
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def split_table(xs: list[float]) -> tuple[list[float], list[float]]:
    """The default division of a table's x values: the largest quarter is held out (the
    longest extrapolation, so the hardest test), and every fourth of the rest."""
    xs = sorted(set(xs))
    top = max(1, len(xs) // 4)
    low, high = xs[:-top], xs[-top:]
    inside = [x for i, x in enumerate(low) if i % 4 == 2]
    return [x for x in low if x not in inside], inside + high


FEWEST = 5  # settings a range must hold: four to fit and one to hold out


def split_range(
    settings: list[float], aside: list[float] = (), at: Callable | None = None
) -> tuple[list[float], list[float]]:  # fmt: skip
    """The first settings for a question that gives a range and no settings: seven to fit, over the
    lower two fifths of it, and five to hold out beyond them, evenly spread on the range's scale
    (`at`; a log scale when they are all above zero). `settings` are the ones to choose from, in
    order; `aside` is left out of both."""
    at = at or (math.log if settings[0] > 0 else float)
    clear = 0.05 * (at(settings[-1]) - at(settings[0]))  # not right beside a setting kept aside
    settings = [x for x in settings if all(abs(at(x) - at(v)) > clear for v in aside)]
    if len(settings) < FEWEST:
        raise QuestionError(
            f"range holds only {len(settings)} settings: at least {FEWEST} are needed"
        )
    low, high = settings[0], settings[-1]

    def nearest(part: float) -> float:
        want = at(low) + part * (at(high) - at(low))
        return min(settings, key=lambda x: (abs(at(x) - want), x))

    fit = sorted({nearest(0.4 * i / 6) for i in range(7)})
    if len(fit) < 4 or fit[-1] == high:  # few settings near the low end: start with the first ones
        fit = settings[: max(4, min(7, len(settings) // 2))]
    held = {high, *(nearest(0.4 + 0.12 * i) for i in range(1, 5))}
    return fit, sorted(x for x in held if x > fit[-1])


@dataclass(frozen=True)
class Question:
    id: str
    fit_at: tuple[float, ...]
    heldout_pool: tuple[float, ...]
    experiment: dict
    title: str = ""
    x: str = "x"
    y: str = "y"
    repeats: int = 5  # runs at each x (a table has as many as it has rows)
    heldout_per_round: int = 3
    laws: tuple[str, ...] | None = None  # None: the library for the data (below)
    # laws of the question's own, by name: {"formula", "start", ...} (research_loop.own_laws).
    # `laws` names the ones to ask, beside any from the library
    own_laws: dict = field(default_factory=dict)
    space: str = "auto"  # fit space: log when every value is positive, else linear
    max_rounds: int = 2
    max_runs: float = math.inf  # runs of the experiment the whole question may spend
    # A candidate whose held-out test has p below this is rejected. 0.01, not 0.05: each round
    # tests every law again, and a true law wrongly rejected leaves room for a wrong one.
    alpha: float = 0.01
    # A law is named only when no rival as simple that also passed is this close in BIC. 10 ("very
    # strong" on Kass and Raftery's scale), not lattice-lab's 6 ("strong"): with honest error bars,
    # 6 let the loop name the wrong law for a true power law 2.9% of the time and for one run per
    # setting 2.1%; a study on development streams, run against a rule fixed beforehand, chose 10
    # (docs/decision-rule.md).
    decisive_bic: float = 10.0
    equivalence: float = 0.5  # a richer rival within +-50% of it everywhere does not block it
    contender_window: float = 10.0  # laws this close to the best BIC steer the planner
    min_points: int = 4  # settings needed before anything is fitted
    reproducible: bool = True  # the same x and seed give the same y: verify may run it again
    robust: bool = False  # Huber locations with a shared scale: for runs that can go wild
    # "varying": a run's variance follows its setting's mean; "pooled": one variance for every
    # setting on the fit scale. Left out, it is "varying" for values that are not summarised
    # robustly and "pooled" otherwise (see the module docstring)
    scatter: str | None = None
    # several groups asked the same question, and then which constants they share (see the
    # module docstring); empty for an ordinary question
    groups: tuple[str, ...] = ()
    # with groups: find the law from all the groups at once (research_loop.joint), each group
    # keeping constants of its own; false asks each group on its own (research_loop.groups)
    pool_groups: bool = True
    # a share of the value (0.05 is 5%): when no law passes its held-out test exactly, the law
    # whose recorded predictions provably came this close to every held-out setting's true value
    # is named, with the verdict "approximate" (see the module docstring); None asks for exact
    tolerance: float | None = None
    # "mean" (the default) or "median": what one setting's runs are summarised by (see the
    # module docstring)
    summary: str = "mean"
    # with groups: the x at which the groups' level is compared (the law is written about it,
    # so that its amplitude or offset is its value there); left out, the middle of the settings
    compare_at: float | None = None
    # settings kept aside for a named law's last test (see the module docstring); empty for none
    confirm_at: tuple[float, ...] = ()
    # the lowest and the highest setting `lab go` may choose, and a step when not every setting
    # between them is allowed (see the module docstring); None for those of the settings named above
    range: tuple[float, ...] | None = None
    # what is expected, written down before anything is measured (research_loop.expect)
    expect: tuple[dict, ...] = ()
    # "values" (a number per run), "successes" (successes out of trials per run; a yes/no outcome
    # is one trial) or "counts" (events over an exposure per run): see the module docstring
    data: str = "values"
    note: str = ""
    extra: dict = field(default_factory=dict)  # unknown keys, kept for the record (`astray`)

    def __post_init__(self) -> None:
        if self.laws is None:
            library = PROBABILITY_LAWS if self.data == "successes" else GROWTH_LAWS
            object.__setattr__(self, "laws", tuple(library))
        if self.scatter is None:
            varying = self.data == "values" and not self.robust
            object.__setattr__(self, "scatter", "varying" if varying else "pooled")
        wrong = own.problems(self.own_laws)
        if wrong:
            raise QuestionError("; ".join(wrong))
        try:
            own.register(self.own_laws)
        except ValueError as exc:
            raise QuestionError(str(exc)) from None
        problems = self.problems()
        if problems:
            raise QuestionError("; ".join(problems))

    def problems(self) -> list[str]:
        out: list[str] = []
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", self.id or ""):
            out.append(f"id {self.id!r} must be letters, digits, '.', '_' or '-'")
        kind = self.experiment.get("kind")
        if kind not in KINDS:
            out.append(f"[experiment] kind must be one of {KINDS} (got {kind!r})")
        needs = {"function": "function", "command": "command", "table": "table"}.get(kind)
        if needs and not self.experiment.get(needs):
            out.append(f"a {kind} experiment needs `{needs}`")
        if kind == "function" and ":" not in str(self.experiment.get("function", ":")):
            out.append("function is written 'file.py:name'")
        if self.money is not None:
            if not isinstance(self.money, str) or not self.money.strip():
                out.append('[experiment] cost names what runs are paid in, as cost = "$"')
            elif kind not in ("function", "command"):
                out.append("[experiment] cost is for an experiment that says what each run cost")
        for name in ("repeats", "heldout_per_round", "max_rounds", "min_points"):
            if getattr(self, name) < 1:
                out.append(f"{name} must be at least 1")
        if self.space not in SPACES:
            out.append(f"space must be one of {SPACES} (got {self.space!r})")
        if self.data not in DATA:
            out.append(f"data must be one of {DATA} (got {self.data!r})")
        if self.data != "values" and self.robust:
            out.append(
                "robust summaries are for values; counts and successes have their own errors"
            )
        if self.groups:
            bad = [g for g in self.groups if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", g)]
            if bad:
                out.append(f"group names must be letters, digits, '.', '_' or '-' (got {bad})")
            if len(self.groups) < 2 or len(set(self.groups)) != len(self.groups):
                out.append("groups needs at least two names, each once")
            if kind == "table" and not self.experiment.get("group_column"):
                out.append("a table asked of several groups needs `group_column`")
            if self.experiment.get("group") is not None:
                out.append("[experiment] group is set by the loop, one group at a time")
        if self.scatter not in SCATTER:
            out.append(f"scatter must be one of {SCATTER} (got {self.scatter!r})")
        elif self.scatter == "varying" and self.data != "values":
            out.append("scatter is for values; counts and successes have their own errors")
        elif self.scatter == "varying" and self.robust:
            out.append('scatter = "varying" does not go with robust = true')
        unknown = [law for law in self.laws if law not in LAWS]
        if unknown:
            out.append(f"unknown laws {unknown}; known: {', '.join(LAWS)}")
        several = [law for law in self.laws if law in LAWS and LAWS[law].variables != ("x",)]
        if several:
            out.append(f"laws {several} take several variables; a question asks about one")
        if not self.laws:
            out.append("laws is empty")
        unasked = [name for name in self.own_laws if name not in self.laws]
        if unasked:
            out.append(f"own laws {unasked} are defined but not named in `laws`")
        if self.own_laws and self.data != "values":
            out.append("own laws are for values; counts and successes use the library's laws")
        if not 0 < self.alpha < 1:
            out.append("alpha must be between 0 and 1")
        if self.summary not in SUMMARY:
            out.append(f"summary must be one of {SUMMARY} (got {self.summary!r})")
        elif self.summary == "median" and (self.data != "values" or self.robust):
            out.append("a median summary is for values, and is robust already (no robust = true)")
        elif self.summary == "median" and self.kind != "table" and self.repeats < 10:
            out.append("a median's error needs at least 10 runs at each setting (repeats >= 10)")
        if self.tolerance is not None and not 0 < self.tolerance < 1:
            out.append("tolerance is a share of the value, between 0 and 1 (0.05 is 5%)")
        if self.tolerance is not None and (self.data != "values" or self.robust):
            out.append("tolerance is for values with plain means")
        if not self.equivalence > 0:
            out.append("equivalence must be positive")
        keys = [xkey(v) for v in self.fit_at]
        if len(set(keys)) != len(keys):
            out.append("fit_at repeats a value")
        if len({xkey(v) for v in self.heldout_pool}) != len(self.heldout_pool):
            out.append("heldout_pool repeats a value")
        if set(keys) & {xkey(v) for v in self.heldout_pool}:
            out.append("a value cannot be both fitted and held out")
        aside = {xkey(v) for v in self.confirm_at}
        if len(aside) != len(self.confirm_at) or aside & {
            *keys, *(xkey(v) for v in self.heldout_pool)
        }:  # fmt: skip
            out.append("confirm_at names settings of its own, not in fit_at or heldout_pool")
        if self.range is not None:
            named = (*self.fit_at, *self.heldout_pool, *self.confirm_at)
            if not self.range[0] < self.range[1] or len(self.range) > 3 or (self.step or 1) <= 0:
                out.append("range is the lowest and the highest setting, and a step if need be")
            elif any(not self.range[0] <= x <= self.top() or self.snap(x) != x for x in named):
                out.append("range leaves out a setting that the question names")
        if self.confirm_at and self.groups and self.pool_groups:
            out.append("confirm_at is for one group at a time: set pool_groups = false")
        if len(self.fit_at) < self.min_points:
            out.append(f"fit_at needs at least min_points = {self.min_points} values")
        if not self.heldout_pool:
            out.append("heldout_pool is empty")
        if not self.max_runs > 0:
            out.append("max_runs must be positive")
        return out + expect.problems(self.expect, {*LAWS, *CURVES})

    @property
    def step(self) -> float | None:
        """The step of the range: the one given (none, if that is 0), or 1 when both its ends are
        whole numbers."""
        return step_of({"range": self.range})

    def snap(self, x: float) -> float:
        """The setting nearest to x that the range's step allows."""
        if self.step is None:
            return tidy(x)
        low = self.range[0]
        return on_grid(low, round((x - low) / self.step), self.step)

    def top(self) -> float:
        """The highest setting the range allows: with a step, the last one that is in it."""
        low, high = self.range[:2]
        if self.step is None:
            return float(high)
        return on_grid(low, math.floor((high - low) / self.step + 1e-9), self.step)

    def every_setting(self, most: int) -> list[float] | None:
        """Every setting the range allows, or None when there are more than `most`."""
        if self.step is None:
            return None
        low = self.range[0]
        count = round((self.top() - low) / self.step) + 1
        return [on_grid(low, i, self.step) for i in range(count)] if count <= most else None

    @property
    def kind(self) -> str:
        return self.experiment["kind"]

    @property
    def money(self) -> str | None:
        """What the runs say their cost in ("$"), where the experiment gives one."""
        return self.experiment.get("cost")

    @property
    def meter(self) -> str:
        """What the runs are weighed by beside their number, as the ledger calls it."""
        return "cost" if self.money else "seconds"

    def heading(self) -> str:
        return self.title or f"How does {self.y} depend on {self.x}?"

    def astray(self) -> list[str]:
        """What stands in the question's file and changes nothing there: keys that no question has,
        and keys of the question that came to stand under [experiment]."""
        own_keys, out = {f.name for f in fields(self)} - {"extra"}, []
        for key in self.extra:
            near = difflib.get_close_matches(key, own_keys, n=1)
            meant = f" (is {near[0]!r} meant?)" if near else ""
            out.append(f"{key!r} is no part of a question and changes nothing{meant}")
        for key in self.experiment:
            if key in own_keys:
                out.append(
                    f"{key!r} stands under [experiment], where it changes nothing: it belongs "
                    "above the file's first [table]"
                )
        return out

    def cost(self, values) -> float:
        """Runs of the experiment that measuring these settings takes. A table costs nothing:
        its measurements are already made."""
        return 0.0 if self.kind == "table" else float(self.repeats * len(list(values)))

    def to_dict(self) -> dict:
        data = asdict(self)
        data["fit_at"] = list(self.fit_at)
        data["heldout_pool"] = list(self.heldout_pool)
        data["confirm_at"] = list(self.confirm_at)
        if not self.confirm_at:  # a question without it reads as it did before there was one
            del data["confirm_at"]
        data["expect"] = [dict(e) for e in self.expect]
        if not self.expect:  # (as for confirm_at)
            del data["expect"]
        if self.range is None:
            del data["range"]
        else:
            data["range"] = list(self.range)
        data["laws"] = list(self.laws)
        data["groups"] = list(self.groups)
        data["max_runs"] = None if math.isinf(self.max_runs) else self.max_runs
        return data

    @property
    def group(self) -> str | None:
        """The group this question is asked of, when it is one group's part of a larger one."""
        return self.experiment.get("group")

    def for_group(self, group: str) -> Question:
        """One group's question: the same in everything, with the experiment told the group."""
        if group not in self.groups:
            raise QuestionError(f"{self.id} has no group {group!r}")
        return replace(
            self, id=f"{self.id}.{group}", groups=(), experiment={**self.experiment, "group": group}
        )

    @classmethod
    def from_dict(cls, data: dict, base: Path | None = None) -> Question:
        """`base`: the directory the experiment's paths are taken from. They are stored
        resolved, so a question means the same thing wherever it is asked from."""
        known = {f.name for f in fields(cls)} - {"extra"}
        experiment = dict(data.get("experiment") or {})
        if "id" not in data or not experiment:
            raise QuestionError("a question needs an id and an [experiment] table")
        values = {k: v for k, v in data.items() if k in known}
        values["extra"] = {
            **(data.get("extra") or {}),
            **{k: v for k, v in data.items() if k not in known and k != "extra"},
        }
        if base is not None:
            for key in ("table", "results", "cwd"):
                if experiment.get(key):
                    experiment[key] = str((base / experiment[key]).resolve())
            if experiment.get("files"):
                experiment["files"] = [str((base / f).resolve()) for f in experiment["files"]]
            if experiment.get("function") and ":" in experiment["function"]:
                file, _, name = experiment["function"].rpartition(":")
                experiment["function"] = f"{(base / file).resolve()}:{name}"
            if experiment.get("kind") == "command":
                experiment.setdefault("cwd", str(base.resolve()))
        values["experiment"] = experiment
        if experiment.get("kind") == "table" and experiment.get("table"):
            experiment.setdefault("x_column", "x")
            experiment.setdefault("y_column", "y")
            path = Path(experiment["table"])
            if not path.is_file():
                raise QuestionError(f"no table at {path}")
            rows = table_rows(
                path,
                experiment["x_column"],
                experiment["y_column"],
                experiment.get("y_err_column"),
                experiment.get("x_err_column"),
                experiment.get("trials_column"),
                experiment.get("exposure_column"),
                experiment.get("group_column"),
                experiment.get("group"),
            )
            names = [str(g) for g in data.get("groups") or []]
            if names and experiment.get("group_column"):
                rows = [r for r in rows if r["group"] in names]  # the groups asked about
            have = {xkey(r["x"]) for r in rows}
            if "fit_at" not in data:
                aside = {xkey(v) for v in values.get("confirm_at", [])}
                there = [tidy(r["x"]) for r in rows if xkey(r["x"]) not in aside]
                if len(set(there)) < values.get("min_points", cls.min_points):
                    slips = unreadable(path, experiment["x_column"], experiment["y_column"])
                    raise QuestionError(
                        f"{path.name} has readings at only {len(set(there))} settings"
                        + (f" that can be read: {slips[0]}" if slips else "")
                    )
                fit, held = split_table(there)
                if len(fit) < values.get("min_points", cls.min_points):  # few: hold out one
                    fit, held = sorted(set(there))[:-1], sorted(set(there))[-1:]
                values["fit_at"] = fit
                values.setdefault("heldout_pool", held)
            wanted = [
                *values.get("fit_at", []), *values.get("heldout_pool", []),
                *values.get("confirm_at", []),
            ]  # fmt: skip
            for name in names if experiment.get("group_column") else [None]:
                here = have if name is None else {xkey(r["x"]) for r in rows if r["group"] == name}
                absent = [v for v in wanted if xkey(v) not in here]
                if absent:
                    whose = "" if name is None else f" for group {name}"
                    raise QuestionError(f"{path.name} has no rows at x = {absent}{whose}")
        if values.get("range") is not None:
            values = _with_range(values)
        missing = [k for k in ("fit_at", "heldout_pool") if k not in values]
        if missing:
            raise QuestionError(
                f"missing {', '.join(missing)}: say which settings to use, or give "
                "range = [lowest, highest]"
            )
        try:
            for name in ("fit_at", "heldout_pool", "confirm_at"):
                values[name] = tuple(sorted(tidy(v) for v in values.get(name) or ()))
        except (TypeError, ValueError):
            raise QuestionError(
                "fit_at, heldout_pool and confirm_at are lists of numbers"
            ) from None
        if "laws" in values:
            values["laws"] = tuple(values["laws"])
        if "groups" in values:
            if isinstance(values["groups"], str) or not isinstance(values["groups"], list | tuple):
                raise QuestionError("groups is a list of names")
            values["groups"] = tuple(str(g) for g in values["groups"])
        if "expect" in values:
            if not isinstance(values["expect"], list | tuple):
                raise QuestionError("what is expected is written as [[expect]], one for each")
            values["expect"] = tuple(values["expect"])
        if values.get("max_runs") is None:
            values.pop("max_runs", None)
        numbers = (
            "alpha",
            "decisive_bic",
            "equivalence",
            "contender_window",
            "compare_at",
            "tolerance",
        )
        for name in numbers:
            if values.get(name) is not None:
                values[name] = float(values[name])
        return cls(**values)

    @classmethod
    def from_toml(cls, path: str | Path) -> Question:
        path = Path(path)
        try:
            data = tomllib.loads(path.read_text())
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise QuestionError(f"{path}: {exc}") from None
        return cls.from_dict(data, base=path.resolve().parent)
