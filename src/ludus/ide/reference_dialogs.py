"""Ventanas modales de referencia: Catálogo de Errores, Tokens/AFD y Gramática BNF."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

# (código, categoría, descripción, ejemplo)
ERROR_CATALOG: tuple[tuple[str, str, str, str], ...] = (
    ("L001", "Léxico", "Comentario de bloque '/*' sin cerrar antes de EOF.", "/* comentario"),
    ("L002", "Léxico", "Literal numérico con ceros a la izquierda.", "05"),
    ("L003", "Léxico", "Número real mal formado sin dígitos decimales.", "5."),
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
    ("SEM001", "Semántico", "Actor duplicado en el mismo programa.", "actor A {} actor A {}"),
    (
        "SEM002",
        "Semántico",
        "Propiedad duplicada dentro del mismo actor.",
        "propiedad x ... propiedad x ...",
    ),
    (
        "SEM003",
        "Semántico",
        "Incompatibilidad de tipos o división por cero constante.",
        "vidas = verdadero;",
    ),
    ("SEM004", "Semántico", "Identificador no declarado en el ámbito del actor.", "vidas = ASAs;"),
    ("SEM005", "Semántico", "Condición de 'si (...)' no evalúa a booleano.", "si (vidas) {}"),
    (
        "SEM006",
        "Semántico",
        "Actor referenciado en colisión o destruir no existe.",
        "destruir(Fantasma);",
    ),
    ("SEM007", "Semántico", "Número o tipo de argumentos inválido en acción.", "mover(1);"),
    (
        "SEM008",
        "Semántico",
        "Valor inicial de propiedad no es literal constante.",
        "propiedad b : entero = a + 1;",
    ),
    ("SEM009", "Semántico", "Argumento inválido en evento del sistema.", "al_presionar(ESPACIO)"),
)

# (símbolo/estado, clasificación, categoría, descripción)
SYMBOL_CATALOG: tuple[tuple[str, str, str, str], ...] = (
    # Palabras reservadas (5)
    ("actor", "KW_ACTOR", "Palabras Reservadas", "Declara un actor del juego."),
    ("propiedad", "KW_PROPIEDAD", "Palabras Reservadas", "Declara una propiedad tipada."),
    ("regla", "KW_REGLA", "Palabras Reservadas", "Declara una regla reactiva a un evento."),
    ("si", "KW_SI", "Palabras Reservadas", "Condicional booleano."),
    ("sino", "KW_SINO", "Palabras Reservadas", "Rama alternativa de 'si'."),
    # Tipos (3)
    ("entero", "TYPE_ENTERO", "Tipos", "Tipo numérico entero."),
    ("real", "TYPE_REAL", "Tipos", "Tipo numérico de punto flotante."),
    ("booleano", "TYPE_BOOL", "Tipos", "Tipo lógico (verdadero / falso)."),
    # Eventos y Acciones (2)
    (
        "al_iniciar / al_presionar / al_colisionar",
        "EVT_SYS",
        "Eventos/Acciones",
        "Eventos del sistema.",
    ),
    (
        "aplicar_impulso / destruir / mover / crear",
        "ACT_SYS",
        "Eventos/Acciones",
        "Acciones del sistema.",
    ),
    # Identificadores y Literales (4)
    (
        "[a-zA-Z_][a-zA-Z0-9_]*",
        "ID",
        "Operadores",
        "Identificadores (actores, propiedades, TECLA_*).",
    ),
    ("0 | [1-9][0-9]*", "LIT_INT", "Tipos", "Literal entero sin ceros a la izquierda."),
    (
        "(0 | [1-9][0-9]*)'.'[0-9]+",
        "LIT_REAL",
        "Tipos",
        "Literal real con parte decimal obligatoria.",
    ),
    ("verdadero | falso", "LIT_BOOL", "Tipos", "Literales booleanos."),
    # Operadores (3)
    ("==, !=, <, <=, >, >=", "OP_REL", "Operadores", "Operadores relacionales."),
    ("=", "OP_ASIG", "Operadores", "Operador de asignación."),
    ("+, -, *, /", "OP_ARIT", "Operadores", "Operadores aritméticos."),
    # Delimitadores (3 + EOF)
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


def _create_modal(master: tk.Misc, title: str, geometry: str = "860x500") -> tk.Toplevel:
    win = tk.Toplevel(master)
    win.title(title)
    win.geometry(geometry)
    win.minsize(640, 380)
    win.configure(bg="#181825")
    win.transient(master.winfo_toplevel())
    return win


def show_error_catalog(master: tk.Misc) -> tk.Toplevel:
    """Abre el catálogo filtrable de códigos de error (L*, S*, SEM*)."""
    win = _create_modal(master, "Catálogo de Errores — Ludus-DSL")

    bar = tk.Frame(win, bg="#181825", pady=8, padx=10)
    bar.pack(fill="x")
    tk.Label(
        bar, text="Filtrar por fase:", bg="#181825", fg="#cdd6f4", font=("Sans", 9, "bold")
    ).pack(side="left", padx=(0, 8))

    cat_var = tk.StringVar(value="Todos")
    combo = ttk.Combobox(
        bar,
        textvariable=cat_var,
        values=["Todos", "Léxico", "Sintáctico", "Semántico"],
        state="readonly",
        width=16,
    )
    combo.pack(side="left")

    frame = tk.Frame(win, bg="#1e1e2e")
    frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    tree = ttk.Treeview(
        frame,
        columns=("code", "cat", "desc", "example"),
        show="headings",
        selectmode="browse",
    )
    tree.heading("code", text="Código")
    tree.heading("cat", text="Fase")
    tree.heading("desc", text="Descripción")
    tree.heading("example", text="Ejemplo")
    tree.column("code", width=80, anchor="center")
    tree.column("cat", width=95, anchor="center")
    tree.column("desc", width=390, anchor="w")
    tree.column("example", width=220, anchor="w")

    yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=yscroll.set)
    tree.pack(side="left", fill="both", expand=True)
    yscroll.pack(side="right", fill="y")

    def populate(_event: object = None) -> None:
        for row in tree.get_children():
            tree.delete(row)
        sel = cat_var.get()
        for item in ERROR_CATALOG:
            if sel == "Todos" or item[1] == sel:
                tree.insert("", "end", values=item)

    combo.bind("<<ComboboxSelected>>", populate)
    populate()
    return win


def show_symbol_reference(master: tk.Misc) -> tk.Toplevel:
    """Abre la referencia de los 20 tokens oficiales y 13 estados del AFD (q0..q12)."""
    win = _create_modal(master, "Tokens Oficiales (Tabla 3.2) y Estados del AFD (Tabla 4.3)")

    bar = tk.Frame(win, bg="#181825", pady=8, padx=10)
    bar.pack(fill="x")
    tk.Label(bar, text="Categoría:", bg="#181825", fg="#cdd6f4", font=("Sans", 9, "bold")).pack(
        side="left", padx=(0, 8)
    )

    cat_var = tk.StringVar(value="Todos")
    combo = ttk.Combobox(
        bar,
        textvariable=cat_var,
        values=[
            "Todos",
            "Palabras Reservadas",
            "Tipos",
            "Eventos/Acciones",
            "Operadores",
            "Delimitadores",
            "Estados AFD",
        ],
        state="readonly",
        width=22,
    )
    combo.pack(side="left")

    frame = tk.Frame(win, bg="#1e1e2e")
    frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    tree = ttk.Treeview(
        frame,
        columns=("sym", "tok", "cat", "desc"),
        show="headings",
        selectmode="browse",
    )
    tree.heading("sym", text="Lexema / Estado")
    tree.heading("tok", text="Token / Tipo")
    tree.heading("cat", text="Categoría")
    tree.heading("desc", text="Descripción")
    tree.column("sym", width=210, anchor="w")
    tree.column("tok", width=150, anchor="center")
    tree.column("cat", width=140, anchor="center")
    tree.column("desc", width=310, anchor="w")

    yscroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=yscroll.set)
    tree.pack(side="left", fill="both", expand=True)
    yscroll.pack(side="right", fill="y")

    def populate(_event: object = None) -> None:
        for row in tree.get_children():
            tree.delete(row)
        sel = cat_var.get()
        for item in SYMBOL_CATALOG:
            if sel == "Todos" or item[2] == sel:
                tree.insert("", "end", values=item)

    combo.bind("<<ComboboxSelected>>", populate)
    populate()
    return win


def show_doc_viewer(master: tk.Misc, doc_path: Path, title: str) -> tk.Toplevel:
    """Abre un visor de solo lectura para documentos `.md` del proyecto."""
    win = _create_modal(master, title, geometry="880x600")

    frame = tk.Frame(win, bg="#1e1e2e")
    frame.pack(fill="both", expand=True, padx=8, pady=8)

    text = tk.Text(
        frame,
        wrap="none",
        bg="#1e1e2e",
        fg="#cdd6f4",
        border=0,
        padx=10,
        pady=8,
        font=("Consolas", 10),
    )
    yscroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
    xscroll = ttk.Scrollbar(frame, orient="horizontal", command=text.xview)
    text.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    text.grid(row=0, column=0, sticky="nsew")
    yscroll.grid(row=0, column=1, sticky="ns")
    xscroll.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)

    content = (
        doc_path.read_text(encoding="utf-8")
        if doc_path.exists()
        else f"No se encontró el documento: {doc_path}"
    )
    text.insert("1.0", content)
    text.configure(state="disabled")
    return win
