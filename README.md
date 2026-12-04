# Ludus-DSL

**Lenguaje Unificado Didáctico para Unidades y Sprites** — Analizador léxico (AFD `q0`–`q12` sin `re`) y analizador sintáctico descendente recursivo en Python.

## Instalación rápida

```bash
uv sync --extra dev
```

## Uso

```bash
uv run ludus lex examples/juego_plataforma.lud
uv run ludus ast examples/juego_plataforma.lud
uv run ludus gui examples/juego_plataforma.lud
```

## Pruebas y calidad

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src
```
# Ludus-Compiler
# Ludus-Compiler
