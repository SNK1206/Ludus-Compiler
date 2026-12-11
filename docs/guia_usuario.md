# Guía de Usuario — Ludus-DSL

**Lenguaje Unificado Didáctico para Unidades y Sprites**  
Extensión de archivos fuente: `.lud`

---

## 1. ¿Qué es Ludus-DSL?

**Ludus-DSL** es un lenguaje declarativo y reactivo diseñado para describir entidades 2D llamadas **actores**, sus **propiedades** tipadas y las **reglas** que responden a eventos del juego.

El compilador analiza tus archivos `.lud` en tres etapas del *Front-End*:
1. **Análisis Léxico:** convierte el código en tokens mediante un Autómata Finito Determinista (AFD `q0`–`q12`).
2. **Análisis Sintáctico:** verifica la gramática LL(1) y construye el Árbol de Sintaxis Abstracta (AST), con recuperación en **Modo Pánico**.
3. **Tabla de Símbolos y Análisis Semántico:** valida tipos, declaraciones y referencias entre actores.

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
| `real` | Números decimales (acepta promoción desde `entero`) | `propiedad gravedad : real = 9.81;` |
| `booleano` | Valores lógicos | `propiedad en_suelo : booleano = verdadero;` |

- El valor inicial de una propiedad debe ser una **constante literal** (ej. `3`, `-12`, `9.81`, `verdadero`). Usar variables en la inicialización produce `SEM008`.
- No puedes declarar dos propiedades con el mismo nombre en el mismo actor (`SEM002`), ni dos actores con el mismo nombre en el mismo archivo (`SEM001`).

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
   El tipo de la expresión debe ser compatible con la propiedad (`SEM003`), y la propiedad debe existir en el actor (`SEM004`).

2. **Condicional `si` / `sino`:**
   ```ludus
   si (vidas > 0) {
       mover(5, 0);
   } sino {
       vidas = 0;
   }
   ```
   La condición dentro de `si (...)` debe evaluar a `booleano` (`SEM005`).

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
- **Botón `▶ Analizar (F5)`:** ejecuta el análisis léxico, sintáctico (Modo Pánico) y semántico.
- **Pestañas de inspección:**
  - **Tokens & AFD:** tabla de tokens y traza paso a paso de estados (`q0`–`q12`) al hacer clic en cualquier token.
  - **AST:** árbol jerárquico colapsable y botón **Ver Árbol Gráfico** (con zoom y pantalla completa).
  - **Tabla de Símbolos:** actores, propiedades, tipos, valores iniciales y ubicación.
- **Botones de referencia:** **Errores**, **Tokens/AFD** y **Gramática BNF**.

### Comandos desde la terminal
```bash
uv run ludus lex examples/juego_plataforma.lud      # Tabla de tokens
uv run ludus ast examples/juego_plataforma.lud      # Árbol de Sintaxis Abstracta
uv run ludus symbols examples/juego_plataforma.lud  # Tabla de Símbolos
uv run ludus check examples/juego_plataforma.lud    # Verificación completa (con recuperación)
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

## 10. Guía Rápida de Errores Comunes

| Código | Fase | Causa frecuente | Cómo corregirlo |
| :--- | :--- | :--- | :--- |
| `L001` | Léxico | Falta `*/` de cierre en comentario de bloque | Agrega `*/` al final del comentario |
| `L002` | Léxico | Cero a la izquierda (`05`) | Escribe `5` |
| `L003` | Léxico | Real sin decimales (`5.`) | Escribe `5.0` o `5` |
| `L201` | Léxico | `!` aislado (`!x`) | Usa `!=` para comparar desigualdad |
| `L203` | Léxico | Carácter inválido (`@`, `"`, etc.) | Elimina el carácter no permitido |
| `S001` | Sintáctico | Falta `;`, `:`, `=` o paréntesis | Revisa la puntuación de la línea marcada |
| `S009` | Sintáctico | `propiedad` escrita después de una `regla` | Mueve todas las `propiedad`es al inicio del `actor` |
| `SEM003` | Semántico | Tipos incompatibles o división entre `0` | Asigna un valor acorde al tipo declarado |
| `SEM004` | Semántico | Variable o propiedad no declarada | Declara la propiedad antes de usarla |
| `SEM006` | Semántico | Actor inexistente en `destruir` / `al_colisionar` | Declara el `actor` o créalo con `crear(...)` |
