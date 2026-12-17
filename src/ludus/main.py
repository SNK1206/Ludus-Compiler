"""Punto de entrada CLI de Ludus-DSL (`lex`, `ast`, `check`, `gui`)."""

import argparse
import sys
from pathlib import Path
from typing import Annotated

from ludus.core.errors import LudusError, filter_cascade_syntax_errors
from ludus.core.tokens import token_pattern_for
from ludus.lexer.scanner import tokenize, tokenize_with_recovery
from ludus.parser.ast_nodes import (
    AccionNode,
    AsignacionNode,
    CondicionalNode,
    ProgramNode,
)
from ludus.parser.parser import parse, parse_with_recovery


def _read_source(file_path: Path) -> str:
    if not file_path.exists():
        print(f"Error: no se encontró el archivo '{file_path}'.", file=sys.stderr)
        raise SystemExit(1)
    return file_path.read_text(encoding="utf-8")


def _format_ast(program: ProgramNode) -> str:
    lines: list[str] = ["ProgramNode"]
    for actor in program.actors:
        lines.append(f"  ActorNode({actor.name})")
        for prop in actor.properties:
            lines.append(f"    PropiedadNode({prop.name}: {prop.data_type})")
        for rule in actor.rules:
            arg = f"({rule.event_arg})" if rule.event_arg else ""
            lines.append(f"    ReglaNode({rule.event_name}{arg})")
            for stmt in rule.body:
                lines.append(_format_stmt(stmt, indent=6))
    return "\n".join(lines)


def _format_stmt(stmt: object, indent: int) -> str:
    pad = " " * indent
    if isinstance(stmt, AsignacionNode):
        return f"{pad}AsignacionNode({stmt.target} = ...)"
    if isinstance(stmt, AccionNode):
        return f"{pad}AccionNode({stmt.action_name}, {len(stmt.args)} args)"
    if isinstance(stmt, CondicionalNode):
        return f"{pad}CondicionalNode(then={len(stmt.then_body)}, else={len(stmt.else_body)})"
    return f"{pad}{type(stmt).__name__}"


def cmd_lex(file_path: Path) -> None:
    """Imprime la tabla de tokens generada por el AFD."""
    source = _read_source(file_path)
    tokens = tokenize(source)
    try:
        from rich.console import Console
        from rich.table import Table
        from rich.text import Text

        table = Table(title=f"Tokens Léxicos: {file_path.name}")
        table.add_column("Lexema", style="green")
        table.add_column("Patrón", style="cyan")
        table.add_column("Coordenadas", justify="center")
        for tok in tokens:
            table.add_row(
                Text(repr(tok.lexeme)),
                Text(token_pattern_for(tok.type)),
                f"L{tok.line}:C{tok.column}",
            )
        Console(width=140).print(table)
    except ImportError:
        for tok in tokens:
            coords = f"L{tok.line}:C{tok.column}"
            print(f"{tok.lexeme!r:<18} {token_pattern_for(tok.type):<42} {coords}")


def cmd_ast(file_path: Path) -> None:
    """Genera e imprime el Árbol de Sintaxis Abstracta (AST)."""
    source = _read_source(file_path)
    tokens = tokenize(source)
    program = parse(tokens)
    print(_format_ast(program))


def cmd_check(file_path: Path) -> None:
    """Ejecuta lexer y parser con recuperación de errores (reporta léxicos y sintácticos)."""
    source = _read_source(file_path)
    tokens, lexical_errors = tokenize_with_recovery(source)
    program, raw_syntax_errors = parse_with_recovery(tokens)
    syntax_errors = filter_cascade_syntax_errors(lexical_errors, raw_syntax_errors)

    if lexical_errors or syntax_errors or program is None:
        for lex_err in lexical_errors:
            print(f"Error léxico: {lex_err}", file=sys.stderr)
        for err in syntax_errors:
            print(f"Error sintáctico: {err}", file=sys.stderr)
        raise SystemExit(1)

    total_props = sum(len(actor.properties) for actor in program.actors)
    print(
        f"Verificación exitosa: {len(program.actors)} actor(es) y "
        f"{total_props} propiedad(es) válidas."
    )


def cmd_gui(file_path: Path | None = None) -> None:
    """Abre el IDE de escritorio nativo de Ludus-DSL."""
    from ludus.ide.app import launch_ide

    launch_ide(initial_file=file_path)


def _run_with_argparse(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ludus", description="Compilador Front-End de Ludus-DSL"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("lex", "ast", "check"):
        p = sub.add_parser(name)
        p.add_argument("file", type=Path)

    p_gui = sub.add_parser("gui")
    p_gui.add_argument("file", nargs="?", type=Path, default=None)

    args = parser.parse_args(argv)
    try:
        if args.command == "lex":
            cmd_lex(args.file)
        elif args.command == "ast":
            cmd_ast(args.file)
        elif args.command == "check":
            cmd_check(args.file)
        elif args.command == "gui":
            cmd_gui(args.file)
    except LudusError as exc:
        print(f"Error de compilación: {exc}", file=sys.stderr)
        return 1
    return 0


def app() -> None:
    """Punto de entrada principal (Typer + Rich si está disponible, o argparse)."""
    try:
        import typer

        cli = typer.Typer(help="Ludus-DSL: Front-End del compilador e IDE de escritorio.")

        @cli.command("lex")
        def _lex(file: Path) -> None:
            try:
                cmd_lex(file)
            except LudusError as exc:
                typer.echo(f"Error de compilación: {exc}", err=True)
                raise typer.Exit(code=1) from exc

        @cli.command("ast")
        def _ast(file: Path) -> None:
            try:
                cmd_ast(file)
            except LudusError as exc:
                typer.echo(f"Error de compilación: {exc}", err=True)
                raise typer.Exit(code=1) from exc

        @cli.command("check")
        def _check(file: Path) -> None:
            try:
                cmd_check(file)
            except LudusError as exc:
                typer.echo(f"Error de compilación: {exc}", err=True)
                raise typer.Exit(code=1) from exc

        @cli.command("gui")
        def _gui(
            file: Annotated[
                Path | None,
                typer.Argument(help="Archivo .lud opcional para precargar en el IDE."),
            ] = None,
        ) -> None:
            cmd_gui(file)

        cli()
    except ImportError:
        raise SystemExit(_run_with_argparse()) from None


if __name__ == "__main__":
    app()
