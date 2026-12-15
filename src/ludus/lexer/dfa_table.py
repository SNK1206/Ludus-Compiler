"""Quíntupla M = (Q, Σ, δ, q0, F) del AFD (Tabla 4.3) y tabla hash O(1) de palabras clave."""

from enum import Enum, auto

from ludus.core.tokens import TokenType


class DFAState(Enum):
    """Los 13 estados del Autómata Finito Determinista según la Tabla 4.3."""

    Q0 = "q0"    # Estado inicial / salto de espacios en blanco
    Q1 = "q1"    # Aceptación: ID / KW_* ([a-zA-Z_][a-zA-Z0-9_]*)
    Q2 = "q2"    # Aceptación: LIT_INT positivo ([1-9][0-9]*)
    Q3 = "q3"    # Aceptación: LIT_INT cero (0)
    Q4 = "q4"    # Aceptación: OP_ASIG (=) y OP_REL simple (<, >)
    Q5 = "q5"    # Aceptación: OP_REL compuesto (==, !=, <=, >=)
    Q6 = "q6"    # Aceptación: OP_ARIT (+, -, *)
    Q7 = "q7"    # Aceptación: Delimitadores (DELIM_LLAVE, DELIM_PAREN, DELIM_SEP)
    Q8 = "q8"    # Aceptación: OP_ARIT división (/)
    Q9 = "q9"    # Aceptación: Comentario de línea (//... hasta \n o EOF)
    Q10 = "q10"  # Transición (no final): Punto decimal '.' visto tras q2 o q3
    Q11 = "q11"  # Aceptación: LIT_REAL (q10 seguido de [0-9]+)
    Q12 = "q12"  # Transición (no final): Signo '!' visto (exige '=' para q5 o error L201)


ACCEPTING_STATES: frozenset[DFAState] = frozenset(
    {
        DFAState.Q1,
        DFAState.Q2,
        DFAState.Q3,
        DFAState.Q4,
        DFAState.Q5,
        DFAState.Q6,
        DFAState.Q7,
        DFAState.Q8,
        DFAState.Q9,
        DFAState.Q11,
    }
)


class CharClass(Enum):
    """Clases de equivalencia del alfabeto de entrada Σ."""

    WHITESPACE = auto()
    NEWLINE = auto()
    LETTER_OR_UNDER = auto()
    ZERO = auto()
    NONZERO_DIGIT = auto()
    DOT = auto()
    SLASH = auto()
    STAR = auto()
    EQ = auto()
    REL_SIMPLE = auto()   # <, >
    BANG = auto()         # !
    ARIT_NO_SLASH = auto()  # +, -
    DELIM_LLAVE = auto()  # {, }
    DELIM_PAREN = auto()  # (, )
    DELIM_SEP = auto()    # :, ;, ,
    EOF = auto()
    OTHER = auto()


def _build_char_map() -> dict[str, CharClass]:
    """Construye la tabla hash O(1) de clasificación de caracteres ASCII (sin `re`)."""
    table: dict[str, CharClass] = {
        "": CharClass.EOF,
        "\n": CharClass.NEWLINE,
        " ": CharClass.WHITESPACE,
        "\t": CharClass.WHITESPACE,
        "\r": CharClass.WHITESPACE,
        "_": CharClass.LETTER_OR_UNDER,
        "0": CharClass.ZERO,
        ".": CharClass.DOT,
        "/": CharClass.SLASH,
        "*": CharClass.STAR,
        "=": CharClass.EQ,
        "<": CharClass.REL_SIMPLE,
        ">": CharClass.REL_SIMPLE,
        "!": CharClass.BANG,
        "+": CharClass.ARIT_NO_SLASH,
        "-": CharClass.ARIT_NO_SLASH,
        "{": CharClass.DELIM_LLAVE,
        "}": CharClass.DELIM_LLAVE,
        "(": CharClass.DELIM_PAREN,
        ")": CharClass.DELIM_PAREN,
        ":": CharClass.DELIM_SEP,
        ";": CharClass.DELIM_SEP,
        ",": CharClass.DELIM_SEP,
    }
    for code in range(ord("a"), ord("z") + 1):
        table[chr(code)] = CharClass.LETTER_OR_UNDER
    for code in range(ord("A"), ord("Z") + 1):
        table[chr(code)] = CharClass.LETTER_OR_UNDER
    for code in range(ord("1"), ord("9") + 1):
        table[chr(code)] = CharClass.NONZERO_DIGIT
    return table


_CHAR_MAP: dict[str, CharClass] = _build_char_map()


def classify_char(ch: str) -> CharClass:
    """Clasifica un carácter individual en tiempo O(1) sin utilizar expresiones regulares."""
    return _CHAR_MAP.get(ch, CharClass.OTHER)


# Matriz de transición δ(q, c) alineada con la Tabla 4.3.
TRANSITIONS: dict[tuple[DFAState, CharClass], DFAState] = {
    # q0: estado inicial
    (DFAState.Q0, CharClass.WHITESPACE): DFAState.Q0,
    (DFAState.Q0, CharClass.NEWLINE): DFAState.Q0,
    (DFAState.Q0, CharClass.LETTER_OR_UNDER): DFAState.Q1,
    (DFAState.Q0, CharClass.NONZERO_DIGIT): DFAState.Q2,
    (DFAState.Q0, CharClass.ZERO): DFAState.Q3,
    (DFAState.Q0, CharClass.EQ): DFAState.Q4,
    (DFAState.Q0, CharClass.REL_SIMPLE): DFAState.Q4,
    (DFAState.Q0, CharClass.ARIT_NO_SLASH): DFAState.Q6,
    (DFAState.Q0, CharClass.STAR): DFAState.Q6,
    (DFAState.Q0, CharClass.DELIM_LLAVE): DFAState.Q7,
    (DFAState.Q0, CharClass.DELIM_PAREN): DFAState.Q7,
    (DFAState.Q0, CharClass.DELIM_SEP): DFAState.Q7,
    (DFAState.Q0, CharClass.SLASH): DFAState.Q8,
    (DFAState.Q0, CharClass.BANG): DFAState.Q12,
    # q1: identificadores y palabras clave
    (DFAState.Q1, CharClass.LETTER_OR_UNDER): DFAState.Q1,
    (DFAState.Q1, CharClass.ZERO): DFAState.Q1,
    (DFAState.Q1, CharClass.NONZERO_DIGIT): DFAState.Q1,
    # q2: entero positivo [1-9][0-9]*
    (DFAState.Q2, CharClass.ZERO): DFAState.Q2,
    (DFAState.Q2, CharClass.NONZERO_DIGIT): DFAState.Q2,
    (DFAState.Q2, CharClass.DOT): DFAState.Q10,
    # q3: entero cero '0'
    (DFAState.Q3, CharClass.DOT): DFAState.Q10,
    # q4: '=', '<', '>' -> q5 al leer '='
    (DFAState.Q4, CharClass.EQ): DFAState.Q5,
    # q8: '/' -> q9 al leer '/' (comentario de línea)
    (DFAState.Q8, CharClass.SLASH): DFAState.Q9,
    # q10: punto decimal -> q11 al leer dígito
    (DFAState.Q10, CharClass.ZERO): DFAState.Q11,
    (DFAState.Q10, CharClass.NONZERO_DIGIT): DFAState.Q11,
    # q11: parte fraccionaria de número real
    (DFAState.Q11, CharClass.ZERO): DFAState.Q11,
    (DFAState.Q11, CharClass.NONZERO_DIGIT): DFAState.Q11,
    # q12: '!' -> q5 al leer '=' (de lo contrario L201)
    (DFAState.Q12, CharClass.EQ): DFAState.Q5,
}


# Tabla Hash O(1) para desambiguar identificadores de palabras reservadas (Tabla 3.2).
KEYWORDS: dict[str, TokenType] = {
    "actor": TokenType.KW_ACTOR,
    "propiedad": TokenType.KW_PROPIEDAD,
    "regla": TokenType.KW_REGLA,
    "si": TokenType.KW_SI,
    "sino": TokenType.KW_SINO,
    "entero": TokenType.TYPE_ENTERO,
    "real": TokenType.TYPE_REAL,
    "booleano": TokenType.TYPE_BOOL,
    "al_presionar": TokenType.EVT_SYS,
    "al_colisionar": TokenType.EVT_SYS,
    "al_iniciar": TokenType.EVT_SYS,
    "aplicar_impulso": TokenType.ACT_SYS,
    "destruir": TokenType.ACT_SYS,
    "mover": TokenType.ACT_SYS,
    "crear": TokenType.ACT_SYS,
    "verdadero": TokenType.LIT_BOOL,
    "falso": TokenType.LIT_BOOL,
}


def lookup_keyword(lexeme: str) -> TokenType:
    """Desambigua un identificador frente a palabras reservadas en tiempo O(1)."""
    return KEYWORDS.get(lexeme, TokenType.ID)


def _damerau_levenshtein(a: str, b: str) -> int:
    """Calcula la distancia Damerau-Levenshtein carácter por carácter (sin `re`)."""
    la, lb = len(a), len(b)
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j

    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(
                dp[i - 1][j] + 1,       # borrado
                dp[i][j - 1] + 1,       # inserción
                dp[i - 1][j - 1] + cost,  # sustitución
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, dp[i - 2][j - 2] + 1)  # transposición adyacente
            dp[i][j] = best
    return dp[la][lb]


def match_misspelled_keyword(lexeme: str) -> tuple[str, TokenType] | None:
    """Detecta palabras reservadas mal escritas evitando falsos positivos en `ID`."""
    if not lexeme or lexeme in KEYWORDS or lexeme.startswith("TECLA_"):
        return None

    lower = lexeme.lower()
    # 1. Coincidencia exacta ignorando mayúsculas/minúsculas (ej. ACTOR, Propiedad, Verdadero)
    if lower in KEYWORDS:
        return (lower, KEYWORDS[lower])

    # 2. Protege identificadores compuestos (en_suelo, actor_1) y nombres PascalCase (Jugador)
    if "_" in lexeme and not (lower.startswith("al_") or lower.startswith("aplicar_")):
        return None
    if lexeme[0].isupper():
        return None

    # 3. Palabra reservada corta ('si')
    if lower == "sii":
        return ("si", TokenType.KW_SI)
    if len(lower) < 3:
        return None

    # 4. Distancia Damerau-Levenshtein sobre palabras reservadas de longitud >= 4
    best_kw: str | None = None
    best_dist = 99
    for kw in KEYWORDS:
        if len(kw) < 4:
            continue
        max_dist = 2 if len(kw) >= 8 else 1
        if abs(len(lower) - len(kw)) > max_dist:
            continue
        dist = _damerau_levenshtein(lower, kw)
        if dist <= max_dist:
            similarity = 1.0 - (dist / max(len(lower), len(kw)))
            if (len(kw) < 8 or similarity >= 0.75) and dist < best_dist:
                best_dist = dist
                best_kw = kw

    if best_kw is not None:
        return (best_kw, KEYWORDS[best_kw])
    return None
