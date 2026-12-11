"""Analizador Sintáctico Descendente Recursivo con soporte de recuperación en Modo Pánico."""

from ludus.core.errors import SyntaxErrorLudus
from ludus.core.tokens import Token, TokenType
from ludus.parser.ast_nodes import (
    AccionNode,
    ActorNode,
    AsignacionNode,
    BinOpNode,
    CondicionalNode,
    ExprNode,
    IdentifierNode,
    LiteralNode,
    ProgramNode,
    PropiedadNode,
    ReglaNode,
    StmtNode,
    UnaryOpNode,
)

_TYPE_TOKENS: frozenset[TokenType] = frozenset(
    {TokenType.TYPE_ENTERO, TokenType.TYPE_REAL, TokenType.TYPE_BOOL}
)


class Parser:
    """Parser descendente recursivo que transforma tokens en un AST."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0
        self.errors: list[SyntaxErrorLudus] = []
        self._recovering = False

    def _current(self) -> Token:
        if self.pos >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def _match(self, token_type: TokenType, lexeme: str | None = None) -> bool:
        tok = self._current()
        if tok.type != token_type:
            return False
        return lexeme is None or tok.lexeme == lexeme

    def _expect(self, token_type: TokenType, lexeme: str | None = None, msg: str = "") -> Token:
        tok = self._current()
        if tok.type != token_type or (lexeme is not None and tok.lexeme != lexeme):
            expected = f"'{lexeme}'" if lexeme is not None else token_type.name
            detail = msg or f"Se esperaba {expected}, pero se encontró {tok.lexeme!r}."
            raise SyntaxErrorLudus("S001", detail, tok.line, tok.column)
        return self._advance()

    def _synchronize(
        self,
        stop_types: frozenset[TokenType] | None = None,
        *,
        stop_on_semicolon: bool = True,
        stop_on_rbrace: bool = True,
    ) -> None:
        """Modo Pánico: avanza hasta encontrar un punto de sincronización seguro."""
        targets = (
            stop_types
            if stop_types is not None
            else frozenset({TokenType.KW_PROPIEDAD, TokenType.KW_REGLA, TokenType.KW_ACTOR})
        )
        while not self._match(TokenType.EOF):
            tok = self._current()
            if stop_on_semicolon and tok.type == TokenType.DELIM_SEP and tok.lexeme == ";":
                self._advance()
                return
            if stop_on_rbrace and tok.type == TokenType.DELIM_LLAVE and tok.lexeme == "}":
                return
            if tok.type in targets:
                return
            self._advance()

    def parse(self) -> ProgramNode:
        """Regla inicial: `Programa -> Actor+` (detiene en el primer error)."""
        self._recovering = False
        self.errors = []
        first = self._current()
        actors: list[ActorNode] = []
        while not self._match(TokenType.EOF):
            actors.append(self._parse_actor())
        if not actors:
            raise SyntaxErrorLudus(
                "S002",
                "El programa debe declarar al menos un 'actor'.",
                first.line,
                first.column,
            )
        return ProgramNode(line=first.line, column=first.column, actors=tuple(actors))

    def parse_with_recovery(self) -> tuple[ProgramNode | None, list[SyntaxErrorLudus]]:
        """Ejecuta el análisis sintáctico recopilando múltiples errores en Modo Pánico."""
        self._recovering = True
        self.errors = []
        self.pos = 0
        first = self._current()
        actors: list[ActorNode] = []

        while not self._match(TokenType.EOF):
            pos_before = self.pos
            try:
                actors.append(self._parse_actor())
            except SyntaxErrorLudus as exc:
                self.errors.append(exc)
                self._synchronize(
                    frozenset({TokenType.KW_ACTOR}),
                    stop_on_semicolon=False,
                    stop_on_rbrace=False,
                )
                if self.pos == pos_before and not self._match(TokenType.EOF):
                    self._advance()

        if not actors and not self.errors:
            self.errors.append(
                SyntaxErrorLudus(
                    "S002",
                    "El programa debe declarar al menos un 'actor'.",
                    first.line,
                    first.column,
                )
            )

        if self.errors:
            return (None, list(self.errors))
        return (ProgramNode(line=first.line, column=first.column, actors=tuple(actors)), [])

    def _parse_actor(self) -> ActorNode:
        """`Actor -> 'actor' ID '{' Propiedad* Regla* '}'`."""
        kw = self._expect(TokenType.KW_ACTOR, msg="Se esperaba la palabra clave 'actor'.")
        name_tok = self._expect(TokenType.ID, msg="Se esperaba el nombre del actor.")
        self._expect(TokenType.DELIM_LLAVE, "{")

        properties: list[PropiedadNode] = []
        rules: list[ReglaNode] = []

        while not self._match(TokenType.DELIM_LLAVE, "}"):
            if self._match(TokenType.EOF):
                raise SyntaxErrorLudus(
                    "S003",
                    f"Bloque del actor '{name_tok.lexeme}' sin cerrar con '}}'.",
                    kw.line,
                    kw.column,
                )
            pos_before = self.pos
            try:
                if self._match(TokenType.KW_PROPIEDAD):
                    if rules:
                        tok = self._advance()
                        raise SyntaxErrorLudus(
                            "S009",
                            "Las propiedades deben declararse antes de las reglas del actor.",
                            tok.line,
                            tok.column,
                        )
                    properties.append(self._parse_propiedad())
                elif self._match(TokenType.KW_REGLA):
                    rules.append(self._parse_regla())
                else:
                    tok = self._current()
                    raise SyntaxErrorLudus(
                        "S004",
                        f"Se esperaba 'propiedad' o 'regla' dentro del actor, no {tok.lexeme!r}.",
                        tok.line,
                        tok.column,
                    )
            except SyntaxErrorLudus as exc:
                if not self._recovering:
                    raise
                self.errors.append(exc)
                self._synchronize()
                if self._match(TokenType.KW_ACTOR):
                    break
                if self.pos == pos_before and not self._match(TokenType.EOF):
                    self._advance()

        if self._match(TokenType.DELIM_LLAVE, "}"):
            self._advance()
        elif not self._recovering:
            raise SyntaxErrorLudus(
                "S003",
                f"Bloque del actor '{name_tok.lexeme}' sin cerrar con '}}'.",
                kw.line,
                kw.column,
            )

        return ActorNode(
            line=kw.line,
            column=kw.column,
            name=name_tok.lexeme,
            properties=tuple(properties),
            rules=tuple(rules),
        )

    def _parse_propiedad(self) -> PropiedadNode:
        """`Propiedad -> 'propiedad' ID ':' Tipo '=' Expr ';'`."""
        kw = self._expect(TokenType.KW_PROPIEDAD)
        name_tok = self._expect(TokenType.ID, msg="Se esperaba nombre de propiedad.")
        self._expect(TokenType.DELIM_SEP, ":")

        type_tok = self._current()
        if type_tok.type not in _TYPE_TOKENS:
            raise SyntaxErrorLudus(
                "S001",
                "Se esperaba tipo ('entero', 'real' o 'booleano').",
                type_tok.line,
                type_tok.column,
            )
        self._advance()

        self._expect(TokenType.OP_ASIG, "=")
        value = self._parse_expr()
        self._expect(TokenType.DELIM_SEP, ";")
        return PropiedadNode(
            line=kw.line,
            column=kw.column,
            data_type=type_tok.lexeme,
            name=name_tok.lexeme,
            initial_value=value,
        )

    def _parse_regla(self) -> ReglaNode:
        """`Regla -> 'regla' EVT_SYS ['(' [ID] ')'] Bloque`."""
        kw = self._expect(TokenType.KW_REGLA)
        evt_tok = self._expect(TokenType.EVT_SYS, msg="Se esperaba un evento del sistema.")
        event_arg: str | None = None

        if self._match(TokenType.DELIM_PAREN, "("):
            self._advance()
            if not self._match(TokenType.DELIM_PAREN, ")"):
                if not self._match(TokenType.ID):
                    tok = self._current()
                    raise SyntaxErrorLudus(
                        "S005",
                        f"Parámetro de evento inválido: {tok.lexeme!r}.",
                        tok.line,
                        tok.column,
                    )
                event_arg = self._advance().lexeme
            self._expect(TokenType.DELIM_PAREN, ")")

        body = self._parse_block()
        return ReglaNode(
            line=kw.line,
            column=kw.column,
            event_name=evt_tok.lexeme,
            event_arg=event_arg,
            body=body,
        )

    def _parse_block(self) -> tuple[StmtNode, ...]:
        """`'{' Sentencia* '}'`."""
        open_brace = self._expect(TokenType.DELIM_LLAVE, "{")
        stmts: list[StmtNode] = []
        while not self._match(TokenType.DELIM_LLAVE, "}"):
            if self._match(TokenType.EOF):
                raise SyntaxErrorLudus(
                    "S006",
                    "Bloque '{' sin cerrar antes del fin de archivo.",
                    open_brace.line,
                    open_brace.column,
                )
            if self._recovering and self._current().type in (
                TokenType.KW_PROPIEDAD,
                TokenType.KW_REGLA,
                TokenType.KW_ACTOR,
            ):
                raise SyntaxErrorLudus(
                    "S006",
                    "Falta '}' de cierre antes de la siguiente declaración.",
                    self._current().line,
                    self._current().column,
                )
            pos_before = self.pos
            try:
                stmts.append(self._parse_stmt())
            except SyntaxErrorLudus as exc:
                if not self._recovering:
                    raise
                self.errors.append(exc)
                self._synchronize()
                if self._match(TokenType.DELIM_LLAVE, "}"):
                    break
                if self._current().type in (
                    TokenType.KW_PROPIEDAD,
                    TokenType.KW_REGLA,
                    TokenType.KW_ACTOR,
                ):
                    return tuple(stmts)
                if self.pos == pos_before and not self._match(TokenType.EOF):
                    self._advance()

        self._expect(TokenType.DELIM_LLAVE, "}")
        return tuple(stmts)

    def _parse_stmt(self) -> StmtNode:
        """`Sentencia -> Si | Asignacion | Accion`."""
        if self._match(TokenType.KW_SI):
            return self._parse_condicional()
        if self._match(TokenType.ACT_SYS):
            return self._parse_accion()
        if self._match(TokenType.ID):
            return self._parse_asignacion()

        tok = self._current()
        raise SyntaxErrorLudus(
            "S007",
            f"Sentencia inesperada: {tok.lexeme!r}.",
            tok.line,
            tok.column,
        )

    def _parse_condicional(self) -> CondicionalNode:
        """`Si -> 'si' '(' Expr ')' Bloque ['sino' Bloque]`."""
        kw = self._expect(TokenType.KW_SI)
        self._expect(TokenType.DELIM_PAREN, "(")
        condition = self._parse_expr()
        self._expect(TokenType.DELIM_PAREN, ")")
        then_body = self._parse_block()
        else_body: tuple[StmtNode, ...] = ()
        if self._match(TokenType.KW_SINO):
            self._advance()
            else_body = self._parse_block()
        return CondicionalNode(
            line=kw.line,
            column=kw.column,
            condition=condition,
            then_body=then_body,
            else_body=else_body,
        )

    def _parse_asignacion(self) -> AsignacionNode:
        """`Asignacion -> ID '=' Expr ';'`."""
        target_tok = self._expect(TokenType.ID)
        self._expect(TokenType.OP_ASIG, "=")
        value = self._parse_expr()
        self._expect(TokenType.DELIM_SEP, ";")
        return AsignacionNode(
            line=target_tok.line,
            column=target_tok.column,
            target=target_tok.lexeme,
            value=value,
        )

    def _parse_accion(self) -> AccionNode:
        """`Accion -> ACT_SYS '(' [Expr (',' Expr)*] ')' ';'`."""
        act_tok = self._expect(TokenType.ACT_SYS)
        self._expect(TokenType.DELIM_PAREN, "(")
        args: list[ExprNode] = []
        if not self._match(TokenType.DELIM_PAREN, ")"):
            args.append(self._parse_expr())
            while self._match(TokenType.DELIM_SEP, ","):
                self._advance()
                args.append(self._parse_expr())
        self._expect(TokenType.DELIM_PAREN, ")")
        self._expect(TokenType.DELIM_SEP, ";")
        return AccionNode(
            line=act_tok.line,
            column=act_tok.column,
            action_name=act_tok.lexeme,
            args=tuple(args),
        )

    def _parse_expr(self) -> ExprNode:
        return self._parse_equality()

    def _parse_equality(self) -> ExprNode:
        expr = self._parse_comparison()
        while self._match(TokenType.OP_REL, "==") or self._match(TokenType.OP_REL, "!="):
            op_tok = self._advance()
            right = self._parse_comparison()
            expr = BinOpNode(
                line=op_tok.line, column=op_tok.column, left=expr, op=op_tok.lexeme, right=right
            )
        return expr

    def _parse_comparison(self) -> ExprNode:
        expr = self._parse_term()
        while self._current().type == TokenType.OP_REL and self._current().lexeme in (
            "<",
            "<=",
            ">",
            ">=",
        ):
            op_tok = self._advance()
            right = self._parse_term()
            expr = BinOpNode(
                line=op_tok.line, column=op_tok.column, left=expr, op=op_tok.lexeme, right=right
            )
        return expr

    def _parse_term(self) -> ExprNode:
        expr = self._parse_factor()
        while self._current().type == TokenType.OP_ARIT and self._current().lexeme in ("+", "-"):
            op_tok = self._advance()
            right = self._parse_factor()
            expr = BinOpNode(
                line=op_tok.line, column=op_tok.column, left=expr, op=op_tok.lexeme, right=right
            )
        return expr

    def _parse_factor(self) -> ExprNode:
        expr = self._parse_unary()
        while self._current().type == TokenType.OP_ARIT and self._current().lexeme in ("*", "/"):
            op_tok = self._advance()
            right = self._parse_unary()
            expr = BinOpNode(
                line=op_tok.line, column=op_tok.column, left=expr, op=op_tok.lexeme, right=right
            )
        return expr

    def _parse_unary(self) -> ExprNode:
        if self._match(TokenType.OP_ARIT, "-"):
            op_tok = self._advance()
            operand = self._parse_unary()
            return UnaryOpNode(
                line=op_tok.line, column=op_tok.column, op=op_tok.lexeme, operand=operand
            )
        return self._parse_primary()

    def _parse_primary(self) -> ExprNode:
        tok = self._current()
        if tok.type == TokenType.LIT_INT:
            self._advance()
            return LiteralNode(tok.line, tok.column, int(tok.lexeme), "entero")
        if tok.type == TokenType.LIT_REAL:
            self._advance()
            return LiteralNode(tok.line, tok.column, float(tok.lexeme), "real")
        if tok.type == TokenType.LIT_BOOL:
            self._advance()
            return LiteralNode(tok.line, tok.column, tok.lexeme == "verdadero", "booleano")
        if tok.type == TokenType.ID:
            self._advance()
            return IdentifierNode(tok.line, tok.column, tok.lexeme)
        if self._match(TokenType.DELIM_PAREN, "("):
            self._advance()
            expr = self._parse_expr()
            self._expect(TokenType.DELIM_PAREN, ")")
            return expr

        raise SyntaxErrorLudus(
            "S008",
            f"Expresión inválida cerca de {tok.lexeme!r}.",
            tok.line,
            tok.column,
        )


def parse(tokens: list[Token]) -> ProgramNode:
    """Función auxiliar para construir el AST a partir de una lista de tokens."""
    return Parser(tokens).parse()


def parse_with_recovery(tokens: list[Token]) -> tuple[ProgramNode | None, list[SyntaxErrorLudus]]:
    """Función auxiliar para analizar tokens recopilando múltiples errores sintácticos."""
    return Parser(tokens).parse_with_recovery()
