"""Pruebas de integración para la CLI (`lex`, `ast`, `check`)."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from ludus.main import _run_with_argparse, cmd_ast, cmd_check, cmd_lex


class TestCLI(unittest.TestCase):
    def setUp(self) -> None:
        self.examples_dir = Path(__file__).resolve().parents[1] / "examples"
        self.canonical = self.examples_dir / "juego_plataforma.lud"
        self.bad_lex = self.examples_dir / "errores_lexicos.lud"
        self.bad_syn = self.examples_dir / "errores_sintacticos.lud"

    def test_cmd_lex_and_ast_and_check_success(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            cmd_lex(self.canonical)
            cmd_ast(self.canonical)
            cmd_check(self.canonical)
        text = out.getvalue()
        self.assertIn("Lexema", text)
        self.assertIn("Patrón", text)
        self.assertIn("Coordenadas", text)
        self.assertIn("KW_ACTOR", text)
        self.assertIn("L2:C1", text)
        self.assertIn("ProgramNode", text)
        self.assertIn("Verificación exitosa", text)

    def test_argparse_exit_codes_success_and_failure(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code_ok = _run_with_argparse(["check", str(self.canonical)])
        self.assertEqual(code_ok, 0)

        err_buf = io.StringIO()
        with redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx_syn:
            _run_with_argparse(["check", str(self.bad_syn)])
        self.assertEqual(ctx_syn.exception.code, 1)
        self.assertIn("Error sintáctico", err_buf.getvalue())

    def test_lexical_error_does_not_turn_into_syntax_error(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx:
            cmd_check(self.bad_lex)
        self.assertEqual(ctx.exception.code, 1)
        output = err_buf.getvalue()
        self.assertIn("[L002]", output)
        self.assertIn("[L201]", output)
        self.assertIn("[L001]", output)
        self.assertNotIn("Error sintáctico", output)

    def test_mixed_lexical_and_syntax_errors_both_reported(self) -> None:
        mixed_path = self.examples_dir / "demo_errores_mixtos.lud"
        err_buf = io.StringIO()
        with redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx:
            cmd_check(mixed_path)
        self.assertEqual(ctx.exception.code, 1)
        output = err_buf.getvalue()
        for code in ("[L002]", "[L003]", "[L004]", "[L201]", "[L203]"):
            self.assertIn(code, output)
        for code in ("[S001]", "[S005]", "[S007]", "[S009]"):
            self.assertIn(code, output)

    def test_nonexistent_file_exits_with_code_1(self) -> None:
        err_buf = io.StringIO()
        with redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx:
            cmd_check(Path("/tmp/no_existe_ludus_xyz.lud"))
        self.assertEqual(ctx.exception.code, 1)
        self.assertIn("no se encontró", err_buf.getvalue())

    def test_empty_file_fails_cleanly_without_unhandled_exception(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".lud", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            err_buf = io.StringIO()
            with redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx:
                _run_with_argparse(["check", str(tmp_path)])
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("S002", err_buf.getvalue())
        finally:
            tmp_path.unlink(missing_ok=True)

    def test_cli_works_without_rich_installed(self) -> None:
        buf = io.StringIO()
        with (
            patch.dict(sys.modules, {"rich": None, "rich.console": None, "rich.table": None}),
            redirect_stdout(buf),
        ):
            cmd_lex(self.canonical)
        text = buf.getvalue()
        self.assertIn("KW_ACTOR", text)
        self.assertIn("L2:C1", text)
