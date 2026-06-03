"""Run all homepage update steps in order."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [
    "update_scholar.py",
    "update_deakin.py",
    "build_site.py",
]


def main() -> int:
    for script in SCRIPTS:
        path = PROJECT_ROOT / "scripts" / script
        print(f"Running {path.name}...")
        completed = subprocess.run([sys.executable, str(path)], cwd=PROJECT_ROOT)
        if completed.returncode != 0:
            return completed.returncode
    print("Homepage update complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
