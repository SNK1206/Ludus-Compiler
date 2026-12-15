"""Editor de código `.lud` con numeración de líneas, resaltado léxico y marcas de error."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import Any

from ludus.core.tokens import Token, TokenType
from ludus.lexer.scanner import tokenize_with_recovery

_NAV_KEYS: frozenset[str] = frozenset(
    {
        "Up",
        "Down",
        "Left",
        "Right",
        "Home",
        "End",
        "Prior",
        "Next",
        "Shift_L",
        "Shift_R",
        "Control_L",
        "Control_R",
        "Alt_L",
        "Alt_R",
        "Caps_Lock",
    }
)

_TOKEN_TAG_MAP: dict[TokenType, str] = {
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
    TokenType.LIT_INT: "num",
    TokenType.LIT_REAL: "num",
    TokenType.LIT_BOOL: "bool",
    TokenType.OP_REL: "op",
    TokenType.OP_ASIG: "op",
    TokenType.OP_ARIT: "op",
}


class CodeEditor(tk.Frame):
    """Editor de texto con barra de números de línea y resaltado impulsado por el Lexer."""

    def __init__(
        self,
        master: tk.Misc,
        on_cursor_moved: Callable[[int, int], None] | None = None,
    ) -> None:
        super().__init__(master, bg="#181825")
        self._on_cursor_moved = on_cursor_moved

        self._line_numbers = tk.Text(
            self,
            width=4,
            padx=6,
            pady=6,
            takefocus=0,
            border=0,
            background="#181825",
            foreground="#6c7086",
            state="disabled",
            font=("Consolas", 11),
            cursor="arrow",
        )
        self._line_numbers.pack(side="left", fill="y")

        self._scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._on_scrollbar)
        self._scrollbar.pack(side="right", fill="y")

        self.text = tk.Text(
            self,
            wrap="none",
            undo=True,
            padx=8,
            pady=6,
            border=0,
            background="#1e1e2e",
            foreground="#cdd6f4",
            insertbackground="#f5e0dc",
            selectbackground="#45475a",
            font=("Consolas", 11),
            yscrollcommand=self._on_text_scroll,
        )
        self.text.pack(side="left", fill="both", expand=True)

        self._highlight_after_id: str | None = None
        self._configure_tags()
        self.text.bind("<KeyRelease>", self._on_content_changed)
        self.text.bind("<ButtonRelease-1>", self._update_cursor_state)
        self.text.bind("<MouseWheel>", self._sync_line_numbers)
        self.text.bind("<Button-4>", self._sync_line_numbers)
        self.text.bind("<Button-5>", self._sync_line_numbers)
        self._update_line_numbers()
        self._update_cursor_state()

    def _configure_tags(self) -> None:
        self.text.tag_configure("current_line", background="#2a2b3d")
        self.text.tag_configure("kw", foreground="#cba6f7", font=("Consolas", 11, "bold"))
        self.text.tag_configure("type", foreground="#89dceb")
        self.text.tag_configure("evt", foreground="#f9e2af")
        self.text.tag_configure("act", foreground="#a6e3a1")
        self.text.tag_configure("num", foreground="#fab387")
        self.text.tag_configure("bool", foreground="#f38ba8")
        self.text.tag_configure("op", foreground="#89b4fa")
        self.text.tag_configure("comment", foreground="#6c7086", font=("Consolas", 11, "italic"))
        self.text.tag_configure("error_line", background="#4a202a", underline=True)
        self.text.tag_configure("selected_token", background="#3b4261", foreground="#ffffff")
        self.text.tag_lower("current_line")

    def _on_scrollbar(self, *args: Any) -> None:
        self.text.yview(*args)
        self._line_numbers.yview(*args)

    def _on_text_scroll(self, first: float | str, last: float | str) -> None:
        self._scrollbar.set(first, last)
        self._line_numbers.yview_moveto(float(first))

    def _sync_line_numbers(self, _event: object = None) -> None:
        self._line_numbers.yview_moveto(self.text.yview()[0])

    def get_cursor_position(self) -> tuple[int, int]:
        """Retorna la posición actual `(línea, columna)` del cursor (base 1)."""
        raw_line, raw_col = self.text.index("insert").split(".")
        return (int(raw_line), int(raw_col) + 1)

    def _update_cursor_state(self, _event: object = None) -> None:
        self.text.tag_remove("current_line", "1.0", "end")
        line, col = self.get_cursor_position()
        self.text.tag_add("current_line", f"{line}.0", f"{line}.end+1c")
        if self._on_cursor_moved is not None:
            self._on_cursor_moved(line, col)

    def _on_content_changed(self, event: Any = None) -> None:
        self._update_cursor_state()
        keysym = getattr(event, "keysym", "")
        if keysym in _NAV_KEYS:
            self._sync_line_numbers()
            return
        if self._highlight_after_id is not None:
            self.after_cancel(self._highlight_after_id)
        self._highlight_after_id = self.after(80, self._apply_live_updates)

    def _apply_live_updates(self) -> None:
        self._highlight_after_id = None
        self._update_line_numbers()
        self.highlight_syntax()

    def _update_line_numbers(self) -> None:
        line_count = int(self.text.index("end-1c").split(".")[0])
        numbers = "\n".join(f"{i:>2}" for i in range(1, line_count + 1))
        self._line_numbers.configure(state="normal")
        self._line_numbers.delete("1.0", "end")
        self._line_numbers.insert("1.0", numbers)
        self._line_numbers.configure(state="disabled")
        self._sync_line_numbers()

    def get_source(self) -> str:
        """Retorna el código fuente actual del editor."""
        return self.text.get("1.0", "end-1c")

    def set_source(self, source: str) -> None:
        """Reemplaza el contenido del editor y actualiza numeración y resaltado."""
        self.text.delete("1.0", "end")
        self.text.insert("1.0", source)
        self.clear_diagnostics()
        self._update_line_numbers()
        self.highlight_syntax()
        self._update_cursor_state()

    def clear_diagnostics(self) -> None:
        """Limpia marcas de error y selección de token."""
        self.text.tag_remove("error_line", "1.0", "end")
        self.text.tag_remove("selected_token", "1.0", "end")

    def highlight_error_line(self, line: int) -> None:
        """Subraya en rojo la línea exacta donde ocurrió un error."""
        self.highlight_error_lines([line])

    def highlight_error_lines(self, lines: list[int]) -> None:
        """Subraya en rojo todas las líneas afectadas por diagnósticos."""
        self.text.tag_remove("error_line", "1.0", "end")
        valid_lines = sorted({ln for ln in lines if ln > 0})
        for ln in valid_lines:
            self.text.tag_add("error_line", f"{ln}.0", f"{ln}.end")
        if valid_lines:
            self.text.see(f"{valid_lines[0]}.0")

    def highlight_token(self, token: Token) -> None:
        """Resalta el lexema correspondiente al token seleccionado en el inspector."""
        self.text.tag_remove("selected_token", "1.0", "end")
        if token.type == TokenType.EOF or token.line <= 0:
            return
        col_start = max(0, token.column - 1)
        col_end = col_start + max(1, len(token.lexeme))
        start = f"{token.line}.{col_start}"
        end = f"{token.line}.{col_end}"
        self.text.tag_add("selected_token", start, end)
        self.text.see(start)

    def _highlight_comments(self, source: str) -> None:
        """Resalta comentarios // y /* ... */ sin expresiones regulares."""
        line = 1
        col = 0
        i = 0
        n = len(source)
        while i < n:
            ch = source[i]
            if ch == "/" and i + 1 < n and source[i + 1] == "/":
                start_col = col
                while i < n and source[i] != "\n":
                    i += 1
                    col += 1
                self.text.tag_add("comment", f"{line}.{start_col}", f"{line}.{col}")
                continue
            if ch == "/" and i + 1 < n and source[i + 1] == "*":
                start_idx = f"{line}.{col}"
                i += 2
                col += 2
                while i < n:
                    if source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                        i += 2
                        col += 2
                        break
                    if source[i] == "\n":
                        line += 1
                        col = 0
                    else:
                        col += 1
                    i += 1
                self.text.tag_add("comment", start_idx, f"{line}.{col}")
                continue
            if ch == "\n":
                line += 1
                col = 0
            else:
                col += 1
            i += 1

    def highlight_syntax(self) -> None:
        """Aplica resaltado de sintaxis usando los tokens producidos por el Lexer."""
        for tag in ("kw", "type", "evt", "act", "num", "bool", "op", "comment"):
            self.text.tag_remove(tag, "1.0", "end")

        source = self.get_source()
        self._highlight_comments(source)
        tokens, _ = tokenize_with_recovery(source)

        for tok in tokens:
            token_tag = _TOKEN_TAG_MAP.get(tok.type)
            if token_tag is None:
                continue
            col_start = max(0, tok.column - 1)
            col_end = col_start + len(tok.lexeme)
            self.text.tag_add(token_tag, f"{tok.line}.{col_start}", f"{tok.line}.{col_end}")
