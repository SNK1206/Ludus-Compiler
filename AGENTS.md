---
description: Reglas obligatorias de arquitectura, stack y calidad para el compilador Front-End e IDE de Ludus-DSL.
---

# Reglas de Arquitectura — Ludus-DSL (Ludus-Compiler)

## Alcance y Stack
- Lenguaje anfitrión: Python 3.11+ gestionado con `uv` (CLI con `typer` + `rich` y respaldo `argparse`).
- Interfaz gráfica: IDE de escritorio nativo 100% offline en `src/ludus/ide/` usando `tkinter` y `tkinter.ttk` estándar (tema `clam` con paleta oscura personalizada).
- Alcance del compilador: Fases Léxica y Sintáctica del Front-End (Léxico AFD con traza de estados y Modo Pánico, Sintáctico Descendente Recursivo LL(1) con Modo Pánico, AST inmutable y Manejador de Errores `L001`–`L203` y `S001`–`S009`), sin Tabla de Símbolos ni Análisis Semántico.

## Restricciones Obligatorias
1. **Lexer puro (sin `re`):** En `src/ludus/lexer/` está prohibido importar el módulo `re`. Todo el escaneo debe operar carácter por carácter sobre la quíntupla $M = (Q, \Sigma, \delta, q_0, F)$ de 13 estados (`q0`..`q12`, Tabla 4.3) usando clasificación $O(1)$ (`_CHAR_MAP`), desambiguación $O(1)$ (`KEYWORDS`), puntero `forward` y `retract()`.
2. **Tokens oficiales:** Mantener exactamente los 20 tokens de `src/ludus/core/tokens.py` más `EOF`. Las constantes `TECLA_*` se clasifican como `ID`.
3. **Gramática LL(1) y AST inmutable:** La sintaxis de propiedades es `propiedad ID : Tipo = Expr ;` y deben declararse antes de cualquier `regla` (`S009`). Todos los nodos en `src/ludus/parser/ast_nodes.py` (así como `Token` y `TokenTrace`) deben conservar `@dataclass(frozen=True, slots=True)`.
4. **Calidad antes de finalizar:** Toda modificación debe pasar `uv run ruff check src tests`, `uv run mypy src` (modo estricto) y `uv run pytest`.
