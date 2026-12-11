# Gramática Libre de Contexto (BNF) de Ludus-DSL

```bnf
<Programa>      ::= <Actor>+

<Actor>         ::= "actor" ID "{" <Propiedad>* <Regla>* "}"

<Propiedad>     ::= "propiedad" ID ":" <Tipo> "=" <Expr> ";"
<Tipo>          ::= "entero" | "real" | "booleano"

<Regla>         ::= "regla" EVT_SYS [ "(" [ ID ] ")" ] <Bloque>

<Bloque>        ::= "{" <Sentencia>* "}"

<Sentencia>     ::= <Si> | <Asignacion> | <Accion>
<Si>            ::= "si" "(" <Expr> ")" <Bloque> [ "sino" <Bloque> ]
<Asignacion>    ::= ID "=" <Expr> ";"
<Accion>        ::= ACT_SYS "(" [ <Expr> ( "," <Expr> )* ] ")" ";"

<Expr>          ::= <Equality>
<Equality>      ::= <Comparison> ( ( "==" | "!=" ) <Comparison> )*
<Comparison>    ::= <Term> ( ( "<" | "<=" | ">" | ">=" ) <Term> )*
<Term>          ::= <Factor> ( ( "+" | "-" ) <Factor> )*
<Factor>        ::= <Unary> ( ( "*" | "/" ) <Unary> )*
<Unary>         ::= "-" <Unary> | <Primary>
<Primary>       ::= LIT_INT | LIT_REAL | LIT_BOOL | ID | "(" <Expr> ")"
```
