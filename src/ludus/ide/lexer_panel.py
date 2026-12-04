"""Panel inspector léxico: tabla de tokens y visor de traza paso a paso del AFD."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from ludus.core.tokens import Token
from ludus.lexer.scanner import TokenTrace


class LexerPanel(tk.Frame):
    """Muestra la tabla de tokens y la secuencia de transiciones δ(q, c) del AFD."""

    def __init__(
        self,
        master: tk.Misc,
        on_token_selected: Callable[[Token], None] | None = None,
    ) -> None:
        super().__init__(master, bg="#1e1e2e")
        self._on_token_selected = on_token_selected
        self._traces: list[TokenTrace] = []

        table_frame = tk.Frame(self, bg="#1e1e2e")
        table_frame.pack(fill="both", expand=True, padx=4, pady=4)

        columns = ("pos", "type", "lexeme", "state")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("pos", text="Línea:Col")
        self.tree.heading("type", text="TokenType")
        self.tree.heading("lexeme", text="Lexema")
        self.tree.heading("state", text="Estado Final")

        self.tree.column("pos", width=75, anchor="center")
        self.tree.column("type", width=130, anchor="w")
        self.tree.column("lexeme", width=140, anchor="w")
        self.tree.column("state", width=85, anchor="center")

        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._handle_select)

        trace_label = tk.Label(
            self,
            text="Traza AFD del token seleccionado (q0..q12):",
            bg="#1e1e2e",
            fg="#bac2de",
            anchor="w",
            font=("Sans", 9, "bold"),
        )
        trace_label.pack(fill="x", padx=6, pady=(4, 0))

        self.trace_box = tk.Text(
            self,
            height=4,
            wrap="word",
            bg="#181825",
            fg="#a6e3a1",
            border=0,
            padx=6,
            pady=4,
            font=("Consolas", 10),
            state="disabled",
        )
        self.trace_box.pack(fill="x", padx=6, pady=(2, 6))

    def set_traces(self, traces: list[TokenTrace]) -> None:
        """Actualiza la tabla de tokens con el resultado de `tokenize_with_trace()`."""
        self.clear()
        self._traces = traces
        for idx, item in enumerate(traces):
            tok = item.token
            self.tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    f"{tok.line}:{tok.column}",
                    tok.type.name,
                    repr(tok.lexeme),
                    item.final_state,
                ),
            )

    def clear(self) -> None:
        """Limpia la tabla de tokens y el visor de traza."""
        self._traces = []
        for row in self.tree.get_children():
            self.tree.delete(row)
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
        steps = "  ->  ".join(trace.transitions) if trace.transitions else trace.final_state
        header = (
            f"Token {trace.token.type.name} ({trace.token.lexeme!r}) "
            f"[Estado final: {trace.final_state}]\n"
        )
        self._set_trace_text(header + steps)
        if self._on_token_selected is not None:
            self._on_token_selected(trace.token)
