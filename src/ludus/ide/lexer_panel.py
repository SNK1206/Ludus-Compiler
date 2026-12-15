"""Panel inspector léxico: tokens coloreados, vista dual Grafo AFD / Tabla δ(q, c) y traza."""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import Any, Literal

from ludus.core.tokens import Token, TokenType, token_pattern_for
from ludus.lexer.dfa_table import ACCEPTING_STATES, DFAState
from ludus.lexer.scanner import TokenTrace

# Coordenadas limpias en 4 columnas sobre un lienzo de referencia 680x284 para q0..q12.
# Los 8 estados alcanzables directamente desde q0 se ubican en la columna 2 sin cruces.
_STATE_POS: dict[str, tuple[int, int]] = {
    "q0": (56, 142),
    "q8": (220, 22),
    "q1": (220, 56),
    "q2": (220, 90),
    "q3": (220, 124),
    "q4": (220, 158),
    "q12": (220, 192),
    "q6": (220, 226),
    "q7": (220, 260),
    "q9": (420, 22),
    "q10": (420, 107),
    "q5": (420, 175),
    "q11": (585, 107),
}

_STATE_LABELS: dict[str, str] = {
    "q1": "ID / KW",
    "q2": "LIT_INT+",
    "q3": "0",
    "q4": "=, <, >",
    "q5": "OP_REL2",
    "q6": "+, -, *",
    "q7": "DELIM",
    "q8": "/",
    "q9": "//",
    "q10": ".",
    "q11": "LIT_REAL",
    "q12": "!",
}

_AFD_EDGES: tuple[tuple[str, str, str], ...] = (
    ("q0", "q8", "/"),
    ("q0", "q1", "a-z,_"),
    ("q0", "q2", "1-9"),
    ("q0", "q3", "0"),
    ("q0", "q4", "=,<>"),
    ("q0", "q12", "!"),
    ("q0", "q6", "+,-,*"),
    ("q0", "q7", "DELIM"),
    ("q2", "q10", "."),
    ("q3", "q10", "."),
    ("q10", "q11", "0-9"),
    ("q4", "q5", "="),
    ("q12", "q5", "="),
    ("q8", "q9", "/"),
)

# Tabla 4.3 oficial de transiciones δ(q, c) para la vista tabular interactiva.
DFA_TRANSITION_COLUMNS: tuple[tuple[str, str, int], ...] = (
    ("state", "Estado", 56),
    ("id", "[a-zA-Z_]", 68),
    ("nz", "[1-9]", 52),
    ("zero", "0", 48),
    ("dot", "'.'", 46),
    ("eq", "'='", 46),
    ("rel", "<,>", 46),
    ("bang", "'!'", 46),
    ("arit", "+,-,*", 52),
    ("delim", "Delim", 52),
    ("slash", "'/'", 46),
    ("token", "Token / Rol", 145),
)

DFA_TRANSITION_ROWS: tuple[tuple[str, ...], ...] = (
    ("q0", "q1", "q2", "q3", "-", "q4", "q4", "q12", "q6", "q7", "q8", "Inicial / Blancos"),
    ("q1*", "q1", "q1", "q1", "-", "-", "-", "-", "-", "-", "-", "ID / KW_* O(1)"),
    ("q2*", "-", "q2", "q2", "q10", "-", "-", "-", "-", "-", "-", "LIT_INT (+)"),
    ("q3*", "-", "L002", "L002", "q10", "-", "-", "-", "-", "-", "-", "LIT_INT (0)"),
    ("q4*", "-", "-", "-", "-", "q5", "-", "-", "-", "-", "-", "OP_ASIG / OP_REL"),
    ("q5*", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "OP_REL (==,!=,<=,>=)"),
    ("q6*", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "OP_ARIT (+,-,*)"),
    ("q7*", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "DELIM_{LLAVE,PAREN,SEP}"),
    ("q8*", "-", "-", "-", "-", "-", "-", "-", "/*", "-", "q9", "OP_ARIT (/)"),
    ("q9*", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "Comentario //"),
    ("q10", "-", "q11", "q11", "-", "-", "-", "-", "-", "-", "-", "Punto '.' (espera dígito)"),
    ("q11*", "-", "q11", "q11", "-", "-", "-", "-", "-", "-", "-", "LIT_REAL"),
    ("q12", "-", "-", "-", "-", "q5", "-", "-", "-", "-", "-", "Signo '!' (exige '=')"),
)

_ACCEPTING_NAMES: frozenset[str] = frozenset(st.value for st in ACCEPTING_STATES)

_TOKEN_CATEGORY_TAGS: dict[TokenType, str] = {
    TokenType.KW_ACTOR: "kw",
    TokenType.KW_PROPIEDAD: "kw",
    TokenType.KW_REGLA: "kw",
    TokenType.KW_SI: "kw",
    TokenType.KW_SINO: "kw",
    TokenType.TYPE_ENTERO: "type",
    TokenType.TYPE_REAL: "type",
    TokenType.TYPE_BOOL: "type",
    TokenType.EVT_SYS: "evt",
    TokenType.ACT_SYS: "act",
    TokenType.ID: "id",
    TokenType.LIT_INT: "num",
    TokenType.LIT_REAL: "num",
    TokenType.LIT_BOOL: "bool",
    TokenType.OP_REL: "op",
    TokenType.OP_ASIG: "op",
    TokenType.OP_ARIT: "op",
    TokenType.DELIM_LLAVE: "delim",
    TokenType.DELIM_PAREN: "delim",
    TokenType.DELIM_SEP: "delim",
    TokenType.EOF: "eof",
}


_TOKEN_TREE_SPECS: tuple[tuple[str, float, int, int | None], ...] = (
    ("lexeme", 0.26, 80, 260),
    ("pattern", 0.54, 130, None),
    ("coords", 0.20, 82, 130),
)


def compute_proportional_widths(
    available_width: int,
    specs: tuple[tuple[str, float, int, int | None], ...],
) -> dict[str, int]:
    """Calcula anchos exactos por columna respetando límites mínimos y máximos."""
    total_min = sum(min_w for _, _, min_w, _ in specs)
    if available_width <= total_min:
        return {col_id: min_w for col_id, _, min_w, _ in specs}

    fixed: dict[str, int] = {}
    remaining_w = available_width
    flexible = list(specs)
    while flexible:
        round_budget = remaining_w
        ratio_sum = sum(ratio for _, ratio, _, _ in flexible) or 1.0
        clamped = False
        next_flex: list[tuple[str, float, int, int | None]] = []
        for col_id, ratio, min_w, max_w in flexible:
            ideal = int(round_budget * (ratio / ratio_sum))
            if ideal < min_w:
                fixed[col_id] = min_w
                remaining_w -= min_w
                clamped = True
            elif max_w is not None and ideal > max_w:
                fixed[col_id] = max_w
                remaining_w -= max_w
                clamped = True
            else:
                next_flex.append((col_id, ratio, min_w, max_w))
        flexible = next_flex
        if not clamped:
            break

    if flexible:
        ratio_sum = sum(ratio for _, ratio, _, _ in flexible) or 1.0
        used = 0
        for idx, (col_id, ratio, min_w, _max_w) in enumerate(flexible):
            if idx == len(flexible) - 1:
                w = max(min_w, remaining_w - used)
            else:
                w = max(min_w, int(remaining_w * (ratio / ratio_sum)))
                used += w
            fixed[col_id] = w
    return fixed


def bind_proportional_columns(
    tree: ttk.Treeview,
    specs: tuple[tuple[str, float, int, int | None], ...],
) -> None:
    """Ajusta las columnas de un `ttk.Treeview` automáticamente al cambiar su ancho."""
    last_width = [-1]

    def on_configure(event: Any) -> None:
        avail = max(1, int(event.width) - 4)
        if abs(avail - last_width[0]) < 2:
            return
        last_width[0] = avail
        widths = compute_proportional_widths(avail, specs)
        for col_id, _, min_w, _ in specs:
            tree.column(col_id, width=widths[col_id], minwidth=min_w, stretch=False)

    tree.bind("<Configure>", on_configure)


def token_tag_for(token_type: TokenType) -> str:
    """Retorna la etiqueta visual asociada a un `TokenType` en la tabla de tokens."""
    return _TOKEN_CATEGORY_TAGS.get(token_type, "id")


def extract_visited_states(trace: TokenTrace) -> tuple[list[str], list[tuple[str, str]]]:
    """Extrae la lista ordenada de estados y aristas recorridas desde `TokenTrace`."""
    visited: list[str] = []
    edges: list[tuple[str, str]] = []
    for step in trace.transitions:
        if "-->" not in step:
            continue
        left, right = step.split("-->", maxsplit=1)
        src = left.split("--", maxsplit=1)[0].strip()
        dst = right.strip()
        if src and src not in visited:
            visited.append(src)
        if dst and dst not in visited:
            visited.append(dst)
        if src and dst:
            edges.append((src, dst))
    if not visited and trace.final_state in _STATE_POS:
        visited.append(trace.final_state)
    return (visited, edges)


class LexerPanel(tk.Frame):
    """Muestra tokens coloreados y vista dual interactiva (Grafo AFD / Tabla δ(q, c))."""

    def __init__(
        self,
        master: tk.Misc,
        on_token_selected: Callable[[Token], None] | None = None,
    ) -> None:
        super().__init__(master, bg="#1e1e2e")
        self._on_token_selected = on_token_selected
        self._traces: list[TokenTrace] = []
        self._node_items: dict[str, tuple[int, int, int | None]] = {}
        self._edge_items: dict[tuple[str, str], int] = {}
        self._last_selected_trace: TokenTrace | None = None
        self._afd_view_mode = "graph"

        paned = ttk.PanedWindow(self, orient="vertical")
        paned.pack(fill="both", expand=True, padx=4, pady=4)

        # Mitad superior: tabla de tokens (Lexema, Patrón, Coordenadas)
        table_frame = tk.Frame(paned, bg="#1e1e2e")
        columns = ("lexeme", "pattern", "coords")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=6,
        )
        self.tree.heading("lexeme", text="Lexema")
        self.tree.heading("pattern", text="Patrón")
        self.tree.heading("coords", text="Coordenadas")

        self.tree.column("lexeme", width=130, minwidth=80, stretch=False, anchor="w")
        self.tree.column("pattern", width=230, minwidth=130, stretch=False, anchor="w")
        self.tree.column("coords", width=95, minwidth=82, stretch=False, anchor="center")
        bind_proportional_columns(self.tree, _TOKEN_TREE_SPECS)

        self._configure_token_tags()

        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        paned.add(table_frame, weight=3)

        # Mitad inferior: barra alternadora + contenedor dual + traza
        bottom = tk.Frame(paned, bg="#1e1e2e")

        switch_bar = tk.Frame(bottom, bg="#181825", pady=4, padx=6)
        switch_bar.pack(fill="x", pady=(2, 2))
        tk.Label(
            switch_bar,
            text="AFD (q0..q12):",
            bg="#181825",
            fg="#bac2de",
            font=("Sans", 9, "bold"),
        ).pack(side="left", padx=(0, 8))

        self._graph_btn = tk.Button(
            switch_bar,
            text="Grafo AFD",
            command=lambda: self._switch_afd_view("graph"),
            activebackground="#45475a",
            activeforeground="#ffffff",
            highlightthickness=0,
            bd=0,
            relief="flat",
            padx=10,
            pady=2,
            font=("Sans", 8, "bold"),
            cursor="hand2",
        )
        self._graph_btn.pack(side="left", padx=(0, 4))

        self._table_btn = tk.Button(
            switch_bar,
            text="Tabla δ(q, c)",
            command=lambda: self._switch_afd_view("table"),
            activebackground="#45475a",
            activeforeground="#ffffff",
            highlightthickness=0,
            bd=0,
            relief="flat",
            padx=10,
            pady=2,
            font=("Sans", 8, "bold"),
            cursor="hand2",
        )
        self._table_btn.pack(side="left")

        self._afd_stack = tk.Frame(bottom, bg="#181825")
        self._afd_stack.pack(fill="both", expand=True, padx=2, pady=(0, 4))

        # Vista 1: Canvas espaciado del Grafo AFD
        self.dfa_canvas = tk.Canvas(
            self._afd_stack,
            height=175,
            bg="#181825",
            highlightthickness=1,
            highlightbackground="#313244",
        )
        self.dfa_canvas.bind("<Configure>", lambda _e: self._redraw_afd())

        # Vista 2: Tabla interactiva δ(q, c) (Tabla 4.3)
        self.delta_frame = tk.Frame(self._afd_stack, bg="#181825")
        delta_cols = [col_id for col_id, _, _ in DFA_TRANSITION_COLUMNS]
        self.delta_tree = ttk.Treeview(
            self.delta_frame,
            columns=delta_cols,
            show="headings",
            selectmode="extended",
            height=6,
        )
        delta_total_w = sum(w for _, _, w in DFA_TRANSITION_COLUMNS)
        delta_specs = tuple(
            (col_id, w / delta_total_w, max(38, w - 8), None if col_id == "token" else w + 28)
            for col_id, _, w in DFA_TRANSITION_COLUMNS
        )
        for col_id, title, width in DFA_TRANSITION_COLUMNS:
            self.delta_tree.heading(col_id, text=title)
            col_anchor: Literal["w", "center"] = "w" if col_id == "token" else "center"
            self.delta_tree.column(
                col_id, width=width, minwidth=max(38, width - 8), stretch=False, anchor=col_anchor
            )
        bind_proportional_columns(self.delta_tree, delta_specs)

        self.delta_tree.tag_configure("evenrow", background="#181825", foreground="#cdd6f4")
        self.delta_tree.tag_configure("oddrow", background="#1e1e2e", foreground="#cdd6f4")
        self.delta_tree.tag_configure("visited", background="#144536", foreground="#10B981")
        self.delta_tree.tag_configure("final", background="#166534", foreground="#a6e3a1")

        dyscroll = ttk.Scrollbar(self.delta_frame, orient="vertical", command=self.delta_tree.yview)
        dxscroll = ttk.Scrollbar(
            self.delta_frame, orient="horizontal", command=self.delta_tree.xview
        )
        self.delta_tree.configure(yscrollcommand=dyscroll.set, xscrollcommand=dxscroll.set)
        self.delta_tree.grid(row=0, column=0, sticky="nsew")
        dyscroll.grid(row=0, column=1, sticky="ns")
        dxscroll.grid(row=1, column=0, sticky="ew")
        self.delta_frame.rowconfigure(0, weight=1)
        self.delta_frame.columnconfigure(0, weight=1)
        self._populate_delta_table()

        trace_label = tk.Label(
            bottom,
            text="Traza δ(q, c) del token seleccionado:",
            bg="#1e1e2e",
            fg="#bac2de",
            anchor="w",
            font=("Sans", 9, "bold"),
        )
        trace_label.pack(fill="x", padx=4, pady=(0, 0))

        self.trace_box = tk.Text(
            bottom,
            height=2,
            wrap="word",
            bg="#181825",
            fg="#a6e3a1",
            border=0,
            padx=6,
            pady=4,
            font=("Consolas", 10),
            state="disabled",
        )
        self.trace_box.pack(fill="x", padx=2, pady=(2, 2))
        paned.add(bottom, weight=2)

        self._switch_afd_view("graph")

    def _configure_token_tags(self) -> None:
        self.tree.tag_configure("evenrow", background="#181825")
        self.tree.tag_configure("oddrow", background="#1e1e2e")
        self.tree.tag_configure("kw", foreground="#cba6f7")
        self.tree.tag_configure("type", foreground="#89dceb")
        self.tree.tag_configure("evt", foreground="#f9e2af")
        self.tree.tag_configure("act", foreground="#a6e3a1")
        self.tree.tag_configure("id", foreground="#cdd6f4")
        self.tree.tag_configure("num", foreground="#fab387")
        self.tree.tag_configure("bool", foreground="#f38ba8")
        self.tree.tag_configure("op", foreground="#89b4fa")
        self.tree.tag_configure("delim", foreground="#94e2d5")
        self.tree.tag_configure("eof", foreground="#6c7086")

    def _populate_delta_table(self) -> None:
        for idx, row in enumerate(DFA_TRANSITION_ROWS):
            state_key = row[0].rstrip("*")
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            self.delta_tree.insert("", "end", iid=state_key, values=row, tags=(stripe,))

    def _switch_afd_view(self, mode: str) -> None:
        self._afd_view_mode = mode
        if mode == "graph":
            self.delta_frame.pack_forget()
            self.dfa_canvas.pack(fill="both", expand=True)
            self._graph_btn.configure(bg="#89b4fa", fg="#11111b")
            self._table_btn.configure(bg="#313244", fg="#cdd6f4")
            self._redraw_afd()
        else:
            self.dfa_canvas.pack_forget()
            self.delta_frame.pack(fill="both", expand=True)
            self._table_btn.configure(bg="#89b4fa", fg="#11111b")
            self._graph_btn.configure(bg="#313244", fg="#cdd6f4")
        self._highlight_delta_table(self._last_selected_trace)

    def _redraw_afd(self) -> None:
        """Dibuja los 13 estados (q0..q12) con todas las transiciones reales desde q0."""
        self.dfa_canvas.delete("all")
        self._node_items.clear()
        self._edge_items.clear()

        width = max(self.dfa_canvas.winfo_width(), 680)
        height = max(self.dfa_canvas.winfo_height(), 280)
        sx = width / 680.0
        sy = height / 284.0
        scale = min(sx, sy)

        def px(name: str) -> tuple[float, float]:
            x, y = _STATE_POS[name]
            return (x * sx, y * sy)

        # Flecha de entrada hacia q0
        x0, y0 = px("q0")
        r = max(11.0, min(17.5, 14.0 * scale))
        self.dfa_canvas.create_line(
            max(6.0, x0 - r - 24.0),
            y0,
            x0 - r - 2.0,
            y0,
            fill="#89b4fa",
            width=2.0,
            arrow="last",
        )

        # Aristas entre columnas (recortadas al borde del círculo para mostrar la punta de flecha)
        edge_font_px = -max(8, min(11, int(9.0 * scale)))
        for src, dst, label in _AFD_EDGES:
            x1, y1 = px(src)
            x2, y2 = px(dst)
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy) or 1.0
            ux, uy = dx / dist, dy / dist
            sx1, sy1 = x1 + ux * r, y1 + uy * r
            ex2, ey2 = x2 - ux * (r + 1.0), y2 - uy * (r + 1.0)
            edge_id = self.dfa_canvas.create_line(
                sx1, sy1, ex2, ey2, fill="#45475a", width=1.6, arrow="last"
            )
            self._edge_items[(src, dst)] = edge_id
            t = 0.56 if src == "q0" else 0.50
            mx = x1 + dx * t
            my = y1 + dy * t - 7.0 * sy
            self.dfa_canvas.create_text(
                mx, my, text=label, fill="#9399b2", font=("Consolas", edge_font_px)
            )

        # Nodos (q0..q12) con doble círculo en estados de aceptación
        node_font_px = -max(9, min(13, int(11 * scale)))
        sub_font_px = -max(8, min(11, int(9.5 * scale)))
        for state in DFAState:
            name = state.value
            cx, cy = px(name)
            outer_id = self.dfa_canvas.create_oval(
                cx - r,
                cy - r,
                cx + r,
                cy + r,
                fill="#313244",
                outline="#6c7086",
                width=1.6,
            )
            inner_id: int | None = None
            if name in _ACCEPTING_NAMES:
                ir = r - 3.8
                inner_id = self.dfa_canvas.create_oval(
                    cx - ir,
                    cy - ir,
                    cx + ir,
                    cy + ir,
                    fill="",
                    outline="#6c7086",
                    width=1.1,
                )
            text_id = self.dfa_canvas.create_text(
                cx, cy, text=name, fill="#cdd6f4", font=("Consolas", node_font_px, "bold")
            )
            sub = _STATE_LABELS.get(name)
            if sub:
                self.dfa_canvas.create_text(
                    cx + r + 8.0 * sx,
                    cy,
                    text=sub,
                    fill="#9399b2",
                    anchor="w",
                    font=("Consolas", sub_font_px),
                )
            self._node_items[name] = (outer_id, text_id, inner_id)

        if self._last_selected_trace is not None:
            self._highlight_afd_trace(self._last_selected_trace)

    def _highlight_afd_trace(self, trace: TokenTrace | None) -> None:
        """Resalta en verde esmeralda (#10B981) los nodos y aristas del token."""
        for outer_id, text_id, inner_id in self._node_items.values():
            self.dfa_canvas.itemconfigure(outer_id, fill="#313244", outline="#6c7086", width=1.6)
            self.dfa_canvas.itemconfigure(text_id, fill="#cdd6f4")
            if inner_id is not None:
                self.dfa_canvas.itemconfigure(inner_id, outline="#6c7086")
        for edge_id in self._edge_items.values():
            self.dfa_canvas.itemconfigure(edge_id, fill="#45475a", width=1.6)

        if trace is None:
            return

        visited, edges = extract_visited_states(trace)
        for src, dst in edges:
            found_edge = self._edge_items.get((src, dst))
            if found_edge is not None:
                self.dfa_canvas.itemconfigure(found_edge, fill="#10B981", width=2.8)

        for state_name in visited:
            node = self._node_items.get(state_name)
            if node is None:
                continue
            outer_id, text_id, inner_id = node
            is_final = state_name == trace.final_state
            fill = "#10B981" if is_final else "#1e463a"
            fg = "#11111b" if is_final else "#a6e3a1"
            self.dfa_canvas.itemconfigure(outer_id, fill=fill, outline="#10B981", width=2.3)
            self.dfa_canvas.itemconfigure(text_id, fill=fg)
            if inner_id is not None:
                self.dfa_canvas.itemconfigure(
                    inner_id, outline="#11111b" if is_final else "#10B981"
                )

    def _highlight_delta_table(self, trace: TokenTrace | None) -> None:
        """Resalta y selecciona en la Tabla δ(q, c) las filas de los estados visitados."""
        for idx, row in enumerate(DFA_TRANSITION_ROWS):
            state_key = row[0].rstrip("*")
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            self.delta_tree.item(state_key, tags=(stripe,))
        self.delta_tree.selection_remove(*self.delta_tree.selection())

        if trace is None:
            return

        visited, _ = extract_visited_states(trace)
        valid_iids: list[str] = []
        for state_name in visited:
            if not self.delta_tree.exists(state_name):
                continue
            tag = "final" if state_name == trace.final_state else "visited"
            self.delta_tree.item(state_name, tags=(tag,))
            valid_iids.append(state_name)
        if valid_iids:
            self.delta_tree.selection_set(valid_iids)
            self.delta_tree.see(valid_iids[-1])

    def set_traces(self, traces: list[TokenTrace]) -> None:
        """Actualiza la tabla de tokens con colores por categoría y filas alternadas."""
        self.clear()
        self._traces = traces
        for idx, item in enumerate(traces):
            tok = item.token
            cat_tag = token_tag_for(tok.type)
            stripe_tag = "evenrow" if idx % 2 == 0 else "oddrow"
            self.tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    repr(tok.lexeme),
                    token_pattern_for(tok.type),
                    f"L{tok.line}:C{tok.column}",
                ),
                tags=(cat_tag, stripe_tag),
            )

    def clear(self) -> None:
        """Limpia la tabla de tokens, el grafo/tabla AFD y el visor de traza."""
        self._traces = []
        self._last_selected_trace = None
        for row in self.tree.get_children():
            self.tree.delete(row)
        self._highlight_afd_trace(None)
        self._highlight_delta_table(None)
        self._set_trace_text("Selecciona un token de la tabla para ver su recorrido en el AFD.")

    def _set_trace_text(self, text: str) -> None:
        self.trace_box.configure(state="normal")
        self.trace_box.delete("1.0", "end")
        self.trace_box.insert("1.0", text)
        self.trace_box.configure(state="disabled")

    def _handle_select(self, _event: object = None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        idx = int(selection[0])
        if idx < 0 or idx >= len(self._traces):
            return
        trace = self._traces[idx]
        self._last_selected_trace = trace
        self._highlight_afd_trace(trace)
        self._highlight_delta_table(trace)
        steps = "  ->  ".join(trace.transitions) if trace.transitions else trace.final_state
        header = (
            f"Token {trace.token.type.name} ({trace.token.lexeme!r}) "
            f"[Estado final: {trace.final_state}]\n"
        )
        self._set_trace_text(header + steps)
        if self._on_token_selected is not None:
            self._on_token_selected(trace.token)
