"""Makes every example package importable in tests and forces offline mode."""

import os
import sys
from pathlib import Path

os.environ["LLM_MODE"] = "offline"  # tests must never spend money

ROOT = Path(__file__).parent
for main_file in ROOT.glob("*/main.py"):
    sys.path.insert(0, str(main_file.parent))
