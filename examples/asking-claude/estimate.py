"""How many words does Claude say are in a list, when it may not count them?"""

import random
import re

from claude import ask

MODEL = "claude-haiku-5-5"
WORDS = (
    "apple river stone cloud table horse paper light green bread chair ocean plant sugar metal "
    "glass music tiger lemon shirt wheel brick candle forest button garden mirror pocket rabbit "
    "silver spider ticket valley window basket butter camera carpet cheese coffee cotton dragon "
    "engine feather finger flower hammer island jacket kitten ladder magnet monkey needle orange"
).split()


def run(n, seed):
    rng = random.Random(f"estimate:{n}:{seed}")
    words = " ".join(rng.choice(WORDS) for _ in range(n))
    told = ask(
        "Do not count. At a glance, about how many words are in the list below? Answer with one "
        f"number and nothing else.\n\n{words}", MODEL, 200, thinking={"type": "disabled"},
    )  # fmt: skip
    out = {"cost": told.cost, "read": told.read, "written": told.written,
           "thought": told.thought, "stopped": told.stopped}  # fmt: skip
    found = re.findall(r"\d[\d,]*", told.text)
    if len(found) != 1 or not float(found[0].replace(",", "")) > 0:
        return {**out, "y": None, "note": f"it said {told.text[:60]!r}"}
    return {**out, "y": float(found[0].replace(",", ""))}
