"""Ventana principal del IDE de escritorio nativo para Ludus-DSL."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any

# Permite ejecutar `python src/ludus/ide/app.py` directamente sin configurar PYTHONPATH
_SRC_DIR = Path(__file__).resolve().parents[2]
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from ludus.core.errors import filter_cascade_syntax_errors  # noqa: E402
from ludus.ide.ast_panel import ASTPanel  # noqa: E402
from ludus.ide.console_panel import ConsolePanel  # noqa: E402
from ludus.ide.editor import CodeEditor  # noqa: E402
from ludus.ide.lexer_panel import LexerPanel  # noqa: E402
from ludus.ide.reference_dialogs import show_reference_center  # noqa: E402
from ludus.lexer.scanner import tokenize_with_trace_and_recovery  # noqa: E402
from ludus.parser.parser import parse_with_recovery  # noqa: E402


def _find_examples_dir() -> Path:
    """Localiza la carpeta `examples/` relativa al proyecto o al directorio actual."""
    pkg_root = Path(__file__).resolve().parents[3]
    candidate = pkg_root / "examples"
    if candidate.is_dir():
        return candidate
    return Path.cwd() / "examples"


def _configure_dark_ttk_style(root: tk.Misc) -> None:
    """Configura tema oscuro completo sin estados blancos al pasar el cursor (hover/active)."""
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    dpi = max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
    row_h = max(28, round(28 * dpi))

    style.configure("TFrame", background="#1e1e2e")
    style.configure(
        "TNotebook",
        background="#181825",
        borderwidth=0,
        bordercolor="#181825",
        lightcolor="#181825",
        darkcolor="#181825",
    )
    style.configure(
        "TNotebook.Tab",
        background="#313244",
        foreground="#cdd6f4",
        bordercolor="#181825",
        lightcolor="#313244",
        darkcolor="#181825",
        padding=(12, 5),
        font=("Sans", 9, "bold"),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", "#45475a"), ("active", "#3b3d52")],
        foreground=[("selected", "#ffffff"), ("active", "#ffffff")],
    )
    style.configure(
        "Treeview",
        background="#181825",
        foreground="#cdd6f4",
        fieldbackground="#181825",
        bordercolor="#313244",
        lightcolor="#181825",
        darkcolor="#181825",
        rowheight=row_h,
        font=("Consolas", 10),
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#313244",
        foreground="#cba6f7",
        bordercolor="#181825",
        lightcolor="#313244",
        darkcolor="#181825",
        font=("Sans", 9, "bold"),
        relief="flat",
        borderwidth=0,
    )
    style.map(
        "Treeview.Heading",
        background=[("active", "#45475a"), ("pressed", "#585b70")],
        foreground=[("active", "#ffffff"), ("pressed", "#ffffff")],
    )
    style.map(
        "Treeview",
        background=[("selected", "#45475a")],
        foreground=[("selected", "#ffffff")],
    )
    style.configure("TPanedwindow", background="#11111b")
    style.configure("Sash", sashthickness=5, gripcount=0, background="#313244")
    style.configure(
        "TScrollbar",
        troughcolor="#11111b",
        background="#45475a",
        bordercolor="#181825",
        lightcolor="#45475a",
        darkcolor="#313244",
        arrowcolor="#cdd6f4",
        relief="flat",
        borderwidth=0,
    )
    style.map(
        "TScrollbar",
        background=[("active", "#585b70"), ("pressed", "#6c7086")],
        arrowcolor=[("active", "#ffffff")],
    )
    style.configure(
        "TCombobox",
        fieldbackground="#26283a",
        background="#313244",
        foreground="#cdd6f4",
        bordercolor="#313244",
        lightcolor="#26283a",
        darkcolor="#26283a",
        arrowcolor="#89b4fa",
    )
    style.map(
        "TCombobox",
        fieldbackground=[
            ("readonly", "focus", "#26283a"),
            ("readonly", "active", "#313244"),
            ("readonly", "#26283a"),
            ("active", "#313244"),
        ],
        foreground=[
            ("readonly", "active", "#ffffff"),
            ("readonly", "#cdd6f4"),
            ("active", "#ffffff"),
        ],
        background=[("active", "#45475a"), ("pressed", "#585b70")],
        selectbackground=[("readonly", "#313244")],
        selectforeground=[("readonly", "#cdd6f4")],
    )
    root.option_add("*TCombobox*Listbox.background", "#26283a")
    root.option_add("*TCombobox*Listbox.foreground", "#cdd6f4")
    root.option_add("*TCombobox*Listbox.selectBackground", "#45475a")
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")


def _create_root_window() -> tk.Tk:
    """Crea la ventana raíz de Tkinter con fondo oscuro."""
    win_tk = tk.Tk()
    win_tk.configure(bg="#181825")
    return win_tk


class LudusIDE:
    """Controlador principal de la aplicación de escritorio Ludus-DSL."""

    def __init__(self, initial_file: Path | None = None) -> None:
        self.root = _create_root_window()
        self.root.title("Ludus-DSL IDE — Inspector Léxico (AFD) y Sintáctico (AST)")
        self.root.geometry("1260x760")
        self.root.minsize(920, 560)
        _configure_dark_ttk_style(self.root)

        self.current_file: Path | None = None
        self.examples_dir = _find_examples_dir()

        self._build_toolbar()
        self._build_status_bar()
        self._build_console()
        self._build_main_workspace()

        self.root.bind("<F5>", lambda _e: self.analyze_code())
        self.root.bind("<F1>", lambda _e: self._open_reference("errors"))
        self.root.bind("<Control-s>", lambda _e: self.save_file())
        self.root.bind("<Control-o>", lambda _e: self.open_file())

        if initial_file is not None and initial_file.exists():
            self.load_file(initial_file)
        else:
            default_example = self.examples_dir / "juego_plataforma.lud"
            if default_example.exists():
                self.load_file(default_example)
            else:
                self.console.log_info("Listo. Escribe código .lud o abre un archivo (F5 analizar).")

    def _build_toolbar(self) -> None:
        toolbar = tk.Frame(self.root, bg="#181825", pady=6, padx=8)
        toolbar.pack(side="top", fill="x")

        btn_style: dict[str, Any] = {
            "bg": "#313244",
            "fg": "#cdd6f4",
            "activebackground": "#45475a",
            "activeforeground": "#ffffff",
            "highlightthickness": 0,
            "bd": 0,
            "relief": "flat",
            "padx": 10,
            "pady": 4,
            "font": ("Sans", 9, "bold"),
            "cursor": "hand2",
        }

        tk.Button(toolbar, text="Abrir .lud", command=self.open_file, **btn_style).pack(
            side="left", padx=(0, 6)
        )
        tk.Button(toolbar, text="Guardar", command=self.save_file, **btn_style).pack(
            side="left", padx=(0, 6)
        )

        tk.Label(toolbar, text="Ejemplo:", bg="#181825", fg="#bac2de", font=("Sans", 9)).pack(
            side="left", padx=(8, 4)
        )

        example_names = self._list_example_names()
        self._example_var = tk.StringVar(
            value=example_names[0] if example_names else "juego_plataforma.lud"
        )
        example_menu = ttk.Combobox(
            toolbar,
            textvariable=self._example_var,
            values=example_names,
            state="readonly",
            width=24,
        )
        example_menu.pack(side="left", padx=(0, 12))
        example_menu.bind("<<ComboboxSelected>>", self._on_example_selected)

        analyze_btn_style = dict(btn_style, bg="#a6e3a1", fg="#11111b", activebackground="#94e2d5")
        tk.Button(
            toolbar,
            text="▶ Analizar (F5)",
            command=self.analyze_code,
            **analyze_btn_style,
        ).pack(side="left", padx=(0, 6))

        clear_btn_style = dict(btn_style, bg="#26283a", fg="#fab387", activebackground="#3c2f36")
        tk.Button(toolbar, text="Limpiar", command=self.clear_results, **clear_btn_style).pack(
            side="left"
        )

        self._status_label = tk.Label(
            toolbar, text="Sin archivo", bg="#181825", fg="#a6adc8", font=("Consolas", 9, "bold")
        )
        self._status_label.pack(side="right", padx=6)

        ref_btn = dict(btn_style, bg="#23263a", fg="#89dceb")
        tk.Button(
            toolbar,
            text="Referencia (F1)",
            command=lambda: self._open_reference("errors"),
            **ref_btn,
        ).pack(side="right", padx=(0, 4))

    def _build_main_workspace(self) -> None:
        paned = ttk.PanedWindow(self.root, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=6, pady=(2, 4))

        # Izquierda: Editor de código
        editor_container = tk.Frame(paned, bg="#181825")
        tk.Label(
            editor_container,
            text="EDITOR DE CÓDIGO (.lud)",
            bg="#181825",
            fg="#bac2de",
            anchor="w",
            font=("Sans", 9, "bold"),
        ).pack(fill="x", padx=6, pady=(4, 2))
        self.editor = CodeEditor(editor_container, on_cursor_moved=self._update_cursor_badge)
        self.editor.pack(fill="both", expand=True)
        paned.add(editor_container, weight=3)

        # Derecha: Pestañas Tokens & AFD / AST
        self.notebook = ttk.Notebook(paned)
        self.lexer_panel = LexerPanel(self.notebook, on_token_selected=self.editor.highlight_token)
        self.ast_panel = ASTPanel(self.notebook)
        self.notebook.add(self.lexer_panel, text="Tokens & AFD")
        self.notebook.add(self.ast_panel, text="AST")
        paned.add(self.notebook, weight=2)

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg="#11111b", pady=3, padx=8)
        bar.pack(side="bottom", fill="x")

        badge_cfg: dict[str, Any] = {
            "bg": "#1e1e2e",
            "fg": "#bac2de",
            "padx": 8,
            "pady": 2,
            "font": ("Consolas", 9, "bold"),
        }
        self._cursor_badge = tk.Label(bar, text="Ln 1, Col 1", **badge_cfg)
        self._cursor_badge.pack(side="left", padx=(0, 6))

        self._tokens_badge = tk.Label(bar, text="Tokens: 0", **badge_cfg)
        self._tokens_badge.pack(side="left", padx=(0, 6))

        self._ast_badge = tk.Label(bar, text="AST: —", **badge_cfg)
        self._ast_badge.pack(side="left", padx=(0, 6))

        self._errors_badge = tk.Label(
            bar,
            text="Errores: 0",
            bg="#1e1e2e",
            fg="#a6e3a1",
            padx=8,
            pady=2,
            font=("Consolas", 9, "bold"),
        )
        self._errors_badge.pack(side="right")

    def _update_cursor_badge(self, line: int, col: int) -> None:
        if hasattr(self, "_cursor_badge"):
            self._cursor_badge.configure(text=f"Ln {line}, Col {col}")

    def _set_analysis_badges(
        self, token_count: int, ast_summary: str, error_count: int
    ) -> None:
        self._tokens_badge.configure(text=f"Tokens: {token_count}")
        self._ast_badge.configure(text=f"AST: {ast_summary}")
        if error_count > 0:
            self._errors_badge.configure(
                text=f"Errores: {error_count}", bg="#4a202a", fg="#f38ba8"
            )
        else:
            self._errors_badge.configure(
                text="Errores: 0", bg="#14332a", fg="#a6e3a1"
            )

    def _build_console(self) -> None:
        self.console = ConsolePanel(self.root)
        self.console.pack(side="bottom", fill="x", padx=6, pady=(0, 2))

    def _open_reference(self, tab: str) -> None:
        docs_dir = self.examples_dir.parent / "docs"
        show_reference_center(
            self.root,
            tab=tab,
            docs_dir=docs_dir,
            on_try_example=self._load_snippet_in_editor,
        )

    def _load_snippet_in_editor(self, snippet: str) -> None:
        self.current_file = None
        self._status_label.configure(text="Muestra de error")
        self.editor.set_source(snippet)
        self.analyze_code()
        self.root.lift()

    def _list_example_names(self) -> list[str]:
        if not self.examples_dir.is_dir():
            return []
        return sorted(p.name for p in self.examples_dir.glob("*.lud"))

    def _on_example_selected(self, _event: object = None) -> None:
        name = self._example_var.get()
        path = self.examples_dir / name
        if path.exists():
            self.load_file(path)

    def load_file(self, path: Path) -> None:
        """Carga un archivo `.lud` en el editor y ejecuta el análisis."""
        self.current_file = path
        self.editor.set_source(path.read_text(encoding="utf-8"))
        self._status_label.configure(text=path.name)
        if path.parent == self.examples_dir:
            self._example_var.set(path.name)
        self.analyze_code()

    def open_file(self) -> None:
        """Abre un diálogo nativo para seleccionar un archivo `.lud`."""
        selected = filedialog.askopenfilename(
            title="Abrir archivo Ludus-DSL",
            initialdir=str(self.examples_dir if self.examples_dir.is_dir() else Path.cwd()),
            filetypes=[("Archivos Ludus-DSL", "*.lud"), ("Todos los archivos", "*.*")],
        )
        if selected:
            self.load_file(Path(selected))

    def save_file(self) -> None:
        """Guarda el contenido actual del editor en disco."""
        target = self.current_file
        if target is None:
            chosen = filedialog.asksaveasfilename(
                title="Guardar archivo Ludus-DSL",
                defaultextension=".lud",
                filetypes=[("Archivos Ludus-DSL", "*.lud"), ("Todos los archivos", "*.*")],
            )
            if not chosen:
                return
            target = Path(chosen)
            self.current_file = target

        try:
            target.write_text(self.editor.get_source(), encoding="utf-8")
            self._status_label.configure(text=target.name)
            self.console.log_info(f"Archivo guardado: {target}")
        except OSError as exc:
            messagebox.showerror("Error al guardar", str(exc))

    def clear_results(self) -> None:
        """Limpia los paneles de tokens, AST, consola, marcas y badges."""
        self.editor.clear_diagnostics()
        self.lexer_panel.clear()
        self.ast_panel.clear()
        self.console.clear()
        self._set_analysis_badges(0, "—", 0)

    def analyze_code(self) -> None:
        """Ejecuta análisis léxico (AFD) y sintáctico (Modo Pánico LL(1))."""
        self.clear_results()
        source = self.editor.get_source()
        self.editor.highlight_syntax()

        traces, lexical_errors = tokenize_with_trace_and_recovery(source)
        self.lexer_panel.set_traces(traces)
        token_count = max(0, len(traces) - 1)  # sin contar EOF

        tokens = [t.token for t in traces]
        program, raw_syntax_errors = parse_with_recovery(tokens)
        syntax_errors = filter_cascade_syntax_errors(lexical_errors, raw_syntax_errors)

        if lexical_errors or syntax_errors or program is None:
            error_lines = [err.line for err in lexical_errors] + [
                err.line for err in syntax_errors
            ]
            self.editor.highlight_error_lines(error_lines)
            total_errors = len(lexical_errors) + len(syntax_errors)
            if lexical_errors and syntax_errors:
                ast_status = "inválido (léx+sint)"
            elif lexical_errors:
                ast_status = "bloqueado"
            else:
                ast_status = "inválido"
            self._set_analysis_badges(token_count, ast_status, total_errors)
            if not lexical_errors:
                self.console.log_success(f"Análisis Léxico: {token_count} tokens reconocidos.")
            for lex_err in lexical_errors:
                self.console.log_error(str(lex_err))
            for syn_err in syntax_errors:
                self.console.log_error(str(syn_err))
            return

        self.ast_panel.set_ast(program)
        total_rules = sum(len(a.rules) for a in program.actors)
        self._set_analysis_badges(
            token_count, f"{len(program.actors)} actor/es, {total_rules} regla/s", 0
        )
        self.console.log_success(
            f"Léxico: {token_count} tokens reconocidos | "
            f"Sintáctico: AST válido ({len(program.actors)} actor/es, {total_rules} regla/s)."
        )

    def run(self) -> None:
        """Inicia el bucle principal de eventos de la ventana."""
        self.root.mainloop()


def launch_ide(initial_file: Path | None = None) -> None:
    """Punto de entrada para abrir el IDE de escritorio Ludus-DSL."""
    ide = LudusIDE(initial_file=initial_file)
    ide.run()


if __name__ == "__main__":
    arg_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    launch_ide(initial_file=arg_path)
