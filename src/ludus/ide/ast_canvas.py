"""Visor gráfico interactivo del AST (tarjetas medidas, curvas, orientación y colapsado)."""

from __future__ import annotations

import contextlib
import math
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable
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

_HGAP = 22.0
_VGAP = 62.0
_HORIZ_LEVEL_GAP = 72.0
_HORIZ_ROW_GAP = 16.0
_PAD = 40.0
_NODE_H = 48.0
_TERM_H = 32.0

_CATEGORY_ACCENTS: dict[str, str] = {
    "program": "#89b4fa",
    "actor": "#74c7ec",
    "prop": "#94e2d5",
    "rule": "#cba6f7",
    "cond": "#f38ba8",
    "stmt": "#fab387",
    "expr": "#f9e2af",
    "leaf": "#a6e3a1",
}

_CATEGORY_BADGES: dict[str, str] = {
    "program": "PROGRAMA",
    "actor": "ACTOR",
    "prop": "PROPIEDAD",
    "rule": "REGLA",
    "cond": "COND",
    "stmt": "SENTENCIA",
    "expr": "EXPR",
    "leaf": "HOJA",
}

_THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas_bg": "#181825",
        "card_bg": "#252637",
        "leaf_bg": "#1e2030",
        "shadow": "#11111b",
        "text": "#cdd6f4",
        "subtext": "#9399b2",
        "edge": "#585b70",
        "highlight_edge": "#a6e3a1",
        "highlight_outline": "#f9e2af",
    },
    "light": {
        "canvas_bg": "#f8fafc",
        "card_bg": "#ffffff",
        "leaf_bg": "#f1f5f9",
        "shadow": "#cbd5e1",
        "text": "#0f172a",
        "subtext": "#475569",
        "edge": "#94a3b8",
        "highlight_edge": "#059669",
        "highlight_outline": "#d97706",
    },
}


@dataclass(frozen=True, slots=True)
class TreeLayoutNode:
    """Nodo lógico del árbol visual (desacoplado de Tkinter)."""

    label: str
    is_terminal: bool = False
    category: str = "expr"
    children: tuple[TreeLayoutNode, ...] = ()
    node_id: str = "0"
    line: int = 0
    column: int = 0
    hidden_count: int = 0


@dataclass(frozen=True, slots=True)
class PositionedNode:
    """Coordenadas naturales (escala 1.0) asignadas a un `TreeLayoutNode`."""

    node: TreeLayoutNode
    cx: float
    cy: float
    width: float
    height: float


@dataclass(frozen=True, slots=True)
class ASTLayoutResult:
    """Resultado completo del layout (vertical u horizontal) del AST."""

    root: TreeLayoutNode
    nodes: tuple[PositionedNode, ...]
    edges: tuple[tuple[int, int], ...]
    raw_width: float
    raw_height: float
    orientation: str = "vertical"


def _format_display_label(node: TreeLayoutNode) -> str:
    return f"{node.label} (+{node.hidden_count})" if node.hidden_count > 0 else node.label


def _expr_to_layout(expr: ExprNode, path: str) -> TreeLayoutNode:
    if isinstance(expr, LiteralNode):
        val = (
            "verdadero"
            if expr.value is True
            else ("falso" if expr.value is False else str(expr.value))
        )
        return TreeLayoutNode(
            label=val,
            is_terminal=True,
            category="leaf",
            node_id=path,
            line=expr.line,
            column=expr.column,
        )
    if isinstance(expr, IdentifierNode):
        return TreeLayoutNode(
            label=expr.name,
            is_terminal=True,
            category="leaf",
            node_id=path,
            line=expr.line,
            column=expr.column,
        )
    if isinstance(expr, UnaryOpNode):
        return TreeLayoutNode(
            label=f"Unary({expr.op})",
            category="expr",
            children=(_expr_to_layout(expr.operand, f"{path}.0"),),
            node_id=path,
            line=expr.line,
            column=expr.column,
        )
    if isinstance(expr, BinOpNode):
        return TreeLayoutNode(
            label=f"BinOp({expr.op})",
            category="expr",
            children=(
                _expr_to_layout(expr.left, f"{path}.0"),
                _expr_to_layout(expr.right, f"{path}.1"),
            ),
            node_id=path,
            line=expr.line,
            column=expr.column,
        )
    return TreeLayoutNode(
        label=type(expr).__name__,
        is_terminal=True,
        category="leaf",
        node_id=path,
        line=expr.line,
        column=expr.column,
    )


def _stmt_to_layout(stmt: StmtNode, path: str) -> TreeLayoutNode:
    if isinstance(stmt, AsignacionNode):
        return TreeLayoutNode(
            label=f"Asig({stmt.target})",
            category="stmt",
            children=(
                TreeLayoutNode(
                    label=stmt.target,
                    is_terminal=True,
                    category="leaf",
                    node_id=f"{path}.0",
                    line=stmt.line,
                    column=stmt.column,
                ),
                _expr_to_layout(stmt.value, f"{path}.1"),
            ),
            node_id=path,
            line=stmt.line,
            column=stmt.column,
        )
    if isinstance(stmt, AccionNode):
        return TreeLayoutNode(
            label=f"Accion({stmt.action_name})",
            category="stmt",
            children=tuple(_expr_to_layout(arg, f"{path}.{i}") for i, arg in enumerate(stmt.args)),
            node_id=path,
            line=stmt.line,
            column=stmt.column,
        )
    if isinstance(stmt, CondicionalNode):
        children: list[TreeLayoutNode] = [
            TreeLayoutNode(
                label="cond",
                category="cond",
                children=(_expr_to_layout(stmt.condition, f"{path}.0.0"),),
                node_id=f"{path}.0",
                line=stmt.condition.line,
                column=stmt.condition.column,
            ),
            TreeLayoutNode(
                label="entonces",
                category="cond",
                children=tuple(
                    _stmt_to_layout(s, f"{path}.1.{i}") for i, s in enumerate(stmt.then_body)
                ),
                node_id=f"{path}.1",
                line=stmt.line,
                column=stmt.column,
            ),
        ]
        if stmt.else_body:
            children.append(
                TreeLayoutNode(
                    label="sino",
                    category="cond",
                    children=tuple(
                        _stmt_to_layout(s, f"{path}.2.{i}") for i, s in enumerate(stmt.else_body)
                    ),
                    node_id=f"{path}.2",
                    line=stmt.line,
                    column=stmt.column,
                )
            )
        return TreeLayoutNode(
            label="Si",
            category="cond",
            children=tuple(children),
            node_id=path,
            line=stmt.line,
            column=stmt.column,
        )
    return TreeLayoutNode(
        label=type(stmt).__name__,
        is_terminal=True,
        category="leaf",
        node_id=path,
        line=stmt.line,
        column=stmt.column,
    )


def _rule_to_layout(rule: ReglaNode, path: str) -> TreeLayoutNode:
    arg = f"({rule.event_arg})" if rule.event_arg else ""
    return TreeLayoutNode(
        label=f"{rule.event_name}{arg}",
        category="rule",
        children=tuple(_stmt_to_layout(s, f"{path}.{i}") for i, s in enumerate(rule.body)),
        node_id=path,
        line=rule.line,
        column=rule.column,
    )


def _prop_to_layout(prop: PropiedadNode, path: str) -> TreeLayoutNode:
    return TreeLayoutNode(
        label=f"{prop.name}:{prop.data_type}",
        category="prop",
        children=(_expr_to_layout(prop.initial_value, f"{path}.0"),),
        node_id=path,
        line=prop.line,
        column=prop.column,
    )


def _actor_to_layout(actor: ActorNode, path: str) -> TreeLayoutNode:
    children: list[TreeLayoutNode] = []
    idx = 0
    for prop in actor.properties:
        children.append(_prop_to_layout(prop, f"{path}.{idx}"))
        idx += 1
    for rule in actor.rules:
        children.append(_rule_to_layout(rule, f"{path}.{idx}"))
        idx += 1
    return TreeLayoutNode(
        label=f"Actor({actor.name})",
        category="actor",
        children=tuple(children),
        node_id=path,
        line=actor.line,
        column=actor.column,
    )


def build_ast_layout_tree(program: ProgramNode) -> TreeLayoutNode:
    """Convierte un `ProgramNode` en un árbol visual de `TreeLayoutNode`."""
    return TreeLayoutNode(
        label="Programa",
        category="program",
        children=tuple(_actor_to_layout(a, f"0.{i}") for i, a in enumerate(program.actors)),
        node_id="0",
        line=program.line,
        column=program.column,
    )


def _apply_collapsed(node: TreeLayoutNode, collapsed_ids: frozenset[str]) -> TreeLayoutNode:
    """Recorta visualmente subárboles cuyos `node_id` están en `collapsed_ids`."""
    if not node.children:
        return node
    if node.node_id in collapsed_ids:
        return TreeLayoutNode(
            label=node.label,
            is_terminal=node.is_terminal,
            category=node.category,
            children=(),
            node_id=node.node_id,
            line=node.line,
            column=node.column,
            hidden_count=len(node.children),
        )
    return TreeLayoutNode(
        label=node.label,
        is_terminal=node.is_terminal,
        category=node.category,
        children=tuple(_apply_collapsed(ch, collapsed_ids) for ch in node.children),
        node_id=node.node_id,
        line=node.line,
        column=node.column,
        hidden_count=0,
    )


def _default_node_size(node: TreeLayoutNode) -> tuple[float, float]:
    display_text = _format_display_label(node)
    char_w = 8.4 if node.is_terminal else 8.8
    pad_w = 26.0 if node.is_terminal else 36.0
    min_w = 72.0 if node.is_terminal else 112.0
    w = max(min_w, len(display_text) * char_w + pad_w)
    h = _TERM_H if node.is_terminal else _NODE_H
    return (w, h)


def compute_ancestor_path(
    edges: tuple[tuple[int, int], ...], target_idx: int
) -> tuple[frozenset[int], frozenset[tuple[int, int]]]:
    """Retorna el conjunto de nodos y aristas desde la raíz hasta `target_idx`."""
    parent_of: dict[int, int] = {child: parent for parent, child in edges}
    path_nodes: set[int] = {target_idx}
    path_edges: set[tuple[int, int]] = set()
    cur = target_idx
    while cur in parent_of:
        par = parent_of[cur]
        path_nodes.add(par)
        path_edges.add((par, cur))
        cur = par
    return (frozenset(path_nodes), frozenset(path_edges))


def compute_ast_layout(
    program: ProgramNode,
    *,
    orientation: str = "vertical",
    collapsed_ids: frozenset[str] = frozenset(),
    measure_fn: Callable[[TreeLayoutNode], tuple[float, float]] | None = None,
    gap_scale: float = 1.0,
) -> ASTLayoutResult:
    """Calcula posiciones sin superposiciones (vertical u horizontal) para el AST."""
    sizer = measure_fn or _default_node_size
    hgap = _HGAP * gap_scale
    vgap = _VGAP * gap_scale
    horiz_level_gap = _HORIZ_LEVEL_GAP * gap_scale
    horiz_row_gap = _HORIZ_ROW_GAP * gap_scale
    pad = _PAD * gap_scale

    full_root = build_ast_layout_tree(program)
    root = _apply_collapsed(full_root, collapsed_ids) if collapsed_ids else full_root
    nodes_list: list[PositionedNode] = []
    edges_list: list[tuple[int, int]] = []
    size_cache: dict[int, tuple[float, float]] = {}

    def node_dim(node: TreeLayoutNode) -> tuple[float, float]:
        key = id(node)
        cached = size_cache.get(key)
        if cached is None:
            cached = sizer(node)
            size_cache[key] = cached
        return cached

    if orientation == "horizontal":
        subtree_heights: dict[int, float] = {}
        depth_max_w: dict[int, float] = {}

        def calc_height(node: TreeLayoutNode, depth: int) -> float:
            nw, nh = node_dim(node)
            depth_max_w[depth] = max(depth_max_w.get(depth, 0.0), nw)
            if not node.children:
                total = nh + horiz_row_gap
            else:
                ch_sum = sum(calc_height(ch, depth + 1) for ch in node.children)
                total = max(nh + horiz_row_gap, ch_sum)
            subtree_heights[id(node)] = total
            return total

        total_h = calc_height(root, 0)

        level_x: dict[int, float] = {}
        cur_x = pad
        for depth in sorted(depth_max_w):
            level_x[depth] = cur_x + depth_max_w[depth] / 2.0
            cur_x += depth_max_w[depth] + horiz_level_gap

        def assign_horiz(node: TreeLayoutNode, depth: int, cy: float) -> int:
            nw, nh = node_dim(node)
            idx = len(nodes_list)
            nodes_list.append(
                PositionedNode(node=node, cx=level_x[depth], cy=cy, width=nw, height=nh)
            )
            if not node.children:
                return idx

            start_y = cy - subtree_heights[id(node)] / 2.0
            for child in node.children:
                ch_h = subtree_heights[id(child)]
                child_idx = assign_horiz(child, depth + 1, start_y + ch_h / 2.0)
                edges_list.append((idx, child_idx))
                start_y += ch_h
            return idx

        assign_horiz(root, 0, pad + total_h / 2.0)
    else:
        subtree_widths: dict[int, float] = {}

        def calc_width(node: TreeLayoutNode) -> float:
            nw, _ = node_dim(node)
            if not node.children:
                total = nw + hgap
            else:
                children_sum = sum(calc_width(ch) for ch in node.children)
                total = max(nw + hgap, children_sum)
            subtree_widths[id(node)] = total
            return total

        total_w = calc_width(root)

        def assign_vert(node: TreeLayoutNode, cx: float, top_y: float) -> int:
            nw, nh = node_dim(node)
            idx = len(nodes_list)
            nodes_list.append(
                PositionedNode(node=node, cx=cx, cy=top_y + nh / 2.0, width=nw, height=nh)
            )
            if not node.children:
                return idx

            start_x = cx - subtree_widths[id(node)] / 2.0
            child_top_y = top_y + nh + vgap
            for child in node.children:
                cw = subtree_widths[id(child)]
                child_idx = assign_vert(child, start_x + cw / 2.0, child_top_y)
                edges_list.append((idx, child_idx))
                start_x += cw
            return idx

        assign_vert(root, pad + total_w / 2.0, pad)

    max_x = max(p.cx + p.width / 2.0 for p in nodes_list) + pad
    max_y = max(p.cy + p.height / 2.0 for p in nodes_list) + pad

    return ASTLayoutResult(
        root=root,
        nodes=tuple(nodes_list),
        edges=tuple(edges_list),
        raw_width=max_x,
        raw_height=max_y,
        orientation=orientation,
    )


def _rounded_rect_polygon(
    x1: float, y1: float, x2: float, y2: float, radius: float
) -> list[float]:
    """Genera un polígono exacto con esquinas circulares suaves sin deformar bordes."""
    r = max(2.0, min(radius, (x2 - x1) * 0.25, (y2 - y1) * 0.35))
    corners = (
        (x2 - r, y1 + r, -90, 0),
        (x2 - r, y2 - r, 0, 90),
        (x1 + r, y2 - r, 90, 180),
        (x1 + r, y1 + r, 180, 270),
    )
    pts: list[float] = []
    for cx, cy, start_deg, end_deg in corners:
        for step in range(4):
            deg = start_deg + (end_deg - start_deg) * (step / 3.0)
            rad = math.radians(deg)
            pts.append(cx + r * math.cos(rad))
            pts.append(cy + r * math.sin(rad))
    return pts


class ASTCanvasView(tk.Frame):
    """Lienzo interactivo con temas, tarjetas medidas, curvas, orientación, pan y colapsado."""

    def __init__(
        self,
        master: tk.Misc,
        program: ProgramNode,
        *,
        allow_fullscreen: bool = True,
        theme: str = "dark",
        orientation: str = "vertical",
        connector: str = "curved",
        collapsed_ids: set[str] | None = None,
    ) -> None:
        super().__init__(master, bg="#181825")
        self._program = program
        self._theme_name = theme
        self._orientation = orientation
        self._connector = connector
        self._collapsed_ids: set[str] = set(collapsed_ids) if collapsed_ids else set()
        self._selected_node_id: str | None = None
        self._drag_origin: tuple[int, int] | None = None
        self._did_drag = False
        self._did_initial_fit = False
        self._node_hitboxes: list[tuple[int, float, float, float, float]] = []

        # Factor DPI para dimensionar fuentes exactas en píxeles respecto a 96 DPI.
        self._dpi = max(1.0, float(self.winfo_fpixels("1i")) / 96.0)
        self._base_label_px = max(11, round(13 * self._dpi))
        self._base_leaf_px = max(10, round(12 * self._dpi))
        self._base_badge_px = max(8, round(9 * self._dpi))

        self._measure_label_font = tkfont.Font(
            family="TkFixedFont", size=-self._base_label_px, weight="bold"
        )
        self._measure_leaf_font = tkfont.Font(
            family="TkFixedFont", size=-self._base_leaf_px, weight="bold"
        )
        self._measure_badge_font = tkfont.Font(
            family="TkDefaultFont", size=-self._base_badge_px, weight="bold"
        )
        self._draw_label_font = tkfont.Font(
            family="TkFixedFont", size=-self._base_label_px, weight="bold"
        )
        self._draw_leaf_font = tkfont.Font(
            family="TkFixedFont", size=-self._base_leaf_px, weight="bold"
        )
        self._draw_badge_font = tkfont.Font(
            family="TkDefaultFont", size=-self._base_badge_px, weight="bold"
        )

        self._scale = 1.0
        self._layout = compute_ast_layout(
            program,
            orientation=self._orientation,
            collapsed_ids=frozenset(self._collapsed_ids),
            measure_fn=self._measure_node,
            gap_scale=self._dpi,
        )

        toolbar = tk.Frame(self, bg="#181825", pady=6, padx=8)
        toolbar.pack(fill="x")

        btn_cfg: dict[str, Any] = {
            "bg": "#313244",
            "fg": "#cdd6f4",
            "activebackground": "#45475a",
            "activeforeground": "#ffffff",
            "highlightthickness": 0,
            "bd": 0,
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
            cursor="hand2",
        )
        self._zoom_label.pack(side="left", padx=2)
        self._zoom_label.bind("<Button-1>", lambda _e: self.zoom_reset())
        tk.Button(toolbar, text=" + ", command=self.zoom_in, **btn_cfg).pack(side="left", padx=2)
        tk.Button(toolbar, text="1:1", command=self.zoom_reset, **btn_cfg).pack(
            side="left", padx=(4, 2)
        )
        tk.Button(toolbar, text="Ajustar", command=self.zoom_fit, **btn_cfg).pack(
            side="left", padx=(2, 8)
        )

        self._orient_btn = tk.Button(
            toolbar, text=self._orient_label(), command=self.toggle_orientation, **btn_cfg
        )
        self._orient_btn.pack(side="left", padx=2)

        self._conn_btn = tk.Button(
            toolbar, text=self._conn_label(), command=self.toggle_connector, **btn_cfg
        )
        self._conn_btn.pack(side="left", padx=2)

        self._theme_btn = tk.Button(
            toolbar, text=self._theme_label(), command=self.toggle_theme, **btn_cfg
        )
        self._theme_btn.pack(side="left", padx=2)

        tk.Button(toolbar, text="Expandir todo", command=self.expand_all, **btn_cfg).pack(
            side="left", padx=(6, 4)
        )

        if allow_fullscreen:
            fs_cfg = dict(btn_cfg, bg="#16a085", fg="#ffffff")
            tk.Button(
                toolbar,
                text="⛶ Pantalla Completa",
                command=self._open_fullscreen,
                **fs_cfg,
            ).pack(side="left", padx=(4, 0))

        canvas_frame = tk.Frame(self, bg="#11111b")
        canvas_frame.pack(fill="both", expand=True, padx=6, pady=(0, 4))

        self.canvas = tk.Canvas(
            canvas_frame,
            bg=_THEMES[self._theme_name]["canvas_bg"],
            highlightthickness=0,
            cursor="fleur",
        )
        xscroll = ttk.Scrollbar(canvas_frame, orient="horizontal", command=self.canvas.xview)
        yscroll = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xscroll.set, yscrollcommand=yscroll.set)

        self.canvas.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        self._info_label = tk.Label(
            self,
            text=(
                "Clic: resaltar ruta desde Programa  |  Doble clic: colapsar/expandir subárbol  |  "
                "Arrastrar: mover  |  Ctrl+Rueda: zoom"
            ),
            bg="#11111b",
            fg="#a6adc8",
            anchor="w",
            padx=10,
            pady=4,
            font=("Consolas", 9),
        )
        self._info_label.pack(fill="x", padx=6, pady=(0, 6))

        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<Control-MouseWheel>", self._on_wheel_zoom)
        self.canvas.bind("<Control-Button-4>", lambda _e: self.zoom_in())
        self.canvas.bind("<Control-Button-5>", lambda _e: self.zoom_out())
        self.canvas.bind("<Button-4>", lambda _e: self.canvas.yview_scroll(-2, "units"))
        self.canvas.bind("<Button-5>", lambda _e: self.canvas.yview_scroll(2, "units"))
        self.canvas.bind("<Shift-Button-4>", lambda _e: self.canvas.xview_scroll(-2, "units"))
        self.canvas.bind("<Shift-Button-5>", lambda _e: self.canvas.xview_scroll(2, "units"))

        self._render()

    def _measure_node(self, node: TreeLayoutNode) -> tuple[float, float]:
        """Mide en píxeles reales la tarjeta necesaria para el nodo a escala 1.0."""
        display_text = _format_display_label(node)
        if node.is_terminal:
            text_w = float(self._measure_leaf_font.measure(display_text))
            text_h = float(self._measure_leaf_font.metrics("linespace"))
            w = max(68.0 * self._dpi, text_w + 26.0 * self._dpi)
            h = max(_TERM_H * self._dpi, text_h + 14.0 * self._dpi)
            return (w, h)

        badge = _CATEGORY_BADGES.get(node.category, node.category.upper())
        label_w = float(self._measure_label_font.measure(display_text))
        badge_w = float(self._measure_badge_font.measure(badge))
        label_h = float(self._measure_label_font.metrics("linespace"))
        badge_h = float(self._measure_badge_font.metrics("linespace"))
        w = max(108.0 * self._dpi, max(label_w, badge_w) + 32.0 * self._dpi)
        h = max(_NODE_H * self._dpi, badge_h + label_h + 18.0 * self._dpi)
        return (w, h)

    def _fit_scale_for_viewport(self, *, min_readable: float = 0.35) -> float:
        vw = float(self.canvas.winfo_width())
        vh = float(self.canvas.winfo_height())
        if vw < 80.0 or vh < 80.0:
            vw, vh = 1040.0, 620.0
        fit_w = (vw - 24.0) / max(1.0, self._layout.raw_width)
        fit_h = (vh - 24.0) / max(1.0, self._layout.raw_height)
        return max(min_readable, min(1.25, fit_w, fit_h))

    def _on_canvas_configure(self, _event: object = None) -> None:
        if not self._did_initial_fit and self.canvas.winfo_width() >= 100:
            self._did_initial_fit = True
            self._scale = self._fit_scale_for_viewport(min_readable=0.72)
            self._zoom_label.configure(text=self._zoom_pct())
            self._render()

    def _orient_label(self) -> str:
        return "↕ Vertical" if self._orientation == "vertical" else "↔ Horizontal"

    def _conn_label(self) -> str:
        return "〰 Curvo" if self._connector == "curved" else "└─ Ortogonal"

    def _theme_label(self) -> str:
        return "🌙 Oscuro" if self._theme_name == "dark" else "☀ Claro"

    def _zoom_pct(self) -> str:
        return f"{round(self._scale * 100)}%"

    def _recompute_layout(self, *, refit: bool = False) -> None:
        self._layout = compute_ast_layout(
            self._program,
            orientation=self._orientation,
            collapsed_ids=frozenset(self._collapsed_ids),
            measure_fn=self._measure_node,
            gap_scale=self._dpi,
        )
        if refit:
            self._scale = self._fit_scale_for_viewport(min_readable=0.72)
            self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def toggle_orientation(self) -> None:
        self._orientation = "horizontal" if self._orientation == "vertical" else "vertical"
        self._orient_btn.configure(text=self._orient_label())
        self._recompute_layout(refit=True)

    def toggle_connector(self) -> None:
        self._connector = "orthogonal" if self._connector == "curved" else "curved"
        self._conn_btn.configure(text=self._conn_label())
        self._render()

    def toggle_theme(self) -> None:
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        self._theme_btn.configure(text=self._theme_label())
        self.canvas.configure(bg=_THEMES[self._theme_name]["canvas_bg"])
        self._render()

    def expand_all(self) -> None:
        if not self._collapsed_ids:
            return
        self._collapsed_ids.clear()
        self._recompute_layout(refit=False)

    def zoom_in(self) -> None:
        self._scale = min(self._scale * 1.2, 2.5)
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def zoom_out(self) -> None:
        self._scale = max(self._scale * 0.85, 0.3)
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def zoom_reset(self) -> None:
        self._scale = 1.0
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def zoom_fit(self) -> None:
        self._scale = self._fit_scale_for_viewport(min_readable=0.3)
        self._zoom_label.configure(text=self._zoom_pct())
        self._render()

    def _on_wheel_zoom(self, event: Any) -> None:
        if getattr(event, "delta", 0) > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def _find_node_at(self, canvas_x: float, canvas_y: float) -> int | None:
        for idx, x1, y1, x2, y2 in reversed(self._node_hitboxes):
            if x1 <= canvas_x <= x2 and y1 <= canvas_y <= y2:
                return idx
        return None

    def _on_press(self, event: Any) -> None:
        self._drag_origin = (int(event.x), int(event.y))
        self._did_drag = False
        self.canvas.scan_mark(int(event.x), int(event.y))

    def _on_drag(self, event: Any) -> None:
        if self._drag_origin is None:
            return
        dx = abs(int(event.x) - self._drag_origin[0])
        dy = abs(int(event.y) - self._drag_origin[1])
        if dx > 4 or dy > 4:
            self._did_drag = True
            self.canvas.scan_dragto(int(event.x), int(event.y), gain=1)

    def _on_release(self, event: Any) -> None:
        if self._did_drag:
            return
        cx = float(self.canvas.canvasx(event.x))
        cy = float(self.canvas.canvasy(event.y))
        idx = self._find_node_at(cx, cy)
        if idx is None:
            self._selected_node_id = None
            self._info_label.configure(
                text=(
                    "Clic: resaltar ruta desde Programa  |  Doble clic: colapsar/expandir  |  "
                    "Arrastrar: mover  |  Ctrl+Rueda: zoom"
                ),
                fg="#a6adc8",
            )
        else:
            node = self._layout.nodes[idx].node
            self._selected_node_id = node.node_id
            badge = _CATEGORY_BADGES.get(node.category, node.category.upper())
            loc = f"L{node.line}:C{node.column}" if node.line > 0 else "—"
            child_info = (
                f"{node.hidden_count} colapsado(s)"
                if node.hidden_count > 0
                else f"{len(node.children)} hijo(s)"
            )
            self._info_label.configure(
                text=(
                    f"Nodo: {node.label}  |  Categoría: {badge}  |  "
                    f"Ubicación: {loc}  |  {child_info}"
                ),
                fg="#a6e3a1",
            )
        self._render()

    def _on_double_click(self, event: Any) -> None:
        cx = float(self.canvas.canvasx(event.x))
        cy = float(self.canvas.canvasy(event.y))
        idx = self._find_node_at(cx, cy)
        if idx is None:
            return
        node = self._layout.nodes[idx].node
        if node.is_terminal:
            return
        if node.node_id in self._collapsed_ids:
            self._collapsed_ids.remove(node.node_id)
        elif node.children:
            self._collapsed_ids.add(node.node_id)
        else:
            return
        self._recompute_layout(refit=False)

    def _open_fullscreen(self) -> None:
        win = tk.Toplevel(self)
        win.title("Árbol de Sintaxis Abstracta (AST) — Pantalla Completa")
        win.geometry("1280x820")
        with contextlib.suppress(tk.TclError):
            win.attributes("-zoomed", True)
        view = ASTCanvasView(
            win,
            self._program,
            allow_fullscreen=False,
            theme=self._theme_name,
            orientation=self._orientation,
            connector=self._connector,
            collapsed_ids=self._collapsed_ids,
        )
        view.pack(fill="both", expand=True)

    def _draw_edge(
        self,
        parent: PositionedNode,
        child: PositionedNode,
        s: float,
        color: str,
        width: float,
    ) -> None:
        if self._orientation == "horizontal":
            x1 = (parent.cx + parent.width / 2.0) * s
            y1 = parent.cy * s
            x2 = (child.cx - child.width / 2.0) * s
            y2 = child.cy * s
            mx = (x1 + x2) / 2.0
            pts: list[float] = [x1, y1, mx, y1, mx, y2, x2, y2]
        else:
            x1 = parent.cx * s
            y1 = (parent.cy + parent.height / 2.0) * s
            x2 = child.cx * s
            y2 = (child.cy - child.height / 2.0) * s
            my = (y1 + y2) / 2.0
            pts = [x1, y1, x1, my, x2, my, x2, y2]

        if self._connector == "curved":
            self.canvas.create_line(pts, fill=color, width=width, smooth=True, splinesteps=24)
        else:
            self.canvas.create_line(pts, fill=color, width=width)

    def _render(self) -> None:
        self.canvas.delete("all")
        self._node_hitboxes.clear()
        palette = _THEMES[self._theme_name]
        s = self._scale
        w = max(1, int(self._layout.raw_width * s))
        h = max(1, int(self._layout.raw_height * s))
        self.canvas.configure(scrollregion=(0, 0, w, h))

        label_px = max(5, int(self._base_label_px * s))
        leaf_px = max(5, int(self._base_leaf_px * s))
        badge_px = max(4, int(self._base_badge_px * s))
        self._draw_label_font.configure(size=-label_px)
        self._draw_leaf_font.configure(size=-leaf_px)
        self._draw_badge_font.configure(size=-badge_px)

        selected_idx: int | None = None
        if self._selected_node_id is not None:
            for idx, pos_node in enumerate(self._layout.nodes):
                if pos_node.node.node_id == self._selected_node_id:
                    selected_idx = idx
                    break

        hi_nodes: frozenset[int] = frozenset()
        hi_edges: frozenset[tuple[int, int]] = frozenset()
        if selected_idx is not None:
            hi_nodes, hi_edges = compute_ancestor_path(self._layout.edges, selected_idx)

        for p_idx, c_idx in self._layout.edges:
            if (p_idx, c_idx) in hi_edges:
                continue
            self._draw_edge(
                self._layout.nodes[p_idx],
                self._layout.nodes[c_idx],
                s,
                palette["edge"],
                max(1.2, 1.5 * s),
            )
        for p_idx, c_idx in self._layout.edges:
            if (p_idx, c_idx) not in hi_edges:
                continue
            self._draw_edge(
                self._layout.nodes[p_idx],
                self._layout.nodes[c_idx],
                s,
                palette["highlight_edge"],
                max(2.2, 2.8 * s),
            )

        radius = max(3.0, 8.0 * s)
        shadow_off = max(1.5, 2.5 * s)

        for idx, pos_node in enumerate(self._layout.nodes):
            node = pos_node.node
            cx = pos_node.cx * s
            cy = pos_node.cy * s
            nw = pos_node.width * s
            nh = pos_node.height * s
            x1, y1 = cx - nw / 2.0, cy - nh / 2.0
            x2, y2 = cx + nw / 2.0, cy + nh / 2.0
            self._node_hitboxes.append((idx, x1, y1, x2, y2))

            accent = _CATEGORY_ACCENTS.get(node.category, "#89b4fa")
            is_hi = idx in hi_nodes
            outline = palette["highlight_outline"] if is_hi else accent
            outline_w = max(2.2, 2.6 * s) if is_hi else max(1.2, 1.5 * s)
            card_bg = palette["leaf_bg"] if node.is_terminal else palette["card_bg"]

            self.canvas.create_polygon(
                _rounded_rect_polygon(
                    x1 + shadow_off, y1 + shadow_off, x2 + shadow_off, y2 + shadow_off, radius
                ),
                fill=palette["shadow"],
                outline="",
            )
            self.canvas.create_polygon(
                _rounded_rect_polygon(x1, y1, x2, y2, radius),
                fill=card_bg,
                outline=outline,
                width=outline_w,
            )

            display_text = _format_display_label(node)

            if node.is_terminal:
                self.canvas.create_text(
                    cx,
                    cy,
                    text=display_text,
                    fill=accent if self._theme_name == "dark" else palette["text"],
                    font=self._draw_leaf_font,
                )
            else:
                badge = _CATEGORY_BADGES.get(node.category, node.category.upper())
                self.canvas.create_text(
                    cx,
                    y1 + nh * 0.27,
                    text=badge,
                    fill=accent,
                    font=self._draw_badge_font,
                )
                self.canvas.create_text(
                    cx,
                    y1 + nh * 0.67,
                    text=display_text,
                    fill=palette["text"],
                    font=self._draw_label_font,
                )


def open_ast_graph_window(master: tk.Misc, program: ProgramNode) -> tk.Toplevel:
    """Abre una ventana modal/flotante con el visor gráfico interactivo del AST."""
    win = tk.Toplevel(master)
    win.title("Árbol de Sintaxis Abstracta (AST) — Visor Gráfico Interactivo")
    win.geometry("1100x720")
    win.minsize(780, 520)
    view = ASTCanvasView(win, program, allow_fullscreen=True)
    view.pack(fill="both", expand=True)
    return win
