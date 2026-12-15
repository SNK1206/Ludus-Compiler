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
