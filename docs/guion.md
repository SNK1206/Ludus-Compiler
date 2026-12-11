# Guion de Exposición — Ludus-DSL

Guía paso a paso para demostrar en vivo el **Analizador Léxico** y el **Analizador Sintáctico** de Ludus-DSL desde el IDE (`uv run ludus gui`) y la terminal.

---

## 1. Arquitectura General del Front-End

```text
Código fuente (.lud)
   │
   ▼
[Lexer (AFD q0–q12, sin re)] ──► Flujo de Tokens + Traza δ(q, c)
   │
   ▼
[Parser LL(1) Descendente Recursivo] ──► AST Inmutable + Modo Pánico (S001–S009)
   │
   ▼
[Tabla de Símbolos + Semántico] ──► Ámbitos por Actor y Verificación de Tipos
```

- **Regla de Oro del Lexer:** todo el análisis léxico (`src/ludus/lexer/scanner.py` y `dfa_table.py`) recorre el código carácter por carácter mediante la matriz de transición $\delta(q, c)$ de 13 estados (`q0`–`q12`), sin usar el módulo `re`.

---

## 2. Demo 1 — Código Canónico (`examples/juego_plataforma.lud`)

1. **Abrir el IDE:** `uv run ludus gui examples/juego_plataforma.lud` (o seleccionarlo en el menú **Ejemplo:**).
2. **Explicar los 20 tokens y el AFD:**
   - Abrir la pestaña **Tokens & AFD** y hacer clic en el token `9.81` (`LIT_REAL`) o `==` (`OP_REL`).
   - Mostrar en el panel inferior la traza real de estados:
     `q0 --('9')--> q2 --('.')--> q10 --('8')--> q11 --('1')--> q11 -> retract()`.
   - Abrir el botón **Tokens/AFD** en la barra superior para mostrar la Tabla 3.2 y los 13 estados `q0`–`q12`.
3. **Explicar la Gramática LL(1) y el AST:**
   - Abrir el botón **Gramática BNF** para mostrar `docs/gramatica_bnf.md` (BNF pura, sin recursividad izquierda, `FIRST` y `FOLLOW`).
   - Ir a la pestaña **AST** para mostrar el árbol colapsable y hacer clic en **Ver Árbol Gráfico** (probar **Zoom + / − / Ajustar** y **Pantalla Completa**).

---

## 3. Demo 2 — Errores Léxicos (`examples/errores_lexicos.lud`)

1. Cargar `examples/errores_lexicos.lud` en el IDE o ejecutar `uv run ludus lex examples/errores_lexicos.lud`.
2. Mostrar cómo el AFD detecta el primer error léxico (`L002`: entero con cero a la izquierda `05`) y subraya la línea exacta en rojo en el editor.
3. Comentar los demás errores léxicos documentados en el botón **Errores**:
   - `L001`: comentario de bloque `/*` sin cerrar antes de EOF.
   - `L003`: real mal formado (`5.`).
   - `L201`: `!` aislado (solo es válido `!=`).
   - `L203`: carácter fuera del alfabeto (`@`, `"`).

---

## 4. Demo 3 — Recuperación en Modo Pánico (`examples/errores_sintacticos.lud`)

1. Cargar `examples/errores_sintacticos.lud` en el IDE o ejecutar `uv run ludus check examples/errores_sintacticos.lud`.
2. Mostrar en la consola inferior cómo el parser **no se detiene en el primer error**:
   - Reporta múltiples diagnósticos (`S001`, `S007`, `S009`, `S005`) en una sola pasada.
   - El editor subraya simultáneamente todas las líneas afectadas.
   - Explicar `_synchronize()` en `src/ludus/parser/parser.py`: avanza hasta puntos seguros (`;`, `}`, `propiedad`, `regla`, `actor`, `EOF`) con guarda anti-bucle infinito.

---

## 5. Respaldo Automatizado (Terminal)

```bash
uv run pytest -v
uv run ruff check src tests
uv run mypy src
```
