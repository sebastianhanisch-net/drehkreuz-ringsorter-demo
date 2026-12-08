"""Gemeinsame Einrichtung. Der Wurzelordner (Kern) und der Ordner tests (eingefrorene Referenzen `ref_*.py`) stehen im Importpfad."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
