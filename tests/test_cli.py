"""Pruebas de integración para la CLI (`lex`, `ast`, `symbols`, `check`)."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from ludus.core.errors import LexicalError
from ludus.main import _run_with_argparse, cmd_ast, cmd_check, cmd_lex, cmd_symbols


class TestCLI(unittest.TestCase):
    def setUp(self) -> None:
        self.examples_dir = Path(__file__).resolve().parents[1] / "examples"
        self.canonical = self.examples_dir / "juego_plataforma.lud"
        self.bad_lex = self.examples_dir / "errores_lexicos.lud"
        self.bad_syn = self.examples_dir / "errores_sintacticos.lud"

    def test_cmd_lex_and_ast_and_symbols_and_check_success(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            cmd_lex(self.canonical)
            cmd_ast(self.canonical)
            cmd_symbols(self.canonical)
            cmd_check(self.canonical)
        text = out.getvalue()
        self.assertIn("KW_ACTOR", text)
        self.assertIn("ProgramNode", text)
        self.assertIn("Jugador", text)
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
        with self.assertRaises(LexicalError) as ctx:
            cmd_check(self.bad_lex)
        self.assertEqual(ctx.exception.code, "L002")

        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            code = _run_with_argparse(["check", str(self.bad_lex)])
        self.assertEqual(code, 1)
        self.assertIn("[L002]", err_buf.getvalue())
        self.assertNotIn("Error sintáctico", err_buf.getvalue())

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
            cmd_symbols(self.canonical)
        text = buf.getvalue()
        self.assertIn("KW_ACTOR", text)
        self.assertIn("Actor Jugador", text)
