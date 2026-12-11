# Fases de Ludus-Compiler

Este documento describe las fases implementadas actualmente en Ludus-Compiler, siguiendo como referencia [fases_de_un_compilador.md](fases_de_un_compilador.md). El lenguaje fuente se escribe en archivos `.lud` y representa actores con propiedades y reglas.

## Diagrama de fases

```text
                         Código fuente (.lud)
                                |
                                v
                  +---------------------------+
                  | Análisis léxico           |
                  | IMPLEMENTADO              |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Análisis sintáctico       |
                  | IMPLEMENTADO              |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Análisis semántico        |
                  | IMPLEMENTADO              |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Generación de código IR   |
                  |                           |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Optimización independiente|
                  | de la máquina             |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Generación de código      |
                  | objetivo                  |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  | Optimización dependiente  |
                  | de la máquina             |
                  +-------------+-------------+
                                |
                                v
                         Código objetivo

     . . . . . . . . . . . . . . . . . . . . .
     .       Manejo de errores (implementado)  .
     .       Tabla de símbolos (implementado)  .
     . . . . . . . . . . . . . . . . . . . . .
```

Las líneas verticales muestran el flujo secuencial entre fases del *Front-End* (`Lexer -> Parser -> SymbolTable -> SemanticAnalyzer`). Las fases de síntesis (*Middle-End* y *Back-End*) permanecen pendientes.

## Fases de análisis (Front-End)

### 1. Análisis léxico

- **Implementación:** `src/ludus/lexer/` (`scanner.py`, `dfa_table.py`).
- **Entrada y salida:** recibe el texto del programa y genera tokens con tipo, lexema y ubicación (línea y columna). Incluye `tokenize_with_trace()` para inspección paso a paso en el IDE.
- **Método:** AFD explícito de estados `q0`–`q12`, clasificación de caracteres y estrategia *Maximal Munch*. No usa expresiones regulares.
- **Uso:** `ludus lex examples/juego_plataforma.lud` muestra los tokens.

### 2. Análisis sintáctico

- **Implementación:** `src/ludus/parser/` (`parser.py`, `ast_nodes.py`, `visitor.py`) y gramática LL(1) en `docs/gramatica_bnf.md`.
- **Entrada y salida:** consume los tokens y construye un AST con nodos inmutables.
- **Método y construcciones:** parser descendente recursivo con soporte de recuperación en **Modo Pánico** (`parse_with_recovery()`).
- **Uso:** `ludus ast examples/juego_plataforma.lud` analiza el archivo e imprime el AST.

### 3. Análisis semántico

- **Implementación:** `src/ludus/semantic/` (`analyzer.py`) basado en `ASTVisitor`.
- **Qué hace:** recorre el AST en dos pasadas para registrar actores/propiedades en la `SymbolTable` y validar tipos (`entero`, `real`, `booleano`, con promoción `entero -> real`), condiciones booleanas en `si (...)`, referencias a actores, división por cero constante y argumentos de acciones del sistema. Incluye `analyze_with_recovery()` para recopilar múltiples errores semánticos.
- **Uso:** `ludus check examples/juego_plataforma.lud` ejecuta léxico, sintaxis con recuperación y análisis semántico con recuperación. En el IDE (`ludus gui`), el simulador 2D solo se carga si el análisis semántico aprueba.

## Fases de síntesis (Middle-End y Back-End)

### 4. Generación de código intermedio (IR)

### 5. Optimizador de código independiente de la máquina

### 6. Generador de código

### 7. Optimizador de código dependiente de la máquina

## Componentes transversales

### Tabla de símbolos

`src/ludus/core/symbol_table.py` implementa `SymbolTable`, `ActorScope` y `PropertySymbol`, registrando actores y propiedades con su tipo, valor inicial y ubicación. Se puede inspeccionar con `ludus symbols <archivo.lud>` o desde la pestaña **Tabla de Símbolos** del IDE (`ludus gui`).

### Manejo de errores

`src/ludus/core/errors.py` define `LudusError`, `LexicalError` (`L001`–`L203`), `SyntaxErrorLudus` (`S001`–`S009`) y `SemanticError` (`SEM001`–`SEM009`). Tanto `parse_with_recovery()` (Modo Pánico) como `analyze_with_recovery()` recopilan múltiples diagnósticos en una sola pasada y el IDE marca todas las líneas afectadas. Los errores léxicos detienen el flujo antes del parser para evitar cascadas falsas.
