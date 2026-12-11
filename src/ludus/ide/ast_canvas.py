"""Visor gráfico del AST en Canvas con layout top-down, zoom y pantalla completa."""

from __future__ import annotations

import contextlib
import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk
from typing import Any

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

_HGAP = 16.0
_VGAP = 62.0
_PAD = 36.0
_NODE_H = 32.0
_TERM_H = 24.0

_CATEGORY_COLORS: dict[str, str] = {
    "program": "#1a252f",
    "actor": "#1e3a5f",
    "prop": "#117a65",
    "rule": "#7d3c98",
    "cond": "#b03a2e",
    "stmt": "#1a6ea8",
    "expr": "#2e4053",
}


@dataclass(frozen=True)
class TreeLayoutNode:
    """Nodo lógico del árbol visual (desacoplado de Tkinter)."""

    label: str
    is_terminal: bool = False
    category: str = "expr"
    children: tuple[TreeLayoutNode, ...] = ()


@dataclass(frozen=True)
class PositionedNode:
    """Coordenadas naturales (escala 1.0) asignadas a un `TreeLayoutNode`."""

    node: TreeLayoutNode
    cx: float
    cy: float
    width: float
    height: float


@dataclass(frozen=True)
class ASTLayoutResult:
    """Resultado completo del layout top-down del AST."""

    root: TreeLayoutNode
    nodes: tuple[PositionedNode, ...]
    edges: tuple[tuple[int, int], ...]
    raw_width: float
    raw_height: float


def _expr_to_layout(expr: ExprNode) -> TreeLayoutNode:
    if isinstance(expr, LiteralNode):
        val = (
            "verdadero"
            if expr.value is True
            else ("falso" if expr.value is False else str(expr.value))
        )
        return TreeLayoutNode(label=val, is_terminal=True)
    if isinstance(expr, IdentifierNode):
        return TreeLayoutNode(label=expr.name, is_terminal=True)
    if isinstance(expr, UnaryOpNode):
        return TreeLayoutNode(
            label=f"Unary({expr.op})",
            category="expr",
            children=(_expr_to_layout(expr.operand),),
        )
    if isinstance(expr, BinOpNode):
        return TreeLayoutNode(
            label=f"BinOp({expr.op})",
            category="expr",
            children=(_expr_to_layout(expr.left), _expr_to_layout(expr.right)),
        )
    return TreeLayoutNode(label=type(expr).__name__, is_terminal=True)


def _stmt_to_layout(stmt: StmtNode) -> TreeLayoutNode:
    if isinstance(stmt, AsignacionNode):
        return TreeLayoutNode(
            label=f"Asig({stmt.target})",
            category="stmt",
            children=(
                TreeLayoutNode(label=stmt.target, is_terminal=True),
                _expr_to_layout(stmt.value),
            ),
        )
    if isinstance(stmt, AccionNode):
        return TreeLayoutNode(
            label=f"Accion({stmt.action_name})",
            category="stmt",
            children=tuple(_expr_to_layout(arg) for arg in stmt.args),
        )
    if isinstance(stmt, CondicionalNode):
        children: list[TreeLayoutNode] = [
            TreeLayoutNode(
                label="cond",
                category="cond",
                children=(_expr_to_layout(stmt.condition),),
            ),
            TreeLayoutNode(
                label="entonces",
                category="cond",
                children=tuple(_stmt_to_layout(s) for s in stmt.then_body),
            ),
        ]
        if stmt.else_body:
            children.append(
                TreeLayoutNode(
                    label="sino",
                    category="cond",
                    children=tuple(_stmt_to_layout(s) for s in stmt.else_body),
                )
            )
        return TreeLayoutNode(label="Si", category="cond", children=tuple(children))
    return TreeLayoutNode(label=type(stmt).__name__, is_terminal=True)


def _rule_to_layout(rule: ReglaNode) -> TreeLayoutNode:
    arg = f"({rule.event_arg})" if rule.event_arg else ""
    return TreeLayoutNode(
        label=f"{rule.event_name}{arg}",
        category="rule",
        children=tuple(_stmt_to_layout(s) for s in rule.body),
    )


def _prop_to_layout(prop: PropiedadNode) -> TreeLayoutNode:
    return TreeLayoutNode(
        label=f"{prop.name}:{prop.data_type}",
        category="prop",
        children=(_expr_to_layout(prop.initial_value),),
    )


def _actor_to_layout(actor: ActorNode) -> TreeLayoutNode:
    children = [
        *(_prop_to_layout(p) for p in actor.properties),
        *(_rule_to_layout(r) for r in actor.rules),
    ]
    return TreeLayoutNode(
        label=f"Actor({actor.name})",
        category="actor",
        children=tuple(children),
    )


def build_ast_layout_tree(program: ProgramNode) -> TreeLayoutNode:
    """Convierte un `ProgramNode` en un árbol visual de `TreeLayoutNode`."""
    return TreeLayoutNode(
        label="Programa",
        category="program",
        children=tuple(_actor_to_layout(a) for a in program.actors),
    )


def _node_size(node: TreeLayoutNode) -> tuple[float, float]:
    char_w = 7.4 if node.is_terminal else 8.0
    pad_w = 22.0 if node.is_terminal else 34.0
    min_w = 64.0 if node.is_terminal else 96.0
    w = max(min_w, len(node.label) * char_w + pad_w)
    h = _TERM_H if node.is_terminal else _NODE_H
    return (w, h)


def compute_ast_layout(program: ProgramNode) -> ASTLayoutResult:
    """Calcula posiciones top-down sin superposiciones para todo el AST."""
    root = build_ast_layout_tree(program)
    subtree_widths: dict[int, float] = {}

    def calc_width(node: TreeLayoutNode) -> float:
        nw, _ = _node_size(node)
        if not node.children:
            total = nw + _HGAP
        else:
            children_sum = sum(calc_width(ch) for ch in node.children)
            total = max(nw + _HGAP, children_sum)
        subtree_widths[id(node)] = total
        return total

    total_w = calc_width(root)
    nodes_list: list[PositionedNode] = []
    edges_list: list[tuple[int, int]] = []

    def assign_pos(node: TreeLayoutNode, cx: float, top_y: float) -> int:
        nw, nh = _node_size(node)
        idx = len(nodes_list)
        nodes_list.append(
            PositionedNode(node=node, cx=cx, cy=top_y + nh / 2.0, width=nw, height=nh)
        )
        if not node.children:
            return idx

        start_x = cx - subtree_widths[id(node)] / 2.0
        child_top_y = top_y + nh + _VGAP
        for child in node.children:
            cw = subtree_widths[id(child)]
            child_idx = assign_pos(child, start_x + cw / 2.0, child_top_y)
            edges_list.append((idx, child_idx))
            start_x += cw
        return idx

    assign_pos(root, _PAD + total_w / 2.0, _PAD)
    max_x = max(p.cx + p.width / 2.0 for p in nodes_list) + _PAD
    max_y = max(p.cy + p.height / 2.0 for p in nodes_list) + _PAD

    return ASTLayoutResult(
        root=root,
        nodes=tuple(nodes_list),
        edges=tuple(edges_list),
        raw_width=max_x,
        raw_height=max_y,
    )


class ASTCanvasView(tk.Frame):
    """Lienzo interactivo con zoom (+/-/Ajustar) y pantalla completa para el AST."""

    def __init__(
        self, master: tk.Misc, program: ProgramNode, *, allow_fullscreen: bool = True
    ) -> None:
        super().__init__(master, bg="#181825")
        self._program = program
        self._layout = compute_ast_layout(program)
        self._base_scale = min(
            1.0,
            min(
                960.0 / max(1.0, self._layout.raw_width), 560.0 / max(1.0, self._layout.raw_height)
            ),
        )
        self._scale = self._base_scale

        toolbar = tk.Frame(self, bg="#181825", pady=6, padx=8)
        toolbar.pack(fill="x")

        btn_cfg: dict[str, Any] = {
            "bg": "#313244",
            "fg": "#cdd6f4",
            "activebackground": "#45475a",
            "activeforeground": "#ffffff",
            "relief": "flat",
            "padx": 8,
            "pady": 2,
            "font": ("Sans", 9, "bold"),
            "cursor": "hand2",
        }
        tk.Button(toolbar, text=" − ", command=self.zoom_out, **btn_cfg).pack(side="left", padx=2)
        self._zoom_label = tk.Label(
            toolbar,
            text=self._zoom_pct(),
            bg="#181825",
            fg="#a6e3a1",
            width=6,
            font=("Consolas", 9, "bold"),
        )
        self._zoom_label.pack(side="left", padx=2)
        tk.Button(toolbar, text=" + ", command=self.zoom_in, **btn_cfg).pack(side="left", padx=2)
        tk.Button(toolbar, text="Ajustar", command=self.zoom_fit, **btn_cfg).pack(
            side="left", padx=(4, 10)
        )

        if allow_fullscreen:
            fs_cfg = dict(btn_cfg, bg="#16a085", fg="#ffffff")
            tk.Button(
                toolbar,
                text="⛶ Pantalla Completa",
                command=self._open_fullscreen,
                **fs_cfg,
            ).pack(side="left")

        tk.Label(
            toolbar,
            text="Óvalo = nodo estructural   |   Rectángulo = hoja / valor",
            bg="#181825",
            fg="#a6adc8",
            font=("Sans", 8),
        ).pack(side="right")

        canvas_frame = tk.Frame(self, bg="#11111b")
        canvas_frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        self.canvas = tk.Canvas(canvas_frame, bg="#ffffff", highlightthickness=0)
        xscroll = ttk.Scrollbar(canvas_frame, orient="horizontal", command=self.canvas.xview)
        yscroll = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xscroll.set, yscrollcommand=yscroll.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        self._render()

    def _zoom_pct(self) -> str:
        return f"{round((self._scale / max(0.01, self._base_scale)) * 100)}%"

    def zoom_in(self) -> None:
        self._scale = min(self._scale * 1.25, self._base_scale * 6.0)
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def zoom_out(self) -> None:
        self._scale = max(self._scale * 0.8, self._base_scale * 0.3)
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def zoom_fit(self) -> None:
        self._scale = self._base_scale
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def _open_fullscreen(self) -> None:
        win = tk.Toplevel(self)
        win.title("Árbol de Sintaxis Abstracta (AST) — Pantalla Completa")
        win.geometry("1280x820")
        with contextlib.suppress(tk.TclError):
            win.attributes("-zoomed", True)
        view = ASTCanvasView(win, self._program, allow_fullscreen=False)
        view.pack(fill="both", expand=True)

    def _render(self) -> None:
        self.canvas.delete("all")
        s = self._scale
        w = max(1, int(self._layout.raw_width * s))
        h = max(1, int(self._layout.raw_height * s))
        self.canvas.configure(scrollregion=(0, 0, w, h))

        for p_idx, c_idx in self._layout.edges:
            parent = self._layout.nodes[p_idx]
            child = self._layout.nodes[c_idx]
            x1 = parent.cx * s
            y1 = (parent.cy + parent.height / 2.0) * s
            x2 = child.cx * s
            y2 = (child.cy - child.height / 2.0) * s
            self.canvas.create_line(x1, y1, x2, y2, fill="#7f8c8d", width=max(1.0, 1.3 * s))

        font_pt = max(7, int(round(10 * s)))
        for pos_node in self._layout.nodes:
            cx = pos_node.cx * s
            cy = pos_node.cy * s
            nw = pos_node.width * s
            nh = pos_node.height * s
            x1, y1 = cx - nw / 2.0, cy - nh / 2.0
            x2, y2 = cx + nw / 2.0, cy + nh / 2.0

            if pos_node.node.is_terminal:
                self.canvas.create_rectangle(
                    x1, y1, x2, y2, fill="#fdfefe", outline="#566573", width=1
                )
                self.canvas.create_text(
                    cx,
                    cy,
                    text=pos_node.node.label,
                    fill="#1a252f",
                    font=("Consolas", font_pt),
                )
            else:
                fill = _CATEGORY_COLORS.get(pos_node.node.category, "#2e4053")
                self.canvas.create_oval(x1, y1, x2, y2, fill=fill, outline="#11111b", width=1)
                self.canvas.create_text(
                    cx,
                    cy,
                    text=pos_node.node.label,
                    fill="#ffffff",
                    font=("Sans", font_pt, "bold"),
                )


def open_ast_graph_window(master: tk.Misc, program: ProgramNode) -> tk.Toplevel:
    """Abre una ventana modal/flotante con el visor gráfico del AST."""
    win = tk.Toplevel(master)
    win.title("Árbol de Sintaxis Abstracta (AST) — Visor Gráfico")
    win.geometry("1040x680")
    win.minsize(720, 480)
    view = ASTCanvasView(win, program, allow_fullscreen=True)
    view.pack(fill="both", expand=True)
    return win
