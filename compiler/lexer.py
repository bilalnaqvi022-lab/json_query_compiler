"""
========================================================
 JQL — Lexer Module
 Member 1 Contribution
========================================================
 Converts a raw query string into a typed token stream.

 Improvements over v1:
   • Character-based scanner (no dumb whitespace split)
   • Quoted strings with spaces work:  "New York"
   • Negative numbers                  -5
   • Float numbers                     3.14
   • Multi-char operators:  >=  <=  !=
   • New keywords: SELECT, ORDER, BY, ASC, DESC,
                   LIMIT, DISTINCT, IN, CONTAINS,
                   BETWEEN, LIKE, NOT,
                   COUNT, SUM, AVG, MIN, MAX
   • Comma and parentheses tokens for IN lists
   • Token carries its character position for
     meaningful error messages
========================================================
"""

# ── All reserved keywords (case-insensitive) ────────────────────────────────
KEYWORDS = {
    'GET', 'WHERE', 'AND', 'OR', 'NOT',
    'SELECT', 'ORDER', 'BY', 'ASC', 'DESC',
    'LIMIT', 'DISTINCT',
    'IN', 'CONTAINS', 'BETWEEN', 'LIKE',
    'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
}


# ── Token ────────────────────────────────────────────────────────────────────
class Token:
    """A single lexical unit with type, optional value, and source position."""

    def __init__(self, type_: str, value=None, pos: int = None):
        self.type  = type_
        self.value = value
        self.pos   = pos      # character index in original query

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, pos={self.pos})"


# ── Lexer error ───────────────────────────────────────────────────────────────
class LexerError(Exception):
    def __init__(self, message: str, pos: int = None):
        location = f" at position {pos}" if pos is not None else ""
        super().__init__(f"Lexer error{location}: {message}")
        self.pos = pos


# ── Lexer ─────────────────────────────────────────────────────────────────────
class Lexer:
    """
    Character-by-character scanner.

    Usage:
        tokens = Lexer("GET users WHERE age >= 18").tokenize()
    """

    def __init__(self, text: str):
        self.text   = text
        self.pos    = 0
        self.tokens = []

    # ── helpers ───────────────────────────────────────────────────────────────

    def _peek(self, offset: int = 0) -> str | None:
        idx = self.pos + offset
        return self.text[idx] if idx < len(self.text) else None

    def _advance(self) -> str:
        ch = self.text[self.pos]
        self.pos += 1
        return ch

    def _skip_whitespace(self):
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1

    # ── readers ───────────────────────────────────────────────────────────────

    def _read_string(self) -> str:
        """Read a double-quoted string literal, supporting escaped quotes."""
        start = self.pos
        self._advance()          # consume opening "
        chars = []
        while self.pos < len(self.text) and self.text[self.pos] != '"':
            if self.text[self.pos] == '\\':
                self._advance()  # skip backslash
                esc = self._advance()
                chars.append({'n': '\n', 't': '\t', '"': '"'}.get(esc, esc))
            else:
                chars.append(self._advance())
        if self.pos >= len(self.text):
            raise LexerError("Unterminated string literal", start)
        self._advance()          # consume closing "
        return ''.join(chars)

    def _read_number(self) -> int | float:
        """Read an integer or float, including an optional leading minus."""
        chars = []
        if self._peek() == '-':
            chars.append(self._advance())
        while self.pos < len(self.text) and (self.text[self.pos].isdigit()
                                              or self.text[self.pos] == '.'):
            chars.append(self._advance())
        s = ''.join(chars)
        return float(s) if '.' in s else int(s)

    def _read_word(self) -> str:
        """Read an identifier or keyword (letters, digits, underscore, dot)."""
        chars = []
        while self.pos < len(self.text) and (
            self.text[self.pos].isalnum()
            or self.text[self.pos] in ('_', '.')
        ):
            chars.append(self._advance())
        return ''.join(chars)

    # ── main tokenise loop ────────────────────────────────────────────────────

    def tokenize(self) -> list[Token]:
        """
        Scan the full query string and return a list of Token objects.
        Raises LexerError on unrecognised characters.
        """
        while self.pos < len(self.text):
            self._skip_whitespace()
            if self.pos >= len(self.text):
                break

            start = self.pos
            ch    = self.text[self.pos]

            # ── String literal ────────────────────────────────────────────────
            if ch == '"':
                value = self._read_string()
                self.tokens.append(Token('STRING', value, start))

            # ── Negative number ───────────────────────────────────────────────
            elif ch == '-' and self._peek(1) and self.text[self.pos + 1].isdigit():
                value = self._read_number()
                self.tokens.append(Token('NUMBER', value, start))

            # ── Positive number ───────────────────────────────────────────────
            elif ch.isdigit():
                value = self._read_number()
                self.tokens.append(Token('NUMBER', value, start))

            # ── Two-character operators ───────────────────────────────────────
            elif ch == '>' and self._peek(1) == '=':
                self._advance(); self._advance()
                self.tokens.append(Token('GTE', '>=', start))
            elif ch == '<' and self._peek(1) == '=':
                self._advance(); self._advance()
                self.tokens.append(Token('LTE', '<=', start))
            elif ch == '!' and self._peek(1) == '=':
                self._advance(); self._advance()
                self.tokens.append(Token('NEQ', '!=', start))
            elif ch == '=' and self._peek(1) == '=':
                self._advance(); self._advance()
                self.tokens.append(Token('EQ', '==', start))

            # ── Single-character operators ────────────────────────────────────
            elif ch == '>':
                self._advance()
                self.tokens.append(Token('GT', '>', start))
            elif ch == '<':
                self._advance()
                self.tokens.append(Token('LT', '<', start))

            # ── Punctuation ───────────────────────────────────────────────────
            elif ch == ',':
                self._advance()
                self.tokens.append(Token('COMMA', ',', start))
            elif ch == '(':
                self._advance()
                self.tokens.append(Token('LPAREN', '(', start))
            elif ch == ')':
                self._advance()
                self.tokens.append(Token('RPAREN', ')', start))

            # ── Keywords and identifiers ──────────────────────────────────────
            elif ch.isalpha() or ch == '_':
                word = self._read_word()
                upper = word.upper()
                if upper in KEYWORDS:
                    self.tokens.append(Token(upper, word, start))
                else:
                    self.tokens.append(Token('IDENTIFIER', word, start))

            else:
                raise LexerError(f"Unexpected character '{ch}'", start)

        return self.tokens
