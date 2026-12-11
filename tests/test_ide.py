"""Pruebas unitarias para el simulador 2D y la compuerta semántica del IDE."""

import unittest

from ludus.core.tokens import TokenType
from ludus.ide.ast_canvas import compute_ast_layout
from ludus.ide.reference_dialogs import ERROR_CATALOG, SYMBOL_CATALOG
from ludus.ide.simulator_panel import SimulatorEngine
from ludus.ide.symbol_panel import _format_initial_expr
from ludus.lexer.dfa_table import DFAState
from ludus.lexer.scanner import tokenize_with_trace
from ludus.parser.ast_nodes import LiteralNode, UnaryOpNode
from ludus.parser.parser import parse, parse_with_recovery
from ludus.semantic.analyzer import analyze_with_recovery


class TestSimulatorAndIDE(unittest.TestCase):
    def test_simulator_al_iniciar_crear_mover_impulso_colision_destruir(self) -> None:
        src = """
        actor Jugador {
            propiedad x : entero = 100;
            propiedad y : entero = 200;
            propiedad puntaje : entero = 0;
            propiedad gravedad : real = 9.81;
            propiedad en_suelo : booleano = verdadero;

            regla al_iniciar {
                crear(Gema, 110, 200);
            }

            regla al_presionar(TECLA_ESPACIO) {
                si (en_suelo == verdadero) {
                    aplicar_impulso(0, -12);
                    en_suelo = falso;
                }
            }

            regla al_presionar(TECLA_DERECHA) {
                mover(10, 0);
            }

            regla al_colisionar(Gema) {
                puntaje = puntaje + 10;
                destruir(Gema);
            }
        }
        """
        program = parse([t.token for t in tokenize_with_trace(src)])
        symtab, errors = analyze_with_recovery(program)
        self.assertEqual(errors, [])
        self.assertTrue(symtab.has_actor("Jugador"))

        engine = SimulatorEngine()
        engine.load_program(program)
        self.assertEqual(len(engine.entities), 2)
        jugador, gema = engine.entities
        self.assertEqual(gema.name, "Gema")
        self.assertTrue(gema.alive)

        # Paso 1: colisión con Gema -> puntaje += 10 y destruir(Gema)
        engine.step()
        self.assertEqual(jugador.props["puntaje"], 10)
        self.assertFalse(gema.alive)

        # Mover a la derecha y saltar con TECLA_ESPACIO
        engine.press_key("TECLA_DERECHA")
        self.assertEqual(jugador.x, 110.0)
        engine.release_key("TECLA_DERECHA")

        engine.press_key("TECLA_ESPACIO")
        self.assertLess(jugador.vy, 0.0)
        self.assertFalse(jugador.props["en_suelo"])

        # Reiniciar y limpiar
        engine.restart()
        self.assertTrue(engine.entities[1].alive)
        engine.clear()
        self.assertIsNone(engine.program)
        self.assertEqual(engine.entities, [])

    def test_semantic_gate_blocks_invalid_program_from_simulator(self) -> None:
        bad_src = """
        actor Jugador {
            propiedad vidas : entero = ASAs;
            propiedad gravedad : real = ljk;
            propiedad en_suelo : booleano = dasd;
        }
        """
        traces = tokenize_with_trace(bad_src)
        program, syn_errs = parse_with_recovery([t.token for t in traces])
        self.assertEqual(syn_errs, [])
        self.assertIsNotNone(program)
        assert program is not None

        _, sem_errs = analyze_with_recovery(program)
        self.assertEqual(len(sem_errs), 3)
        self.assertTrue(all(e.code == "SEM004" for e in sem_errs))

    def test_symbol_panel_initial_expr_formatter(self) -> None:
        self.assertEqual(_format_initial_expr(LiteralNode(1, 1, True, "booleano")), "verdadero")
        self.assertEqual(_format_initial_expr(LiteralNode(1, 1, False, "booleano")), "falso")
        self.assertEqual(
            _format_initial_expr(UnaryOpNode(1, 1, "-", LiteralNode(1, 1, 12, "entero"))),
            "-12",
        )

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
            self.assertIn(f"SEM00{idx}", error_codes)

        recorded_tokens = {tok for _, tok, cat, _ in SYMBOL_CATALOG if cat != "Estados AFD"}
        for token_type in TokenType:
            self.assertIn(token_type.name, recorded_tokens)

        recorded_states = {sym for sym, _, cat, _ in SYMBOL_CATALOG if cat == "Estados AFD"}
        for state in DFAState:
            self.assertIn(state.value, recorded_states)
