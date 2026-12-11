"""Punto de entrada CLI de Ludus-DSL (`lex`, `ast`, `symbols`, `check`, `gui`)."""

import argparse
import sys
from pathlib import Path
from typing import Annotated

from ludus.core.errors import LudusError
from ludus.lexer.scanner import tokenize
from ludus.parser.ast_nodes import (
    AccionNode,
    AsignacionNode,
    CondicionalNode,
    ProgramNode,
)
from ludus.parser.parser import parse, parse_with_recovery
from ludus.semantic.analyzer import analyze, analyze_with_recovery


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

        table = Table(title=f"Tokens Léxicos: {file_path.name}")
        table.add_column("Línea", justify="right")
        table.add_column("Col", justify="right")
        table.add_column("Tipo", style="cyan")
        table.add_column("Lexema", style="green")
        for tok in tokens:
            table.add_row(str(tok.line), str(tok.column), tok.type.name, repr(tok.lexeme))
        Console().print(table)
    except ImportError:
        for tok in tokens:
            print(f"{tok.line:>3}:{tok.column:<3} {tok.type.name:<14} {tok.lexeme!r}")


def cmd_ast(file_path: Path) -> None:
    """Genera e imprime el Árbol de Sintaxis Abstracta (AST)."""
    source = _read_source(file_path)
    tokens = tokenize(source)
    program = parse(tokens)
    print(_format_ast(program))


def cmd_symbols(file_path: Path) -> None:
    """Construye e imprime la Tabla de Símbolos (actores, propiedades, tipos y ubicación)."""
    source = _read_source(file_path)
    tokens = tokenize(source)
    program = parse(tokens)
    symbol_table = analyze(program)

    try:
        from rich.console import Console
        from rich.table import Table

        table = Table(title=f"Tabla de Símbolos: {file_path.name}")
        table.add_column("Actor", style="cyan")
        table.add_column("Propiedad", style="green")
        table.add_column("Tipo", style="yellow")
        table.add_column("Valor Inicial")
        table.add_column("Ubicación", justify="right")
        for actor_name, scope in symbol_table.actors.items():
            if not scope.properties:
                table.add_row(actor_name, "-", "-", "-", f"L{scope.line}:C{scope.column}")
                continue
            for prop in scope.properties.values():
                table.add_row(
                    actor_name,
                    prop.name,
                    prop.data_type,
                    repr(prop.initial_value),
                    f"L{prop.line}:C{prop.column}",
                )
        Console().print(table)
    except ImportError:
        for actor_name, scope in symbol_table.actors.items():
            print(f"Actor {actor_name} (L{scope.line}:C{scope.column}):")
            for prop in scope.properties.values():
                print(
                    f"  - {prop.name}: {prop.data_type} = {prop.initial_value!r} "
                    f"(L{prop.line}:C{prop.column})"
                )


def cmd_check(file_path: Path) -> None:
    """Ejecuta lexer, parser con recuperación y análisis semántico con recuperación."""
    source = _read_source(file_path)
    tokens = tokenize(source)
    program, syntax_errors = parse_with_recovery(tokens)
    if syntax_errors or program is None:
        for err in syntax_errors:
            print(f"Error sintáctico: {err}", file=sys.stderr)
        raise SystemExit(1)

    symbol_table, semantic_errors = analyze_with_recovery(program)
    if semantic_errors:
        for sem_err in semantic_errors:
            print(f"Error semántico: {sem_err}", file=sys.stderr)
        raise SystemExit(1)

    total_props = sum(len(scope.properties) for scope in symbol_table.actors.values())
    print(
        f"Verificación exitosa: {len(symbol_table.actors)} actor(es) y "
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

    for name in ("lex", "ast", "symbols", "check"):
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
        elif args.command == "symbols":
            cmd_symbols(args.file)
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

        @cli.command("symbols")
        def _symbols(file: Path) -> None:
            try:
                cmd_symbols(file)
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
