"""One call of Claude as one run of an experiment: what it said, how much it wrote, what it cost.

It signs in as `ant auth login` did (PROFILE), or with a key from a file made for this and nothing
else (KEY), if there is one: not with a key from the environment, which may have been meant for
another purpose. PRETEND=1 in the environment puts a stand-in in Claude's place, which costs nothing
and knows nothing: for trying the whole of it out."""

from __future__ import annotations

import functools
import os
import random
import time
from pathlib import Path
from types import SimpleNamespace

from research_loop.question import QuestionError

KEY = Path("~/.config/research-loop/claude-key").expanduser()
PROFILE = "default"  # the name that `ant auth login` gives a sign-in when none is said
PRICES = {  # dollars for a million tokens read, and written (December 2026)
    "claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0), "claude-fable-5-2": (8.0, 40.0),
}  # fmt: skip
PATIENCE = 900.0  # seconds that a run waits for a service that is busy, before it counts as failed


@functools.cache
def client():
    import anthropic

    who = {"api_key": KEY.read_text().strip()} if KEY.is_file() else {"profile": PROFILE}
    try:
        return anthropic.Anthropic(**who, base_url="https://api.anthropic.com", max_retries=4)
    except anthropic.AnthropicError as exc:
        raise QuestionError(
            f"not signed in ({exc}): run `ant auth login`, or put a key that is only for this into "
            f"{KEY}, readable by you alone"
        ) from None


def ask(text: str, model: str, most: int, **more) -> SimpleNamespace:
    """What Claude answers: `text`, `read` and `written` (tokens, its thinking among the written),
    `thought` (those of its thinking alone), `stopped` (why it ended) and `cost` in dollars."""
    if os.environ.get("PRETEND"):
        return _pretend(text, model, most)
    import anthropic

    began, wait = time.monotonic(), 5.0
    while True:
        try:
            with client().messages.stream(
                model=model, max_tokens=most, messages=[{"role": "user", "content": text}], **more
            ) as stream:
                return _told(stream.get_final_message(), model)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError,
                anthropic.BadRequestError, anthropic.NotFoundError) as exc:  # fmt: skip
            # no key, no credit, or a request that is wrong: no run of this kind can be made
            raise QuestionError(f"Claude refuses the call: {exc}") from None
        except (anthropic.APIStatusError, anthropic.APIConnectionError):
            if time.monotonic() - began > PATIENCE:
                raise
            time.sleep(wait * random.uniform(0.7, 1.3))
            wait = min(2 * wait, 120.0)


def _told(message, model: str) -> SimpleNamespace:
    said = "".join(b.text for b in message.content if b.type == "text")
    used = message.usage
    read = used.input_tokens + (used.cache_creation_input_tokens or 0) + (
        used.cache_read_input_tokens or 0)  # fmt: skip
    thought = getattr(getattr(used, "output_tokens_details", None), "thinking_tokens", None)
    return SimpleNamespace(
        text=said, read=read, written=used.output_tokens, thought=thought,
        stopped=message.stop_reason, cost=price(model, read, used.output_tokens),
    )  # fmt: skip


def price(model: str, read: int, written: int) -> float:
    into, out = PRICES[model]
    return (into * read + out * written) / 1e6


def _pretend(text: str, model: str, most: int) -> SimpleNamespace:
    """A stand-in: it writes more for longer numbers, and guesses at lists."""
    rng = random.Random(text)
    words, read = text.split(), len(text) // 4
    if "×" in text:
        a, b = int(words[words.index("×") - 1]), int(words[words.index("×") + 1])
        n = len(str(a))
        written = int((40 + 22 * n**1.8) * rng.lognormvariate(0, 0.35))
        right = rng.random() < 1 / (1 + (n / 14) ** 5)
        said = f"Working.\n{a * b if right else a * b + 10 ** rng.randrange(1, n + 1)}"
    else:
        n = len(words) - 20
        written, said = 5, str(int(float(f"{1.4 * n**0.88 * rng.lognormvariate(0, 0.2):.2g}")))
    stopped = "end_turn" if written < most else "max_tokens"
    written = min(written, most)
    return SimpleNamespace(
        text=said, read=read, written=written, thought=None, stopped=stopped,
        cost=price(model, read, written),
    )  # fmt: skip
