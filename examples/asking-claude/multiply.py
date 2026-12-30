"""How much does Claude write to multiply two numbers of so many digits?"""

import random
import re

from claude import ask

MODEL, MOST = "claude-haiku-5-5", 32_000


def run(digits, seed):
    rng = random.Random(f"multiply:{digits}:{seed}")
    a, b = (rng.randrange(10 ** (digits - 1), 10**digits) for _ in range(2))
    told = ask(
        f"Multiply these two numbers and give the exact product.\n\n{a} × {b}\n\nEnd with a line "
        "that has the product on it and nothing else.", MODEL, MOST,
    )  # fmt: skip
    out = {"cost": told.cost, "read": told.read, "written": told.written,
           "thought": told.thought, "stopped": told.stopped}  # fmt: skip
    if told.stopped != "end_turn":  # cut off, or refused: how much it would have written is unknown
        why = f"it ended with {told.stopped} after {told.written} tokens"
        return {**out, "y": None, "note": why}
    last = re.sub(r"[^\d]", "", told.text.strip().splitlines()[-1]) if told.text.strip() else ""
    return {**out, "y": told.written, "right": last == str(a * b)}
