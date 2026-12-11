# Plan de Implementación: IDE de Escritorio Nativo (Ludus-DSL)

**Enfoque:** Aplicación de escritorio 100% offline en Python (**CustomTkinter** / **Tkinter**) para visualizar en vivo el análisis léxico (AFD $q_0$–$q_{12}$), el Árbol de Sintaxis Abstracta (AST) y el diagnóstico de errores.

---

## 1. Elección Tecnológica

* **Librería recomendada:** **`customtkinter`** (sobre `tkinter` nativo de Python).
  * *Ventajas:* Aspecto moderno (modo oscuro/claro), sin servidores web ni navegadores externos, funciona 100% offline y se instala con un solo paquete (`uv add customtkinter`).
  * *Alternativa cero dependencias:* Si prefieren no agregar ninguna dependencia externa, todo el diseño es 100% compatible con `tkinter` + `ttk` estándar de Python.
* **Integración CLI:** Se lanzará directamente desde la terminal con `uv run ludus gui` (o `ludus gui examples/juego_plataforma.lud`).

---

## 2. Estructura de Carpetas del Módulo `ide/`

Para mantener la separación de responsabilidades y no mezclar lógica de compilación con la interfaz gráfica, el IDE vivirá desacoplado dentro de `src/ludus/ide/`:

```text
src/ludus/
├── core/                  # tokens.py, errors.py (sin cambios)
├── lexer/
│   ├── dfa_table.py       # Tabla δ(q, c) de estados q0..q12
│   └── scanner.py         # Agregar método opcional `tokenize_with_trace()`
├── parser/
│   ├── ast_nodes.py       # Nodos inmutables del AST
│   └── parser.py          # Parser descendente recursivo
├── ide/                   # Nuevo paquete para el IDE de escritorio
│   ├── __init__.py
│   ├── app.py             # Ventana principal, barra superior y coordinación
│   ├── editor.py          # Editor de código con numeración de líneas y resaltado
│   ├── lexer_panel.py     # Tabla de tokens + visor de traza del AFD (q0..q12)
│   ├── ast_panel.py       # Visor jerárquico colapsable del AST (ttk.Treeview)
│   └── console_panel.py   # Consola de diagnóstico de errores (L* y S*)
└── main.py                # Agregar subcomando `ludus gui`
```

---

## 3. Distribución Visual de la Ventana (Wireframe)

```text
+------------------------------------------------------------------------------+
| [Abrir .lud] [Guardar] [Cargar Ejemplo v] | [▶ Analizar] [Limpiar]           |
+------------------------------------+-----------------------------------------+
| EDITOR DE CÓDIGO (.lud)            | [ Pestaña: Tokens & AFD ] [ Pestaña: AST]|
| 01 | // Programa de prueba         | +------+-----------+-----------+------+ |
| 02 | actor Jugador {               | | Pos  | TokenType | Lexema    | Est. | |
| 03 |     propiedad vidas : entero  | +------+-----------+-----------+------+ |
| 04 |       = 3;                    | | 2:1  | KW_ACTOR  | 'actor'   | q1   | |
| 05 |     ...                       | | 2:7  | ID        | 'Jugador' | q1   | |
|                                    | +------+-----------+-----------+------+ |
|                                    | Traza AFD del token seleccionado:       |
|                                    | q0 -('J')-> q1 -('u')-> ... -> retract  |
+------------------------------------+-----------------------------------------+
| CONSOLA DE DIAGNÓSTICO                                                       |
| ✔ Análisis Léxico: 42 tokens reconocidos | ✔ Análisis Sintáctico: AST válido |
| (o en caso de error) ✖ [L201] Línea 8, Columna 12: Carácter '!' aislado...   |
+------------------------------------------------------------------------------+
```

---

## 4. Plan de Implementación por Fases

### Fase 1: Instrumentación del Lexer para Traza del AFD
*Archivo:* `src/ludus/lexer/scanner.py`

1. Crear una `dataclass(frozen=True)` llamada `TokenTrace(token: Token, transitions: tuple[str, ...])` que guarde el token emitido y la lista de pasos ejecutados por $\delta(q, c)$ (ej. `q0 --('9')--> q2 --('.')--> q10 --('8')--> q11`).
2. Implementar el método `Lexer.tokenize_with_trace() -> list[TokenTrace]` sin alterar el comportamiento ni el rendimiento del método estándar `tokenize()`.

### Fase 2: Ventana Principal y Editor de Código
*Archivos:* `src/ludus/ide/app.py`, `src/ludus/ide/editor.py`

1. Construir la ventana principal dividida en paneles redimensionables (`PanedWindow` o grid con pesos).
2. Implementar el componente `CodeEditor` con:
   * Barra lateral izquierda sincronizada con **números de línea**.
   * **Resaltado de sintaxis ligero** usando `tag_configure` de Tkinter alimentado por los tokens de su propio `Lexer` (palabras clave en azul/morado, tipos en cian, números en naranja, comentarios en gris).
   * Subrayado en rojo de la línea exacta cuando ocurra un `LexicalError` o `SyntaxErrorLudus`.
3. Añadir barra de herramientas superior con botones: **Abrir archivo**, **Guardar**, **Selector de ejemplos** (`juego_plataforma.lud`, `errores_lexicos.lud`) y **Analizar (F5)**.

### Fase 3: Inspector Léxico y Visor del AFD
*Archivo:* `src/ludus/ide/lexer_panel.py`

1. Usar `ttk.Treeview` para mostrar la tabla de tokens con columnas: `Línea:Col`, `TokenType`, `Lexema` y `Estado Final`.
2. Al hacer clic en cualquier fila de la tabla:
   * Resaltar el lexema correspondiente dentro del `CodeEditor`.
   * Mostrar en el cuadro inferior la **traza paso a paso de estados del AFD** (`q0 -> ... -> retract`) para demostrar visualmente *Maximal Munch* y el determinismo en tiempo $O(n)$.

### Fase 4: Visor del Árbol de Sintaxis Abstracta (AST) y Consola
*Archivos:* `src/ludus/ide/ast_panel.py`, `src/ludus/ide/console_panel.py`

1. **Panel AST:** Recorrer recursivamente el `ProgramNode` devuelto por `parse(tokens)` e insertar cada nodo en un `ttk.Treeview` jerárquico expandible (`ProgramNode` $\rightarrow$ `ActorNode` $\rightarrow$ `PropiedadNode` / `ReglaNode` $\rightarrow$ `CondicionalNode` / `BinOpNode`).
2. **Consola de Diagnóstico:** Capturar `LexicalError` y `SyntaxErrorLudus` en un bloque `try/except`:
   * Si todo es válido: mostrar resumen en verde (cantidad de tokens, actores y reglas).
   * Si hay error: mostrar en rojo el código (`L001`, `L201`, `S001`, etc.), la línea/columna y el mensaje explicativo.

### Fase 5: Integración con CLI y Pruebas
*Archivos:* `src/ludus/main.py`, `pyproject.toml`

1. Agregar `customtkinter` en `pyproject.toml` (o dejarlo como dependencia opcional `gui`).
2. Registrar el comando `ludus gui [archivo]` en `src/ludus/main.py` para abrir el IDE precargando opcionalmente un archivo `.lud`.
3. Verificar con `ruff check`, `mypy src` y pruebas unitarias que `tokenize_with_trace()` no rompa ningún test existente.

---

## 5. Prompt Listo para Agentes de IA (Copilot / Codex)

> Implementa el IDE de escritorio nativo para Ludus-DSL siguiendo `plan_ide_escritorio_ludus.md`:
> 1. En `src/ludus/lexer/scanner.py`, añade `TokenTrace` y `tokenize_with_trace()` para registrar la secuencia de estados del AFD (`q0`..`q12`) por cada token, manteniendo intacto `tokenize()` y sin usar el módulo `re`.
> 2. Crea el paquete `src/ludus/ide/` usando `customtkinter` (con fallback o widgets `ttk.Treeview` para tablas y árboles) con los archivos `app.py`, `editor.py`, `lexer_panel.py`, `ast_panel.py` y `console_panel.py`.
> 3. El IDE debe permitir abrir/guardar archivos `.lud`, cargar `examples/juego_plataforma.lud`, ejecutar el análisis léxico y sintáctico con un botón o `F5`, mostrar la tabla de tokens con la traza del AFD al seleccionar un token, renderizar el AST de forma colapsable y resaltar en el editor la línea de cualquier `LexicalError` o `SyntaxErrorLudus`.
> 4. Agrega el comando `ludus gui` en `src/ludus/main.py` y verifica que `ruff`, `mypy` y `pytest` pasen correctamente.