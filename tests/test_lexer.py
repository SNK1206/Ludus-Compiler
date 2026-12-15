"""Pruebas unitarias para el analizador léxico AFD (Tabla 3.2 y Tabla 4.3, sin re)."""

import unittest
from pathlib import Path

from ludus.core.errors import LexicalError
from ludus.core.tokens import TokenType
from ludus.lexer.dfa_table import (
    ACCEPTING_STATES,
    TRANSITIONS,
    CharClass,
    DFAState,
    lookup_keyword,
)
from ludus.lexer.scanner import (
    TokenTrace,
    tokenize,
    tokenize_with_recovery,
    tokenize_with_trace,
    tokenize_with_trace_and_recovery,
)


class TestLexer(unittest.TestCase):
    def test_official_token_types_count(self) -> None:
        # 20 tokens oficiales de la Tabla 3.2 + EOF
        self.assertEqual(len(TokenType), 21)

    def test_dfa_states_and_transitions_match_table_4_3(self) -> None:
        self.assertEqual(len(DFAState), 13)
        self.assertEqual([s.value for s in DFAState], [f"q{i}" for i in range(13)])

        # Estados no finales: q0, q10 ('.'), q12 ('!')
        self.assertNotIn(DFAState.Q0, ACCEPTING_STATES)
        self.assertNotIn(DFAState.Q10, ACCEPTING_STATES)
        self.assertNotIn(DFAState.Q12, ACCEPTING_STATES)
        self.assertEqual(len(ACCEPTING_STATES), 10)

        # Transiciones clave de la Tabla 4.3
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.LETTER_OR_UNDER)], DFAState.Q1)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.NONZERO_DIGIT)], DFAState.Q2)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.ZERO)], DFAState.Q3)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.EQ)], DFAState.Q4)
        self.assertEqual(TRANSITIONS[(DFAState.Q4, CharClass.EQ)], DFAState.Q5)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.ARIT_NO_SLASH)], DFAState.Q6)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.DELIM_LLAVE)], DFAState.Q7)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.SLASH)], DFAState.Q8)
        self.assertEqual(TRANSITIONS[(DFAState.Q8, CharClass.SLASH)], DFAState.Q9)
        self.assertEqual(TRANSITIONS[(DFAState.Q2, CharClass.DOT)], DFAState.Q10)
        self.assertEqual(TRANSITIONS[(DFAState.Q3, CharClass.DOT)], DFAState.Q10)
        self.assertEqual(TRANSITIONS[(DFAState.Q10, CharClass.ZERO)], DFAState.Q11)
        self.assertEqual(TRANSITIONS[(DFAState.Q0, CharClass.BANG)], DFAState.Q12)
        self.assertEqual(TRANSITIONS[(DFAState.Q12, CharClass.EQ)], DFAState.Q5)

    def test_keywords_o1_lookup(self) -> None:
        self.assertEqual(lookup_keyword("actor"), TokenType.KW_ACTOR)
        self.assertEqual(lookup_keyword("entero"), TokenType.TYPE_ENTERO)
        self.assertEqual(lookup_keyword("real"), TokenType.TYPE_REAL)
        self.assertEqual(lookup_keyword("booleano"), TokenType.TYPE_BOOL)
        self.assertEqual(lookup_keyword("al_presionar"), TokenType.EVT_SYS)
        self.assertEqual(lookup_keyword("al_iniciar"), TokenType.EVT_SYS)
        self.assertEqual(lookup_keyword("crear"), TokenType.ACT_SYS)
        self.assertEqual(lookup_keyword("aplicar_impulso"), TokenType.ACT_SYS)
        self.assertEqual(lookup_keyword("verdadero"), TokenType.LIT_BOOL)
        # TECLA_* y palabras fuera de especificación se clasifican como ID
        self.assertEqual(lookup_keyword("TECLA_ESPACIO"), TokenType.ID)
        self.assertEqual(lookup_keyword("al_actualizar"), TokenType.ID)
        self.assertEqual(lookup_keyword("imprimir"), TokenType.ID)
        self.assertEqual(lookup_keyword("no"), TokenType.ID)

    def test_maximal_munch_and_separated_delimiters(self) -> None:
        source = "x = 10 / 2; // comentario\n/* bloque */ si (x == 5) {}"
        tokens = tokenize(source)
        types = [t.type for t in tokens]
        self.assertEqual(
            types,
            [
                TokenType.ID,
                TokenType.OP_ASIG,
                TokenType.LIT_INT,
                TokenType.OP_ARIT,
                TokenType.LIT_INT,
                TokenType.DELIM_SEP,
                TokenType.KW_SI,
                TokenType.DELIM_PAREN,
                TokenType.ID,
                TokenType.OP_REL,
                TokenType.LIT_INT,
                TokenType.DELIM_PAREN,
                TokenType.DELIM_LLAVE,
                TokenType.DELIM_LLAVE,
                TokenType.EOF,
            ],
        )

    def test_zero_and_real_literals(self) -> None:
        tokens = tokenize("0 0.5 123 9.81")
        self.assertEqual(
            [(t.type, t.lexeme) for t in tokens[:-1]],
            [
                (TokenType.LIT_INT, "0"),
                (TokenType.LIT_REAL, "0.5"),
                (TokenType.LIT_INT, "123"),
                (TokenType.LIT_REAL, "9.81"),
            ],
        )

    def test_error_l001_unclosed_block_comment(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize("actor A {} /* sin cerrar")
        self.assertEqual(ctx.exception.code, "L001")

    def test_error_l002_leading_zero(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize("propiedad x : entero = 05;")
        self.assertEqual(ctx.exception.code, "L002")

    def test_error_l003_malformed_real(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize("propiedad x : real = 5.;")
        self.assertEqual(ctx.exception.code, "L003")

    def test_error_l201_isolated_bang(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize("si (!x) {}")
        self.assertEqual(ctx.exception.code, "L201")

    def test_inequality_operator_valid(self) -> None:
        tokens = tokenize("x != 0")
        self.assertEqual(tokens[1].type, TokenType.OP_REL)
        self.assertEqual(tokens[1].lexeme, "!=")

    def test_all_compound_relational_operators(self) -> None:
        tokens = tokenize("a == b != c <= d >= e < f > g")
        rel_lexemes = [t.lexeme for t in tokens if t.type == TokenType.OP_REL]
        self.assertEqual(rel_lexemes, ["==", "!=", "<=", ">=", "<", ">"])

    def test_error_l203_unexpected_character(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize("actor A { @ }")
        self.assertEqual(ctx.exception.code, "L203")

    def test_example_canonical_file_tokenizes(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "juego_plataforma.lud"
        tokens = tokenize(path.read_text(encoding="utf-8"))
        self.assertEqual(tokens[-1].type, TokenType.EOF)
        self.assertGreater(len(tokens), 50)

    def test_tokenize_with_trace_records_dfa_states(self) -> None:
        traces = tokenize_with_trace("gravedad = 9.81;")
        self.assertTrue(all(isinstance(t, TokenTrace) for t in traces))
        # Tokens: ID('gravedad'), OP_ASIG('='), LIT_REAL('9.81'), DELIM_SEP(';'), EOF
        self.assertEqual([t.final_state for t in traces], ["q1", "q4", "q11", "q7", "EOF"])
        real_trace = traces[2]
        self.assertEqual(real_trace.token.type, TokenType.LIT_REAL)
        self.assertEqual(
            real_trace.transitions,
            (
                "q0 --('9')--> q2",
                "q2 --('.')--> q10",
                "q10 --('8')--> q11",
                "q11 --('1')--> q11",
                "retract()",
            ),
        )
        # Verifica equivalencia exacta con tokenize()
        self.assertEqual([t.token for t in traces], tokenize("gravedad = 9.81;"))

    def test_tokenize_with_recovery_collects_multiple_lexical_errors(self) -> None:
        path = Path(__file__).resolve().parents[1] / "examples" / "errores_lexicos.lud"
        src = path.read_text(encoding="utf-8")
        tokens, errors = tokenize_with_recovery(src)
        self.assertEqual([e.code for e in errors], ["L002", "L201", "L001"])
        self.assertEqual(tokens[-1].type, TokenType.EOF)

        traces, trace_errors = tokenize_with_trace_and_recovery(src)
        self.assertEqual([e.code for e in trace_errors], ["L002", "L201", "L001"])
        self.assertEqual([t.token for t in traces], tokens)
