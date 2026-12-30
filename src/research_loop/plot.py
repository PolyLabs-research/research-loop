"""One small chart for a report, as an SVG file: what was measured, and what is said of y over the
range. No plotting library is needed, and it follows the reader's light or dark theme.

The measured values and what is said of y are also in the report's tables."""

from __future__ import annotations

import math
from collections.abc import Sequence
from html import escape
from itertools import pairwise

WIDTH, HEIGHT = 760, 420
LEFT, RIGHT, TOP, BOTTOM = 78, 20, 62, 54

STYLE = """
.s{fill:#ffffff}.t{fill:#191919}.u{fill:#666666}.g{stroke:#e6e6e6}.b{fill:#257de0;fill-opacity:.14}
.l{stroke:#257de0}.n{stroke:#8a8a8a}.k{fill:#257de0}.d{fill:#f47230}.e{stroke:#f47230}.r{stroke:#ffffff}
.o{fill:#ffffff;stroke:#f47230}.x{stroke:#8a8a8a}.a{fill:#ffffff;stroke:#8a8a8a}
@media (prefers-color-scheme:dark){.s{fill:#191919}.t{fill:#efefef}.u{fill:#9c9c9c}
.g{stroke:#333333}.b{fill:#338ced;fill-opacity:.22}.l{stroke:#338ced}.k{fill:#338ced}
.d{fill:#e76624}.e{stroke:#e76624}.r{stroke:#191919}.o{fill:#191919;stroke:#e76624}
.a{fill:#191919}}
text{font:13px system-ui,-apple-system,'Segoe UI',sans-serif}
"""


def ticks(low: float, high: float, log: bool, most: int = 8) -> list[float]:
    """Round numbers over an axis: 1, 2, 5 times powers of ten on a log one."""
    if not (math.isfinite(low) and math.isfinite(high)) or high <= low:
        return [low]
    if log:
        first, last = math.floor(math.log10(low)), math.ceil(math.log10(high))
        for within in ((1, 2, 5), (1, 3), (1,)):
            out = [m * 10.0**k for k in range(first, last + 1) for m in within]
            out = [v for v in out if low * 0.999 <= v <= high * 1.001]
            if 2 <= len(out) <= most:
                return out
        if len(out) > most:
            return out[:: math.ceil(len(out) / most)]
        # less than one round number across: ticks as on a plain axis
    rough = (high - low) / (most - 2)
    size = 10.0 ** math.floor(math.log10(rough))
    step = next(m * size for m in (1, 2, 5, 10) if m * size >= rough)
    start = math.ceil(low / step - 1e-9)
    return [k * step for k in range(start, math.floor(high / step + 1e-9) + 1)]


def _number(value: float, figures: int = 10) -> str:
    if value == 0:
        return "0"
    if abs(value) >= 1e6 or abs(value) < 1e-3:
        digits, power = f"{value:.{figures - 1}e}".split("e")
        digits = digits.rstrip("0").rstrip(".") if "." in digits else digits
        return f"{digits}e{int(power)}"
    return f"{float(f'{value:.{figures - 1}e}'):,.10g}"


def _numbers(values: Sequence[float]) -> list[str]:
    """The labels of an axis, in as few figures as tell each tick from the next."""
    values = list(values)
    apart = min((abs(b - a) for a, b in pairwise(values)), default=0.0)
    for figures in range(1, 11):
        told = [_number(v, figures) for v in values]
        off = [abs(float(s.replace(",", "")) - v) for s, v in zip(told, values, strict=True)]
        if max(off, default=0.0) <= 1e-3 * apart:
            return told
    return [_number(v) for v in values]


def fitted_in(text: str, room: float, bold: bool = False) -> str:
    """A text as far as it fits into so many pixels, by whole words, with "…" where it was cut."""
    most = max(int(room / (7.3 if bold else 6.9)), 4)
    if len(text) <= most:
        return text
    cut = text[: most - 1] if text[most - 1] == " " else text[: most - 1].rpartition(" ")[0]
    return f"{(cut if len(cut) > most // 2 else text[: most - 1]).rstrip(' ,;:(')}…"


def chart(
    band: Sequence[dict], points: Sequence[dict], *, x: str, y: str, title: str, said: str,
    log_x: bool, log_y: bool, failed: Sequence[float] = (), apart: dict | None = None,
    more: str = "", open: Sequence[tuple[float, float]] = (),
) -> str:  # fmt: skip
    """`band`: {"x", "y", "low", "high"} along the range (without "low" and "high" a line alone is
    drawn); `points`: {"x", "y", "low", "high", "last"} for each measured setting (`last`: one kept
    aside for a last test; `fresh`: measured to try the answer). `said` names the band in the
    legend; `failed` are the settings where runs gave no number, and `apart` {"x", "y"} the setting
    left out. `more` goes after the name of y. `open`: the stretches in which nothing is said; a
    dashed line crosses them."""
    fitted = all("low" in b for b in band)
    band = [b for b in band if all(math.isfinite(v) for v in b.values())]
    points = [p for p in points if math.isfinite(p["y"])]
    xs = [b["x"] for b in band] + [p["x"] for p in points]
    failed = [x for x in failed if x > 0 or not log_x]
    if apart and math.isfinite(apart["y"]) and (apart["y"] > 0 or not log_y):
        points = [*points, {**apart, "low": apart["y"], "high": apart["y"], "left": True}]
    ys = [p[k] for p in points for k in ("y", "low", "high")] + [b["y"] for b in band]
    if len(set(xs)) < 2:
        return ""
    # the band may be far wider than anything measured: it is cut off, not allowed to set the scale
    ys = [v for v in ys if math.isfinite(v) and (v > 0 or not log_y)]
    if not ys:
        return ""
    fx, fy = (math.log10 if log else float for log in (log_x, log_y))
    x0, x1 = min(map(fx, [*xs, *failed])), max(map(fx, [*xs, *failed]))
    y0, y1 = min(map(fy, ys)), max(map(fy, ys))
    size = max(abs(y0), abs(y1))  # (what the arithmetic leaves of a level y, or of a 0, is none)
    spread = y1 - y0 if y1 - y0 > max(1e-12 * size, 1e-100) else 0.0
    room = 0.08 * (spread or (1.0 if log_y or size < 1e-100 else size))
    y0, y1 = y0 - room, y1 + room
    exact = all(p["low"] == p["high"] for p in points)
    there = (
        ("a last test", any(p.get("last") for p in points)),
        ("fresh runs", any(p.get("fresh") for p in points)),
        ("left out", bool(apart)), ("no number", bool(failed)),
    )  # fmt: skip
    legend, rows = _legend(
        said if band else "", fitted, exact, [text for text, is_ in there if is_]
    )
    top, height = TOP + 20 * (rows - 1), HEIGHT + 20 * (rows - 1)
    wide, tall = WIDTH - LEFT - RIGHT, height - top - BOTTOM

    def px(v: float) -> float:
        return LEFT + 10 + (fx(v) - x0) / (x1 - x0) * (wide - 20)

    def py(v: float) -> float:
        at = fy(v) if v > 0 or not log_y else y0
        return top + (1 - (min(max(at, y0), y1) - y0) / (y1 - y0)) * tall

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" role="img" '
        f'aria-label="{escape(title)}">',
        f"<style>{STYLE}</style>",
        f'<rect class="s" width="{WIDTH}" height="{height}"/>',
    ]
    back = (lambda v: 10.0**v) if log_y else float
    marks = ticks(back(y0), back(y1), log_y, 7)
    for v, label in zip(marks, _numbers(marks), strict=True):
        out.append(f'<line class="g" x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{py(v):.1f}" '
                   f'y2="{py(v):.1f}"/>')  # fmt: skip
        out.append(f'<text class="u" x="{LEFT - 8}" y="{py(v) + 4:.1f}" text-anchor="end">'
                   f"{label}</text>")  # fmt: skip
    back = (lambda v: 10.0**v) if log_x else float
    marks = ticks(back(x0), back(x1), log_x, 9)
    for v, label in zip(marks, _numbers(marks), strict=True):
        out.append(f'<text class="u" x="{px(v):.1f}" y="{height - BOTTOM + 20}" '
                   f'text-anchor="middle">{label}</text>')  # fmt: skip
    at = lambda b: f"{px(b['x']):.1f},{py(b['y']):.1f}"  # noqa: E731
    parts, before = _parts(band, open), None
    for part in parts:
        middle = " ".join(map(at, part))
        if not fitted:
            out.append(f'<polyline class="n" fill="none" stroke-width="1.5" points="{middle}"/>')
            continue
        upper = [f"{px(b['x']):.1f},{py(b['high']):.1f}" for b in part]
        lower = [f"{px(b['x']):.1f},{py(b['low']):.1f}" for b in reversed(part)]
        out.append(f'<polygon class="b" points="{" ".join([*upper, *lower])}"/>')
        if before is not None:
            out.append('<polyline class="l" fill="none" stroke-width="1.5" stroke-dasharray="3 5" '
                       f'points="{at(before)} {at(part[0])}"/>')  # fmt: skip
        out.append(f'<polyline class="l" fill="none" stroke-width="2" stroke-linejoin="round" '
                   f'points="{middle}"/>')  # fmt: skip
        before = part[-1]
    for p in points:
        cx, cy = px(p["x"]), py(p["y"])
        out.append(f'<line class="e" stroke-width="1.5" x1="{cx:.1f}" x2="{cx:.1f}" '
                   f'y1="{py(p["low"]):.1f}" y2="{py(p["high"]):.1f}"/>')  # fmt: skip
        if p.get("fresh"):
            out.append(f'<path class="o" stroke-width="2" d="{_diamond(cx, cy)}"/>')
            continue
        look = 'class="a" stroke-width="2" r="4"' if p.get("left") else (
            'class="o" stroke-width="2" r="4"' if p.get("last") else
            'class="d r" stroke-width="1.5" r="4.5"')  # fmt: skip
        out.append(f'<circle {look} cx="{cx:.1f}" cy="{cy:.1f}"/>')
    for at in failed:
        cx, cy = px(at), height - BOTTOM - 6
        out.append(f'<path class="x" stroke-width="2" d="M{cx - 4:.1f} {cy - 4}l8 8m0 -8l-8 8"/>')
    x_more, more = " (log scale)" * log_x, more + " (log scale)" * log_y
    # each is centred on its axis: the room it has is twice that to the nearer edge
    x = fitted_in(x, 2 * (RIGHT + wide / 2) - 6.9 * len(x_more)) + x_more
    y = fitted_in(y, 2 * min(top + tall / 2, BOTTOM + tall / 2) - 6.9 * len(more)) + more
    title = fitted_in(title, WIDTH - LEFT - 8, bold=True)
    out += [
        f'<text class="t" x="{LEFT}" y="20" font-weight="600">{escape(title)}</text>',
        *legend,
        f'<text class="u" x="{LEFT + wide / 2:.0f}" y="{height - 12}" text-anchor="middle">'
        f"{escape(x)}</text>",
        f'<text class="u" transform="translate(16 {top + tall / 2:.0f}) rotate(-90)" '
        f'text-anchor="middle">{escape(y)}</text>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"


def _parts(band: Sequence[dict], open: Sequence[tuple[float, float]]) -> list[list[dict]]:
    """The band on either side of each stretch in which nothing is said."""
    out, rest = [], list(band)
    for low, high in sorted(open):
        out.append([b for b in rest if b["x"] <= low])
        rest = [b for b in rest if b["x"] >= high]
    return [part for part in (*out, rest) if part]


def _diamond(x: float, y: float, size: float = 5.0) -> str:
    return f"M{x:.1f} {y - size:.1f}l{size} {size}l{-size} {size}l{-size} {-size}z"


def _legend(said: str, fitted: bool, exact: bool, others: Sequence[str]) -> tuple[list[str], int]:
    """The legend, and how many rows it takes."""
    marks = {"a last test": 'class="o" stroke-width="2" r="4"',
             "left out": 'class="a" stroke-width="2" r="4"'}  # fmt: skip
    told = "measured" if exact else "measured ± 2 s.e." if len(others) > 1 else (
        "measured, ± 2 standard errors")  # fmt: skip
    wide = lambda text: int(6.2 * len(text)) + 20  # noqa: E731
    at, row, out = LEFT, 43, []
    if said:
        if fitted:
            out.append(f'<rect class="b" x="{at}" y="{row - 11}" width="20" height="14"/>')
        look = 'class="l" stroke-width="2"' if fitted else 'class="n" stroke-width="1.5"'
        out.append(f'<path {look} d="M{at} {row - 4}h20"/>')
        out.append(f'<text class="u" x="{at + 26}" y="{row}">{escape(said)}</text>')
        at += 26 + wide(said)
        if at + sum(16 + wide(text) for text in (told, *others)) > WIDTH:
            at, row = LEFT, row + 20
    for text in (told, *others):
        if text == "fresh runs":
            out.append(f'<path class="o" stroke-width="2" d="{_diamond(at + 5, row - 4)}"/>')
        elif text == "no number":
            out.append(f'<path class="x" stroke-width="2" d="M{at + 1} {row - 8}l8 8m0 -8l-8 8"/>')
        else:
            look = marks.get(text, 'class="d" r="4.5"')
            out.append(f'<circle {look} cx="{at + 5}" cy="{row - 4}"/>')
        out.append(f'<text class="u" x="{at + 16}" y="{row}">{text}</text>')
        at += 16 + wide(text)
    return out, 1 + (row > 43)
