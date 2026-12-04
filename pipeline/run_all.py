"""Run the corridor pipeline in order. Every step is idempotent and reads cached raw downloads from data/raw/.

    .venv\Scripts\python.exe pipeline\run_all.py            # everything
    .venv\Scripts\python.exe pipeline\run_all.py zones      # only the named steps (in pipeline order)
"""
from __future__ import annotations

import importlib
import sys
import time

# zones before buildings: buildings gets its comuna column from it
STEPS = ("corridor", "zones", "buildings", "landmarks")


def main(argv: list[str]) -> int:
    wanted = [s for s in STEPS if not argv or s in argv]
    unknown = [a for a in argv if a not in STEPS]
    if unknown:
        print("unknown step(s):", ", ".join(unknown), "- choose from", ", ".join(STEPS))
        return 2
    for name in wanted:
        t = time.time()
        print(f"== {name}")
        importlib.import_module(name).run()
        print(f"   {name} done in {time.time() - t:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
