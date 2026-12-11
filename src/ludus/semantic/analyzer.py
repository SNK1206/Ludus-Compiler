"""Analizador Semántico de Ludus-DSL en dos pasadas usando ASTVisitor."""

from ludus.core.errors import SemanticError
from ludus.core.symbol_table import ActorScope, LudusValue, PropertySymbol, SymbolTable
from ludus.parser.ast_nodes import (
    AccionNode,
    ActorNode,
    AsignacionNode,
    BinOpNode,
    CondicionalNode,
    ExprNode,
    IdentifierNode,
    LiteralNode,
    ProgramNode,
    PropiedadNode,
    ReglaNode,
    StmtNode,
    UnaryOpNode,
)
from ludus.parser.visitor import ASTVisitor

NUMERIC_TYPES = frozenset({"entero", "real"})


def _is_compatible(expected: str, actual: str) -> bool:
    """Verifica compatibilidad de tipos (permite promoción entero -> real)."""
    if expected == actual:
        return True
    return expected == "real" and actual == "entero"


class SemanticAnalyzer(ASTVisitor[str]):
    """Valida el AST completo en dos pasadas y retorna la SymbolTable verificada."""

    def __init__(self) -> None:
        self.symbol_table = SymbolTable()
        self._current_scope: ActorScope | None = None
        self._spawned_actors: set[str] = set()
        self.errors: list[SemanticError] = []

    def analyze(self, program: ProgramNode) -> SymbolTable:
        """Ejecuta dos pasadas deteniéndose en el primer SemanticError."""
        self.symbol_table = SymbolTable()
        self._spawned_actors = set()
        self.errors = []

        # Pasada 1: Registrar actores, propiedades y entidades creadas dinámicamente
        for actor in program.actors:
            scope = self.symbol_table.define_actor(actor.name, actor.line, actor.column)
            self._current_scope = scope
            for prop in actor.properties:
                self.visit_propiedad(prop)
            for rule in actor.rules:
                self._collect_spawned_actors(rule.body)

        # Pasada 2: Validar reglas, sentencias, tipos y referencias
        for actor in program.actors:
            resolved = self.symbol_table.resolve_actor(actor.name)
            assert resolved is not None
            self._current_scope = resolved
            for rule in actor.rules:
                self.visit_regla(rule)

        self._current_scope = None
        return self.symbol_table

    def analyze_with_recovery(
        self, program: ProgramNode
    ) -> tuple[SymbolTable, list[SemanticError]]:
        """Ejecuta dos pasadas recopilando múltiples errores semánticos sin abortar."""
        self.symbol_table = SymbolTable()
        self._spawned_actors = set()
        self.errors = []

        # Pasada 1: Registrar actores y propiedades aislando duplicados/errores
        actor_scopes: list[tuple[ActorNode, ActorScope]] = []
        for actor in program.actors:
            try:
                scope = self.symbol_table.define_actor(actor.name, actor.line, actor.column)
            except SemanticError as exc:
                self.errors.append(exc)
                # No alterar el ámbito existente en SymbolTable; usar ámbito temporal
                scope = ActorScope(name=actor.name, line=actor.line, column=actor.column)

            self._current_scope = scope
            for prop in actor.properties:
                try:
                    self.visit_propiedad(prop)
                except SemanticError as exc:
                    self.errors.append(exc)
            for rule in actor.rules:
                self._collect_spawned_actors(rule.body)
            actor_scopes.append((actor, scope))

        # Pasada 2: Validar reglas y sentencias independientemente
        for actor, scope in actor_scopes:
            self._current_scope = scope
            for rule in actor.rules:
                self._validate_rule_with_recovery(rule)

        self._current_scope = None
        return (self.symbol_table, list(self.errors))

    def _validate_rule_with_recovery(self, node: ReglaNode) -> None:
        try:
            self._validate_rule_header(node)
        except SemanticError as exc:
            self.errors.append(exc)

        for stmt in node.body:
            try:
                self.visit(stmt)
            except SemanticError as exc:
                self.errors.append(exc)

    def _collect_spawned_actors(self, stmts: tuple[StmtNode, ...]) -> None:
        for stmt in stmts:
            if isinstance(stmt, AccionNode) and stmt.action_name == "crear" and stmt.args:
                first = stmt.args[0]
                if isinstance(first, IdentifierNode):
                    self._spawned_actors.add(first.name)
            elif isinstance(stmt, CondicionalNode):
                self._collect_spawned_actors(stmt.then_body)
                self._collect_spawned_actors(stmt.else_body)

    def _actor_exists(self, name: str) -> bool:
        return self.symbol_table.has_actor(name) or name in self._spawned_actors

    def _eval_constant_expr(self, expr: ExprNode) -> LudusValue:
        if isinstance(expr, LiteralNode):
            return expr.value
        if isinstance(expr, UnaryOpNode) and expr.op == "-":
            val = self._eval_constant_expr(expr.operand)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return -val
        raise SemanticError(
            "SEM008",
            "El valor inicial de una propiedad debe ser un literal constante.",
            expr.line,
            expr.column,
        )

    def _try_eval_numeric_constant(self, expr: ExprNode) -> float | None:
        if isinstance(expr, LiteralNode) and isinstance(expr.value, (int, float)):
            if isinstance(expr.value, bool):
                return None
            return float(expr.value)
        if isinstance(expr, UnaryOpNode) and expr.op == "-":
            inner = self._try_eval_numeric_constant(expr.operand)
            return -inner if inner is not None else None
        return None

    def _validate_rule_header(self, node: ReglaNode) -> None:
        if node.event_name == "al_presionar":
            if node.event_arg is None or not node.event_arg.startswith("TECLA_"):
                raise SemanticError(
                    "SEM009",
                    "El evento 'al_presionar' requiere una tecla (ej. TECLA_ESPACIO).",
                    node.line,
                    node.column,
                )
        elif node.event_name == "al_colisionar":
            if node.event_arg is None or not self._actor_exists(node.event_arg):
                raise SemanticError(
                    "SEM006",
                    f"El actor '{node.event_arg}' referenciado en 'al_colisionar' no existe.",
                    node.line,
                    node.column,
                )
        elif node.event_name == "al_iniciar" and node.event_arg is not None:
            raise SemanticError(
                "SEM009",
                "El evento 'al_iniciar' no acepta argumentos.",
                node.line,
                node.column,
            )

    def visit_program(self, node: ProgramNode) -> str:
        self.analyze(node)
        return "programa"

    def visit_actor(self, node: ActorNode) -> str:
        return node.name

    def visit_propiedad(self, node: PropiedadNode) -> str:
        assert self._current_scope is not None
        expr_type = self.visit(node.initial_value)
        if not _is_compatible(node.data_type, expr_type):
            raise SemanticError(
                "SEM003",
                f"Incompatibilidad de tipos en propiedad '{node.name}': "
                f"se esperaba '{node.data_type}', se obtuvo '{expr_type}'.",
                node.line,
                node.column,
            )
        initial_val = self._eval_constant_expr(node.initial_value)
        if node.data_type == "real" and isinstance(initial_val, int):
            initial_val = float(initial_val)
        self._current_scope.define_property(
            PropertySymbol(
                name=node.name,
                data_type=node.data_type,
                initial_value=initial_val,
                line=node.line,
                column=node.column,
            )
        )
        return node.data_type

    def visit_regla(self, node: ReglaNode) -> str:
        self._validate_rule_header(node)
        for stmt in node.body:
            self.visit(stmt)
        return "regla"

    def visit_asignacion(self, node: AsignacionNode) -> str:
        assert self._current_scope is not None
        prop = self._current_scope.resolve_property(node.target)
        if prop is None:
            raise SemanticError(
                "SEM004",
                f"La propiedad '{node.target}' no está declarada en '{self._current_scope.name}'.",
                node.line,
                node.column,
            )
        val_type = self.visit(node.value)
        if not _is_compatible(prop.data_type, val_type):
            raise SemanticError(
                "SEM003",
                f"No se puede asignar tipo '{val_type}' a '{node.target}' ({prop.data_type}).",
                node.line,
                node.column,
            )
        return prop.data_type

    def visit_condicional(self, node: CondicionalNode) -> str:
        cond_type = self.visit(node.condition)
        if cond_type != "booleano":
            raise SemanticError(
                "SEM005",
                f"La condición en 'si (...)' debe evaluar a 'booleano', no '{cond_type}'.",
                node.condition.line,
                node.condition.column,
            )
        for stmt in node.then_body:
            self.visit(stmt)
        for stmt in node.else_body:
            self.visit(stmt)
        return "booleano"

    def visit_accion(self, node: AccionNode) -> str:
        if node.action_name in ("aplicar_impulso", "mover"):
            if len(node.args) != 2:
                raise SemanticError(
                    "SEM007",
                    f"La acción '{node.action_name}' requiere 2 argumentos numéricos.",
                    node.line,
                    node.column,
                )
            for arg in node.args:
                arg_type = self.visit(arg)
                if arg_type not in NUMERIC_TYPES:
                    raise SemanticError(
                        "SEM007",
                        f"Los argumentos de '{node.action_name}' deben ser numéricos "
                        f"(entero o real), se obtuvo '{arg_type}'.",
                        arg.line,
                        arg.column,
                    )
            return "vacio"

        if node.action_name == "destruir":
            if len(node.args) != 1 or not isinstance(node.args[0], IdentifierNode):
                raise SemanticError(
                    "SEM006",
                    "La acción 'destruir' requiere exactamente un nombre de actor.",
                    node.line,
                    node.column,
                )
            target = node.args[0].name
            if not self._actor_exists(target):
                raise SemanticError(
                    "SEM006",
                    f"El actor '{target}' referenciado en 'destruir' no existe.",
                    node.args[0].line,
                    node.args[0].column,
                )
            return "vacio"

        if node.action_name == "crear":
            if len(node.args) != 3 or not isinstance(node.args[0], IdentifierNode):
                raise SemanticError(
                    "SEM007",
                    "La acción 'crear' requiere un nombre de actor y 2 coordenadas numéricas.",
                    node.line,
                    node.column,
                )
            for coord in node.args[1:]:
                coord_type = self.visit(coord)
                if coord_type not in NUMERIC_TYPES:
                    raise SemanticError(
                        "SEM007",
                        f"Las coordenadas de 'crear' deben ser numéricas, no '{coord_type}'.",
                        coord.line,
                        coord.column,
                    )
            return "vacio"

        raise SemanticError(
            "SEM007",
            f"Acción desconocida: '{node.action_name}'.",
            node.line,
            node.column,
        )

    def visit_binop(self, node: BinOpNode) -> str:
        left_t = self.visit(node.left)
        right_t = self.visit(node.right)

        if node.op in ("+", "-", "*", "/"):
            if left_t not in NUMERIC_TYPES or right_t not in NUMERIC_TYPES:
                raise SemanticError(
                    "SEM003",
                    f"Operación aritmética '{node.op}' inválida entre '{left_t}' y '{right_t}'.",
                    node.line,
                    node.column,
                )
            if node.op == "/":
                const_den = self._try_eval_numeric_constant(node.right)
                if const_den == 0.0:
                    raise SemanticError(
                        "SEM003",
                        "División por cero en expresión constante.",
                        node.right.line,
                        node.right.column,
                    )
            return "real" if ("real" in (left_t, right_t) or node.op == "/") else "entero"

        if node.op in ("<", "<=", ">", ">="):
            if left_t not in NUMERIC_TYPES or right_t not in NUMERIC_TYPES:
                raise SemanticError(
                    "SEM003",
                    f"Comparación '{node.op}' inválida entre '{left_t}' y '{right_t}'.",
                    node.line,
                    node.column,
                )
            return "booleano"

        if node.op in ("==", "!="):
            if not (_is_compatible(left_t, right_t) or _is_compatible(right_t, left_t)):
                raise SemanticError(
                    "SEM003",
                    f"No se pueden comparar tipos incompatibles '{left_t}' y '{right_t}'.",
                    node.line,
                    node.column,
                )
            return "booleano"

        raise SemanticError(
            "SEM003",
            f"Operador binario no soportado: '{node.op}'.",
            node.line,
            node.column,
        )

    def visit_unaryop(self, node: UnaryOpNode) -> str:
        op_type = self.visit(node.operand)
        if node.op == "-":
            if op_type not in NUMERIC_TYPES:
                raise SemanticError(
                    "SEM003",
                    f"El operador unario '-' requiere tipo numérico, no '{op_type}'.",
                    node.line,
                    node.column,
                )
            return op_type
        raise SemanticError(
            "SEM003",
            f"Operador unario no soportado: '{node.op}'.",
            node.line,
            node.column,
        )

    def visit_literal(self, node: LiteralNode) -> str:
        return node.literal_type

    def visit_identifier(self, node: IdentifierNode) -> str:
        assert self._current_scope is not None
        prop = self._current_scope.resolve_property(node.name)
        if prop is None:
            raise SemanticError(
                "SEM004",
                f"Identificador '{node.name}' no declarado en '{self._current_scope.name}'.",
                node.line,
                node.column,
            )
        return prop.data_type


def analyze(program: ProgramNode) -> SymbolTable:
    """Función auxiliar para ejecutar el análisis semántico completo."""
    return SemanticAnalyzer().analyze(program)


def analyze_with_recovery(program: ProgramNode) -> tuple[SymbolTable, list[SemanticError]]:
    """Función auxiliar para ejecutar el análisis semántico recopilando múltiples errores."""
    return SemanticAnalyzer().analyze_with_recovery(program)
