"""Lanzador directo del IDE de Ludus-DSL sin requerir instalación ni configuración de rutas."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ludus.ide.app import launch_ide  # noqa: E402

if __name__ == "__main__":
    initial = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    launch_ide(initial_file=initial)
 