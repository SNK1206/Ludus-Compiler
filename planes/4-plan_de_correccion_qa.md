# Plan de Corrección QA — Ludus-DSL

Este plan documenta únicamente las acciones recomendadas para corregir los hallazgos del reporte QA. No incluye ejecución ni aplicación de cambios al código fuente.

## Objetivo

Completar la integración semántica en el IDE, mejorar la cobertura de pruebas y cerrar los detalles pendientes sin alterar el comportamiento correcto del compilador y la CLI.

## Alcance

- Integración del análisis semántico en el IDE.
- Gestión visible de errores semánticos.
- Recuperación de errores semánticos.
- Pruebas automatizadas de CLI e IDE.
- Pruebas del simulador 2D.
- Validaciones semánticas adicionales.
- Consolidación de calidad y documentación.

## Prioridad 1 — Integrar el análisis semántico en el IDE

### Archivos relacionados

- `src/ludus/ide/app.py`
- `src/ludus/semantic/analyzer.py`
- `src/ludus/core/errors.py`
- `src/ludus/ide/symbol_panel.py`
- `src/ludus/ide/console_panel.py`

### Acciones propuestas

1. Importar `analyze` o `SemanticAnalyzer` en `LudusIDE.analyze_code()`.
2. Después de confirmar que el parser no produjo errores, ejecutar el análisis semántico.
3. Capturar `SemanticError` y detener el flujo de análisis antes de actualizar el AST o cargar el simulador.
4. Mostrar el diagnóstico semántico en la consola del IDE con código, línea y columna.
5. Resaltar en el editor las líneas relacionadas con los errores semánticos.
6. Cambiar el panel de tabla de símbolos para recibir la `SymbolTable` obtenida por `analyze()`, en lugar de construir una representación parcial directamente desde el AST.
7. Mostrar explícitamente que el análisis sintáctico terminó y el análisis semántico falló.
8. Solo habilitar el simulador cuando el análisis léxico, sintáctico y semántico haya sido exitoso.

### Criterio de aceptación

- Un programa sintácticamente válido pero semánticamente inválido no debe cargar el simulador.
- El IDE debe informar el código semántico correspondiente.
- La tabla de símbolos debe representar los ámbitos y propiedades validados.
- Los ejemplos negativos semánticos deben producir un resultado visible y coherente en el IDE.

## Prioridad 2 — Completar la gestión de errores semánticos

### Archivos relacionados

- `src/ludus/semantic/analyzer.py`
- `src/ludus/core/errors.py`
- `src/ludus/main.py`

### Acciones propuestas

1. Evaluar la implementación de una función de análisis con recuperación.
2. Si se adopta recuperación semántica, recopilar una lista de `SemanticError` y continuar validando declaraciones y reglas independientes.
3. Evitar que una propiedad o actor duplicado altere el estado de la tabla de símbolos.
4. En la CLI, decidir y documentar si `check` mostrará el primer error semántico o todos los errores recuperados.
5. Mantener el comportamiento actual de los diagnósticos para quienes se consumen individualmente.
6. Extender los códigos SEM existentes sin inventar códigos incompatibles con la especificación vigente.

### Criterio de aceptación

- El análisis semántico no debe fallar con excepciones genéricas para entradas inválidas esperadas.
- Los errores semánticos conocidos deben incluir código, descripción, línea y columna.
- El modo sin recuperación debe seguir funcionando para las llamadas unitarias existentes.

## Prioridad 3 — Añadir pruebas semánticas adicionales

### Archivo relacionado

- `tests/test_semantic.py`

### Casos sugeridos

- Duplicación de actores.
- Duplicación de propiedades.
- Operaciones aritméticas entre tipos incompatibles.
- Comparaciones entre tipos incompatibles.
- Asignaciones a propiedades reales con literales enteros.
- Identificadores no declarados dentro de expresiones.
- Eventos `al_presionar` sin prefijo `TECLA_*`.
- Eventos `al_iniciar` con argumento.
- Referencias a actores creados dinámicamente.
- Referencias a actores inexistentes en `destruir` y `al_colisionar`.
- Número incorrecto de argumentos en todas las acciones del sistema.
- Valores iniciales que no sean constantes cuando corresponda.
- División por cero cuando sea una expresión constante conocida.
- Recuperación semántica si se implementa.

### Criterio de aceptación

- Cada código semántico confirmado debe tener al menos una prueba directa.
- Los casos válidos deben verificar la tabla de símbolos generada.
- Los casos inválidos deben verificar el código y la ubicación del error.

## Prioridad 4 — Ampliar las pruebas del parser y lexer

### Archivos relacionados

- `tests/test_parser.py`
- `tests/test_lexer.py`

### Acciones propuestas

1. Conservar las pruebas recientes de terminación ante palabras deletreadas.
2. Añadir casos de recuperación para estructuras que produzcan pérdida de contexto.
3. Verificar que un bloque sin cerrar termine antes del EOF.
4. Verificar que una propiedad después de una regla genere `S009`.
5. Verificar expresiones incompletas y paréntesis faltantes.
6. Verificar números mal formados, comentarios sin cerrar y caracteres aislados inválidos.
7. Aumentar las pruebas de todos los operadores léxicos compuestos.

### Casos límite sugeridos

- Programa vacío.
- Actor vacío.
- Dos actores válidos consecutivos.
- Dos actores duplicados.
- Dos propiedades duplicadas.
- Propiedad después de una regla.
- Sentencia no reconocida dentro de un bloque.
- Cierre ausente de actor, regla o condicional.
- `!` aislado y operador `!=` válido.
- Ceros a la izquierda y reales mal formados.

### Criterio de aceptación

- Ningún caso de recuperación puede provocar bucles infinitos.
- Cada camino sintáctico importante debe tener una prueba positiva o negativa.
- Los mensajes reportados deben contener posición coherente.

## Prioridad 5 — Crear pruebas de integración para CLI

### Archivo relacionado

- `tests/test_semantic.py` o un nuevo módulo `tests/test_cli.py`

### Acciones propuestas

1. Crear pruebas de entrada y salida para `cmd_lex`.
2. Crear pruebas para `cmd_ast`.
3. Crear pruebas para `cmd_symbols`.
4. Crear pruebas para `cmd_check`.
5. Verificar códigos de salida exitosos y fallidos.
6. Verificar rutas inexistentes.
7. Verificar archivos vacíos.
8. Verificar errores léxicos sin que se conviertan en errores sintácticos secundarios.
9. Verificar que Rich no sea obligatorio mediante una ruta sin dependencia opcional.

### Criterio de aceptación

- Los comandos existentes deben producir salida estable y códigos de salida adecuados.
- Los errores conocidos deben capturarse como diagnósticos Ludus, no como excepciones Python no controladas.

## Prioridad 6 — Crear pruebas del IDE y simulador

### Archivos relacionados

- `src/ludus/ide/app.py`
- `src/ludus/ide/editor.py`
- `src/ludus/ide/simulator_panel.py`
- `src/ludus/ide/lexer_panel.py`
- `src/ludus/ide/ast_panel.py`
- `src/ludus/ide/symbol_panel.py`
- `src/ludus/ide/console_panel.py`

### Acciones propuestas

1. Separar lógica no gráfica de los paneles cuando sea posible para facilitar pruebas.
2. Crear pruebas de construcción de datos sin abrir una ventana real.
3. Verificar que `clear()` limpie todos los paneles y marcas del editor.
4. Verificar que `open_file()` y `save_file()` manejen errores de acceso.
5. Verificar carga de ejemplos válidos e inválidos.
6. Verificar que el análisis semántico impida cargar la vista previa.
7. Verificar reinicio y pausa del simulador.
8. Verificar ejecución de reglas `al_iniciar`.
9. Verificar eventos `al_presionar` con las teclas soportadas.
10. Verificar detección de colisiones y acciones `destruir`, `crear`, `mover` y `aplicar_impulso`.
11. Verificar ciclo de pausa y reanudación sin múltiples temporizadores activos.
12. Documentar si CustomTkinter es obligatorio o opcional.

### Criterio de aceptación

- Ningún componente gráfico debe perder el estado interno al limpiar o reiniciar.
- El simulador no debe aceptar programas no validados semánticamente.
- Las acciones principales deben tener pruebas unitarias o de integración por AST.

## Prioridad 7 — Revisar consistencia de la implementación con la documentación

### Archivos relacionados

- `README.md`
- `docs/especificacion_formal.md`
- `docs/gramatica_bnf.md`
- `docs/guia_usuario.md`
- `LudusCompiler_Fases.md`

### Acciones propuestas

1. Verificar que el IDE ejecute realmente todas las fases documentadas.
2. Evitar afirmar diagnósticos semánticos múltiples si aún no existe recuperación semántica.
3. Actualizar el estado de implementación del simulador si requiere validación previa.
4. Documentar qué errores se pueden recuperar y cuáles son terminales.
5. Documentar los casos admitidos por el simulador que no pertenezcan al lenguaje formal.

### Criterio de aceptación

- La documentación debe coincidir con el comportamiento verificable del programa.
- La lista de características completadas no debe describir como terminada una integración pendiente.

## Orden de ejecución recomendado

1. Integración semántica en el IDE.
2. Corrección y bloqueo de cargas inválidas en el simulador.
3. Pruebas semánticas adicionales.
4. Pruebas de CLI.
5. Recuperación semántica, si forma parte del alcance académico.
6. Pruebas del simulador e IDE.
7. Actualización documental.

## Validaciones finales

Al aplicar el plan, ejecutar en este orden:

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src
uv run pytest --cov=ludus --cov-report=term-missing
```

Además, validar manualmente:

- `uv run ludus check examples/juego_plataforma.lud`
- `uv run ludus check examples/pong_basico.lud`
- `uv run ludus check examples/errores_sintacticos.lud`
- `uv run ludus check examples/errores_lexicos.lud`
- `uv run ludus gui examples/juego_plataforma.lud`

## Riesgos

- Modificar el parser sin volver a ejecutar todas las pruebas puede reintroducir bucles de recuperación.
- Añadir recuperación semántica sin cuidar los ámbitos puede producir falsos positivos o negativos.
- Ejecutar el simulador sin validación semántica puede ocultar errores de tipos.
- Las pruebas gráficas pueden ser frágiles si dependen de hardware o entorno Tk.

## Evidencia base del reporte QA

- 30 pruebas unitarias aprobadas.
- `ruff check`: aprobado.
- `mypy src`: aprobado.
- Cobertura global aproximada: 46%.
- Cobertura del IDE: 0% en sus módulos principales.
- Ejemplos positivos: aprobados.
- Ejemplos negativos: producen diagnósticos esperados por sintaxis o léxico.
- Hallazgo principal: falta integración de análisis semántico en `analyze_code()` del IDE.
