# Plan por fases: Analizador Sintáctico de Ludus-DSL

**Objetivo:** completar el analizador sintáctico de Ludus-DSL, conectarlo con una tabla de símbolos y dejar preparada la base para el análisis semántico y el código intermedio.

## Estado inicial

Ya existe un parser descendente recursivo que recibe `list[Token]` y construye un AST inmutable. También existen la gramática base, los nodos del AST, errores con línea/columna y pruebas básicas.

Las fases siguientes son un plan de trabajo. No se consideran implementadas hasta cumplir sus entregables y criterios de aceptación.

## Fase 1 — Formalización de la gramática LL(1)

**Objetivo:** documentar formalmente la gramática que utiliza el parser.

**Archivos:** `docs/gramatica_bnf.md`.

**Tareas:**

1. Definir `G = (V, T, P, S)`, con los tokens oficiales y `<Programa>` como símbolo inicial.
2. Convertir las reglas con `*`, `+` y `[]` a BNF pura.
3. Eliminar ambigüedades, recursividad por la izquierda y conflictos mediante factorización.
4. Documentar `FIRST` y `FOLLOW` de los no terminales principales y justificar que la gramática es LL(1).

**Entregable:** gramática BNF completa con tablas `FIRST` y `FOLLOW`.

**Criterio de finalización:** cada producción usada por `parser.py` aparece en la documentación y no quedan construcciones EBNF sin explicar.

## Fase 2 — Recuperación de errores sintácticos

**Objetivo:** permitir que el parser reporte varios errores en una sola ejecución.

**Archivos:** `src/ludus/parser/parser.py`, `src/ludus/core/errors.py`, `examples/errores_sintacticos.lud`.

**Tareas:**

1. Mantener `parse()` y agregar `parse_with_recovery() -> tuple[ProgramNode | None, list[SyntaxErrorLudus]]`.
2. Añadir `self.errors` y conservar código, mensaje, línea y columna de cada diagnóstico.
3. Implementar `_synchronize()` con estos puntos de recuperación: `;`, `}`, `propiedad`, `regla`, `actor` y `EOF`.
4. Estandarizar los errores sintácticos `S001`–`S009`.
5. Crear un ejemplo con varios errores intencionales.

**Entregable:** parser con modo normal y modo pánico, sin romper la API existente.

**Criterio de finalización:** el ejemplo negativo produce varios diagnósticos y el parser continúa hasta encontrar el siguiente punto válido.

## Fase 3 — Tabla de símbolos

**Objetivo:** registrar actores y propiedades declarados en el AST.

**Archivos:** `src/ludus/core/symbol_table.py`, `src/ludus/core/errors.py`.

**Tareas:**

1. Crear `PropertySymbol` con nombre, tipo, valor inicial y ubicación.
2. Crear `ActorScope` con sus propiedades.
3. Crear `SymbolTable` con `define_actor()`, `resolve_actor()`, `has_actor()` y acceso de solo lectura.
4. Agregar `SemanticError` y los códigos `SEM001`–`SEM004`.
5. Detectar actores duplicados, propiedades duplicadas, tipos incompatibles e identificadores no declarados.

**Entregable:** tabla construible a partir del AST y diagnósticos semánticos básicos.

**Criterio de finalización:** un programa válido produce ámbitos correctos y los duplicados generan errores con ubicación precisa.

## Fase 4 — Visitor y análisis semántico base

**Objetivo:** separar el recorrido del AST de las reglas del parser y validar el programa antes de futuras fases de síntesis.

**Archivos:** `src/ludus/parser/visitor.py`, `src/ludus/semantic/__init__.py`, `src/ludus/semantic/analyzer.py`.

**Tareas:**

1. Definir `ASTVisitor` con métodos para programa, actor, propiedad, regla, sentencias y expresiones.
2. Implementar `SemanticAnalyzer` en dos pasadas:
   - registrar actores y propiedades;
   - validar referencias, asignaciones, condiciones y acciones.
3. Comprobar tipos `entero`, `real` y `booleano`, permitiendo promoción de entero a real cuando corresponda.
4. Validar argumentos numéricos y referencias usadas por eventos y acciones.

**Entregable:** análisis semántico que recibe un `ProgramNode` y devuelve una `SymbolTable` validada o errores.

**Criterio de finalización:** los casos válidos pasan y los casos con tipos o referencias incorrectas reciben diagnósticos `SEM*`.

## Fase 5 — Integración, IDE y pruebas

**Objetivo:** hacer visibles las nuevas capacidades desde la CLI y el IDE, y cubrirlas con pruebas.

**Archivos:** `src/ludus/main.py`, `src/ludus/ide/`, `tests/`, `LudusCompiler_Fases.md`, `pyproject.toml`.

**Tareas:**

1. Añadir `ludus symbols <archivo.lud>` para mostrar actores, propiedades, tipos y ubicaciones.
2. Añadir `ludus check <archivo.lud>` para ejecutar lexer, parser con recuperación y análisis semántico.
3. Crear `src/ludus/ide/symbol_panel.py` y una pestaña de tabla de símbolos.
4. Mostrar múltiples diagnósticos en la consola y marcar todas las líneas afectadas.
5. Añadir pruebas para recuperación, tabla de símbolos, tipos, referencias y comandos.
6. Actualizar `LudusCompiler_Fases.md` y revisar dependencias no utilizadas.

**Entregable:** flujo integrado `Lexer → Parser → SymbolTable → SemanticAnalyzer` disponible en CLI e IDE.

**Criterio de finalización:** la documentación, el IDE, la CLI y las pruebas reflejan el mismo flujo y no quedan módulos planificados sin integrar.

## Orden y dependencias

```text
Fase 1 → Fase 2 → Fase 3 → Fase 4 → Fase 5
```

La Fase 1 puede documentarse primero. La Fase 2 depende del parser actual; la Fase 3 depende del AST; la Fase 4 depende de la tabla de símbolos; y la Fase 5 debe ejecutarse después de estabilizar las fases anteriores.

## Resultado esperado

Al completar todas las fases, Ludus-Compiler tendrá un Front-End completo: lexer, parser con recuperación, AST, tabla de símbolos y análisis semántico base. La generación de IR y las fases de código objetivo quedan fuera de este plan.
