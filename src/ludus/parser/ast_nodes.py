"""Nodos inmutables del Árbol de Sintaxis Abstracta (AST) de Ludus-DSL."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ASTNode:
    """Clase base para todos los nodos del AST."""

    line: int
    column: int


@dataclass(frozen=True, slots=True)
class ExprNode(ASTNode):
    """Nodo base para expresiones."""


@dataclass(frozen=True, slots=True)
class StmtNode(ASTNode):
    """Nodo base para sentencias."""


@dataclass(frozen=True, slots=True)
class LiteralNode(ExprNode):
    """Literal primitivo (entero, real o booleano)."""

    value: int | float | bool
    literal_type: str  # "entero", "real", "booleano"


@dataclass(frozen=True, slots=True)
class IdentifierNode(ExprNode):
    """Referencia a una propiedad, tecla o actor por nombre."""

    name: str


@dataclass(frozen=True, slots=True)
class UnaryOpNode(ExprNode):
    """Operación unaria aritmética ('-')."""

    op: str
    operand: ExprNode


@dataclass(frozen=True, slots=True)
class BinOpNode(ExprNode):
    """Operación binaria aritmética (+, -, *, /) o relacional (==, !=, <, <=, >, >=)."""

    left: ExprNode
    op: str
    right: ExprNode


@dataclass(frozen=True, slots=True)
class AsignacionNode(StmtNode):
    """Sentencia de asignación: `propiedad = expr;`."""

    target: str
    value: ExprNode


@dataclass(frozen=True, slots=True)
class AccionNode(StmtNode):
    """Invocación de acción del sistema: `aplicar_impulso`, `destruir`, `mover`, `crear`."""

    action_name: str
    args: tuple[ExprNode, ...]


@dataclass(frozen=True, slots=True)
class CondicionalNode(StmtNode):
    """Sentencia condicional `si (cond) { ... } [sino { ... }]`."""

    condition: ExprNode
    then_body: tuple[StmtNode, ...]
    else_body: tuple[StmtNode, ...] = ()


@dataclass(frozen=True, slots=True)
class ReglaNode(ASTNode):
    """Bloque reactivo `regla evento[(arg)] { ... }`."""

    event_name: str
    event_arg: str | None
    body: tuple[StmtNode, ...]


@dataclass(frozen=True, slots=True)
class PropiedadNode(ASTNode):
    """Declaración de propiedad `propiedad nombre : tipo = valor;`."""

    data_type: str
    name: str
    initial_value: ExprNode


@dataclass(frozen=True, slots=True)
class ActorNode(ASTNode):
    """Declaración de actor `actor Nombre { ... }`."""

    name: str
    properties: tuple[PropiedadNode, ...]
    rules: tuple[ReglaNode, ...]


@dataclass(frozen=True, slots=True)
class ProgramNode(ASTNode):
    """Nodo raíz del programa Ludus-DSL (`Programa -> Actor+`)."""

    actors: tuple[ActorNode, ...]
