"""Módulo de análisis léxico basado en Autómata Finito Determinista (AFD)."""

from ludus.lexer.dfa_table import (
    ACCEPTING_STATES,
    KEYWORDS,
    TRANSITIONS,
    DFAState,
    lookup_keyword,
    match_misspelled_keyword,
)
from ludus.lexer.scanner import (
    Lexer,
    TokenTrace,
    tokenize,
    tokenize_with_recovery,
    tokenize_with_trace,
    tokenize_with_trace_and_recovery,
)

__all__ = [
    "ACCEPTING_STATES",
    "DFAState",
    "KEYWORDS",
    "Lexer",
    "TRANSITIONS",
    "TokenTrace",
    "lookup_keyword",
    "match_misspelled_keyword",
    "tokenize",
    "tokenize_with_recovery",
    "tokenize_with_trace",
    "tokenize_with_trace_and_recovery",
]
