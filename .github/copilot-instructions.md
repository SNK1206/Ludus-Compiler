# Instrucciones del Proyecto Ludus-DSL

## Reglas de Arquitectura (Fases Léxica y Sintáctica)
- **Regla de Oro del Lexer:** NUNCA utilizar el módulo `re` en `src/ludus/lexer/`. Todo el escaneo debe implementarse carácter por carácter con el AFD de 13 estados (`q0`..`q12`, Tabla 4.3), `forward` y `retract()`.
- **Tabla Hash O(1):** Usar `KEYWORDS` en `src/ludus/lexer/dfa_table.py` (`actor`, `propiedad`, `regla`, `si`, `sino`, `entero`, `real`, `booleano`, `al_presionar`, `al_colisionar`, `al_iniciar`, `aplicar_impulso`, `destruir`, `mover`, `crear`, `verdadero`, `falso`). `TECLA_*` se reconoce como `ID`.
- **Códigos de Error Léxicos:** `L001` (`/*` sin cerrar), `L002` (ceros a la izquierda), `L003` (real mal formado), `L201` (`!` aislado), `L203` (carácter inválido).
- **Gramática de Propiedades:** `propiedad ID : Tipo = Expr ;`.
- **AST Inmutable:** Todos los nodos en `src/ludus/parser/ast_nodes.py` son `@dataclass(frozen=True)`.
- **Calidad:** Todo el código debe pasar `ruff check`, `mypy` en modo estricto y `pytest`.
