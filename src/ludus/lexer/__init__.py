"""Módulo de análisis léxico basado en Autómata Finito Determinista (AFD)."""

from ludus.lexer.dfa_table import (
    ACCEPTING_STATES,
    KEYWORDS,
    TRANSITIONS,
    DFAState,
    lookup_keyword,
)
from ludus.lexer.scanner import Lexer, TokenTrace, tokenize, tokenize_with_trace

__all__ = [
    "ACCEPTING_STATES",
    "DFAState",
    "KEYWORDS",
    "Lexer",
    "TRANSITIONS",
    "TokenTrace",
    "lookup_keyword",
    "tokenize",
    "tokenize_with_trace",
]
