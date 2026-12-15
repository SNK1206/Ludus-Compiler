# Ludus-DSL (`Ludus-Compiler`)

**Lenguaje Unificado Didáctico para Unidades y Sprites** — Compilador *Front-End* (Léxico y Sintáctico) e IDE de escritorio nativo en Python para la enseñanza de teoría de compiladores.

## Estado actual del compilador

El proyecto implementa las fases **Léxica y Sintáctica** del *Front-End*:

- **Análisis Léxico (`src/ludus/lexer/`):** Autómata Finito Determinista (AFD) explícito de 13 estados (`q0`–`q12`) carácter por carácter (sin `re`), *Maximal Munch* con `retract()`, tabla hash $O(1)$ para palabras clave y `tokenize_with_trace()` / `tokenize_with_trace_and_recovery()` para inspección paso a paso y recuperación en Modo Pánico.
- **Análisis Sintáctico (`src/ludus/parser/`):** Parser descendente recursivo LL(1) con `parse()` y `parse_with_recovery()` (recuperación en **Modo Pánico**) y nodos AST inmutables (`@dataclass(frozen=True)`).
- **Manejador de Errores (`src/ludus/core/errors.py`):** Diagnósticos con código, línea y columna para errores léxicos (`L001`–`L203`) y sintácticos (`S001`–`S009`). Los errores léxicos detienen el análisis antes del parser.
- **IDE de Escritorio (`src/ludus/ide/`):** Interfaz gráfica offline (Tkinter estándar) con editor numerado, resaltado léxico, tabla de tokens con traza del AFD, visor colapsable y gráfico del AST, consola de diagnósticos múltiples y diálogos de referencia (**Errores**, **Tokens/AFD**, **Gramática BNF**).

## Estructura del proyecto

```text
ludus-compiler_2.0/
├── docs/
│   ├── especificacion_formal.md   # Tokens oficiales (Tabla 3.2) y AFD (Tabla 4.3)
│   ├── gramatica_bnf.md           # Gramática LL(1), FIRST y FOLLOW
│   └── guia_usuario.md            # Manual rápido del lenguaje .lud
├── examples/
│   ├── juego_plataforma.lud       # Programa canónico válido
│   ├── pong_basico.lud            # Segundo ejemplo válido
│   ├── escalador.lud              # Ejemplo de prueba válido
│   ├── errores_lexicos.lud        # Casos negativos léxicos (L001, L002, L201)
│   └── errores_sintacticos.lud    # Casos negativos sintácticos (Modo Pánico)
├── src/ludus/
│   ├── core/                      # tokens.py, errors.py
│   ├── lexer/                     # dfa_table.py, scanner.py
│   ├── parser/                    # ast_nodes.py, parser.py
│   ├── ide/                       # app.py, editor.py, lexer_panel.py, ast_panel.py, ast_canvas.py, console_panel.py, reference_dialogs.py
│   └── main.py                    # CLI (`ludus lex|ast|check|gui`)
├── ejecutar_ide.py                # Lanzador directo opcional del IDE
└── tests/                         # test_lexer.py, test_parser.py, test_cli.py, test_ide.py
```

## Tabla de los 20 Tokens Oficiales (`TokenType`)

Definidos en `src/ludus/core/tokens.py` (más `EOF`):

| Categoría | Token (`TokenType`) | Lexemas / Patrón |
| :--- | :--- | :--- |
| Palabras Reservadas (5) | `KW_ACTOR`, `KW_PROPIEDAD`, `KW_REGLA`, `KW_SI`, `KW_SINO` | `actor`, `propiedad`, `regla`, `si`, `sino` |
| Tipos de Dato (3) | `TYPE_ENTERO`, `TYPE_REAL`, `TYPE_BOOL` | `entero`, `real`, `booleano` |
| Dominio (2) | `EVT_SYS`, `ACT_SYS` | Eventos: `al_iniciar`, `al_presionar`, `al_colisionar` / Acciones: `aplicar_impulso`, `destruir`, `mover`, `crear` |
| Identificadores y Literales (4) | `ID`, `LIT_INT`, `LIT_REAL`, `LIT_BOOL` | `[a-zA-Z_][a-zA-Z0-9_]*`, `0 \| [1-9][0-9]*`, `entero '.' [0-9]+`, `verdadero \| falso` |
| Operadores (3) | `OP_REL`, `OP_ASIG`, `OP_ARIT` | `==`, `!=`, `<`, `>`, `<=`, `>=` / `=` / `+`, `-`, `*`, `/` |
| Delimitadores y Fin (3 + `EOF`) | `DELIM_LLAVE`, `DELIM_PAREN`, `DELIM_SEP`, `EOF` | `{`, `}` / `(`, `)` / `:`, `;`, `,` / Fin de archivo |

Para la especificación completa de estados del AFD (`q0`–`q12`), consulta [docs/especificacion_formal.md](docs/especificacion_formal.md).

## Catálogo de Errores

| Código | Fase | Descripción |
| :--- | :--- | :--- |
| `L001` | Léxico | Comentario de bloque `/*` sin cerrar antes del fin de archivo (`EOF`). |
| `L002` | Léxico | Literal numérico con ceros a la izquierda no permitido (ej. `05`). |
| `L003` | Léxico | Número real mal formado sin dígitos decimales (ej. `5.`). |
| `L004` | Léxico | Palabra reservada mal escrita (con sugerencia, ej. `propdad`). |
| `L201` | Léxico | Carácter `!` aislado; debe usarse `!=` para desigualdad. |
| `L203` | Léxico | Carácter inesperado o fuera del alfabeto $\Sigma$ (ej. `@`, `"`). |
| `S001` | Sintáctico | Token inesperado o faltante (`;`, `:`, `=`, `(`, `)`). |
| `S002` | Sintáctico | Programa vacío: debe declarar al menos un `actor`. |
| `S003` | Sintáctico | Bloque de `actor` sin llave de cierre `}`. |
| `S004` | Sintáctico | Declaración inválida dentro de `actor`. |
| `S005` | Sintáctico | Parámetro de evento inválido en `regla`. |
| `S006` | Sintáctico | Bloque `{ ... }` de regla o condicional sin cierre `}`. |
| `S007` | Sintáctico | Sentencia inesperada dentro de bloque. |
| `S008` | Sintáctico | Expresión aritmética o relacional inválida. |
| `S009` | Sintáctico | Propiedad declarada después de una regla. |

## Instalación rápida

```bash
uv sync --extra dev
```

## Uso (CLI e IDE)

| Comando | Qué hace |
| :--- | :--- |
| `uv run ludus lex <archivo.lud>` | Ejecuta el AFD (`q0`–`q12`) e imprime la tabla de tokens con línea, columna, tipo y lexema. |
| `uv run ludus ast <archivo.lud>` | Ejecuta léxico + parser descendente recursivo e imprime el Árbol de Sintaxis Abstracta (AST). |
| `uv run ludus check <archivo.lud>` | Ejecuta léxico y parser en Modo Pánico (reporta múltiples errores si existen). |
| `uv run ludus gui [archivo.lud]` | Abre el IDE de escritorio nativo (opcionalmente precargando un archivo `.lud`). |
| `uv run ludus --help` | Muestra la ayuda general de la CLI (también disponible por subcomando, ej. `ludus check --help`). |

Ejemplos:

```bash
uv run ludus lex examples/juego_plataforma.lud
uv run ludus ast examples/juego_plataforma.lud
uv run ludus check examples/juego_plataforma.lud
uv run ludus check examples/errores_sintacticos.lud
uv run ludus gui examples/juego_plataforma.lud
```

## Pruebas y calidad

| Comando | Qué hace |
| :--- | :--- |
| `uv run pytest` | Ejecuta todas las pruebas automatizadas en `tests/` (léxico, parser/recuperación, IDE y CLI). |
| `uv run pytest --cov=ludus --cov-report=term-missing` | Ejecuta las pruebas mostrando el porcentaje de cobertura y las líneas no cubiertas en `src/ludus/`. |
| `uv run ruff check src tests` | Analiza el código con el linter para detectar errores de estilo, variables o imports sin usar. |
| `uv run ruff check --fix src tests` | Corrige automáticamente los problemas de estilo e imports que admite Ruff. |
| `uv run mypy src` | Verifica los *type hints* en modo estricto (`strict = true`) para atrapar inconsistencias de tipos antes de ejecutar. |

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src
```
