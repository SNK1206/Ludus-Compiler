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

from ludus.core.errors import LexicalError  # noqa: E402
from ludus.ide.ast_panel import ASTPanel  # noqa: E402
from ludus.ide.console_panel import ConsolePanel  # noqa: E402
from ludus.ide.editor import CodeEditor  # noqa: E402
from ludus.ide.lexer_panel import LexerPanel  # noqa: E402
from ludus.ide.reference_dialogs import (  # noqa: E402
    show_doc_viewer,
    show_error_catalog,
    show_symbol_reference,
)
from ludus.ide.symbol_panel import SymbolPanel  # noqa: E402
from ludus.lexer.scanner import tokenize_with_trace  # noqa: E402
from ludus.parser.parser import parse_with_recovery  # noqa: E402


def _find_examples_dir() -> Path:
    """Localiza la carpeta `examples/` relativa al proyecto o al directorio actual."""
    pkg_root = Path(__file__).resolve().parents[3]
    candidate = pkg_root / "examples"
    if candidate.is_dir():
        return candidate
    return Path.cwd() / "examples"


def _configure_dark_ttk_style(root: tk.Misc) -> None:
    """Configura un tema oscuro limpio para los widgets ttk (Treeview, Notebook, PanedWindow)."""
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure("TFrame", background="#1e1e2e")
    style.configure("TNotebook", background="#181825", borderwidth=0)
    style.configure(
        "TNotebook.Tab",
        background="#313244",
        foreground="#cdd6f4",
        padding=(12, 5),
        font=("Sans", 9, "bold"),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", "#45475a")],
        foreground=[("selected", "#ffffff")],
    )
    style.configure(
        "Treeview",
        background="#181825",
        foreground="#cdd6f4",
        fieldbackground="#181825",
        rowheight=24,
        font=("Consolas", 10),
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background="#313244",
        foreground="#cba6f7",
        font=("Sans", 9, "bold"),
        borderwidth=0,
    )
    style.map("Treeview", background=[("selected", "#45475a")])
    style.configure("TPanedwindow", background="#11111b")


def _create_root_window() -> tk.Tk:
    """Usa CustomTkinter si está instalado; de lo contrario, usa Tkinter nativo."""
    try:
        import customtkinter as ctk  # type: ignore[import-not-found]

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        win: Any = ctk.CTk()
        return win  # type: ignore[no-any-return]
    except ImportError:
        win_tk = tk.Tk()
        win_tk.configure(bg="#181825")
        return win_tk


class LudusIDE:
    """Controlador principal de la aplicación de escritorio Ludus-DSL."""

    def __init__(self, initial_file: Path | None = None) -> None:
        self.root = _create_root_window()
        self.root.title(
            "Ludus-DSL IDE — Inspector Léxico (AFD), Sintáctico (AST) y Tabla de Símbolos"
        )
        self.root.geometry("1260x760")
        self.root.minsize(920, 560)
        _configure_dark_ttk_style(self.root)

        self.current_file: Path | None = None
        self.examples_dir = _find_examples_dir()

        self._build_toolbar()
        self._build_main_workspace()
        self._build_console()

        self.root.bind("<F5>", lambda _e: self.analyze_code())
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

        tk.Button(toolbar, text="Limpiar", command=self.clear_results, **btn_style).pack(
            side="left"
        )

        self._status_label = tk.Label(
            toolbar, text="Sin archivo", bg="#181825", fg="#6c7086", font=("Sans", 9)
        )
        self._status_label.pack(side="right", padx=6)

        ref_btn = dict(btn_style, bg="#26283a", fg="#bac2de")
        tk.Button(
            toolbar,
            text="Gramática BNF",
            command=self._open_grammar_doc,
            **ref_btn,
        ).pack(side="right", padx=(0, 4))
        tk.Button(
            toolbar,
            text="Tokens/AFD",
            command=lambda: show_symbol_reference(self.root),
            **ref_btn,
        ).pack(side="right", padx=(0, 4))
        tk.Button(
            toolbar,
            text="Errores",
            command=lambda: show_error_catalog(self.root),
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
        self.editor = CodeEditor(editor_container)
        self.editor.pack(fill="both", expand=True)
        paned.add(editor_container, weight=3)

        # Derecha: Pestañas Tokens & AFD / AST / Tabla de Símbolos
        self.notebook = ttk.Notebook(paned)
        self.lexer_panel = LexerPanel(self.notebook, on_token_selected=self.editor.highlight_token)
        self.ast_panel = ASTPanel(self.notebook)
        self.symbol_panel = SymbolPanel(self.notebook)
        self.notebook.add(self.lexer_panel, text="Tokens & AFD")
        self.notebook.add(self.ast_panel, text="AST")
        self.notebook.add(self.symbol_panel, text="Tabla de Símbolos")
        paned.add(self.notebook, weight=2)

    def _build_console(self) -> None:
        self.console = ConsolePanel(self.root)
        self.console.pack(side="bottom", fill="x", padx=6, pady=(0, 6))

    def _open_grammar_doc(self) -> None:
        docs_dir = self.examples_dir.parent / "docs"
        show_doc_viewer(
            self.root,
            docs_dir / "gramatica_bnf.md",
            "Gramática Formal LL(1) — Ludus-DSL",
        )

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
        """Limpia los paneles de tokens, AST, tabla de símbolos, consola y marcas."""
        self.editor.clear_diagnostics()
        self.lexer_panel.clear()
        self.ast_panel.clear()
        self.symbol_panel.clear()
        self.console.clear()

    def analyze_code(self) -> None:
        """Ejecuta análisis léxico (AFD), sintáctico (Modo Pánico) y llena Tabla de Símbolos."""
        self.clear_results()
        source = self.editor.get_source()
        self.editor.highlight_syntax()

        try:
            traces = tokenize_with_trace(source)
        except LexicalError as exc:
            self.editor.highlight_error_line(exc.line)
            self.console.log_error(str(exc))
            return

        self.lexer_panel.set_traces(traces)
        tokens = [t.token for t in traces]
        token_count = max(0, len(tokens) - 1)  # sin contar EOF

        program, syntax_errors = parse_with_recovery(tokens)
        if syntax_errors or program is None:
            self.editor.highlight_error_lines([err.line for err in syntax_errors])
            self.console.log_success(f"Análisis Léxico: {token_count} tokens reconocidos.")
            for err in syntax_errors:
                self.console.log_error(str(err))
            return

        self.ast_panel.set_ast(program)
        self.symbol_panel.set_program(program)
        total_rules = sum(len(a.rules) for a in program.actors)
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
