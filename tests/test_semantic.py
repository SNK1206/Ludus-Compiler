"""Pruebas unitarias para SymbolTable, ASTVisitor, SemanticAnalyzer y recuperación."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ludus.core.errors import SemanticError
from ludus.core.symbol_table import PropertySymbol, SymbolTable
from ludus.lexer.scanner import tokenize
from ludus.main import cmd_check, cmd_symbols
from ludus.parser.parser import parse
from ludus.semantic.analyzer import analyze, analyze_with_recovery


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

    def test_duplicate_actors_in_ast_raise_sem001(self) -> None:
        src = """
        actor Heroe { propiedad x : entero = 1; }
        actor Heroe { propiedad y : entero = 2; }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM001")
        self.assertEqual(ctx.exception.line, 3)

    def test_duplicate_properties_in_ast_raise_sem002(self) -> None:
        src = """
        actor Heroe {
            propiedad vidas : entero = 3;
            propiedad vidas : entero = 5;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM002")
        self.assertEqual(ctx.exception.line, 4)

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

    def test_incompatible_arithmetic_and_comparisons_raise_sem003(self) -> None:
        arith_src = """
        actor Jugador {
            propiedad x : entero = 1;
            propiedad flag : booleano = verdadero;
            regla al_iniciar {
                x = x + flag;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx1:
            analyze(parse(tokenize(arith_src)))
        self.assertEqual(ctx1.exception.code, "SEM003")

        cmp_src = """
        actor Jugador {
            propiedad x : entero = 1;
            propiedad flag : booleano = verdadero;
            regla al_iniciar {
                si (x < flag) {
                    mover(1, 0);
                }
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx2:
            analyze(parse(tokenize(cmp_src)))
        self.assertEqual(ctx2.exception.code, "SEM003")

    def test_undeclared_identifier_in_assignment_and_expr_raises_sem004(self) -> None:
        src_assign = """
        actor Jugador {
            regla al_iniciar {
                energia = 10;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx1:
            analyze(parse(tokenize(src_assign)))
        self.assertEqual(ctx1.exception.code, "SEM004")

        src_expr = """
        actor Jugador {
            propiedad x : entero = 0;
            regla al_iniciar {
                x = desconocido + 1;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx2:
            analyze(parse(tokenize(src_expr)))
        self.assertEqual(ctx2.exception.code, "SEM004")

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

    def test_unknown_actor_reference_in_collision_and_destroy_raises_sem006(self) -> None:
        src_col = """
        actor Jugador {
            regla al_colisionar(Fantasma) {
                mover(1, 0);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx1:
            analyze(parse(tokenize(src_col)))
        self.assertEqual(ctx1.exception.code, "SEM006")

        src_dest = """
        actor Jugador {
            regla al_iniciar {
                destruir(Fantasma);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx2:
            analyze(parse(tokenize(src_dest)))
        self.assertEqual(ctx2.exception.code, "SEM006")

    def test_dynamically_created_actor_is_valid_reference(self) -> None:
        src = """
        actor Jugador {
            regla al_iniciar {
                crear(Moneda, 100, 200);
            }
            regla al_colisionar(Moneda) {
                destruir(Moneda);
            }
        }
        """
        symtab = analyze(parse(tokenize(src)))
        self.assertTrue(symtab.has_actor("Jugador"))

    def test_action_argument_validation_raises_sem007(self) -> None:
        bad_types = """
        actor Jugador {
            propiedad activo : booleano = verdadero;
            regla al_iniciar {
                aplicar_impulso(activo, 0);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx1:
            analyze(parse(tokenize(bad_types)))
        self.assertEqual(ctx1.exception.code, "SEM007")

        bad_arity_mover = """
        actor Jugador {
            regla al_iniciar {
                mover(1);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx2:
            analyze(parse(tokenize(bad_arity_mover)))
        self.assertEqual(ctx2.exception.code, "SEM007")

        bad_arity_crear = """
        actor Jugador {
            regla al_iniciar {
                crear(Gema, 10);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx3:
            analyze(parse(tokenize(bad_arity_crear)))
        self.assertEqual(ctx3.exception.code, "SEM007")

    def test_non_constant_property_initializer_raises_sem008(self) -> None:
        src = """
        actor Jugador {
            propiedad a : entero = 1;
            propiedad b : entero = a + 2;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM008")

    def test_invalid_event_arguments_raise_sem009(self) -> None:
        src_key = """
        actor Jugador {
            regla al_presionar(ESPACIO) {
                mover(1, 0);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx1:
            analyze(parse(tokenize(src_key)))
        self.assertEqual(ctx1.exception.code, "SEM009")

        src_init = """
        actor Jugador {
            regla al_iniciar(algo) {
                mover(1, 0);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx2:
            analyze(parse(tokenize(src_init)))
        self.assertEqual(ctx2.exception.code, "SEM009")

    def test_constant_division_by_zero_raises_sem003(self) -> None:
        src = """
        actor Jugador {
            propiedad x : real = 10.0;
            regla al_iniciar {
                x = x / 0;
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            analyze(parse(tokenize(src)))
        self.assertEqual(ctx.exception.code, "SEM003")

    def test_analyze_with_recovery_collects_multiple_errors_preserving_scope(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = ASAs;
            propiedad vidas : entero = 3;
            propiedad puntaje : entero = 0;
            regla al_iniciar(extra) {
                desconocido = 5;
                si (puntaje) {
                    mover(1, 0);
                }
                mover(1);
            }
        }
        actor Jugador {
            propiedad x : entero = 1;
        }
        """
        symtab, errors = analyze_with_recovery(parse(tokenize(src)))
        codes = {e.code for e in errors}
        self.assertGreaterEqual(len(errors), 5)
        self.assertIn("SEM004", codes)
        self.assertIn("SEM009", codes)
        self.assertIn("SEM005", codes)
        self.assertIn("SEM007", codes)
        self.assertIn("SEM001", codes)
        # El actor original Jugador conserva su ámbito sin corromperse
        self.assertIsNotNone(symtab.resolve_actor("Jugador"))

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
