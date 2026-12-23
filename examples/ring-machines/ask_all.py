"""Ask `lab relate` of every fresh system, one after another, into this example's own lab/.

python ask_all.py            the registered run (README.md, "Predictions")
"""

import sys
from pathlib import Path

from research_loop import cli

HERE = Path(__file__).resolve().parent
FRESH = (
    "ring7",
    "trio2",
    "trio3",
    "digits12",
    "digits15",
    "collatz",
    "fibonacci",
    "totient",
    "rule45",
    "rule54",
    "rule106",
)
TARGETS = [
    138,
    139,
    141,
    142,
    148,
    150,
    156,
    157,
    161,
    173,
    201,
    205,
    207,
    218,
    256,
    260,
    261,
    262,
    263,
    267,
    271,
    272,
    273,
    290,
]  # random.Random(20261223).sample of 131 to 300

if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    asked = ",".join(map(str, TARGETS))
    for name in FRESH:
        print(f"== {name}", file=sys.stderr, flush=True)
        done = cli.main(["relate", str(HERE / "questions" / f"{name}.toml"), "--targets", asked,
                         "--check", "--lab", str(HERE / "lab")])  # fmt: skip
        if done:
            sys.exit(done)
