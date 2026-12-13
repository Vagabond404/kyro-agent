import os
import sys
from pathlib import Path

# PyInstaller --windowed / pythonw.exe sets sys.stdout & sys.stderr to None;
# Uvicorn's logging formatter calls .isatty() on them and crashes if None.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from pc_manager.app import main

if __name__ == "__main__":
    main()
