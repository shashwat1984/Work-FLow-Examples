"""Run every example, or only the ones you name.

    python run_all.py                          # all 18
    python run_all.py "Foundational-Routing"   # one
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent


def main() -> int:
    available = sorted(p.parent.name for p in ROOT.glob("*/main.py"))
    wanted = sys.argv[1:] or available
    unknown = [name for name in wanted if name not in available]
    if unknown:
        print("Unknown example(s):", ", ".join(unknown))
        print("Available:\n  " + "\n  ".join(available))
        return 2
    failed = []
    for name in wanted:
        print(f"\n{'=' * 78}\n{name}\n{'=' * 78}", flush=True)
        if subprocess.run([sys.executable, "main.py"], cwd=ROOT / name).returncode:
            failed.append(name)
    print(f"\n{len(wanted) - len(failed)} of {len(wanted)} examples finished successfully.")
    if failed:
        print("Failed:", ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
