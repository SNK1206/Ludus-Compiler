"""Pruebas unitarias para SymbolTable, ASTVisitor, SemanticAnalyzer y CLI."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ludus.core.errors import SemanticError
from ludus.core.symbol_table import PropertySymbol, SymbolTable
from ludus.lexer.scanner import tokenize
from ludus.main import cmd_check, cmd_symbols
from ludus.parser.parser import parse
from ludus.semantic.analyzer import analyze


class TestSemanticAndSymbolTable(unittest.TestCase):
    def test_symbol_table_duplicates_raise_sem001_and_sem002(self) -> None:
        symtab = SymbolTable()
        scope = symtab.define_actor("Jugador", 1, 1)
        self.assertTrue(symtab.has_actor("Jugador"))
        self.assertIsNotNone(symtab.resolve_actor("Jugador"))

        with self.assertRaises(SemanticError) as ctx_actor:
            symtab.define_actor("Jugador", 10, 1)
        self.assertEqual(ctx_actor.exception.code, "SEM001")

        scope.define_property(PropertySymbol("vidas", "entero", 3, 2, 5))
        with self.assertRaises(SemanticError) as ctx_prop:
            scope.define_property(PropertySymbol("vidas", "entero", 5, 3, 5))
        self.assertEqual(ctx_prop.exception.code, "SEM002")

    def test_valid_examples_pass_semantic_analysis(self) -> None:
        examples_dir = Path(__file__).resolve().parents[1] / "examples"
        for name in ("juego_plataforma.lud", "pong_basico.lud", "primer codigo.lud"):
            src = (examples_dir / name).read_text(encoding="utf-8")
            symtab = analyze(parse(tokenize(src)))
            self.assertGreaterEqual(len(symtab.actors), 1)

    def test_entero_to_real_promotion_allowed(self) -> None:
        src = """
        actor Fisica {
            propiedad g : real = 10;
            regla al_iniciar {
                g = 5;
            }
        }
        """
        symtab = analyze(parse(tokenize(src)))
        prop = symtab.actors["Fisica"].resolve_property("g")
        self.assertIsNotNone(prop)
        assert prop is not None
        self.assertEqual(prop.data_type, "real")
        self.assertIsInstance(prop.initial_value, float)

    def test_incompatible_assignment_raises_sem003(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = 3;
            regla al_iniciar {
                vidas = verdadero;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM003")

    def test_undeclared_identifier_raises_sem004(self) -> None:
        src = """
        actor Jugador {
            regla al_iniciar {
                energia = 10;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM004")

    def test_non_boolean_condition_raises_sem005(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = 3;
            regla al_iniciar {
                si (vidas) {
                    mover(1, 0);
                }
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM005")

    def test_unknown_actor_reference_raises_sem006(self) -> None:
        src = """
        actor Jugador {
            regla al_colisionar(Fantasma) {
                destruir(Fantasma);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM006")

    def test_non_numeric_action_args_raise_sem007(self) -> None:
        src = """
        actor Jugador {
            propiedad activo : booleano = verdadero;
            regla al_iniciar {
                aplicar_impulso(activo, 0);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM007")

    def test_cli_symbols_and_check(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "juego_plataforma.lud"
        buf_sym = io.StringIO()
        with redirect_stdout(buf_sym):
            cmd_symbols(path)
        self.assertIn("Jugador", buf_sym.getvalue())
        self.assertIn("vidas", buf_sym.getvalue())

        buf_chk = io.StringIO()
        with redirect_stdout(buf_chk):
            cmd_check(path)
        self.assertIn("Verificación exitosa", buf_chk.getvalue())
