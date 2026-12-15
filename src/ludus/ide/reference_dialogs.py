"""Centro unificado de referencia: Errores, Tokens/AFD (Tablas 3.2/4.3) y Gramática BNF LL(1)."""

from __future__ import annotations

import contextlib
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tkinter import ttk
from typing import Any, Literal

from ludus.core.tokens import TokenType
from ludus.ide.lexer_panel import bind_proportional_columns, token_tag_for

# (código, categoría, descripción, ejemplo_corto)
ERROR_CATALOG: tuple[tuple[str, str, str, str], ...] = (
    ("L001", "Léxico", "Comentario de bloque '/*' sin cerrar antes de EOF.", "/* comentario"),
    ("L002", "Léxico", "Literal numérico con ceros a la izquierda.", "05"),
    ("L003", "Léxico", "Número real mal formado sin dígitos decimales.", "5."),
    (
        "L004",
        "Léxico",
        "Palabra reservada mal escrita (con sugerencia).",
        "propdad vidas : entero = 3;",
    ),
    ("L201", "Léxico", "Carácter '!' aislado; use '!=' para desigualdad.", "si (!x) {}"),
    ("L203", "Léxico", "Carácter inesperado o fuera del alfabeto Σ.", "@"),
    (
        "S001",
        "Sintáctico",
        "Token inesperado o faltante (';', ':', '=', '(', ')').",
        "vidas entero = 3;",
    ),
    ("S002", "Sintáctico", "Programa vacío: debe declarar al menos un actor.", "(archivo vacío)"),
    ("S003", "Sintáctico", "Bloque de 'actor' sin llave de cierre '}'.", "actor A { ..."),
    ("S004", "Sintáctico", "Declaración inválida dentro de 'actor'.", "actor A { mover(1,0); }"),
    ("S005", "Sintáctico", "Parámetro de evento inválido en 'regla'.", "al_presionar(123)"),
    (
        "S006",
        "Sintáctico",
        "Bloque '{ ... }' de regla o condicional sin cierre '}'.",
        "regla al_iniciar {",
    ),
    ("S007", "Sintáctico", "Sentencia inesperada dentro de bloque.", "= 10;"),
    ("S008", "Sintáctico", "Expresión aritmética o relacional inválida.", "(1 + ;)"),
    (
        "S009",
        "Sintáctico",
        "Propiedad declarada después de una regla.",
        "regla ... {} propiedad x : entero = 1;",
    ),
)

ERROR_SOLUTIONS: dict[str, str] = {
    "L001": "Agrega el delimitador de cierre '*/' al finalizar el comentario de bloque.",
    "L002": "Elimina los ceros iniciales (usa '5' en vez de '05', o '0.5' para decimales).",
    "L003": "Agrega al menos un dígito decimal después del punto (ej. '5.0') o quita el punto.",
    "L004": (
        "Corrige la palabra reservada según la sugerencia (ej. 'propiedad', 'actor', 'entero')."
    ),
    "L201": "El operador de desigualdad es '!='; no existe el operador unario '!'.",
    "L203": "Elimina el carácter ajeno al alfabeto Σ (como '@', '#', '$' o comillas '\"').",
    "S001": "Verifica que la sentencia incluya ':', '=', '(' / ')' y ';' en el orden esperado.",
    "S002": "Declara al menos un bloque 'actor Nombre { ... }' al inicio del programa.",
    "S003": "Cierra el bloque del actor con '}' después de sus propiedades y reglas.",
    "S004": "Dentro de 'actor' solo se permiten declaraciones 'propiedad' y 'regla'.",
    "S005": "Entre paréntesis de 'regla' solo se admite un identificador (ID) o vacío.",
    "S006": "Cierra todos los bloques de 'regla', 'si' o 'sino' con '}'.",
    "S007": "Usa una sentencia válida: condicional 'si', asignación 'id = expr;' o acción.",
    "S008": "Completa operandos, operadores y paréntesis balanceados en la expresión.",
    "S009": "Mueve todas las declaraciones 'propiedad' antes de la primera 'regla' del actor.",
}

ERROR_SNIPPETS: dict[str, str] = {
    "L001": "actor Demo {\n    /* comentario sin cerrar\n}\n",
    "L002": "actor Demo {\n    propiedad vidas : entero = 05;\n}\n",
    "L003": "actor Demo {\n    propiedad gravedad : real = 5.;\n}\n",
    "L004": "actor Demo {\n    propdad vidas : entreo = 3;\n}\n",
    "L201": (
        "actor Demo {\n"
        "    propiedad x : entero = 1;\n"
        "    regla al_iniciar {\n"
        "        si (!x) {\n"
        "            mover(1, 0);\n"
        "        }\n"
        "    }\n"
        "}\n"
    ),
    "L203": "actor Demo {\n    propiedad malo : entero = @;\n}\n",
    "S001": "actor Demo {\n    propiedad vidas entero = 3;\n}\n",
    "S002": "// Programa sin actores declarados\n",
    "S003": "actor Demo {\n    propiedad vidas : entero = 3;\n",
    "S004": "actor Demo {\n    mover(1, 0);\n}\n",
    "S005": "actor Demo {\n    regla al_presionar(123) {\n        mover(1, 0);\n    }\n}\n",
    "S006": (
        "actor Demo {\n"
        "    regla al_iniciar {\n"
        "        mover(1, 0);\n"
        "    regla al_colisionar(Gema) {\n"
        "        destruir(Gema);\n"
        "    }\n"
        "}\n"
    ),
    "S007": "actor Demo {\n    regla al_iniciar {\n        = 10;\n    }\n}\n",
    "S008": "actor Demo {\n    propiedad x : entero = (1 + );\n}\n",
    "S009": (
        "actor Demo {\n"
        "    regla al_iniciar {\n"
        "        mover(1, 0);\n"
        "    }\n"
        "    propiedad x : entero = 1;\n"
        "}\n"
    ),
}

# (símbolo/estado, clasificación, categoría, descripción)
SYMBOL_CATALOG: tuple[tuple[str, str, str, str], ...] = (
    # Palabras reservadas (5)
    ("actor", "KW_ACTOR", "Palabras Reservadas", "Declara un actor del juego."),
    ("propiedad", "KW_PROPIEDAD", "Palabras Reservadas", "Declara una propiedad tipada."),
    ("regla", "KW_REGLA", "Palabras Reservadas", "Declara una regla reactiva a un evento."),
    ("si", "KW_SI", "Palabras Reservadas", "Condicional booleano."),
    ("sino", "KW_SINO", "Palabras Reservadas", "Rama alternativa de 'si'."),
    # Tipos de dato (3)
    ("entero", "TYPE_ENTERO", "Tipos de Dato", "Tipo numérico entero."),
    ("real", "TYPE_REAL", "Tipos de Dato", "Tipo numérico de punto flotante."),
    ("booleano", "TYPE_BOOL", "Tipos de Dato", "Tipo lógico (verdadero / falso)."),
    # Eventos y Acciones (2)
    (
        "al_iniciar / al_presionar / al_colisionar",
        "EVT_SYS",
        "Eventos y Acciones",
        "Eventos del sistema.",
    ),
    (
        "aplicar_impulso / destruir / mover / crear",
        "ACT_SYS",
        "Eventos y Acciones",
        "Acciones del sistema.",
    ),
    # Identificadores y Literales (4)
    (
        "[a-zA-Z_][a-zA-Z0-9_]*",
        "ID",
        "Identificadores y Literales",
        "Identificadores (actores, propiedades, TECLA_*).",
    ),
    (
        "0 | [1-9][0-9]*",
        "LIT_INT",
        "Identificadores y Literales",
        "Literal entero sin ceros a la izquierda.",
    ),
    (
        "(0 | [1-9][0-9]*)'.'[0-9]+",
        "LIT_REAL",
        "Identificadores y Literales",
        "Literal real con parte decimal obligatoria.",
    ),
    (
        "verdadero | falso",
        "LIT_BOOL",
        "Identificadores y Literales",
        "Literales booleanos.",
    ),
    # Operadores (3)
    ("==, !=, <, <=, >, >=", "OP_REL", "Operadores", "Operadores relacionales."),
    ("=", "OP_ASIG", "Operadores", "Operador de asignación."),
    ("+, -, *, /", "OP_ARIT", "Operadores", "Operadores aritméticos."),
    # Delimitadores y Fin (3 + EOF)
    ("{, }", "DELIM_LLAVE", "Delimitadores", "Delimitadores de bloque."),
    ("(, )", "DELIM_PAREN", "Delimitadores", "Paréntesis de agrupación y parámetros."),
    (":, ;, ,", "DELIM_SEP", "Delimitadores", "Separadores de tipo, sentencia y argumentos."),
    ("<fin de archivo>", "EOF", "Delimitadores", "Marcador de fin de entrada."),
    # Estados del AFD q0..q12 (13)
    ("q0", "Inicial", "Estados AFD", "Estado inicial y salto de espacios en blanco."),
    ("q1", "Final (ID/KW)", "Estados AFD", "Reconoce identificadores y palabras clave O(1)."),
    ("q2", "Final (LIT_INT)", "Estados AFD", "Entero positivo [1-9][0-9]*."),
    ("q3", "Final (LIT_INT)", "Estados AFD", "Cero inicial '0' (rechaza 05 con L002)."),
    ("q4", "Final (=, <, >)", "Estados AFD", "Asignación '=' o relacional simple '<', '>'."),
    ("q5", "Final (OP_REL)", "Estados AFD", "Relacional compuesto ==, !=, <=, >=."),
    ("q6", "Final (OP_ARIT)", "Estados AFD", "Operadores aritméticos +, -, *."),
    ("q7", "Final (DELIM_*)", "Estados AFD", "Delimitadores {, }, (, ), :, ;, ,."),
    ("q8", "Final (/)", "Estados AFD", "División '/' o prefijo de comentario // y /*."),
    ("q9", "Final (//)", "Estados AFD", "Comentario de línea hasta '\\n' o EOF."),
    (
        "q10",
        "No final (.)",
        "Estados AFD",
        "Punto decimal visto tras q2 o q3 (L003 si falta dígito).",
    ),
    ("q11", "Final (LIT_REAL)", "Estados AFD", "Parte fraccionaria de número real."),
    ("q12", "No final (!)", "Estados AFD", "Signo '!' visto; exige '=' para q5 o lanza L201."),
)

_TOKEN_FILTER_OPTIONS: tuple[str, ...] = (
    "Todos",
    "Palabras Reservadas",
    "Tipos de Dato",
    "Eventos y Acciones",
    "Identificadores y Literales",
    "Operadores",
    "Delimitadores",
)


@dataclass(frozen=True, slots=True)
class GrammarDocData:
    """Contenido estructurado extraído de `docs/gramatica_bnf.md`."""

    formal_lines: tuple[str, ...]
    bnf_lines: tuple[str, ...]
    first_follow_rows: tuple[tuple[str, str, str], ...]
    justification_lines: tuple[str, ...]


def filter_error_catalog(
    phase: str = "Todos", query: str = ""
) -> list[tuple[str, str, str, str]]:
    """Filtra `ERROR_CATALOG` por fase (`Todos`, `Léxico`, `Sintáctico`) y texto."""
    q = query.strip().lower()
    results: list[tuple[str, str, str, str]] = []
    for item in ERROR_CATALOG:
        if phase != "Todos" and item[1] != phase:
            continue
        if q and not any(q in field.lower() for field in item):
            continue
        results.append(item)
    return results


def filter_token_catalog(
    category: str = "Todos", query: str = ""
) -> list[tuple[str, str, str, str]]:
    """Filtra los 20 tokens (+ EOF) de `SYMBOL_CATALOG` por categoría y texto."""
    q = query.strip().lower()
    results: list[tuple[str, str, str, str]] = []
    for item in SYMBOL_CATALOG:
        if item[2] == "Estados AFD":
            continue
        if category != "Todos" and item[2] != category:
            continue
        if q and not any(q in field.lower() for field in item):
            continue
        results.append(item)
    return results


def parse_grammar_markdown(markdown_text: str) -> GrammarDocData:
    """Extrae secciones estructuradas de `docs/gramatica_bnf.md` sin usar `re`."""
    formal: list[str] = []
    bnf: list[str] = []
    ff_rows: list[tuple[str, str, str]] = []
    justification: list[str] = []

    section = "formal"
    in_bnf_fence = False

    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()
        if line.startswith("## 1."):
            section = "formal"
            continue
        if line.startswith("## 2."):
            section = "bnf"
            continue
        if line.startswith("## 3."):
            section = "ff"
            continue
        if line.startswith("## 4."):
            section = "just"
            continue

        if section == "bnf":
            if line.strip().startswith("```"):
                in_bnf_fence = not in_bnf_fence
                continue
            if in_bnf_fence:
                bnf.append(line)
        elif section == "ff":
            stripped = line.strip()
            if stripped.startswith("|") and not stripped.startswith("| :---") and (
                "No Terminal" not in stripped
            ):
                parts = [p.strip().strip("`") for p in stripped.strip("|").split("|")]
                if len(parts) >= 3:
                    ff_rows.append((parts[0], parts[1], parts[2]))
        elif section == "just":
            if line.strip() != "---":
                justification.append(line)
        elif section == "formal" and line.strip() != "---" and not line.startswith("# "):
            formal.append(line)

    return GrammarDocData(
        formal_lines=tuple(formal),
        bnf_lines=tuple(bnf),
        first_follow_rows=tuple(ff_rows),
        justification_lines=tuple(justification),
    )


def _tag_for_token_name(tok_name: str) -> str:
    try:
        return token_tag_for(TokenType[tok_name])
    except KeyError:
        return "id"


def _configure_syntax_tags_on_text(widget: tk.Text) -> None:
    widget.tag_configure("h1", foreground="#cba6f7", font=("Sans", 11, "bold"), spacing3=6)
    widget.tag_configure("bullet", foreground="#cdd6f4", lmargin1=12, lmargin2=24)
    widget.tag_configure("nonterm", foreground="#89b4fa", font=("Consolas", 10, "bold"))
    widget.tag_configure("term", foreground="#a6e3a1", font=("Consolas", 10, "bold"))
    widget.tag_configure("bnf_op", foreground="#cba6f7", font=("Consolas", 10, "bold"))
    widget.tag_configure("eps", foreground="#fab387", font=("Consolas", 10, "italic"))
    widget.tag_configure("token_kw", foreground="#f9e2af", font=("Consolas", 10, "bold"))
    widget.tag_configure("muted", foreground="#9399b2")


def _insert_bnf_line(widget: tk.Text, line: str) -> None:
    """Inserta una línea BNF coloreando `<NoTerminal>`, `"terminal"`, `::=`, `|` y `ε`."""
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "<":
            end = line.find(">", i + 1)
            if end != -1:
                widget.insert("end", line[i : end + 1], "nonterm")
                i = end + 1
                continue
        if ch == '"':
            end = line.find('"', i + 1)
            if end != -1:
                widget.insert("end", line[i : end + 1], "term")
                i = end + 1
                continue
        if line.startswith("::=", i):
            widget.insert("end", "::=", "bnf_op")
            i += 3
            continue
        if ch == "|":
            widget.insert("end", "|", "bnf_op")
            i += 1
            continue
        if ch == "ε":
            widget.insert("end", "ε", "eps")
            i += 1
            continue
        if "A" <= ch <= "Z":
            j = i
            while j < n and (("A" <= line[j] <= "Z") or line[j] == "_"):
                j += 1
            word = line[i:j]
            if word in ("ID", "EVT_SYS", "ACT_SYS", "LIT_INT", "LIT_REAL", "LIT_BOOL", "EOF"):
                widget.insert("end", word, "token_kw")
                i = j
                continue
        widget.insert("end", ch)
        i += 1
    widget.insert("end", "\n")


def _insert_clean_markdown_lines(widget: tk.Text, lines: tuple[str, ...]) -> None:
    """Inserta líneas descriptivas limpiando `**` y `` ` `` con formato legible."""
    for raw in lines:
        cleaned = raw.replace("**", "").replace("`", "")
        if cleaned.strip() == "":
            widget.insert("end", "\n")
            continue
        widget.insert("end", f"{cleaned}\n", "bullet")


class ReferenceCenterDialog:
    """Ventana modal unificada con pestañas Errores, Tokens/AFD y Gramática BNF."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        docs_dir: Path | None = None,
        initial_tab: str = "errors",
        on_try_example: Callable[[str], None] | None = None,
    ) -> None:
        self._docs_dir = docs_dir or (Path(__file__).resolve().parents[3] / "docs")
        self._on_try_example = on_try_example
        self._selected_error_code: str | None = None

        self.win = tk.Toplevel(master)
        self.win.title("Centro de Referencia — Ludus-DSL")
        self._dpi = max(1.0, float(self.win.winfo_fpixels("1i")) / 96.0)
        sw = max(800, self.win.winfo_screenwidth() - 80)
        sh = max(560, self.win.winfo_screenheight() - 100)
        init_w = min(sw, round(1120 * self._dpi))
        init_h = min(sh, round(680 * self._dpi))
        self._col_scale = min(self._dpi, max(0.85, (init_w - 64) / 920.0))
        self._normal_geometry = f"{init_w}x{init_h}"
        self._is_maximized = False
        self.win.geometry(self._normal_geometry)
        self.win.minsize(640, 420)
        self.win.resizable(True, True)
        self.win.configure(bg="#181825")

        top_strip = tk.Frame(self.win, bg="#11111b", padx=10, pady=4)
        top_strip.pack(fill="x")
        tk.Label(
            top_strip,
            text="CENTRO DE REFERENCIA — LUDUS-DSL",
            bg="#11111b",
            fg="#cba6f7",
            font=("Sans", 9, "bold"),
        ).pack(side="left")
        self._max_btn = tk.Button(
            top_strip,
            text="⛶ Maximizar",
            command=self.toggle_maximize,
            bg="#313244",
            fg="#cdd6f4",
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
        self._max_btn.pack(side="right")

        self.notebook = ttk.Notebook(self.win)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        self._tab_errors = tk.Frame(self.notebook, bg="#1e1e2e")
        self._tab_tokens = tk.Frame(self.notebook, bg="#1e1e2e")
        self._tab_grammar = tk.Frame(self.notebook, bg="#1e1e2e")

        self.notebook.add(self._tab_errors, text="Errores (L* / S*)")
        self.notebook.add(self._tab_tokens, text="Tokens & AFD")
        self.notebook.add(self._tab_grammar, text="Gramática BNF & LL(1)")

        self._build_errors_tab()
        self._build_tokens_tab()
        self._build_grammar_tab()
        self.select_tab(initial_tab)

    def select_tab(self, tab: str) -> None:
        tab_widgets = {
            "errors": self._tab_errors,
            "tokens": self._tab_tokens,
            "grammar": self._tab_grammar,
        }
        nb: Any = self.notebook
        nb.select(tab_widgets.get(tab, self._tab_errors))
        self.win.deiconify()
        self.win.lift()

    def set_try_callback(self, callback: Callable[[str], None] | None) -> None:
        self._on_try_example = callback
        if hasattr(self, "_try_btn"):
            btn_state: Literal["normal", "disabled"] = (
                "normal" if (callback and self._selected_error_code) else "disabled"
            )
            self._try_btn.configure(state=btn_state)

    def _make_phase_handler(self, phase: str) -> Callable[[], None]:
        return lambda: self._set_error_phase(phase)

    def toggle_maximize(self) -> None:
        """Alterna entre tamaño normal y maximizado en pantalla completa."""
        if not self._is_maximized:
            self._normal_geometry = self.win.geometry()
            self._is_maximized = True
            self._max_btn.configure(text="🗗 Restaurar")
            with contextlib.suppress(tk.TclError):
                self.win.attributes("-zoomed", True)
                return
            sw = self.win.winfo_screenwidth()
            sh = self.win.winfo_screenheight()
            self.win.geometry(f"{sw}x{sh}+0+0")
        else:
            self._is_maximized = False
            self._max_btn.configure(text="⛶ Maximizar")
            with contextlib.suppress(tk.TclError):
                self.win.attributes("-zoomed", False)
            self.win.geometry(self._normal_geometry)

    # ------------------------------------------------------------------
    # Tab 1: Catálogo de Errores Maestro-Detalle
    # ------------------------------------------------------------------
    def _build_errors_tab(self) -> None:
        bar = tk.Frame(self._tab_errors, bg="#181825", pady=6, padx=8)
        bar.pack(fill="x")

        self._err_phase = tk.StringVar(value="Todos")
        self._err_buttons: dict[str, tk.Button] = {}
        for phase in ("Todos", "Léxico", "Sintáctico"):
            btn = tk.Button(
                bar,
                text=phase,
                command=self._make_phase_handler(phase),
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
            btn.pack(side="left", padx=(0, 4))
            self._err_buttons[phase] = btn

        tk.Label(bar, text="Buscar:", bg="#181825", fg="#bac2de", font=("Sans", 9)).pack(
            side="left", padx=(14, 4)
        )
        self._err_query = tk.StringVar()
        self._err_query.trace_add("write", lambda *_a: self._populate_errors())
        tk.Entry(
            bar,
            textvariable=self._err_query,
            bg="#26283a",
            fg="#cdd6f4",
            insertbackground="#f5e0dc",
            relief="flat",
            font=("Consolas", 9),
            width=26,
        ).pack(side="left", padx=(0, 6))

        paned = ttk.PanedWindow(self._tab_errors, orient="vertical")
        paned.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        top_frame = tk.Frame(paned, bg="#1e1e2e")
        self.error_tree = ttk.Treeview(
            top_frame,
            columns=("code", "cat", "desc", "example"),
            show="headings",
            selectmode="browse",
        )
        self.error_tree.heading("code", text="Código")
        self.error_tree.heading("cat", text="Fase")
        self.error_tree.heading("desc", text="Descripción")
        self.error_tree.heading("example", text="Muestra")
        self.error_tree.column(
            "code", width=round(76 * self._col_scale), stretch=False, anchor="center"
        )
        self.error_tree.column(
            "cat", width=round(96 * self._col_scale), stretch=False, anchor="center"
        )
        self.error_tree.column(
            "desc", width=round(440 * self._col_scale), stretch=False, anchor="w"
        )
        self.error_tree.column(
            "example", width=round(260 * self._col_scale), stretch=False, anchor="w"
        )
        bind_proportional_columns(
            self.error_tree,
            (
                ("code", 0.09, 68, 95),
                ("cat", 0.11, 82, 120),
                ("desc", 0.50, 220, None),
                ("example", 0.30, 140, None),
            ),
        )
        self.error_tree.tag_configure("lex", foreground="#f38ba8")
        self.error_tree.tag_configure("syn", foreground="#fab387")
        self.error_tree.tag_configure("evenrow", background="#181825")
        self.error_tree.tag_configure("oddrow", background="#1e1e2e")

        yscroll = ttk.Scrollbar(top_frame, orient="vertical", command=self.error_tree.yview)
        xscroll = ttk.Scrollbar(top_frame, orient="horizontal", command=self.error_tree.xview)
        self.error_tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.error_tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        top_frame.rowconfigure(0, weight=1)
        top_frame.columnconfigure(0, weight=1)
        self.error_tree.bind("<<TreeviewSelect>>", self._on_error_selected)
        paned.add(top_frame, weight=3)

        # Panel inferior de detalle + Probar en Editor
        detail_frame = tk.Frame(paned, bg="#181825", padx=10, pady=8)
        header_row = tk.Frame(detail_frame, bg="#181825")
        header_row.pack(fill="x", pady=(0, 6))

        self._err_detail_title = tk.Label(
            header_row,
            text="Selecciona un código de error para ver cómo reproducirlo y corregirlo.",
            bg="#181825",
            fg="#89b4fa",
            anchor="w",
            font=("Sans", 10, "bold"),
        )
        self._err_detail_title.pack(side="left", fill="x", expand=True)

        self._try_btn = tk.Button(
            header_row,
            text="▶ Probar ejemplo en Editor",
            command=self._try_selected_error,
            bg="#a6e3a1",
            fg="#11111b",
            activebackground="#94e2d5",
            activeforeground="#11111b",
            highlightthickness=0,
            bd=0,
            relief="flat",
            padx=10,
            pady=3,
            font=("Sans", 9, "bold"),
            cursor="hand2",
            state="disabled",
        )
        self._try_btn.pack(side="right")

        self._err_solution_lbl = tk.Label(
            detail_frame,
            text="",
            bg="#181825",
            fg="#cdd6f4",
            anchor="w",
            justify="left",
            wraplength=760,
            font=("Sans", 9),
        )
        self._err_solution_lbl.pack(fill="x", pady=(0, 6))
        detail_frame.bind(
            "<Configure>",
            lambda e: self._err_solution_lbl.configure(wraplength=max(320, e.width - 24)),
        )

        self._err_snippet_box = tk.Text(
            detail_frame,
            height=6,
            bg="#11111b",
            fg="#f38ba8",
            border=0,
            padx=8,
            pady=6,
            font=("Consolas", 10),
            state="disabled",
        )
        self._err_snippet_box.pack(fill="both", expand=True)
        paned.add(detail_frame, weight=2)

        self._set_error_phase("Todos")

    def _set_error_phase(self, phase: str) -> None:
        self._err_phase.set(phase)
        for name, btn in self._err_buttons.items():
            if name == phase:
                btn.configure(bg="#89b4fa", fg="#11111b")
            else:
                btn.configure(bg="#313244", fg="#cdd6f4")
        self._populate_errors()

    def _populate_errors(self) -> None:
        for row in self.error_tree.get_children():
            self.error_tree.delete(row)
        rows = filter_error_catalog(self._err_phase.get(), self._err_query.get())
        for idx, item in enumerate(rows):
            cat_tag = "lex" if item[1] == "Léxico" else "syn"
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            self.error_tree.insert(
                "", "end", iid=item[0], values=item, tags=(cat_tag, stripe)
            )
        if rows:
            first_code = rows[0][0]
            self.error_tree.selection_set(first_code)
            self._show_error_detail(first_code)

    def _on_error_selected(self, _event: object = None) -> None:
        sel = self.error_tree.selection()
        if sel:
            self._show_error_detail(sel[0])

    def _show_error_detail(self, code: str) -> None:
        self._selected_error_code = code
        row = next((item for item in ERROR_CATALOG if item[0] == code), None)
        if row is None:
            return
        solution = ERROR_SOLUTIONS.get(code, "")
        snippet = ERROR_SNIPPETS.get(code, row[3])
        self._err_detail_title.configure(text=f"[{code}] {row[1]} — {row[2]}")
        self._err_solution_lbl.configure(text=f"Cómo corregir: {solution}")
        self._err_snippet_box.configure(state="normal")
        self._err_snippet_box.delete("1.0", "end")
        self._err_snippet_box.insert("1.0", snippet)
        self._err_snippet_box.configure(state="disabled")
        if self._on_try_example is not None:
            self._try_btn.configure(state="normal")

    def _try_selected_error(self) -> None:
        if self._on_try_example is None or self._selected_error_code is None:
            return
        snippet = ERROR_SNIPPETS.get(self._selected_error_code)
        if snippet:
            self._on_try_example(snippet)

    # ------------------------------------------------------------------
    # Tab 2: 20 Tokens Oficiales + Estados AFD (q0..q12)
    # ------------------------------------------------------------------
    def _build_tokens_tab(self) -> None:
        sub_nb = ttk.Notebook(self._tab_tokens)
        sub_nb.pack(fill="both", expand=True, padx=4, pady=4)

        tok_tab = tk.Frame(sub_nb, bg="#1e1e2e")
        afd_tab = tk.Frame(sub_nb, bg="#1e1e2e")
        sub_nb.add(tok_tab, text="20 Tokens Oficiales (Tabla 3.2)")
        sub_nb.add(afd_tab, text="Estados del AFD (Tabla 4.3)")

        # Sub-tab 1: Tokens
        bar = tk.Frame(tok_tab, bg="#181825", pady=6, padx=8)
        bar.pack(fill="x")
        tk.Label(bar, text="Categoría:", bg="#181825", fg="#cdd6f4", font=("Sans", 9, "bold")).pack(
            side="left", padx=(0, 6)
        )
        self._tok_cat = tk.StringVar(value="Todos")
        combo = ttk.Combobox(
            bar,
            textvariable=self._tok_cat,
            values=list(_TOKEN_FILTER_OPTIONS),
            state="readonly",
            width=26,
        )
        combo.pack(side="left", padx=(0, 12))
        combo.bind("<<ComboboxSelected>>", lambda _e: self._populate_tokens())

        tk.Label(bar, text="Buscar:", bg="#181825", fg="#bac2de", font=("Sans", 9)).pack(
            side="left", padx=(0, 4)
        )
        self._tok_query = tk.StringVar()
        self._tok_query.trace_add("write", lambda *_a: self._populate_tokens())
        tk.Entry(
            bar,
            textvariable=self._tok_query,
            bg="#26283a",
            fg="#cdd6f4",
            insertbackground="#f5e0dc",
            relief="flat",
            font=("Consolas", 9),
            width=22,
        ).pack(side="left")

        tok_frame = tk.Frame(tok_tab, bg="#1e1e2e")
        tok_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.token_tree = ttk.Treeview(
            tok_frame,
            columns=("sym", "tok", "cat", "desc"),
            show="headings",
            selectmode="browse",
        )
        self.token_tree.heading("sym", text="Lexema / Patrón")
        self.token_tree.heading("tok", text="TokenType")
        self.token_tree.heading("cat", text="Categoría")
        self.token_tree.heading("desc", text="Descripción")
        self.token_tree.column("sym", width=round(250 * self._col_scale), anchor="w")
        self.token_tree.column(
            "tok", width=round(140 * self._col_scale), stretch=False, anchor="center"
        )
        self.token_tree.column("cat", width=round(205 * self._col_scale), anchor="center")
        self.token_tree.column(
            "desc", width=round(340 * self._col_scale), stretch=False, anchor="w"
        )
        bind_proportional_columns(
            self.token_tree,
            (
                ("sym", 0.27, 140, None),
                ("tok", 0.16, 110, 165),
                ("cat", 0.21, 130, 240),
                ("desc", 0.36, 180, None),
            ),
        )

        self.token_tree.tag_configure("evenrow", background="#181825")
        self.token_tree.tag_configure("oddrow", background="#1e1e2e")
        self.token_tree.tag_configure("kw", foreground="#cba6f7")
        self.token_tree.tag_configure("type", foreground="#89dceb")
        self.token_tree.tag_configure("evt", foreground="#f9e2af")
        self.token_tree.tag_configure("act", foreground="#a6e3a1")
        self.token_tree.tag_configure("id", foreground="#cdd6f4")
        self.token_tree.tag_configure("num", foreground="#fab387")
        self.token_tree.tag_configure("bool", foreground="#f38ba8")
        self.token_tree.tag_configure("op", foreground="#89b4fa")
        self.token_tree.tag_configure("delim", foreground="#94e2d5")
        self.token_tree.tag_configure("eof", foreground="#6c7086")

        tscroll = ttk.Scrollbar(tok_frame, orient="vertical", command=self.token_tree.yview)
        txscroll = ttk.Scrollbar(tok_frame, orient="horizontal", command=self.token_tree.xview)
        self.token_tree.configure(yscrollcommand=tscroll.set, xscrollcommand=txscroll.set)
        self.token_tree.grid(row=0, column=0, sticky="nsew")
        tscroll.grid(row=0, column=1, sticky="ns")
        txscroll.grid(row=1, column=0, sticky="ew")
        tok_frame.rowconfigure(0, weight=1)
        tok_frame.columnconfigure(0, weight=1)
        self._populate_tokens()

        # Sub-tab 2: Estados AFD q0..q12
        afd_frame = tk.Frame(afd_tab, bg="#1e1e2e")
        afd_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.afd_tree = ttk.Treeview(
            afd_frame,
            columns=("state", "role", "desc"),
            show="headings",
            selectmode="browse",
        )
        self.afd_tree.heading("state", text="Estado")
        self.afd_tree.heading("role", text="Tipo / Aceptación")
        self.afd_tree.heading("desc", text="Transiciones y Regla Léxica")
        self.afd_tree.column(
            "state", width=round(80 * self._col_scale), stretch=False, anchor="center"
        )
        self.afd_tree.column("role", width=round(180 * self._col_scale), anchor="center")
        self.afd_tree.column("desc", width=round(600 * self._col_scale), stretch=False, anchor="w")
        bind_proportional_columns(
            self.afd_tree,
            (
                ("state", 0.10, 68, 95),
                ("role", 0.22, 130, 220),
                ("desc", 0.68, 260, None),
            ),
        )

        self.afd_tree.tag_configure("evenrow", background="#181825")
        self.afd_tree.tag_configure("oddrow", background="#1e1e2e")
        self.afd_tree.tag_configure("init", foreground="#89b4fa")
        self.afd_tree.tag_configure("final", foreground="#a6e3a1")
        self.afd_tree.tag_configure("trans", foreground="#f9e2af")

        ascroll = ttk.Scrollbar(afd_frame, orient="vertical", command=self.afd_tree.yview)
        axscroll = ttk.Scrollbar(afd_frame, orient="horizontal", command=self.afd_tree.xview)
        self.afd_tree.configure(yscrollcommand=ascroll.set, xscrollcommand=axscroll.set)
        self.afd_tree.grid(row=0, column=0, sticky="nsew")
        ascroll.grid(row=0, column=1, sticky="ns")
        axscroll.grid(row=1, column=0, sticky="ew")
        afd_frame.rowconfigure(0, weight=1)
        afd_frame.columnconfigure(0, weight=1)

        afd_rows = [item for item in SYMBOL_CATALOG if item[2] == "Estados AFD"]
        for idx, (st, role, _, desc) in enumerate(afd_rows):
            if role == "Inicial":
                role_tag = "init"
            elif role.startswith("Final"):
                role_tag = "final"
            else:
                role_tag = "trans"
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            self.afd_tree.insert(
                "", "end", values=(st, role, desc), tags=(role_tag, stripe)
            )

    def _populate_tokens(self) -> None:
        for row in self.token_tree.get_children():
            self.token_tree.delete(row)
        rows = filter_token_catalog(self._tok_cat.get(), self._tok_query.get())
        for idx, item in enumerate(rows):
            cat_tag = _tag_for_token_name(item[1])
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            self.token_tree.insert("", "end", values=item, tags=(cat_tag, stripe))

    # ------------------------------------------------------------------
    # Tab 3: Gramática BNF LL(1) Formateada
    # ------------------------------------------------------------------
    def _build_grammar_tab(self) -> None:
        grammar_path = self._docs_dir / "gramatica_bnf.md"
        raw_text = (
            grammar_path.read_text(encoding="utf-8")
            if grammar_path.exists()
            else f"No se encontró el documento: {grammar_path}"
        )
        data = parse_grammar_markdown(raw_text)

        sub_nb = ttk.Notebook(self._tab_grammar)
        sub_nb.pack(fill="both", expand=True, padx=4, pady=4)

        bnf_tab = tk.Frame(sub_nb, bg="#1e1e2e")
        ff_tab = tk.Frame(sub_nb, bg="#1e1e2e")
        info_tab = tk.Frame(sub_nb, bg="#1e1e2e")
        sub_nb.add(bnf_tab, text="Producciones BNF (P)")
        sub_nb.add(ff_tab, text="Conjuntos FIRST y FOLLOW")
        sub_nb.add(info_tab, text="Definición Formal y LL(1)")

        # Sub-tab 1: Producciones BNF coloreadas
        bnf_box = self._create_scrolled_text(bnf_tab)
        bnf_box.insert("end", "Gramática Libre de Contexto — Producciones en BNF Pura\n", "h1")
        for line in data.bnf_lines:
            _insert_bnf_line(bnf_box, line)
        bnf_box.configure(state="disabled")

        # Sub-tab 2: Tabla FIRST y FOLLOW
        ff_frame = tk.Frame(ff_tab, bg="#1e1e2e")
        ff_frame.pack(fill="both", expand=True, padx=4, pady=4)
        ff_tree = ttk.Treeview(
            ff_frame,
            columns=("nt", "first", "follow"),
            show="headings",
            selectmode="browse",
        )
        ff_tree.heading("nt", text="No Terminal")
        ff_tree.heading("first", text="FIRST(A)")
        ff_tree.heading("follow", text="FOLLOW(A)")
        ff_tree.column("nt", width=round(180 * self._col_scale), anchor="w")
        ff_tree.column("first", width=round(320 * self._col_scale), anchor="w")
        ff_tree.column("follow", width=round(380 * self._col_scale), stretch=False, anchor="w")
        bind_proportional_columns(
            ff_tree,
            (
                ("nt", 0.20, 130, 240),
                ("first", 0.36, 180, None),
                ("follow", 0.44, 220, None),
            ),
        )
        ff_tree.tag_configure("evenrow", background="#181825", foreground="#89b4fa")
        ff_tree.tag_configure("oddrow", background="#1e1e2e", foreground="#94e2d5")
        fscroll = ttk.Scrollbar(ff_frame, orient="vertical", command=ff_tree.yview)
        fxscroll = ttk.Scrollbar(ff_frame, orient="horizontal", command=ff_tree.xview)
        ff_tree.configure(yscrollcommand=fscroll.set, xscrollcommand=fxscroll.set)
        ff_tree.grid(row=0, column=0, sticky="nsew")
        fscroll.grid(row=0, column=1, sticky="ns")
        fxscroll.grid(row=1, column=0, sticky="ew")
        ff_frame.rowconfigure(0, weight=1)
        ff_frame.columnconfigure(0, weight=1)
        for idx, row in enumerate(data.first_follow_rows):
            stripe = "evenrow" if idx % 2 == 0 else "oddrow"
            ff_tree.insert("", "end", values=row, tags=(stripe,))

        # Sub-tab 3: Definición formal y justificación LL(1)
        info_box = self._create_scrolled_text(info_tab)
        info_box.insert("end", "1. Definición Formal G = (V, T, P, S)\n", "h1")
        _insert_clean_markdown_lines(info_box, data.formal_lines)
        info_box.insert("end", "\n2. Justificación de Gramática LL(1)\n", "h1")
        _insert_clean_markdown_lines(info_box, data.justification_lines)
        info_box.configure(state="disabled")

    def _create_scrolled_text(self, parent: tk.Misc) -> tk.Text:
        frame = tk.Frame(parent, bg="#1e1e2e")
        frame.pack(fill="both", expand=True, padx=4, pady=4)
        box = tk.Text(
            frame,
            wrap="word",
            bg="#181825",
            fg="#cdd6f4",
            border=0,
            padx=12,
            pady=10,
            font=("Consolas", 10),
        )
        _configure_syntax_tags_on_text(box)
        yscroll = ttk.Scrollbar(frame, orient="vertical", command=box.yview)
        box.configure(yscrollcommand=yscroll.set)
        box.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")
        return box


_ACTIVE_REF_ATTR = "_ludus_ref_center"


def show_reference_center(
    master: tk.Misc,
    *,
    tab: str = "errors",
    docs_dir: Path | None = None,
    on_try_example: Callable[[str], None] | None = None,
) -> tk.Toplevel:
    """Abre (o reutiliza si ya existe) el Centro unificado de Referencia."""
    root_win: Any = master.winfo_toplevel()
    existing: ReferenceCenterDialog | None = getattr(root_win, _ACTIVE_REF_ATTR, None)
    if existing is not None:
        try:
            if existing.win.winfo_exists():
                if on_try_example is not None:
                    existing.set_try_callback(on_try_example)
                existing.select_tab(tab)
                return existing.win
        except tk.TclError:
            pass

    dialog = ReferenceCenterDialog(
        root_win,
        docs_dir=docs_dir,
        initial_tab=tab,
        on_try_example=on_try_example,
    )
    setattr(root_win, _ACTIVE_REF_ATTR, dialog)
    return dialog.win


def show_error_catalog(
    master: tk.Misc,
    *,
    on_try_example: Callable[[str], None] | None = None,
) -> tk.Toplevel:
    """Abre el Centro de Referencia en la pestaña de Errores."""
    return show_reference_center(master, tab="errors", on_try_example=on_try_example)


def show_symbol_reference(master: tk.Misc) -> tk.Toplevel:
    """Abre el Centro de Referencia en la pestaña de Tokens & AFD."""
    return show_reference_center(master, tab="tokens")


def show_doc_viewer(master: tk.Misc, doc_path: Path, title: str) -> tk.Toplevel:
    """Abre el Centro de Referencia en la pestaña de Gramática BNF."""
    _ = title
    return show_reference_center(master, tab="grammar", docs_dir=doc_path.parent)
