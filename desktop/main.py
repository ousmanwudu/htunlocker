"""
Desktop entry point — thin wrapper that delegates to the canonical
flash_desktop.main module (desktop/src/flash_desktop/main.py).
"""
import sys
import os
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from flash_desktop import main as flash_main

if __name__ == "__main__":
    sys.exit(flash_main.main())