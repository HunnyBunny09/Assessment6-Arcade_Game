import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in ("shared", "harness"):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))
os.environ.setdefault("LOG_TO_FILE", "0")
