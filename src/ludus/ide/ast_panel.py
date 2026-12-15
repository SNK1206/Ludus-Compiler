"""Visor jerárquico colapsable del Árbol de Sintaxis Abstracta (AST)."""

import tkinter as tk
from tkinter import ttk
from typing import Any

from ludus.ide.ast_canvas import open_ast_graph_window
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


class ASTPanel(tk.Frame):
    """Renderiza el `ProgramNode` de Ludus-DSL en un `ttk.Treeview` expandible y coloreado."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg="#1e1e2e")
        self._current_program: ProgramNode | None = None

        bar = tk.Frame(self, bg="#181825", pady=4, padx=6)
        bar.pack(fill="x", padx=4, pady=(4, 0))
        sub_btn_cfg: dict[str, Any] = {
            "bg": "#313244",
            "fg": "#cdd6f4",
            "activebackground": "#45475a",
            "activeforeground": "#ffffff",
            "highlightthickness": 0,
            "bd": 0,
            "relief": "flat",
            "padx": 8,
            "pady": 2,
            "font": ("Sans", 8, "bold"),
            "cursor": "hand2",
            "state": "disabled",
        }
        self._expand_btn = tk.Button(
            bar, text="Expandir todo", command=self.expand_all, **sub_btn_cfg
        )
        self._expand_btn.pack(side="left", padx=(0, 4))

        self._collapse_btn = tk.Button(
            bar, text="Colapsar todo", command=self.collapse_all, **sub_btn_cfg
        )
        self._collapse_btn.pack(side="left")

        btn_cfg = dict(
            sub_btn_cfg,
            bg="#16a085",
            fg="#ffffff",
            activebackground="#1abc9c",
            padx=10,
            font=("Sans", 9, "bold"),
        )
        self._graph_btn = tk.Button(
            bar, text="Ver Árbol Gráfico", command=self._open_graph, **btn_cfg
        )
        self._graph_btn.pack(side="right")

        tree_frame = tk.Frame(self, bg="#1e1e2e")
        tree_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(tree_frame, show="tree")
        self._configure_node_tags()
        yscroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        yscroll.pack(side="right", fill="y", pady=4)

    def _configure_node_tags(self) -> None:
        self.tree.tag_configure("program", foreground="#89b4fa")
        self.tree.tag_configure("actor", foreground="#74c7ec")
        self.tree.tag_configure("prop", foreground="#94e2d5")
        self.tree.tag_configure("rule", foreground="#cba6f7")
        self.tree.tag_configure("cond", foreground="#f38ba8")
        self.tree.tag_configure("stmt", foreground="#fab387")
        self.tree.tag_configure("expr", foreground="#f9e2af")
        self.tree.tag_configure("leaf", foreground="#a6e3a1")

    def _open_graph(self) -> None:
        if self._current_program is not None:
            open_ast_graph_window(self, self._current_program)

    def _set_subtree_open(self, item_id: str, is_open: bool, *, keep_root_open: bool) -> None:
        self.tree.item(item_id, open=True if keep_root_open else is_open)
        for child_id in self.tree.get_children(item_id):
            self._set_subtree_open(child_id, is_open, keep_root_open=False)

    def expand_all(self) -> None:
        """Expande todos los nodos del árbol AST."""
        for root_id in self.tree.get_children():
            self._set_subtree_open(root_id, True, keep_root_open=True)

    def collapse_all(self) -> None:
        """Colapsa todos los actores y subárboles dejando visible la raíz."""
        for root_id in self.tree.get_children():
            self._set_subtree_open(root_id, False, keep_root_open=True)

    def clear(self) -> None:
        """Elimina todos los nodos del visor del AST."""
        self._current_program = None
        for btn in (self._expand_btn, self._collapse_btn, self._graph_btn):
            btn.configure(state="disabled")
        for item in self.tree.get_children():
            self.tree.delete(item)

    def set_ast(self, program: ProgramNode) -> None:
        """Puebla recursivamente el árbol visual a partir de `ProgramNode`."""
        self.clear()
        self._current_program = program
        for btn in (self._expand_btn, self._collapse_btn, self._graph_btn):
            btn.configure(state="normal")
        root_id = self.tree.insert(
            "",
            "end",
            text=f"ProgramNode ({len(program.actors)} actor/es)",
            open=True,
            tags=("program",),
        )
        for actor in program.actors:
            self._insert_actor(root_id, actor)

    def _insert_actor(self, parent: str, actor: ActorNode) -> None:
        actor_id = self.tree.insert(
            parent,
            "end",
            text=f"ActorNode({actor.name}) [L{actor.line}]",
            open=False,
            tags=("actor",),
        )
        for prop in actor.properties:
            self._insert_propiedad(actor_id, prop)
        for rule in actor.rules:
            self._insert_regla(actor_id, rule)

    def _insert_propiedad(self, parent: str, prop: PropiedadNode) -> None:
        prop_id = self.tree.insert(
            parent,
            "end",
            text=f"PropiedadNode({prop.name}: {prop.data_type}) [L{prop.line}]",
            open=False,
            tags=("prop",),
        )
        self._insert_expr(prop_id, prop.initial_value, prefix="valor = ")

    def _insert_regla(self, parent: str, rule: ReglaNode) -> None:
        arg = f"({rule.event_arg})" if rule.event_arg else ""
        rule_id = self.tree.insert(
            parent,
            "end",
            text=f"ReglaNode({rule.event_name}{arg}) [L{rule.line}]",
            open=False,
            tags=("rule",),
        )
        for stmt in rule.body:
            self._insert_stmt(rule_id, stmt)

    def _insert_stmt(self, parent: str, stmt: StmtNode) -> None:
        if isinstance(stmt, AsignacionNode):
            node_id = self.tree.insert(
                parent,
                "end",
                text=f"AsignacionNode({stmt.target} = ...) [L{stmt.line}]",
                open=False,
                tags=("stmt",),
            )
            self._insert_expr(node_id, stmt.value)
        elif isinstance(stmt, AccionNode):
            node_id = self.tree.insert(
                parent,
                "end",
                text=f"AccionNode({stmt.action_name}, {len(stmt.args)} args) [L{stmt.line}]",
                open=False,
                tags=("stmt",),
            )
            for idx, arg in enumerate(stmt.args, start=1):
                self._insert_expr(node_id, arg, prefix=f"arg{idx}: ")
        elif isinstance(stmt, CondicionalNode):
            node_id = self.tree.insert(
                parent,
                "end",
                text=f"CondicionalNode(si) [L{stmt.line}]",
                open=False,
                tags=("cond",),
            )
            cond_id = self.tree.insert(node_id, "end", text="condición", open=False, tags=("cond",))
            self._insert_expr(cond_id, stmt.condition)
            then_id = self.tree.insert(node_id, "end", text="entonces", open=False, tags=("cond",))
            for sub in stmt.then_body:
                self._insert_stmt(then_id, sub)
            if stmt.else_body:
                else_id = self.tree.insert(node_id, "end", text="sino", open=False, tags=("cond",))
                for sub in stmt.else_body:
                    self._insert_stmt(else_id, sub)

    def _insert_expr(self, parent: str, expr: ExprNode, prefix: str = "") -> None:
        if isinstance(expr, LiteralNode):
            self.tree.insert(
                parent,
                "end",
                text=f"{prefix}LiteralNode({expr.value!r}: {expr.literal_type})",
                tags=("leaf",),
            )
        elif isinstance(expr, IdentifierNode):
            self.tree.insert(
                parent,
                "end",
                text=f"{prefix}IdentifierNode({expr.name})",
                tags=("leaf",),
            )
        elif isinstance(expr, UnaryOpNode):
            node_id = self.tree.insert(
                parent,
                "end",
                text=f"{prefix}UnaryOpNode({expr.op!r})",
                open=False,
                tags=("expr",),
            )
            self._insert_expr(node_id, expr.operand)
        elif isinstance(expr, BinOpNode):
            node_id = self.tree.insert(
                parent,
                "end",
                text=f"{prefix}BinOpNode({expr.op!r})",
                open=False,
                tags=("expr",),
            )
            self._insert_expr(node_id, expr.left, prefix="izq: ")
            self._insert_expr(node_id, expr.right, prefix="der: ")
