"""Excepciones y códigos de error oficiales de análisis léxico y sintáctico."""


class LudusError(Exception):
    """Excepción base para todos los errores de compilación en Ludus-DSL."""

    def __init__(self, code: str, message: str, line: int = 0, column: int = 0) -> None:
        self.code = code
        self.message = message
        self.line = line
        self.column = column
        loc = f"Línea {line}, Columna {column}" if line > 0 else "Posición desconocida"
        super().__init__(f"[{code}] {loc}: {message}")


class LexicalError(LudusError):
    """Error durante el análisis léxico (AFD)."""


class SyntaxErrorLudus(LudusError):
    """Error durante el análisis sintáctico (Parser Descendente Recursivo).

    Códigos estandarizados:
    - S001: Token inesperado o faltante.
    - S002: Programa vacío (sin actores).
    - S003: Bloque de actor sin cerrar.
    - S004: Declaración inválida dentro de actor.
    - S005: Parámetro de evento inválido en regla.
    - S006: Bloque '{' sin cerrar.
    - S007: Sentencia inesperada.
    - S008: Expresión inválida.
    - S009: Propiedad declarada después de una regla.
    """


def unclosed_block_comment(line: int, column: int) -> LexicalError:
    """Error L001: Comentario de bloque /* sin cerrar antes del fin de archivo."""
    return LexicalError(
        "L001",
        "Comentario de bloque '/*' sin cerrar antes del fin de archivo.",
        line,
        column,
    )


def leading_zero_error(lexeme: str, line: int, column: int) -> LexicalError:
    """Error L002: Entero con ceros a la izquierda no permitido (ej. 05)."""
    return LexicalError(
        "L002",
        f"Literal numérico inválido '{lexeme}': no se permiten ceros a la izquierda.",
        line,
        column,
    )


def malformed_real_error(lexeme: str, line: int, column: int) -> LexicalError:
    """Error L003: Número real mal formado (ej. 5. sin dígitos decimales)."""
    return LexicalError(
        "L003",
        f"Número real mal formado '{lexeme}': se esperaba al menos un dígito tras el punto.",
        line,
        column,
    )


def isolated_bang_error(line: int, column: int) -> LexicalError:
    """Error L201: Operador '!' aislado (debe ser '!=')."""
    return LexicalError(
        "L201",
        "Carácter '!' aislado no válido; se esperaba '=' para formar '!='.",
        line,
        column,
    )


def unexpected_char_error(char: str, line: int, column: int) -> LexicalError:
    """Error L203: Carácter no reconocido por el alfabeto del lenguaje."""
    return LexicalError(
        "L203",
        f"Carácter inesperado o no reconocido: {char!r}.",
        line,
        column,
    )


def misspelled_keyword_error(
    lexeme: str, suggestion: str, line: int, column: int
) -> LexicalError:
    """Error L004: Palabra reservada mal escrita detectada tras estado q1."""
    return LexicalError(
        "L004",
        f"Palabra reservada mal escrita '{lexeme}'. ¿Quisiste escribir '{suggestion}'?",
        line,
        column,
    )


def filter_cascade_syntax_errors(
    lexical_errors: list[LexicalError],
    syntax_errors: list[SyntaxErrorLudus],
) -> list[SyntaxErrorLudus]:
    """Descarta errores sintácticos en cascada causados por tokens omitidos en el lexer.

    Los errores léxicos distintos de ``L004`` omiten el lexema inválido del flujo de tokens,
    por lo que cualquier error sintáctico en esa misma línea es un efecto colateral.
    ``L004`` sí emite el token recuperado, por lo que su línea sigue siendo verificable.
    Además, cuando hay errores léxicos se descarta ``S002`` (programa vacío).
    """
    if not lexical_errors:
        return syntax_errors
    dropped_token_lines = {err.line for err in lexical_errors if err.code != "L004"}
    return [
        err
        for err in syntax_errors
        if err.code != "S002" and err.line not in dropped_token_lines
    ]
