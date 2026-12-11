# Plan de Implementación — Mejoras Visuales y Pedagógicas del IDE (Ludus-DSL)

**Objetivo:** incorporar las mejores ideas visuales y didácticas (árbol gráfico interactivo, ventanas de referencia y guion de exposición) al IDE de Ludus-DSL **sin modificar** el lenguaje `.lud`, el AFD (`q0`–`q12`), el parser LL(1), el analizador semántico ni la CLI.

---

## Fase 1 — Visor Gráfico del AST con Zoom y Pantalla Completa

**Archivos:** `src/ludus/ide/ast_canvas.py` *(nuevo)*, `src/ludus/ide/ast_panel.py`, `src/ludus/ide/app.py`

1. **Lógica de layout desacoplada de Tkinter (`TreeLayoutNode`, `compute_ast_layout()`):**
   - Convertir el `ProgramNode` en un árbol de nodos etiquetados diferenciando:
     - **Nodos estructurales / no-terminales** (óvalos coloreados por tipo: `ProgramNode`, `ActorNode`, `PropiedadNode`, `ReglaNode`, `CondicionalNode`, `BinOpNode`, etc.).
     - **Hojas / valores terminales** (rectángulos redondeados con el lexema o literal).
   - Calcular posiciones top-down `(cx, cy)` con ancho dinámico y espaciado uniforme (100% testeable sin ventana gráfica).
2. **Lienzo interactivo (`ASTCanvasView` en `tk.Canvas`):**
   - Dibujar conexiones padre $\rightarrow$ hijo, óvalos y rectángulos con scroll horizontal y vertical.
   - Agregar barra superior con controles **`−`**, **porcentaje de zoom**, **`+`**, **`Ajustar`** y **`⛶ Pantalla Completa`** (ventana `tk.Toplevel` independiente).
3. **Integración en el IDE:**
   - Mantener el `ttk.Treeview` colapsable actual en la pestaña **AST** y añadir un botón **"Ver Árbol Gráfico"** que abre o actualiza el visor gráfico con el último `ProgramNode` válido.

---

## Fase 2 — Catálogo de Errores, Simbología (Tokens + AFD) y Visor de Gramática

**Archivos:** `src/ludus/ide/reference_dialogs.py` *(nuevo)*, `src/ludus/ide/app.py`

1. **Catálogo de Errores filtrable (`show_error_catalog()`):**
   - Ventana modal con `ttk.Treeview` y `Combobox` de filtro (`Todos`, `Léxicos`, `Sintácticos`, `Semánticos`).
   - Listar los códigos oficiales de `src/ludus/core/errors.py` (`L001`–`L203`, `S001`–`S009`, `SEM001`–`SEM009`) con descripción y ejemplo breve.
2. **Tabla de Simbología del Lenguaje (`show_symbol_reference()`):**
   - Ventana modal con los **20 tokens oficiales** (Tabla 3.2) y los **13 estados del AFD** (`q0`–`q12`, Tabla 4.3), filtrable por categoría (`Palabras Reservadas`, `Tipos`, `Eventos/Acciones`, `Operadores`, `Delimitadores`, `Estados AFD`).
3. **Visor de Gramática BNF (`show_doc_viewer()`):**
   - Ventana de solo lectura con scroll para abrir directamente `docs/gramatica_bnf.md` y `docs/especificacion_formal.md` desde el IDE.
4. **Barra de herramientas en `app.py`:**
   - Agregar en el extremo derecho de la toolbar 3 botones discretos: **Errores**, **Tokens/AFD** y **Gramática BNF**.

---

## Fase 3 — Guion de Exposición, Pruebas y Validación

**Archivos:** `docs/guion.md` *(nuevo)*, `tests/test_ide.py`

1. **Guion de exposición (`docs/guion.md`):**
   - Guía paso a paso para presentar en clase:
     1. Arquitectura, los 20 tokens y el AFD `q0`–`q12` sin `re` (demo con `juego_plataforma.lud` y traza paso a paso en **Tokens & AFD**).
     2. Gramática LL(1) (`FIRST` / `FOLLOW`), AST colapsable y árbol gráfico.
     3. Demostración en vivo de errores léxicos (`errores_lexicos.lud`) y recuperación en **Modo Pánico** (`errores_sintacticos.lud`).
2. **Pruebas automatizadas (`tests/test_ide.py`):**
   - Probar `compute_ast_layout()` (posiciones válidas sin superposición) y la integridad de los catálogos de errores y tokens en `reference_dialogs.py` (sin requerir `$DISPLAY`).
3. **Validación final:**
   - `.venv/bin/ruff check src tests`
   - `.venv/bin/mypy src`
   - `.venv/bin/pytest -v`

---

## Garantías de no-regresión

- **Cero cambios** en `src/ludus/lexer/`, `src/ludus/parser/`, `src/ludus/semantic/`, `src/ludus/core/` y la CLI (`lex`, `ast`, `symbols`, `check`).
- Las 52 pruebas unitarias e integración existentes permanecen intactas.
