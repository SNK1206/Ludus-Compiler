"""Definición de los 20 tokens oficiales (más EOF) y estructura Token de Ludus-DSL."""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Tipos de tokens oficiales según la Tabla 3.2 de la especificación formal."""

    # Palabras Reservadas (5)
    KW_ACTOR = auto()       # actor
    KW_PROPIEDAD = auto()   # propiedad
    KW_REGLA = auto()       # regla
    KW_SI = auto()          # si
    KW_SINO = auto()        # sino

    # Tipos de Dato (3)
    TYPE_ENTERO = auto()    # entero
    TYPE_REAL = auto()      # real
    TYPE_BOOL = auto()      # booleano

    # Dominio (2)
    EVT_SYS = auto()        # al_presionar, al_colisionar, al_iniciar
    ACT_SYS = auto()        # aplicar_impulso, destruir, mover, crear

    # Identificadores y Literales (4)
    ID = auto()             # letra · (letra | digito)*
    LIT_INT = auto()        # 0 | (no_cero · digito*)
    LIT_REAL = auto()       # (0 | no_cero · digito*) · '.' · digito+
    LIT_BOOL = auto()       # verdadero | falso

    # Operadores (3)
    OP_REL = auto()         # ==, !=, <, >, <=, >=
    OP_ASIG = auto()        # =
    OP_ARIT = auto()        # +, -, *, /

    # Delimitadores y Fin de Archivo (4)
    DELIM_LLAVE = auto()    # {, }
    DELIM_PAREN = auto()    # (, )
    DELIM_SEP = auto()      # :, ;, ,
    EOF = auto()            # Fin de archivo


@dataclass(frozen=True, slots=True)
class Token:
    """Representa un token léxico con su posición exacta en el código fuente."""

    type: TokenType
    lexeme: str
    line: int
    column: int

    def __str__(self) -> str:
        return f"Token({self.type.name}, {self.lexeme!r}, L{self.line}:C{self.column})"


TOKEN_PATTERNS: dict[TokenType, str] = {
    TokenType.KW_ACTOR: "KW_ACTOR: actor",
    TokenType.KW_PROPIEDAD: "KW_PROPIEDAD: propiedad",
    TokenType.KW_REGLA: "KW_REGLA: regla",
    TokenType.KW_SI: "KW_SI: si",
    TokenType.KW_SINO: "KW_SINO: sino",
    TokenType.TYPE_ENTERO: "TYPE_ENTERO: entero",
    TokenType.TYPE_REAL: "TYPE_REAL: real",
    TokenType.TYPE_BOOL: "TYPE_BOOL: booleano",
    TokenType.EVT_SYS: "EVT_SYS: al_iniciar | al_presionar | al_colisionar",
    TokenType.ACT_SYS: "ACT_SYS: aplicar_impulso | destruir | mover | crear",
    TokenType.ID: "ID: [a-zA-Z_][a-zA-Z0-9_]*",
    TokenType.LIT_INT: "LIT_INT: 0 | [1-9][0-9]*",
    TokenType.LIT_REAL: "LIT_REAL: (0 | [1-9][0-9]*).[0-9]+",
    TokenType.LIT_BOOL: "LIT_BOOL: verdadero | falso",
    TokenType.OP_REL: "OP_REL: == | != | < | <= | > | >=",
    TokenType.OP_ASIG: "OP_ASIG: =",
    TokenType.OP_ARIT: "OP_ARIT: + | - | * | /",
    TokenType.DELIM_LLAVE: "DELIM_LLAVE: { | }",
    TokenType.DELIM_PAREN: "DELIM_PAREN: ( | )",
    TokenType.DELIM_SEP: "DELIM_SEP: : | ; | ,",
    TokenType.EOF: "EOF: <fin de archivo>",
}


def token_pattern_for(token_type: TokenType) -> str:
    """Retorna el patrón formal legible asociado a un `TokenType`."""
    return TOKEN_PATTERNS.get(token_type, token_type.name)
