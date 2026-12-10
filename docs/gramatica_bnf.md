# Gramática Libre de Contexto LL(1) de Ludus-DSL

## 1. Definición Formal $G = (V, T, P, S)$

- **Símbolo inicial ($S$):** `<Programa>`
- **Conjunto de No Terminales ($V$):**
  `<Programa>`, `<ProgramaResto>`, `<Actor>`, `<ListaPropiedades>`, `<ListaReglas>`, `<Propiedad>`, `<Tipo>`, `<Regla>`, `<ParamEventoOpt>`, `<IdOpt>`, `<Bloque>`, `<ListaSentencias>`, `<Sentencia>`, `<Si>`, `<SinoOpt>`, `<Asignacion>`, `<Accion>`, `<ListaArgsOpt>`, `<MasArgs>`, `<Expr>`, `<Equality>`, `<EqualityPrima>`, `<Comparison>`, `<ComparisonPrima>`, `<Term>`, `<TermPrima>`, `<Factor>`, `<FactorPrima>`, `<Unary>`, `<Primary>`.
- **Conjunto de Terminales ($T$):**
  Los 20 tokens oficiales (más `EOF` como marcador de fin de entrada):
  `KW_ACTOR` (`actor`), `KW_PROPIEDAD` (`propiedad`), `KW_REGLA` (`regla`), `KW_SI` (`si`), `KW_SINO` (`sino`), `TYPE_ENTERO` (`entero`), `TYPE_REAL` (`real`), `TYPE_BOOL` (`booleano`), `EVT_SYS`, `ACT_SYS`, `ID`, `LIT_INT`, `LIT_REAL`, `LIT_BOOL`, `OP_REL` (`==`, `!=`, `<`, `<=`, `>`, `>=`), `OP_ASIG` (`=`), `OP_ARIT` (`+`, `-`, `*`, `/`), `DELIM_LLAVE` (`{`, `}`), `DELIM_PAREN` (`(`, `)`), `DELIM_SEP` (`:`, `;`, `,`).

---

## 2. Producciones en BNF Pura ($P$)

Todas las construcciones repetitivas y opcionales han sido convertidas a BNF pura sin recursividad por la izquierda y factorizadas por la izquierda:

```bnf
<Programa>          ::= <Actor> <ProgramaResto>
<ProgramaResto>     ::= <Actor> <ProgramaResto>
                      | ε

<Actor>             ::= "actor" ID "{" <ListaPropiedades> <ListaReglas> "}"
<ListaPropiedades>  ::= <Propiedad> <ListaPropiedades>
                      | ε
<ListaReglas>       ::= <Regla> <ListaReglas>
                      | ε

<Propiedad>         ::= "propiedad" ID ":" <Tipo> "=" <Expr> ";"
<Tipo>              ::= "entero"
                      | "real"
                      | "booleano"

<Regla>             ::= "regla" EVT_SYS <ParamEventoOpt> <Bloque>
<ParamEventoOpt>    ::= "(" <IdOpt> ")"
                      | ε
<IdOpt>             ::= ID
                      | ε

<Bloque>            ::= "{" <ListaSentencias> "}"
<ListaSentencias>   ::= <Sentencia> <ListaSentencias>
                      | ε

<Sentencia>         ::= <Si>
                      | <Asignacion>
                      | <Accion>

<Si>                ::= "si" "(" <Expr> ")" <Bloque> <SinoOpt>
<SinoOpt>           ::= "sino" <Bloque>
                      | ε

<Asignacion>        ::= ID "=" <Expr> ";"

<Accion>            ::= ACT_SYS "(" <ListaArgsOpt> ")" ";"
<ListaArgsOpt>      ::= <Expr> <MasArgs>
                      | ε
<MasArgs>           ::= "," <Expr> <MasArgs>
                      | ε

<Expr>              ::= <Equality>

<Equality>          ::= <Comparison> <EqualityPrima>
<EqualityPrima>     ::= "==" <Comparison> <EqualityPrima>
                      | "!=" <Comparison> <EqualityPrima>
                      | ε

<Comparison>        ::= <Term> <ComparisonPrima>
<ComparisonPrima>   ::= "<" <Term> <ComparisonPrima>
                      | "<=" <Term> <ComparisonPrima>
                      | ">" <Term> <ComparisonPrima>
                      | ">=" <Term> <ComparisonPrima>
                      | ε

<Term>              ::= <Factor> <TermPrima>
<TermPrima>         ::= "+" <Factor> <TermPrima>
                      | "-" <Factor> <TermPrima>
                      | ε

<Factor>            ::= <Unary> <FactorPrima>
<FactorPrima>       ::= "*" <Unary> <FactorPrima>
                      | "/" <Unary> <FactorPrima>
                      | ε

<Unary>             ::= "-" <Unary>
                      | <Primary>

<Primary>           ::= LIT_INT
                      | LIT_REAL
                      | LIT_BOOL
                      | ID
                      | "(" <Expr> ")"
```

---

## 3. Conjuntos `FIRST` y `FOLLOW`

| No Terminal | `FIRST` | `FOLLOW` |
| :--- | :--- | :--- |
| `<Programa>` | `{ "actor" }` | `{ EOF }` |
| `<ProgramaResto>` | `{ "actor", ε }` | `{ EOF }` |
| `<Actor>` | `{ "actor" }` | `{ "actor", EOF }` |
| `<ListaPropiedades>` | `{ "propiedad", ε }` | `{ "regla", "}" }` |
| `<ListaReglas>` | `{ "regla", ε }` | `{ "}" }` |
| `<Propiedad>` | `{ "propiedad" }` | `{ "propiedad", "regla", "}" }` |
| `<Tipo>` | `{ "entero", "real", "booleano" }` | `{ "=" }` |
| `<Regla>` | `{ "regla" }` | `{ "regla", "}" }` |
| `<ParamEventoOpt>` | `{ "(", ε }` | `{ "{" }` |
| `<IdOpt>` | `{ ID, ε }` | `{ ")" }` |
| `<Bloque>` | `{ "{" }` | `{ "regla", "}", "sino", "si", ID, ACT_SYS }` |
| `<ListaSentencias>` | `{ "si", ID, ACT_SYS, ε }` | `{ "}" }` |
| `<Sentencia>` | `{ "si", ID, ACT_SYS }` | `{ "si", ID, ACT_SYS, "}" }` |
| `<Si>` | `{ "si" }` | `{ "si", ID, ACT_SYS, "}" }` |
| `<SinoOpt>` | `{ "sino", ε }` | `{ "si", ID, ACT_SYS, "}" }` |
| `<Asignacion>` | `{ ID }` | `{ "si", ID, ACT_SYS, "}" }` |
| `<Accion>` | `{ ACT_SYS }` | `{ "si", ID, ACT_SYS, "}" }` |
| `<ListaArgsOpt>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(", ε }` | `{ ")" }` |
| `<MasArgs>` | `{ ",", ε }` | `{ ")" }` |
| `<Expr>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ ";", ")", "," }` |
| `<Equality>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ ";", ")", "," }` |
| `<EqualityPrima>` | `{ "==", "!=", ε }` | `{ ";", ")", "," }` |
| `<Comparison>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ "==", "!=", ";", ")", "," }` |
| `<ComparisonPrima>` | `{ "<", "<=", ">", ">=", ε }` | `{ "==", "!=", ";", ")", "," }` |
| `<Term>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |
| `<TermPrima>` | `{ "+", "-", ε }` | `{ "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |
| `<Factor>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ "+", "-", "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |
| `<FactorPrima>` | `{ "*", "/", ε }` | `{ "+", "-", "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |
| `<Unary>` | `{ "-", LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ "*", "/", "+", "-", "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |
| `<Primary>` | `{ LIT_INT, LIT_REAL, LIT_BOOL, ID, "(" }` | `{ "*", "/", "+", "-", "<", "<=", ">", ">=", "==", "!=", ";", ")", "," }` |

---

## 4. Justificación LL(1)

La gramática anterior pertenece a la clase **LL(1)** por las siguientes razones:

1. **Sin recursividad por la izquierda:** Las producciones de expresiones (`<Equality>`, `<Comparison>`, `<Term>`, `<Factor>`) y las listas (`<ProgramaResto>`, `<ListaPropiedades>`, `<ListaReglas>`, `<ListaSentencias>`, `<MasArgs>`) fueron transformadas a recursividad por la derecha (`*Prima` / `*Resto`).
2. **Conjuntos `FIRST` disjuntos:** En todas las reglas con múltiples alternativas explícitas (`<Tipo>`, `<Sentencia>`, `<Primary>`, `<Unary>`), los `FIRST` de cada alternativa son completamente disjuntos (ej. en `<Sentencia>`: `"si"`, `ID` y `ACT_SYS` son tokens distintos).
3. **Disjunción `FIRST` / `FOLLOW` en producciones anulables ($\varepsilon$):** Para todo no terminal $A \to \alpha \mid \varepsilon$, se cumple $FIRST(\alpha) \cap FOLLOW(A) = \emptyset$:
   - `<ProgramaResto>`: `{"actor"} ∩ {EOF} = ∅`
   - `<ListaPropiedades>`: `{"propiedad"} ∩ {"regla", "}"} = ∅`
   - `<ListaReglas>`: `{"regla"} ∩ {"}"} = ∅`
   - `<ParamEventoOpt>`: `{"("} ∩ {"{"} = ∅`
   - `<IdOpt>`: `{ID} ∩ {")"} = ∅`
   - `<ListaSentencias>`: `{"si", ID, ACT_SYS} ∩ {"}"} = ∅`
   - `<SinoOpt>`: `{"sino"} ∩ {"si", ID, ACT_SYS, "}"} = ∅`
   - `<ListaArgsOpt>`: `{"-", LIT_*, ID, "("} ∩ {")"} = ∅`
   - `<MasArgs>`: `{","} ∩ {")"} = ∅`
   - `<*Prima>`: los operadores de cada nivel tienen precedencia estrictamente distinta a los operadores de niveles superiores y delimitadores de `FOLLOW`.

Por lo tanto, un analizador descendente recursivo con **1 token de anticipación (*lookahead* = 1)** determina de manera única y determinista qué producción aplicar en cada paso.
