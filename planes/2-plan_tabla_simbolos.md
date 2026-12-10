# Plan propuesto: Tabla de símbolos de Ludus-Compiler

## Objetivo

Registrar los actores y sus propiedades a partir del AST, para que una futura fase semántica pueda resolver nombres, detectar declaraciones duplicadas y comprobar tipos.

## 1. Diseñar las estructuras

Crear `src/ludus/core/symbol_table.py` con:

- `PropertySymbol`: nombre, tipo (`entero`, `real` o `booleano`), valor inicial y ubicación.
- `ActorScope`: nombre y ubicación del actor, más un diccionario de propiedades.
- `SymbolTable`: diccionario global de actores y operaciones para definir y resolver actores.

La tabla tendrá ámbitos por actor, que es la estructura que actualmente representa el lenguaje. No se añadirá una pila de ámbitos anidados hasta que la gramática incorpore funciones o bloques con declaraciones locales.

## 2. Definir reglas y errores

- Rechazar dos actores con el mismo nombre (`SEM001`).
- Rechazar dos propiedades con el mismo nombre dentro de un actor (`SEM002`).
- Conservar línea y columna en cada símbolo para producir diagnósticos precisos.
- Agregar `SemanticError` a `src/ludus/core/errors.py` como excepción específica.

## 3. Construir la tabla desde el AST

Crear una fase separada, por ejemplo `src/ludus/semantic/analyzer.py`, que recorra `ProgramNode`:

1. Registrar todos los `ActorNode`.
2. Registrar las `PropiedadNode` dentro del ámbito de cada actor.
3. Devolver la tabla validada para futuras comprobaciones de reglas y expresiones.

La tabla no se llenará desde el lexer: los identificadores solo se reconocen léxicamente y se resuelven después de construir el AST.

## 4. Pruebas previstas

Añadir pruebas para actores únicos, actores duplicados, propiedades únicas, propiedades duplicadas y resolución de nombres inexistentes. Usar los códigos y ubicaciones de error en las aserciones.

## 5. Integración posterior

Cuando se apruebe este plan, conectar el analizador semántico a un nuevo comando o al flujo `ast`, y después ampliar la validación de tipos, asignaciones, acciones y eventos.

## Orden de ejecución

1. Estructuras y errores.
2. Construcción desde el AST.
3. Pruebas unitarias.
4. Integración con la CLI.
5. Validaciones semánticas adicionales.

Este archivo solo documenta el plan; no implementa ni ejecuta ninguna de estas tareas.
