"""Patrón Visitor genérico para recorrer el Árbol de Sintaxis Abstracta (AST)."""

from typing import Generic, TypeVar

from ludus.parser.ast_nodes import (
    AccionNode,
    ActorNode,
    AsignacionNode,
    ASTNode,
    BinOpNode,
    CondicionalNode,
    IdentifierNode,
    LiteralNode,
    ProgramNode,
    PropiedadNode,
    ReglaNode,
    UnaryOpNode,
)

T = TypeVar("T")


class ASTVisitor(Generic[T]):
    """Clase base para recorridos sobre el AST desacoplados del parser."""

    def visit(self, node: ASTNode) -> T:
        """Despacha el nodo al método `visit_<tipo>` correspondiente."""
        if isinstance(node, ProgramNode):
            return self.visit_program(node)
        if isinstance(node, ActorNode):
            return self.visit_actor(node)
        if isinstance(node, PropiedadNode):
            return self.visit_propiedad(node)
        if isinstance(node, ReglaNode):
            return self.visit_regla(node)
        if isinstance(node, AsignacionNode):
            return self.visit_asignacion(node)
        if isinstance(node, AccionNode):
            return self.visit_accion(node)
        if isinstance(node, CondicionalNode):
            return self.visit_condicional(node)
        if isinstance(node, BinOpNode):
            return self.visit_binop(node)
        if isinstance(node, UnaryOpNode):
            return self.visit_unaryop(node)
        if isinstance(node, LiteralNode):
            return self.visit_literal(node)
        if isinstance(node, IdentifierNode):
            return self.visit_identifier(node)
        return self.generic_visit(node)

    def generic_visit(self, node: ASTNode) -> T:
        """Método de respaldo si un subtipo de ASTNode no tiene manejador específico."""
        raise NotImplementedError(f"No hay método visit para {type(node).__name__}.")

    def visit_program(self, node: ProgramNode) -> T:
        raise NotImplementedError

    def visit_actor(self, node: ActorNode) -> T:
        raise NotImplementedError

    def visit_propiedad(self, node: PropiedadNode) -> T:
        raise NotImplementedError

    def visit_regla(self, node: ReglaNode) -> T:
        raise NotImplementedError

    def visit_asignacion(self, node: AsignacionNode) -> T:
        raise NotImplementedError

    def visit_accion(self, node: AccionNode) -> T:
        raise NotImplementedError

    def visit_condicional(self, node: CondicionalNode) -> T:
        raise NotImplementedError

    def visit_binop(self, node: BinOpNode) -> T:
        raise NotImplementedError

    def visit_unaryop(self, node: UnaryOpNode) -> T:
        raise NotImplementedError

    def visit_literal(self, node: LiteralNode) -> T:
        raise NotImplementedError

    def visit_identifier(self, node: IdentifierNode) -> T:
        raise NotImplementedError
