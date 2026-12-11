"""Pruebas unitarias para el analizador sintáctico descendente recursivo."""

import unittest
from pathlib import Path

from ludus.core.errors import SyntaxErrorLudus
from ludus.lexer.scanner import tokenize
from ludus.parser.ast_nodes import (
    AccionNode,
    ActorNode,
    AsignacionNode,
    BinOpNode,
    CondicionalNode,
    ProgramNode,
)
from ludus.parser.parser import parse, parse_with_recovery


class TestParser(unittest.TestCase):
    def test_parse_actor_properties_and_rules(self) -> None:
        src = """
        actor Jugador {
            propiedad vidas : entero = 3;
            propiedad en_suelo : booleano = verdadero;
            regla al_presionar(TECLA_ESPACIO) {
                si (en_suelo == verdadero) {
                    aplicar_impulso(0, -12);
                    en_suelo = falso;
                } sino {
                    vidas = vidas - 1;
                }
            }
        }
        """
        ast = parse(tokenize(src))
        self.assertIsInstance(ast, ProgramNode)
        self.assertEqual(len(ast.actors), 1)
        actor = ast.actors[0]
        self.assertIsInstance(actor, ActorNode)
        self.assertEqual(actor.name, "Jugador")
        self.assertEqual(len(actor.properties), 2)
        self.assertEqual(actor.properties[0].name, "vidas")
        self.assertEqual(actor.properties[0].data_type, "entero")
        self.assertEqual(len(actor.rules), 1)
        self.assertEqual(actor.rules[0].event_arg, "TECLA_ESPACIO")

        cond = actor.rules[0].body[0]
        self.assertIsInstance(cond, CondicionalNode)
        assert isinstance(cond, CondicionalNode)
        self.assertIsInstance(cond.condition, BinOpNode)
        self.assertIsInstance(cond.then_body[0], AccionNode)
        self.assertIsInstance(cond.then_body[1], AsignacionNode)
        self.assertIsInstance(cond.else_body[0], AsignacionNode)

    def test_parse_canonical_examples(self) -> None:
        examples_dir = Path(__file__).resolve().parents[1] / "examples"
        for filename in ("juego_plataforma.lud", "pong_basico.lud", "primer codigo.lud"):
            src = (examples_dir / filename).read_text(encoding="utf-8")
            ast = parse(tokenize(src))
            self.assertIsInstance(ast, ProgramNode)
            self.assertGreaterEqual(len(ast.actors), 1)

    def test_operator_precedence(self) -> None:
        src = """
        actor Calc {
            propiedad r : entero = 0;
            regla al_iniciar {
                r = 2 + 3 * 4;
            }
        }
        """
        ast = parse(tokenize(src))
        assign = ast.actors[0].rules[0].body[0]
        assert isinstance(assign, AsignacionNode)
        expr = assign.value
        assert isinstance(expr, BinOpNode)
        self.assertEqual(expr.op, "+")
        self.assertIsInstance(expr.right, BinOpNode)
        assert isinstance(expr.right, BinOpNode)
        self.assertEqual(expr.right.op, "*")

    def test_syntax_error_missing_colon_in_property(self) -> None:
        src = """
        actor Jugador {
            propiedad entero x = 10;
        }
        """
        with self.assertRaises(SyntaxErrorLudus) as ctx:
            parse(tokenize(src))
        self.assertEqual(ctx.exception.code, "S001")

    def test_syntax_error_missing_semicolon(self) -> None:
        src = """
        actor Jugador {
            propiedad x : entero = 10
        }
        """
        with self.assertRaises(SyntaxErrorLudus) as ctx:
            parse(tokenize(src))
        self.assertEqual(ctx.exception.code, "S001")

    def test_syntax_error_empty_program(self) -> None:
        with self.assertRaises(SyntaxErrorLudus) as ctx:
            parse(tokenize(""))
        self.assertEqual(ctx.exception.code, "S002")

    def test_parse_with_recovery_reports_multiple_errors(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "errores_sintacticos.lud"
        program, errors = parse_with_recovery(tokenize(path.read_text(encoding="utf-8")))
        self.assertIsNone(program)
        self.assertGreaterEqual(len(errors), 4)
        codes = {e.code for e in errors}
        self.assertIn("S001", codes)
        self.assertIn("S007", codes)
        self.assertIn("S009", codes)
        self.assertIn("S005", codes)

    def test_parse_with_recovery_valid_program(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "juego_plataforma.lud"
        program, errors = parse_with_recovery(tokenize(path.read_text(encoding="utf-8")))
        self.assertEqual(errors, [])
        self.assertIsNotNone(program)

    def test_parse_with_recovery_terminates_on_deleted_letters(self) -> None:
        cases = [
            "acto Jugador { propiedad vidas : entero = 3; }",
            "actor Jugador { propieda vidas : entero = 3; }",
            "actor Jugador { regla al_iniciar { propiedad x : entero = 1; } }",
            "actor Jugador { regla al_iniciar mover(1, 0); }",
        ]
        for src in cases:
            program, errors = parse_with_recovery(tokenize(src))
            self.assertIsNone(program)
            self.assertGreaterEqual(len(errors), 1)

    def test_empty_actor_and_two_consecutive_actors(self) -> None:
        src = """
        actor Vacio {}
        actor Segundo {
            propiedad x : entero = 1;
        }
        """
        program, errors = parse_with_recovery(tokenize(src))
        self.assertEqual(errors, [])
        self.assertIsNotNone(program)
        assert program is not None
        self.assertEqual(len(program.actors), 2)

    def test_unclosed_blocks_and_incomplete_expressions(self) -> None:
        with self.assertRaises(SyntaxErrorLudus) as ctx_actor:
            parse(tokenize("actor A { propiedad x : entero = 1;"))
        self.assertEqual(ctx_actor.exception.code, "S003")

        with self.assertRaises(SyntaxErrorLudus) as ctx_rule:
            parse(tokenize("actor A { regla al_iniciar { mover(1, 0);"))
        self.assertEqual(ctx_rule.exception.code, "S006")

        with self.assertRaises(SyntaxErrorLudus) as ctx_expr:
            parse(tokenize("actor A { propiedad x : entero = (1 + ; }"))
        self.assertEqual(ctx_expr.exception.code, "S008")

        with self.assertRaises(SyntaxErrorLudus) as ctx_paren:
            parse(tokenize("actor A { propiedad x : entero = (1 + 2; }"))
        self.assertEqual(ctx_paren.exception.code, "S001")

    def test_property_after_rule_raises_s009(self) -> None:
        src = """
        actor A {
            regla al_iniciar { mover(1, 0); }
            propiedad x : entero = 1;
        }
        """
        with self.assertRaises(SyntaxErrorLudus) as ctx:
            parse(tokenize(src))
        self.assertEqual(ctx.exception.code, "S009")
