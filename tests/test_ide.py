"""Pruebas unitarias para el layout gráfico del AST y catálogos de referencia del IDE."""

import unittest
from pathlib import Path
from unittest.mock import MagicMock

from ludus.core.tokens import TOKEN_PATTERNS, TokenType, token_pattern_for
from ludus.ide.ast_canvas import compute_ancestor_path, compute_ast_layout
from ludus.ide.lexer_panel import (
    DFA_TRANSITION_COLUMNS,
    DFA_TRANSITION_ROWS,
    bind_proportional_columns,
    compute_proportional_widths,
    extract_visited_states,
    token_tag_for,
)
from ludus.ide.reference_dialogs import (
    ERROR_CATALOG,
    ERROR_SNIPPETS,
    ERROR_SOLUTIONS,
    SYMBOL_CATALOG,
    filter_error_catalog,
    filter_token_catalog,
    parse_grammar_markdown,
)
from ludus.lexer.dfa_table import DFAState
from ludus.lexer.scanner import tokenize_with_recovery, tokenize_with_trace
from ludus.parser.parser import parse, parse_with_recovery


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
        for code in ("L001", "L002", "L003", "L004", "L201", "L203"):
            self.assertIn(code, error_codes)
        for idx in range(1, 10):
            self.assertIn(f"S00{idx}", error_codes)

        recorded_tokens = {tok for _, tok, cat, _ in SYMBOL_CATALOG if cat != "Estados AFD"}
        for token_type in TokenType:
            self.assertIn(token_type.name, recorded_tokens)

        recorded_states = {sym for sym, _, cat, _ in SYMBOL_CATALOG if cat == "Estados AFD"}
        for state in DFAState:
            self.assertIn(state.value, recorded_states)

    def test_extract_visited_states_from_real_token_trace(self) -> None:
        traces = tokenize_with_trace("9.81")
        real_trace = traces[0]
        visited, edges = extract_visited_states(real_trace)
        self.assertEqual(visited, ["q0", "q2", "q10", "q11"])
        self.assertIn(("q0", "q2"), edges)
        self.assertIn(("q2", "q10"), edges)
        self.assertIn(("q10", "q11"), edges)

    def test_horizontal_layout_collapse_and_ancestor_path(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = 3;
            regla al_iniciar {
                mover(1, 2);
            }
        }
        """
        program = parse([t.token for t in tokenize_with_trace(src)])
        full = compute_ast_layout(program, orientation="horizontal")
        self.assertEqual(full.orientation, "horizontal")
        self.assertEqual(len(full.edges), len(full.nodes) - 1)

        # Verificar que en horizontal los nodos de la misma columna (cx) no se superponen en Y
        # y que columnas adyacentes (distinto cx) tampoco se superponen en X
        by_col: dict[float, list[tuple[float, float]]] = {}
        col_x_spans: dict[float, tuple[float, float]] = {}
        for pos in full.nodes:
            by_col.setdefault(pos.cx, []).append(
                (pos.cy - pos.height / 2.0, pos.cy + pos.height / 2.0)
            )
            left, right = pos.cx - pos.width / 2.0, pos.cx + pos.width / 2.0
            if pos.cx in col_x_spans:
                prev_l, prev_r = col_x_spans[pos.cx]
                col_x_spans[pos.cx] = (min(prev_l, left), max(prev_r, right))
            else:
                col_x_spans[pos.cx] = (left, right)
        for spans in by_col.values():
            spans.sort()
            for i in range(len(spans) - 1):
                self.assertLess(spans[i][1], spans[i + 1][0])
        sorted_cols = sorted(col_x_spans.values())
        for i in range(len(sorted_cols) - 1):
            self.assertLess(sorted_cols[i][1], sorted_cols[i + 1][0])

        # Colapsar el actor ("0.0") reduce nodos visibles y marca hidden_count == 2
        collapsed = compute_ast_layout(
            program, orientation="vertical", collapsed_ids=frozenset({"0.0"})
        )
        self.assertEqual(len(collapsed.nodes), 2)
        self.assertEqual(collapsed.nodes[1].node.hidden_count, 2)

        # Ruta de ancestros hasta la última hoja llega hasta la raíz (0)
        leaf_idx = len(full.nodes) - 1
        path_nodes, path_edges = compute_ancestor_path(full.edges, leaf_idx)
        self.assertIn(0, path_nodes)
        self.assertIn(leaf_idx, path_nodes)
        self.assertEqual(len(path_edges), len(path_nodes) - 1)

    def test_dfa_transition_table_and_token_tags_cover_all_states_and_tokens(self) -> None:
        self.assertEqual(len(DFA_TRANSITION_ROWS), len(DFAState))
        row_states = {row[0].rstrip("*") for row in DFA_TRANSITION_ROWS}
        for state in DFAState:
            self.assertIn(state.value, row_states)
        for row in DFA_TRANSITION_ROWS:
            self.assertEqual(len(row), len(DFA_TRANSITION_COLUMNS))

        valid_tags = {"kw", "type", "evt", "act", "id", "num", "bool", "op", "delim", "eof"}
        for token_type in TokenType:
            self.assertIn(token_tag_for(token_type), valid_tags)
            self.assertIn(token_type, TOKEN_PATTERNS)
            self.assertIn(token_type.name, token_pattern_for(token_type))

    def test_error_snippets_and_filters_and_grammar_parser(self) -> None:
        for code, phase, _, _ in ERROR_CATALOG:
            self.assertIn(code, ERROR_SOLUTIONS)
            self.assertIn(code, ERROR_SNIPPETS)
            snippet = ERROR_SNIPPETS[code]
            tokens, lex_errs = tokenize_with_recovery(snippet)
            if phase == "Léxico":
                self.assertIn(code, [e.code for e in lex_errs], msg=f"Snippet para {code} falló")
            else:
                self.assertEqual(lex_errs, [])
                _, syn_errs = parse_with_recovery(tokens)
                self.assertIn(code, [e.code for e in syn_errs], msg=f"Snippet para {code} falló")

        self.assertEqual(len(filter_error_catalog("Léxico")), 6)
        self.assertEqual(len(filter_error_catalog("Sintáctico")), 9)
        self.assertGreaterEqual(len(filter_error_catalog("Todos", "S009")), 1)
        self.assertEqual(len(filter_token_catalog("Todos")), 21)
        self.assertEqual(len(filter_token_catalog("Identificadores y Literales")), 4)

        grammar_path = Path(__file__).resolve().parents[1] / "docs" / "gramatica_bnf.md"
        parsed = parse_grammar_markdown(grammar_path.read_text(encoding="utf-8"))
        self.assertGreater(len(parsed.bnf_lines), 20)
        self.assertEqual(len(parsed.first_follow_rows), 30)
        self.assertGreater(len(parsed.formal_lines), 3)
        self.assertGreater(len(parsed.justification_lines), 3)

    def test_proportional_widths_adjust_for_small_and_large_containers(self) -> None:
        specs = (
            ("lexeme", 0.26, 80, 260),
            ("pattern", 0.54, 130, None),
            ("coords", 0.20, 82, 130),
        )
        small = compute_proportional_widths(320, specs)
        self.assertEqual(sum(small.values()), 320)
        self.assertGreaterEqual(small["coords"], 82)
        self.assertGreaterEqual(small["lexeme"], 80)

        large = compute_proportional_widths(900, specs)
        self.assertEqual(sum(large.values()), 900)
        self.assertEqual(large["coords"], 130)
        self.assertEqual(large["lexeme"], 250)
        self.assertEqual(large["pattern"], 520)

        xlarge = compute_proportional_widths(1200, specs)
        self.assertEqual(sum(xlarge.values()), 1200)
        self.assertEqual(xlarge["coords"], 130)
        self.assertEqual(xlarge["lexeme"], 260)
        self.assertEqual(xlarge["pattern"], 810)

        tiny = compute_proportional_widths(180, specs)
        self.assertEqual(tiny, {"lexeme": 80, "pattern": 130, "coords": 82})

        fake_tree = MagicMock()
        bind_proportional_columns(fake_tree, specs)
        fake_tree.bind.assert_called_once()
        callback = fake_tree.bind.call_args[0][1]
        fake_event = MagicMock()
        fake_event.width = 504
        callback(fake_event)
        self.assertEqual(fake_tree.column.call_count, 3)
