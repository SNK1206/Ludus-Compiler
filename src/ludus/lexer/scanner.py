"""Motor del Autómata Finito Determinista (AFD) con Maximal Munch y retract().

Nota pedagógica: este módulo NO utiliza el módulo `re` (expresiones regulares);
implementa carácter por carácter la quíntupla M = (Q, Σ, δ, q0, F) de la Tabla 4.3.
"""

from dataclasses import dataclass

from ludus.core.errors import (
    LexicalError,
    isolated_bang_error,
    leading_zero_error,
    malformed_real_error,
    misspelled_keyword_error,
    unclosed_block_comment,
    unexpected_char_error,
)
from ludus.core.tokens import Token, TokenType
from ludus.lexer.dfa_table import (
    TRANSITIONS,
    CharClass,
    DFAState,
    classify_char,
    lookup_keyword,
    match_misspelled_keyword,
)


@dataclass(frozen=True, slots=True)
class TokenTrace:
    """Asocia un token emitido con su estado final y la traza de transiciones δ(q, c)."""

    token: Token
    transitions: tuple[str, ...]
    final_state: str = "q0"


class Lexer:
    """Escáner léxico determinista con puntero forward y operación retract()."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.lexeme_begin = 0
        self.forward = 0
        self.line = 1
        self.column = 1
        self.token_line = 1
        self.token_column = 1
        self._trace_enabled = False
        self._current_trace: list[str] = []
        self._last_state: DFAState = DFAState.Q0
        self._recover_mode = False
        self._recovery_errors: list[LexicalError] | None = None

    def _record(self, step: str) -> None:
        if self._trace_enabled:
            self._current_trace.append(step)

    def _record_transition(self, src: str, ch: str, dst: str) -> None:
        if self._trace_enabled:
            self._current_trace.append(f"{src} --({ch!r})--> {dst}")

    def _peek(self) -> str:
        """Retorna el carácter actual bajo `forward` sin consumirlo (o '' si EOF)."""
        if self.forward >= self.length:
            return ""
        return self.source[self.forward]

    def _advance(self) -> str:
        """Consume el carácter bajo `forward` y actualiza línea/columna."""
        if self.forward >= self.length:
            return ""
        ch = self.source[self.forward]
        self.forward += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def retract(self) -> None:
        """Retrocede el puntero `forward` un carácter (Maximal Munch)."""
        if self.forward <= 0:
            return
        self.forward -= 1
        ch = self.source[self.forward]
        if ch == "\n":
            self.line -= 1
            prev_nl = self.source.rfind("\n", 0, self.forward)
            self.column = (self.forward - prev_nl) if prev_nl != -1 else self.forward + 1
        else:
            self.column -= 1
        self._record("retract()")

    def _current_lexeme(self) -> str:
        return self.source[self.lexeme_begin : self.forward]

    def _make_token(self, token_type: TokenType) -> Token:
        return Token(
            type=token_type,
            lexeme=self._current_lexeme(),
            line=self.token_line,
            column=self.token_column,
        )

    def _skip_line_comment(self) -> None:
        """Estado q9: consume comentario de línea // hasta salto de línea o EOF."""
        while True:
            ch = self._advance()
            if ch == "" or ch == "\n":
                break

    def _skip_block_comment(self, start_line: int, start_col: int) -> None:
        """Extensión desde q8 al leer '*': consume /* ... */ o lanza error L001."""
        saw_star = False
        while True:
            ch = self._advance()
            if ch == "":
                raise unclosed_block_comment(start_line, start_col)
            if saw_star and ch == "/":
                return
            saw_star = ch == "*"

    def _scan_identifier(self) -> Token:
        """Estado q1: reconoce identificador y desambigua palabra clave en O(1)."""
        self._last_state = DFAState.Q1
        while True:
            ch = self._advance()
            cclass = classify_char(ch)
            if (DFAState.Q1, cclass) not in TRANSITIONS:
                if ch != "":
                    self.retract()
                break
            self._record_transition("q1", ch, "q1")
        lexeme = self._current_lexeme()
        tok_type = lookup_keyword(lexeme)
        if tok_type == TokenType.ID:
            misspelled = match_misspelled_keyword(lexeme)
            if misspelled is not None:
                expected_kw, expected_type = misspelled
                err = misspelled_keyword_error(
                    lexeme, expected_kw, self.token_line, self.token_column
                )
                if self._recover_mode and self._recovery_errors is not None:
                    self._recovery_errors.append(err)
                    return Token(
                        type=expected_type,
                        lexeme=expected_kw,
                        line=self.token_line,
                        column=self.token_column,
                    )
                raise err
        return self._make_token(tok_type)

    def _scan_number(self, start_state: DFAState) -> Token:
        """Estados q2 (entero > 0), q3 (cero), q10 ('.') y q11 (real)."""
        state = start_state
        while True:
            ch = self._advance()
            cclass = classify_char(ch)

            if state == DFAState.Q3 and cclass in (CharClass.ZERO, CharClass.NONZERO_DIGIT):
                while classify_char(self._peek()) in (CharClass.ZERO, CharClass.NONZERO_DIGIT):
                    self._advance()
                raise leading_zero_error(
                    self._current_lexeme(), self.token_line, self.token_column
                )

            next_state = TRANSITIONS.get((state, cclass))
            if next_state is not None:
                self._record_transition(state.value, ch, next_state.value)
                state = next_state
                continue

            if state == DFAState.Q10:
                if ch != "":
                    self.retract()
                raise malformed_real_error(
                    self._current_lexeme(), self.token_line, self.token_column
                )

            if ch != "":
                self.retract()
            break

        self._last_state = state
        if state == DFAState.Q11:
            return self._make_token(TokenType.LIT_REAL)
        return self._make_token(TokenType.LIT_INT)

    def _scan_q4(self, first_char: str) -> Token:
        """Estado q4 (=, <, >) -> q5 (==, <=, >=) mediante Maximal Munch y retract()."""
        nxt = self._advance()
        if TRANSITIONS.get((DFAState.Q4, classify_char(nxt))) == DFAState.Q5:
            self._record_transition("q4", nxt, "q5")
            self._last_state = DFAState.Q5
            return self._make_token(TokenType.OP_REL)
        if nxt != "":
            self.retract()
        self._last_state = DFAState.Q4
        if first_char == "=":
            return self._make_token(TokenType.OP_ASIG)
        return self._make_token(TokenType.OP_REL)

    def _scan_q12(self) -> Token:
        """Estado q12 ('!'): exige '=' para ir a q5 ('!='), si no lanza L201."""
        nxt = self._advance()
        if TRANSITIONS.get((DFAState.Q12, classify_char(nxt))) == DFAState.Q5:
            self._record_transition("q12", nxt, "q5")
            self._last_state = DFAState.Q5
            return self._make_token(TokenType.OP_REL)
        if nxt != "":
            self.retract()
        raise isolated_bang_error(self.token_line, self.token_column)

    def next_token(self) -> Token:
        """Ejecuta el AFD desde q0 hasta aceptar un token o alcanzar EOF."""
        while True:
            self.lexeme_begin = self.forward
            self.token_line = self.line
            self.token_column = self.column
            if self._trace_enabled:
                self._current_trace = []
            self._last_state = DFAState.Q0

            ch = self._advance()
            cclass = classify_char(ch)

            if cclass == CharClass.EOF:
                self._record("q0 --(EOF)--> EOF")
                return Token(TokenType.EOF, "", self.line, self.column)

            next_state = TRANSITIONS.get((DFAState.Q0, cclass))

            if next_state == DFAState.Q0:
                continue
            if next_state is not None:
                self._record_transition("q0", ch, next_state.value)

            if next_state == DFAState.Q1:
                return self._scan_identifier()
            if next_state in (DFAState.Q2, DFAState.Q3):
                return self._scan_number(next_state)
            if next_state == DFAState.Q4:
                return self._scan_q4(ch)
            if next_state == DFAState.Q6:
                self._last_state = DFAState.Q6
                return self._make_token(TokenType.OP_ARIT)
            if next_state == DFAState.Q7:
                self._last_state = DFAState.Q7
                if cclass == CharClass.DELIM_LLAVE:
                    return self._make_token(TokenType.DELIM_LLAVE)
                if cclass == CharClass.DELIM_PAREN:
                    return self._make_token(TokenType.DELIM_PAREN)
                return self._make_token(TokenType.DELIM_SEP)
            if next_state == DFAState.Q8:
                nxt = self._advance()
                nxt_class = classify_char(nxt)
                if TRANSITIONS.get((DFAState.Q8, nxt_class)) == DFAState.Q9:
                    self._skip_line_comment()
                    continue
                if nxt_class == CharClass.STAR:
                    self._skip_block_comment(self.token_line, self.token_column)
                    continue
                if nxt != "":
                    self.retract()
                self._last_state = DFAState.Q8
                return self._make_token(TokenType.OP_ARIT)
            if next_state == DFAState.Q12:
                return self._scan_q12()

            raise unexpected_char_error(ch, self.token_line, self.token_column)

    def _scan_all(
        self, *, trace: bool, recover: bool
    ) -> tuple[list[Token], list[TokenTrace], list[LexicalError]]:
        """Motor unificado de escaneo con soporte opcional de traza δ(q, c) y Modo Pánico."""
        prev = self._trace_enabled
        prev_recover = self._recover_mode
        prev_errs = self._recovery_errors
        self._trace_enabled = trace
        self._recover_mode = recover
        tokens: list[Token] = []
        traces: list[TokenTrace] = []
        errors: list[LexicalError] = []
        self._recovery_errors = errors if recover else None
        try:
            while True:
                pos_before = self.forward
                try:
                    tok = self.next_token()
                except LexicalError as exc:
                    if not recover:
                        raise
                    errors.append(exc)
                    if self.forward == pos_before and self.forward < self.length:
                        self._advance()
                    continue

                if trace:
                    final = "EOF" if tok.type == TokenType.EOF else self._last_state.value
                    traces.append(
                        TokenTrace(
                            token=tok,
                            transitions=tuple(self._current_trace),
                            final_state=final,
                        )
                    )
                else:
                    tokens.append(tok)

                if tok.type == TokenType.EOF:
                    return (tokens, traces, errors)
        finally:
            self._trace_enabled = prev
            self._recover_mode = prev_recover
            self._recovery_errors = prev_errs

    def tokenize(self) -> list[Token]:
        """Escanea todo el código fuente y retorna la lista completa de tokens (incluye EOF)."""
        tokens, _, _ = self._scan_all(trace=False, recover=False)
        return tokens

    def tokenize_with_trace(self) -> list[TokenTrace]:
        """Escanea el código fuente registrando la secuencia de estados δ(q, c) por token."""
        _, traces, _ = self._scan_all(trace=True, recover=False)
        return traces

    def tokenize_with_recovery(self) -> tuple[list[Token], list[LexicalError]]:
        """Escanea en Modo Pánico recopilando múltiples errores léxicos sin abortar."""
        tokens, _, errors = self._scan_all(trace=False, recover=True)
        return (tokens, errors)

    def tokenize_with_trace_and_recovery(
        self,
    ) -> tuple[list[TokenTrace], list[LexicalError]]:
        """Escanea con traza δ(q, c) y Modo Pánico léxico para el IDE."""
        _, traces, errors = self._scan_all(trace=True, recover=True)
        return (traces, errors)


def tokenize(source: str) -> list[Token]:
    """Función auxiliar de conveniencia para tokenizar una cadena fuente."""
    return Lexer(source).tokenize()


def tokenize_with_trace(source: str) -> list[TokenTrace]:
    """Función auxiliar de conveniencia para tokenizar con traza del AFD."""
    return Lexer(source).tokenize_with_trace()


def tokenize_with_recovery(source: str) -> tuple[list[Token], list[LexicalError]]:
    """Función auxiliar para tokenizar recopilando múltiples errores léxicos."""
    return Lexer(source).tokenize_with_recovery()


def tokenize_with_trace_and_recovery(
    source: str,
) -> tuple[list[TokenTrace], list[LexicalError]]:
    """Función auxiliar para tokenizar con traza AFD y recuperación léxica."""
    return Lexer(source).tokenize_with_trace_and_recovery()
