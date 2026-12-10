# Arquitectura y Fases de un Compilador

Este documento describe la estructura estándar de un compilador moderno. Está diseñado de manera **agnóstica al lenguaje de programación** para servir como guía de referencia arquitectónica tanto para desarrolladores humanos como para agentes de inteligencia artificial que necesiten diseñar, implementar o mantener un compilador.

---

## Diagrama de Arquitectura

```text
                                 +---------------------------+
                                 |       Código Fuente       |
                                 +-------------+-------------+
                                               |
                                               v
                                 +---------------------------+
                  ...............|      Análisis Léxico      |...............
                 .               +-------------+-------------+               .
                .                              |                              .
               .                               v                               .
              .                  +---------------------------+                  .
             .   ................|    Análisis Sintáctico    |................   .
            .   .                +-------------+-------------+                .   .
           .   .                               |                               .   .
          .   .                                v                                .   .
         .   .                   +---------------------------+                   .   .
        .   .   .................|    Análisis Semántico     |.................   .   .
       .   .   .                 +-------------+-------------+                 .   .   .
      .   .   .                                |                                .   .   .
     .   .   .                                 v                                 .   .   .
+----+---+---+-----+             +---------------------------+             +-----+---+---+----+
|                  |.............|   Generación de Código    |.............|                  |
|     Tabla de     |             |        Intermedio         |             |   Manejador de   |
|     Símbolos     |             +-------------+-------------+             |     Errores      |
|                  |                           |                           |                  |
+----+---+---+-----+                           v                           +-----+---+---+----+
      .   .   .                  +---------------------------+                  .   .   .
       .   .   ..................|   Optimizador de Código   |..................   .   .
        .   .                    | Independiente de Máquina  |                    .   .
         .   .                   +-------------+-------------+                   .   .
          .   .                                |                                .   .
           .   .                               v                               .   .
            .   .                +---------------------------+                .   .
             .   ................|    Generador de Código    |................   .
              .                  +-------------+-------------+                  .
               .                               |                               .
                .                              v                              .
                 .               +---------------------------+               .
                  ...............|   Optimizador de Código   |...............
                                 |   Dependiente de Máquina  |
                                 +-------------+-------------+
                                               |
                                               v
                                 +---------------------------+
                                 |      Código Objetivo      |
                                 +---------------------------+
```

> **Leyenda:**
> - **Líneas sólidas (`|`, `v`)**: Flujo secuencial de transformación de datos entre fases.
> - **Líneas punteadas (`.`)**: Comunicación bidireccional continua con la Tabla de Símbolos y el Manejador de Errores.

---

## Entradas y Salidas del Sistema

- **Código Fuente (Entrada):** Flujo de caracteres en texto plano escrito en un lenguaje de alto nivel que representa el programa a compilar.
- **Código Objetivo (Salida):** Código máquina nativo, lenguaje ensamblador o *bytecode* optimizado, listo para ser ejecutado por una arquitectura de hardware o una máquina virtual específica.

---

## Fases de Análisis (Front-End)

El *Front-End* se encarga de comprender el código fuente, validar que cumpla las reglas del lenguaje y construir una representación estructurada del mismo.

### 1. Análisis Léxico (Scanner / Lexer)
- **Descripción:** Es la primera fase del compilador. Lee el código fuente carácter por carácter y los agrupa en unidades lógicas con significado llamadas **tokens**.
- **Qué hace:**
  - **Entrada:** Flujo de caracteres (Código Fuente).
  - **Salida:** Flujo de tokens (ej. `<IDENTIFICADOR, "total">`, `<OPERADOR, "+">`, `<NUMERO, 42>`).
  - Elimina espacios en blanco innecesarios, tabulaciones y comentarios.
  - Rastrea números de línea y columna para el reporte de errores.
- **Cuándo se manda a llamar:** Al iniciar la compilación. En muchos diseños modernos, no se ejecuta de golpe, sino **bajo demanda** (el Analizador Sintáctico le solicita el "siguiente token" cada vez que lo necesita).
- **Herramientas comunes:** Lex, Flex, ANTLR, Ragel, expresiones regulares nativas del lenguaje anfitrión.
- **Cómo construirlo (Enfoque general):**
  1. Definir el conjunto de tokens del lenguaje mediante **Expresiones Regulares**.
  2. Implementar un **Autómata Finito Determinista (AFD)** (puede ser codificado manualmente con estructuras `switch/case` o generado automáticamente mediante tablas de transición).
  3. Crear una función principal `getNextToken()` que lea del búfer de entrada, aplique la regla de coincidencia más larga (*maximal munch*), registre identificadores en la Tabla de Símbolos y reporte caracteres inválidos al Manejador de Errores.

### 2. Análisis Sintáctico (Parser)
- **Descripción:** Verifica que la secuencia de tokens cumpla con las reglas gramaticales del lenguaje y organiza dichos tokens en una estructura jerárquica.
- **Qué hace:**
  - **Entrada:** Flujo de tokens.
  - **Salida:** Árbol de Sintaxis Abstracta (**AST**, por sus siglas en inglés) o árbol de derivación.
  - Valida la estructura de expresiones, bloques, declaraciones y sentencias de control.
- **Cuándo se manda a llamar:** Inmediatamente después (o en paralelo bajo demanda) del Análisis Léxico. Es el motor principal que dirige el *Front-End*.
- **Herramientas comunes:** Yacc, Bison, ANTLR, Tree-sitter, Menhir, pest.
- **Cómo construirlo (Enfoque general):**
  1. Definir la gramática del lenguaje en notación **BNF** o **EBNF** (Gramática Libre de Contexto).
  2. Elegir una estrategia de análisis:
     - **Descendente (Top-Down / LL):** Ideal para construcción manual usando *Recursive Descent Parsing* (una función por cada regla gramatical). Para expresiones matemáticas, combinar con *Pratt Parsing* o *Shunting-Yard* para manejar precedencia de operadores.
     - **Ascendente (Bottom-Up / LR, LALR):** Recomendado cuando se utilizan generadores automáticos de parsers.
  3. Diseñar clases o estructuras de datos para cada nodo del AST (ej. `BinaryExprNode`, `IfStatementNode`, `FunctionDeclNode`).

### 3. Análisis Semántico
- **Descripción:** Verifica el significado y la coherencia lógica del programa más allá de su forma gramatical.
- **Qué hace:**
  - **Entrada:** AST y Tabla de Símbolos.
  - **Salida:** AST anotado/decorado (con información de tipos y referencias resueltas).
  - Realiza comprobación de tipos (*Type Checking*), resolución de alcances (*Scope Resolution*), verificación de declaración antes de uso, validación de argumentos en llamadas a funciones y detección de código inalcanzable.
- **Cuándo se manda a llamar:** Una vez que el Analizador Sintáctico ha construido el AST (ya sea el árbol completo o subárboles específicos).
- **Herramientas comunes:** Suele escribirse a mano sobre el AST, o mediante frameworks de atributos gramaticales y sistemas de tipos (como el patrón *Visitor* en cualquier lenguaje OOP/funcional).
- **Cómo construirlo (Enfoque general):**
  1. Implementar un recorrido sobre el AST (usualmente en profundidad / *Depth-First Search*) utilizando el **patrón Visitor** o *Pattern Matching*.
  2. Mantener una pila de ámbitos (*Scope Stack*) conectada a la Tabla de Símbolos para entrar y salir de bloques (`{ ... }`, funciones, clases).
  3. Aplicar reglas de inferencia y compatibilidad de tipos en cada nodo de expresión y asignación.

---

## Fases de Síntesis (Middle-End y Back-End)

Estas fases transforman el programa validado en código ejecutable eficiente.

### 4. Generación de Código Intermedio (IR)
- **Descripción:** Traduce el AST anotado a una representación intermedia (**IR** - *Intermediate Representation*) de bajo nivel, pero todavía independiente de la arquitectura de hardware destino.
- **Qué hace:**
  - **Entrada:** AST anotado.
  - **Salida:** Código Intermedio (ej. Código de Tres Direcciones / TAC, formato SSA - *Static Single Assignment*, o Grafo de Flujo de Control / CFG).
  - Descompone expresiones complejas y estructuras de alto nivel (`for`, `while`, `switch`) en instrucciones simples, saltos condicionales y variables temporales.
- **Cuándo se manda a llamar:** Inmediatamente después de que el Análisis Semántico confirma que no existen errores lógicos ni de tipos.
- **Herramientas comunes:** LLVM IR, MLIR, Cranelift, GCC GIMPLE, JVM Bytecode.
- **Cómo construirlo (Enfoque general):**
  1. Diseñar un conjunto mínimo de instrucciones atómicas (asignación, operaciones aritméticas/lógicas, saltos condicionales/incondicionales, llamadas a función, lectura/escritura de memoria).
  2. Recorrer el AST generando instrucciones lineales y creando etiquetas (`L1`, `L2`) para el control de flujo y registros virtuales temporales (`t1`, `t2`).
  3. Opcionalmente, agrupar las instrucciones en **Bloques Básicos** para formar un Grafo de Flujo de Control (CFG).

### 5. Optimizador de Código Independiente de la Máquina
- **Descripción:** Mejora el Código Intermedio para que sea más rápido, consuma menos memoria o sea más pequeño, sin asumir características de ningún procesador específico.
- **Qué hace:**
  - **Entrada:** Código Intermedio (IR).
  - **Salida:** Código Intermedio optimizado (misma semántica, mejor rendimiento).
  - Aplica transformaciones como: plegado de constantes (*Constant Folding*), eliminación de código muerto (*Dead Code Elimination*), propagación de copias, eliminación de subexpresiones comunes (*CSE*) e *inlining* de funciones.
- **Cuándo se manda a llamar:** Después de generar el Código Intermedio y antes de la generación de código objetivo. Suele ejecutarse en múltiples pasadas (*passes*) configurables según el nivel de optimización (ej. `-O1`, `-O2`, `-O3`).
- **Herramientas comunes:** LLVM Pass Manager, MLIR Passes, bibliotecas de análisis de flujo de datos.
- **Cómo construirlo (Enfoque general):**
  1. Diseñar una arquitectura de **tubería de pasadas (Pass Pipeline)** donde cada optimización es un módulo independiente que recibe un IR y devuelve un IR transformado.
  2. Implementar algoritmos de **Análisis de Flujo de Datos** (ej. análisis de variables vivas / *Liveness Analysis*, definiciones alcanzables) sobre el CFG.
  3. Garantizar que cada transformación preserve estrictamente el comportamiento observable del programa original.

### 6. Generador de Código
- **Descripción:** Traduce el Código Intermedio optimizado al lenguaje ensamblador o código máquina específico de la arquitectura objetivo (x86-64, ARM64, RISC-V, WebAssembly, etc.).
- **Qué hace:**
  - **Entrada:** Código Intermedio optimizado.
  - **Salida:** Código Objetivo (ensamblador o binario).
  - Realiza tres tareas críticas: **Selección de instrucciones** (mapear IR a instrucciones reales de la CPU), **Asignación de registros** (mapear infinitos temporales a los registros físicos limitados de la CPU) y **Planificación de instrucciones**.
- **Cuándo se manda a llamar:** Tras finalizar las optimizaciones independientes de la máquina.
- **Herramientas comunes:** LLVM Backends, Cranelift, GNU Assembler (GAS), NASM, DynASM.
- **Cómo construirlo (Enfoque general):**
  1. Definir el modelo de la máquina objetivo (registros disponibles, convenciones de llamada / ABI, modos de direccionamiento).
  2. Implementar la **Selección de Instrucciones** (ej. *Maximal Munch* sobre árboles de expresiones o coincidencia de patrones).
  3. Implementar la **Asignación de Registros** usando algoritmos clásicos como *Linear Scan* (rápido, ideal para compiladores JIT) o *Graph Coloring* (óptimo, ideal para compiladores AOT), gestionando el volcado a memoria (*spilling*) cuando faltan registros.

### 7. Optimizador de Código Dependiente de la Máquina
- **Descripción:** Realiza ajustes finos directamente sobre el código objetivo aprovechando las características específicas del hardware (arquitectura de pipeline, caché, instrucciones vectoriales SIMD, modos de direccionamiento).
- **Qué hace:**
  - **Entrada:** Código Objetivo generado.
  - **Salida:** Código Objetivo final altamente optimizado.
  - Aplica optimización de mirilla (*Peephole Optimization* —ej. reemplazar `mov eax, 0` por `xor eax, eax`—), reordenamiento de instrucciones para evitar atascos en el *pipeline* del procesador y uso de instrucciones especializadas del CPU.
- **Cuándo se manda a llamar:** Es la última fase de transformación, justo antes de emitir el archivo ejecutable o ensamblador final.
- **Herramientas comunes:** Backends específicos de LLVM/GCC, optimizadores post-enlace (BOLT).
- **Cómo construirlo (Enfoque general):**
  1. Implementar un escáner de ventana deslizante (*Peephole*) que inspeccione bloques pequeños de 2 a 5 instrucciones consecutivas y las sustituya por equivalentes más rápidos o cortos mediante reglas de reescritura.
  2. Eliminar cargas y almacenamientos redundantes consecutivos hacia la misma dirección de memoria o registro.

---

## Componentes Transversales

Estos módulos no son fases secuenciales, sino servicios compartidos a los que acceden todas las fases del compilador (representados por las líneas punteadas en el diagrama).

### Tabla de Símbolos (Symbol Table)
- **Descripción:** Estructura de datos centralizada que almacena metadatos sobre todos los identificadores declarados en el programa (variables, funciones, clases, tipos, constantes).
- **Qué hace:** Guarda nombre, tipo de dato, ámbito (*scope*), dirección o desplazamiento en memoria (*offset*), tamaño y parámetros de cada símbolo.
- **Cuándo se manda a llamar:**
  - *Léxico/Sintáctico:* Para insertar nuevos identificadores encontrados.
  - *Semántico:* Para consultar tipos y verificar duplicados o declaraciones faltantes.
  - *Generación de Código:* Para conocer ubicaciones de memoria y tamaños de reserva en la pila (*stack*).
- **Cómo construirla (Enfoque general):**
  - Implementar una **Tabla Hash (Diccionario/Mapa)** para búsquedas en tiempo $O(1)$.
  - Para soportar ámbitos anidados (variables globales vs. locales), estructurarla como una **Pila de Tablas Hash** o un árbol de entornos donde cada tabla apunta a su ámbito padre (*Parent Pointer*).

### Manejador de Errores (Error Handler)
- **Descripción:** Subsistema encargado de detectar, registrar, formatear y reportar cualquier anomalía encontrada durante la compilación, intentando recuperarse para encontrar múltiples errores en una sola ejecución.
- **Qué hace:** Clasifica errores (léxicos, sintácticos, semánticos, advertencias), captura el contexto exacto (archivo, línea, columna, fragmento de código) y decide si abortar la compilación o continuar.
- **Cuándo se manda a llamar:** Cada vez que cualquier fase detecta una entrada inválida, una violación de reglas o un fallo interno.
- **Cómo construirlo (Enfoque general):**
  - Crear una interfaz centralizada con métodos como `reportError(phase, location, message, severity)`.
  - Almacenar los diagnósticos en una lista/cola para imprimirlos ordenadamente al final (o en tiempo real).
  - Implementar estrategias de **recuperación de errores** en el parser (como el *Modo Pánico*, descartando tokens hasta encontrar un delimitador seguro como `;` o `}`) para evitar cascadas de errores falsos.