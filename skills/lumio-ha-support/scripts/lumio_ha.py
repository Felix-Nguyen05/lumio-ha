#!/usr/bin/env python3
"""Check, fix and arrange a Home Assistant for its owner. Run with --help."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if sys.version_info < (3, 9):
    sys.exit('{"ok": false, "error": "python_too_old", "say": "Python 3.9+"}')

from lha.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
