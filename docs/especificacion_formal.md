# Especificación Formal de Ludus-DSL

## 1. Los 20 Tipos de Tokens Oficiales (Tabla 3.2) + `EOF`

| # | TokenType | Descripción / Lexemas |
| :--- | :--- | :--- |
| 1 | `KW_ACTOR` | `actor` |
| 2 | `KW_PROPIEDAD` | `propiedad` |
| 3 | `KW_REGLA` | `regla` |
| 4 | `KW_SI` | `si` |
| 5 | `KW_SINO` | `sino` |
| 6 | `TYPE_ENTERO` | `entero` |
| 7 | `TYPE_REAL` | `real` |
| 8 | `TYPE_BOOL` | `booleano` |
| 9 | `EVT_SYS` | `al_presionar`, `al_colisionar`, `al_iniciar` |
| 10 | `ACT_SYS` | `aplicar_impulso`, `destruir`, `mover`, `crear` |
| 11 | `ID` | `[a-zA-Z_][a-zA-Z0-9_]*` (incluye `TECLA_ESPACIO`, nombres de actores y propiedades) |
| 12 | `LIT_INT` | `0 \| [1-9][0-9]*` |
| 13 | `LIT_REAL` | `(0 \| [1-9][0-9]*)\.[0-9]+` |
| 14 | `LIT_BOOL` | `verdadero`, `falso` |
| 15 | `OP_REL` | `==`, `!=`, `<`, `>`, `<=`, `>=` |
| 16 | `OP_ASIG` | `=` |
| 17 | `OP_ARIT` | `+`, `-`, `*`, `/` |
| 18 | `DELIM_LLAVE` | `{`, `}` |
| 19 | `DELIM_PAREN` | `(`, `)` |
| 20 | `DELIM_SEP` | `:`, `;`, `,` |
| 21 | `EOF` | Fin de archivo |

## 2. Quíntupla del AFD $M = (Q, \Sigma, \delta, q_0, F)$ (Tabla 4.3)

- `q0`: Estado inicial / salto de espacios en blanco.
- `q1` *(Final)*: `ID` / palabras reservadas `[a-zA-Z_][a-zA-Z0-9_]*` (resuelto en O(1) con `KEYWORDS`).
- `q2` *(Final)*: `LIT_INT` positivo `[1-9][0-9]*` (transiciona a `q10` con `.`).
- `q3` *(Final)*: `LIT_INT` cero `0` (transiciona a `q10` con `.`, lanza `L002` si sigue dígito).
- `q4` *(Final)*: `OP_ASIG` (`=`) y `OP_REL` simple (`<`, `>`); transiciona a `q5` al leer `=`.
- `q5` *(Final)*: `OP_REL` compuesto (`==`, `!=`, `<=`, `>=`).
- `q6` *(Final)*: `OP_ARIT` (`+`, `-`, `*`).
- `q7` *(Final)*: Delimitadores (`DELIM_LLAVE`, `DELIM_PAREN`, `DELIM_SEP`).
- `q8` *(Final)*: `OP_ARIT` división (`/`). Transiciona a `q9` con `/` (o a comentario de bloque con `*`).
- `q9` *(Final)*: Comentario de línea `//...` hasta `\n` o EOF.
- `q10` *(No final)*: Punto decimal `.` visto tras `q2` o `q3` (exige `[0-9]` para ir a `q11`; de lo contrario `L003`).
- `q11` *(Final)*: `LIT_REAL` (`q10` seguido de `[0-9]+`).
- `q12` *(No final)*: Signo `!` visto (exige `=` para ir a `q5`; de lo contrario `L201`).

## 3. Códigos de Error Léxicos

- `L001`: Comentario de bloque `/*` sin cerrar antes de EOF.
- `L002`: Literal numérico con ceros a la izquierda (ej. `05`).
- `L003`: Número real mal formado sin dígitos tras el punto (ej. `5.`).
- `L004`: Palabra reservada mal escrita (ej. `propdad` -> `propiedad`).
- `L201`: Carácter `!` aislado (se esperaba `=`).
- `L203`: Carácter no reconocido.
