# Ludus-DSL (`Ludus-Compiler`)

**Lenguaje Unificado Didáctico para Unidades y Sprites** — Compilador *Front-End* e IDE de escritorio nativo en Python para la enseñanza de teoría de compiladores.

## Estado actual del compilador

El proyecto implementa el **Front-End completo** (las fases de generación de código intermedio y código objetivo permanecen pendientes; ver [LudusCompiler_Fases.md](LudusCompiler_Fases.md)):

- **Análisis Léxico (`src/ludus/lexer/`):** Autómata Finito Determinista (AFD) explícito de 13 estados (`q0`–`q12`) carácter por carácter (sin `re`), *Maximal Munch* con `retract()`, tabla hash $O(1)$ para palabras clave y `tokenize_with_trace()` para inspección paso a paso.
- **Análisis Sintáctico (`src/ludus/parser/`):** Parser descendente recursivo LL(1) con `parse()` y `parse_with_recovery()` (recuperación en **Modo Pánico**), nodos AST inmutables (`@dataclass(frozen=True)`) y patrón `ASTVisitor`.
- **Tabla de Símbolos (`src/ludus/core/symbol_table.py`):** Ámbitos por actor (`ActorScope`) y propiedades tipadas (`PropertySymbol`) con detección de duplicados.
- **Análisis Semántico (`src/ludus/semantic/`):** Verificación en dos pasadas (`analyze()` y `analyze_with_recovery()`) de tipos (`entero`, `real`, `booleano`, con promoción `entero -> real`), condiciones booleanas en `si (...)`, referencias a actores, división por cero constante y argumentos de acciones del sistema.
- **Manejador de Errores (`src/ludus/core/errors.py`):** Diagnósticos con código, línea y columna para errores léxicos (`L001`–`L203`), sintácticos (`S001`–`S009`, recuperables en Modo Pánico) y semánticos (`SEM001`–`SEM009`, con recuperación por regla/declaración). Los errores léxicos son terminales y detienen el análisis antes del parser.
- **IDE de Escritorio (`src/ludus/ide/`):** Interfaz gráfica offline (Tkinter estándar; `customtkinter` opcional vía `--extra gui`) con editor numerado, resaltado léxico, tabla de tokens con traza del AFD, visor colapsable del AST, tabla de símbolos validada y consola de diagnósticos múltiples (la pestaña de Vista Previa 2D en `simulator_panel.py` está deshabilitada por defecto para enfocar el IDE en análisis léxico y sintáctico).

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
│   ├── primer codigo.lud          # Ejemplo de prueba válido
│   ├── errores_lexicos.lud        # Casos negativos léxicos (L001, L002, L201)
│   └── errores_sintacticos.lud    # Casos negativos sintácticos (Modo Pánico)
├── src/ludus/
│   ├── core/                      # tokens.py, errors.py, symbol_table.py
│   ├── lexer/                     # dfa_table.py, scanner.py
│   ├── parser/                    # ast_nodes.py, parser.py, visitor.py
│   ├── semantic/                  # analyzer.py
│   ├── ide/                       # app.py, editor.py, lexer_panel.py, ast_panel.py, symbol_panel.py, simulator_panel.py, console_panel.py
│   └── main.py                    # CLI (`ludus lex|ast|symbols|check|gui`)
├── ejecutar_ide.py                # Lanzador directo opcional del IDE
└── tests/                         # test_lexer.py, test_parser.py, test_semantic.py
```

## Instalación rápida

```bash
uv sync --extra dev
# Opcional para tema CustomTkinter en el IDE:
uv sync --extra dev --extra gui
```

## Uso (CLI e IDE)

| Comando | Qué hace |
| :--- | :--- |
| `uv run ludus lex <archivo.lud>` | Ejecuta el AFD (`q0`–`q12`) e imprime la tabla de tokens con línea, columna, tipo y lexema. |
| `uv run ludus ast <archivo.lud>` | Ejecuta léxico + parser descendente recursivo e imprime el Árbol de Sintaxis Abstracta (AST). |
| `uv run ludus symbols <archivo.lud>` | Construye e imprime la Tabla de Símbolos (actores, propiedades, tipos, valor inicial y ubicación). |
| `uv run ludus check <archivo.lud>` | Ejecuta todo el *Front-End*: léxico, parser en Modo Pánico y análisis semántico con recuperación (reporta múltiples errores). |
| `uv run ludus gui [archivo.lud]` | Abre el IDE de escritorio nativo (opcionalmente precargando un archivo `.lud`). |
| `uv run ludus --help` | Muestra la ayuda general de la CLI (también disponible por subcomando, ej. `ludus check --help`). |

Ejemplos:

```bash
uv run ludus lex examples/juego_plataforma.lud
uv run ludus ast examples/juego_plataforma.lud
uv run ludus symbols examples/juego_plataforma.lud
uv run ludus check examples/juego_plataforma.lud
uv run ludus check examples/errores_sintacticos.lud
uv run ludus gui examples/juego_plataforma.lud
```

## Pruebas y calidad

| Comando | Qué hace |
| :--- | :--- |
| `uv run pytest` | Ejecuta todas las pruebas automatizadas en `tests/` (léxico, parser/recuperación, tabla de símbolos, semántico y CLI). |
| `uv run pytest --cov=ludus --cov-report=term-missing` | Ejecuta las pruebas mostrando el porcentaje de cobertura y las líneas no cubiertas en `src/ludus/`. |
| `uv run ruff check src tests` | Analiza el código con el linter para detectar errores de estilo, variables o imports sin usar. |
| `uv run ruff check --fix src tests` | Corrige automáticamente los problemas de estilo e imports que admite Ruff. |
| `uv run mypy src` | Verifica los *type hints* en modo estricto (`strict = true`) para atrapar inconsistencias de tipos antes de ejecutar. |

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src
```
