"""Pruebas unitarias para el layout gráfico del AST y catálogos de referencia del IDE."""

import unittest

from ludus.core.tokens import TokenType
from ludus.ide.ast_canvas import compute_ast_layout
from ludus.ide.reference_dialogs import ERROR_CATALOG, SYMBOL_CATALOG
from ludus.lexer.dfa_table import DFAState
from ludus.lexer.scanner import tokenize_with_trace
from ludus.parser.parser import parse


class TestIDE(unittest.TestCase):
    def test_compute_ast_layout_has_no_overlaps_and_valid_bounds(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = 3;
            propiedad gravedad : real = 9.81;
            regla al_presionar(TECLA_ESPACIO) {
                si (vidas > 0) {
                    mover(5, 0);
                } sino {
                    vidas = 0;
                }
            }
        }
        """
        program = parse([t.token for t in tokenize_with_trace(src)])
        layout = compute_ast_layout(program)
        self.assertGreater(len(layout.nodes), 10)
        self.assertEqual(len(layout.edges), len(layout.nodes) - 1)
        self.assertGreater(layout.raw_width, 0.0)
        self.assertGreater(layout.raw_height, 0.0)

        # Verificar que nodos en el mismo nivel (misma cy) no se superponen en X
        by_row: dict[float, list[tuple[float, float]]] = {}
        for pos in layout.nodes:
            by_row.setdefault(pos.cy, []).append(
                (pos.cx - pos.width / 2.0, pos.cx + pos.width / 2.0)
            )
        for spans in by_row.values():
            spans.sort()
            for i in range(len(spans) - 1):
                self.assertLess(spans[i][1], spans[i + 1][0])

    def test_reference_catalogs_cover_all_errors_tokens_and_dfa_states(self) -> None:
        error_codes = {code for code, _, _, _ in ERROR_CATALOG}
        for code in ("L001", "L002", "L003", "L201", "L203"):
            self.assertIn(code, error_codes)
        for idx in range(1, 10):
            self.assertIn(f"S00{idx}", error_codes)

        recorded_tokens = {tok for _, tok, cat, _ in SYMBOL_CATALOG if cat != "Estados AFD"}
        for token_type in TokenType:
            self.assertIn(token_type.name, recorded_tokens)

        recorded_states = {sym for sym, _, cat, _ in SYMBOL_CATALOG if cat == "Estados AFD"}
        for state in DFAState:
            self.assertIn(state.value, recorded_states)
