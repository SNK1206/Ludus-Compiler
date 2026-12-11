"""IDE de escritorio nativo para inspección léxica (AFD), sintáctica (AST) y vista previa 2D."""

from ludus.ide.app import LudusIDE, launch_ide
from ludus.ide.simulator_panel import SimulatorPanel

__all__ = ["LudusIDE", "SimulatorPanel", "launch_ide"]
