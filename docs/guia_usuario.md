# Guía de Usuario — Ludus-DSL

**Lenguaje Unificado Didáctico para Unidades y Sprites**  
Extensión de archivos fuente: `.lud`

---

## 1. ¿Qué es Ludus-DSL?

**Ludus-DSL** es un lenguaje declarativo y reactivo diseñado para describir entidades 2D llamadas **actores**, sus **propiedades** tipadas y las **reglas** que responden a eventos del juego.

El compilador analiza tus archivos `.lud` en dos etapas del *Front-End*:
1. **Análisis Léxico:** convierte el código en tokens mediante un Autómata Finito Determinista (AFD `q0`–`q12`).
2. **Análisis Sintáctico:** verifica la gramática LL(1) y construye el Árbol de Sintaxis Abstracta (AST), con recuperación en **Modo Pánico**.

---

## 2. Reglas Léxicas Básicas

### Identificadores
- Deben iniciar con una letra (`a`–`z`, `A`–`Z`) o guion bajo (`_`).
- Pueden continuar con letras, dígitos (`0`–`9`) o `_`.
- Distinguen mayúsculas de minúsculas (`Jugador` es distinto de `jugador`).
- **Válidos:** `Jugador`, `en_suelo`, `TECLA_ESPACIO`, `vidas2`.
- **Inválidos:** `2vidas` (inicia con dígito), `mi@actor` (carácter fuera del alfabeto $\Sigma$).

### Literales
- **Enteros (`entero`):** `0` o `[1-9][0-9]*` (ej. `0`, `3`, `260`).  
  *Nota:* No se permiten ceros a la izquierda como `05` (error `L002`).
- **Reales (`real`):** parte entera + `.` + al menos un dígito decimal (ej. `0.5`, `9.81`).  
  *Nota:* `5.` sin decimales produce error `L003`.
- **Booleanos (`booleano`):** `verdadero` o `falso`.
- **Texto con comillas (`"..."`):** no forma parte del alfabeto del lenguaje; usar `"` genera error léxico `L203`.

### Comentarios
- **De línea:** `// comentario hasta el final de la línea`
- **De bloque:** `/* comentario de varias líneas */` (si no se cierra antes del fin de archivo genera error `L001`).

---

## 3. Estructura de un Programa `.lud`

Todo archivo `.lud` debe declarar **uno o más actores** (`Programa -> Actor+`).

```ludus
actor NombreActor {
    // 1. Primero van todas las propiedades
    propiedad nombre : tipo = valor_inicial;

    // 2. Después van todas las reglas
    regla evento {
        // sentencias...
    }
}
```

> **Regla importante de orden:** todas las `propiedad`es deben declararse **antes** de la primera `regla` del actor (de lo contrario se reporta el error sintáctico `S009`).

---

## 4. Propiedades y Tipos de Dato

Sintaxis obligatoria:
```ludus
propiedad <identificador> : <tipo> = <valor_constante>;
```

| Tipo | Descripción | Ejemplos válidos |
| :--- | :--- | :--- |
| `entero` | Números enteros | `propiedad vidas : entero = 3;` |
| `real` | Números decimales | `propiedad gravedad : real = 9.81;` |
| `booleano` | Valores lógicos | `propiedad en_suelo : booleano = verdadero;` |

- El valor inicial de una propiedad puede ser cualquier expresión válida según la gramática (ej. `3`, `-12`, `9.81`, `verdadero`).

---

## 5. Reglas y Eventos del Sistema

Las reglas definen cómo reacciona un actor ante eventos:

| Evento | Parámetro | Cuándo se activa |
| :--- | :--- | :--- |
| `al_iniciar` | Sin parámetro | Al comenzar la ejecución del actor |
| `al_presionar(TECLA_*)` | Identificador con prefijo `TECLA_` | Al presionar una tecla (ej. `TECLA_ESPACIO`, `TECLA_W`, `TECLA_DERECHA`) |
| `al_colisionar(Actor)` | Nombre de un actor declarado o creado con `crear(...)` | Cuando el actor colisiona con otro |

Ejemplos:
```ludus
regla al_iniciar {
    crear(Gema, 260, 500);
}

regla al_presionar(TECLA_ESPACIO) {
    si (en_suelo == verdadero) {
        aplicar_impulso(0, -12);
        en_suelo = falso;
    }
}

regla al_colisionar(Gema) {
    puntaje = puntaje + 10;
    destruir(Gema);
}
```

---

## 6. Sentencias y Acciones del Sistema

Dentro del bloque `{ ... }` de una regla puedes escribir:

1. **Asignación:**
   ```ludus
   puntaje = puntaje + 10;
   ```

2. **Condicional `si` / `sino`:**
   ```ludus
   si (vidas > 0) {
       mover(5, 0);
   } sino {
       vidas = 0;
   }
   ```

3. **Acciones del sistema (`ACT_SYS`):**

| Acción | Argumentos | Qué hace |
| :--- | :--- | :--- |
| `crear(Actor, x, y);` | Nombre de entidad + 2 numéricos | Crea una instancia en la posición `(x, y)` |
| `mover(dx, dy);` | 2 numéricos (`entero` o `real`) | Desplaza al actor en `(dx, dy)` |
| `aplicar_impulso(vx, vy);` | 2 numéricos (`entero` o `real`) | Aplica un impulso de velocidad |
| `destruir(Actor);` | Nombre de un actor existente | Elimina al actor referenciado |

---

## 7. Operadores y Precedencia

De mayor a menor precedencia:
1. Paréntesis: `( ... )`
2. Negativo unario: `-expr`
3. Multiplicación y división: `*`, `/`
4. Suma y resta: `+`, `-`
5. Relacionales de orden: `<`, `<=`, `>`, `>=`
6. Igualdad y desigualdad: `==`, `!=` *(usar `!` solo sin `=` produce error léxico `L201`)*

---

## 8. Uso del IDE y Comandos de la CLI

### Abrir el IDE de Escritorio
```bash
uv run ludus gui
# O precargando un archivo:
uv run ludus gui examples/juego_plataforma.lud
```

En el IDE dispones de:
- **Editor de código** con numeración de líneas, resaltado de sintaxis y subrayado rojo en líneas con error.
- **Botón `▶ Analizar (F5)`:** ejecuta el análisis léxico y sintáctico (Modo Pánico).
- **Pestañas de inspección:**
  - **Tokens & AFD:** tabla de tokens y traza paso a paso de estados (`q0`–`q12`) al hacer clic en cualquier token.
  - **AST:** árbol jerárquico colapsable y botón **Ver Árbol Gráfico** (con zoom y pantalla completa).
- **Botones de referencia:** **Errores**, **Tokens/AFD** y **Gramática BNF**.

### Comandos desde la terminal
```bash
uv run ludus lex examples/juego_plataforma.lud      # Tabla de tokens
uv run ludus ast examples/juego_plataforma.lud      # Árbol de Sintaxis Abstracta
uv run ludus check examples/juego_plataforma.lud    # Verificación léxica y sintáctica
```

---

## 9. Ejemplos Completos

### Ejemplo 1: Juego de plataforma (`examples/juego_plataforma.lud`)
```ludus
actor Jugador {
    propiedad vidas : entero = 3;
    propiedad puntaje : entero = 0;
    propiedad gravedad : real = 9.81;
    propiedad en_suelo : booleano = verdadero;

    regla al_iniciar {
        crear(Gema, 260, 500);
    }

    regla al_presionar(TECLA_ESPACIO) {
        si (en_suelo == verdadero) {
            aplicar_impulso(0, -12);
            en_suelo = falso;
        }
    }

    regla al_colisionar(Gema) {
        puntaje = puntaje + 10;
        destruir(Gema);
        mover(5, 0);
    }
}
```

### Ejemplo 2: Pong básico (`examples/pong_basico.lud`)
```ludus
actor PaletaIzquierda {
    propiedad x : entero = 40;
    propiedad y : entero = 250;
    propiedad ancho : entero = 16;
    propiedad alto : entero = 90;

    regla al_presionar(TECLA_W) {
        mover(0, -6);
    }

    regla al_presionar(TECLA_S) {
        mover(0, 6);
    }
}

actor Pelota {
    propiedad x : entero = 390;
    propiedad y : entero = 290;
    propiedad vx : entero = 4;
    propiedad vy : entero = 3;

    regla al_colisionar(PaletaIzquierda) {
        vx = -vx;
        mover(vx, vy);
    }
}
```

---

## 10. Tabla de los 20 Tokens Oficiales (`TokenType`)

| # | Token | Categoría | Lexemas / Patrón |
| :-: | :--- | :--- | :--- |
| 1 | `KW_ACTOR` | Palabra Reservada | `actor` |
| 2 | `KW_PROPIEDAD` | Palabra Reservada | `propiedad` |
| 3 | `KW_REGLA` | Palabra Reservada | `regla` |
| 4 | `KW_SI` | Palabra Reservada | `si` |
| 5 | `KW_SINO` | Palabra Reservada | `sino` |
| 6 | `TYPE_ENTERO` | Tipo de Dato | `entero` |
| 7 | `TYPE_REAL` | Tipo de Dato | `real` |
| 8 | `TYPE_BOOL` | Tipo de Dato | `booleano` |
| 9 | `EVT_SYS` | Dominio (Evento) | `al_iniciar`, `al_presionar`, `al_colisionar` |
| 10 | `ACT_SYS` | Dominio (Acción) | `aplicar_impulso`, `destruir`, `mover`, `crear` |
| 11 | `ID` | Identificador | `[a-zA-Z_][a-zA-Z0-9_]*` |
| 12 | `LIT_INT` | Literal Entero | `0` o `[1-9][0-9]*` |
| 13 | `LIT_REAL` | Literal Real | `(0 \| [1-9][0-9]*).[0-9]+` |
| 14 | `LIT_BOOL` | Literal Booleano | `verdadero`, `falso` |
| 15 | `OP_REL` | Operador Relacional | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| 16 | `OP_ASIG` | Operador Asignación | `=` |
| 17 | `OP_ARIT` | Operador Aritmético | `+`, `-`, `*`, `/` |
| 18 | `DELIM_LLAVE` | Delimitador | `{`, `}` |
| 19 | `DELIM_PAREN` | Delimitador | `(`, `)` |
| 20 | `DELIM_SEP` | Delimitador | `:`, `;`, `,` |
| — | `EOF` | Fin de Archivo | Fin de entrada |

---

## 11. Catálogo Completo de Errores

| Código | Fase | Causa frecuente | Cómo corregirlo |
| :--- | :--- | :--- | :--- |
| `L001` | Léxico | Falta `*/` de cierre en comentario de bloque | Agrega `*/` al final del comentario |
| `L002` | Léxico | Cero a la izquierda (`05`) | Escribe `5` |
| `L003` | Léxico | Real sin decimales (`5.`) | Escribe `5.0` o `5` |
| `L004` | Léxico | Palabra reservada mal escrita (`propdad`) | Corrige la palabra según la sugerencia (`propiedad`) |
| `L201` | Léxico | `!` aislado (`!x`) | Usa `!=` para comparar desigualdad |
| `L203` | Léxico | Carácter fuera del alfabeto $\Sigma$ (ej. `@`, `"`) | Elimina el carácter no válido |
| `S001` | Sintáctico | Token inesperado o faltante (`;`, `:`, `=`, `(`, `)`) | Revisa la puntuación de la línea |
| `S002` | Sintáctico | Archivo vacío (sin ningún `actor`) | Declara al menos un `actor Nombre { ... }` |
| `S003` | Sintáctico | Bloque de `actor` sin `}` de cierre | Agrega `}` al final del bloque del actor |
| `S004` | Sintáctico | Declaración inválida dentro de `actor` | Usa solo `propiedad` o `regla` dentro de `actor` |
| `S005` | Sintáctico | Parámetro de evento inválido en `regla` | Usa un identificador válido entre `(...)` |
| `S006` | Sintáctico | Bloque `{ ... }` de regla o `si` sin `}` | Cierra el bloque con `}` |
| `S007` | Sintáctico | Sentencia inesperada dentro de bloque | Usa asignación, `si`/`sino` o acción del sistema |
| `S008` | Sintáctico | Expresión aritmética o relacional inválida | Verifica operandos, operadores y paréntesis |
| `S009` | Sintáctico | `propiedad` declarada después de una `regla` | Mueve todas las `propiedad`es antes de la primera `regla` |
| `L203` | Léxico | Carácter inválido (`@`, `"`, etc.) | Elimina el carácter no permitido |
| `S001` | Sintáctico | Falta `;`, `:`, `=` o paréntesis | Revisa la puntuación de la línea marcada |
| `S009` | Sintáctico | `propiedad` escrita después de una `regla` | Mueve todas las `propiedad`es al inicio del `actor` |
| `SEM003` | Semántico | Tipos incompatibles o división entre `0` | Asigna un valor acorde al tipo declarado |
| `SEM004` | Semántico | Variable o propiedad no declarada | Declara la propiedad antes de usarla |
| `SEM006` | Semántico | Actor inexistente en `destruir` / `al_colisionar` | Declara el `actor` o créalo con `crear(...)` |
