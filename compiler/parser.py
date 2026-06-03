"""
========================================================
 JQL — Parser Module
 Member 2 Contribution
========================================================
 Converts a flat token stream into a typed AST.

 Supported grammar (simplified BNF)
 ────────────────────────────────────
 query       ::= get_query | agg_query

 get_query   ::= GET [DISTINCT] IDENTIFIER
                     [SELECT field_list]
                     [WHERE condition]
                     [ORDER BY order_list]
                     [LIMIT NUMBER]

 agg_query   ::= (COUNT|SUM|AVG|MIN|MAX)
                     IDENTIFIER[.IDENTIFIER]
                     [WHERE condition]

 field_list  ::= IDENTIFIER (',' IDENTIFIER)*
 order_list  ::= order_item  (',' order_item)*
 order_item  ::= IDENTIFIER [ASC|DESC]

 condition   ::= single_cond ((AND|OR) single_cond)*

 single_cond ::= [NOT] IDENTIFIER operator value
               | [NOT] IDENTIFIER IN    '(' value (',' value)* ')'
               | [NOT] IDENTIFIER CONTAINS value
               | [NOT] IDENTIFIER BETWEEN value AND value
               | [NOT] IDENTIFIER LIKE   value

 operator    ::= '==' | '!=' | '>' | '<' | '>=' | '<='
 value       ::= NUMBER | STRING | IDENTIFIER
========================================================
"""

from compiler.ast_nodes import QueryNode, AggregateQueryNode, ConditionNode, OrderByNode
AGGREGATE_FUNCS = {'COUNT', 'SUM', 'AVG', 'MIN', 'MAX'}


# ── ParseError ────────────────────────────────────────────────────────────────
class ParseError(Exception):
    def __init__(self, message: str, token=None):
        location = f" (near {token!r})" if token else ""
        super().__init__(f"Parse error{location}: {message}")
        self.token = token


# ── Parser ────────────────────────────────────────────────────────────────────
class Parser:
    """
    Recursive-descent parser.

    Usage:
        ast = Parser(tokens).parse()
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos    = 0

    # ── navigation ────────────────────────────────────────────────────────────

    def _current(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _peek(self, offset: int = 1):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else None

    def _eat(self, expected_type: str = None):
        """Consume and return the current token.
        Raises ParseError if expected_type doesn't match."""
        token = self._current()
        if expected_type and (not token or token.type != expected_type):
            got = token.type if token else 'EOF'
            raise ParseError(f"Expected {expected_type}, got {got}", token)
        self.pos += 1
        return token

    # ── entry point ───────────────────────────────────────────────────────────

    def parse(self):
        token = self._current()
        if not token:
            raise ParseError("Empty query — nothing to parse.")

        if token.type == 'GET':
            return self._parse_get()
        elif token.type in AGGREGATE_FUNCS:
            return self._parse_aggregate()
        else:
            raise ParseError(
                "Query must start with GET, COUNT, SUM, AVG, MIN, or MAX.",
                token
            )

    # ── GET query ─────────────────────────────────────────────────────────────

    def _parse_get(self):
        self._eat('GET')

        # Optional DISTINCT flag
        distinct = False
        if self._current() and self._current().type == 'DISTINCT':
            distinct = True
            self._eat('DISTINCT')

        # Collection name (first dot-segment is the collection)
        token = self._current()
        if not token or token.type != 'IDENTIFIER':
            raise ParseError("Expected collection name after GET.", token)

        parts      = token.value.split('.')
        collection = parts[0]
        # Shorthand field:  GET users.name  →  fields=['name']
        shorthand_fields = parts[1:] if len(parts) > 1 else None
        self._eat()

        # Optional SELECT clause (overrides shorthand)
        fields = shorthand_fields
        if self._current() and self._current().type == 'SELECT':
            self._eat('SELECT')
            fields = self._parse_field_list()

        # Optional WHERE clause
        condition = None
        if self._current() and self._current().type == 'WHERE':
            self._eat('WHERE')
            condition = self._parse_condition()

        # Optional ORDER BY clause
        order_by = None
        if self._current() and self._current().type == 'ORDER':
            self._eat('ORDER')
            self._eat('BY')
            order_by = self._parse_order_by_list()

        # Optional LIMIT clause
        limit = None
        if self._current() and self._current().type == 'LIMIT':
            self._eat('LIMIT')
            tok = self._current()
            if not tok or tok.type != 'NUMBER':
                raise ParseError("Expected an integer after LIMIT.", tok)
            limit = int(self._eat().value)

        return QueryNode(collection, fields, condition, order_by, limit, distinct)

    # ── field list (SELECT / ORDER BY) ────────────────────────────────────────

    def _parse_field_list(self) -> list[str]:
        token = self._current()
        if not token or token.type != 'IDENTIFIER':
            raise ParseError("Expected field name in SELECT clause.", token)
        fields = [self._eat().value]
        while self._current() and self._current().type == 'COMMA':
            self._eat('COMMA')
            tok = self._current()
            if not tok or tok.type != 'IDENTIFIER':
                raise ParseError("Expected field name after comma.", tok)
            fields.append(self._eat().value)
        return fields

    def _parse_order_by_list(self) -> list:
        items = [self._parse_order_by_item()]
        while self._current() and self._current().type == 'COMMA':
            self._eat('COMMA')
            items.append(self._parse_order_by_item())
        return items

    def _parse_order_by_item(self):
        tok = self._current()
        if not tok or tok.type != 'IDENTIFIER':
            raise ParseError("Expected field name in ORDER BY clause.", tok)
        field     = self._eat().value
        direction = 'ASC'
        if self._current() and self._current().type in ('ASC', 'DESC'):
            direction = self._eat().type
        return OrderByNode(field, direction)

    # ── aggregate query ───────────────────────────────────────────────────────

    def _parse_aggregate(self):
        func_token = self._eat()         # COUNT / SUM / AVG / MIN / MAX
        func       = func_token.type

        token = self._current()
        if not token or token.type != 'IDENTIFIER':
            raise ParseError(f"Expected collection[.field] after {func}.", token)

        parts      = token.value.split('.')
        collection = parts[0]
        field      = '.'.join(parts[1:]) if len(parts) > 1 else None
        self._eat()

        if func != 'COUNT' and field is None:
            raise ParseError(
                f"{func} requires a field path. "
                f"Example: {func} {collection}.price", token
            )

        condition = None
        if self._current() and self._current().type == 'WHERE':
            self._eat('WHERE')
            condition = self._parse_condition()

        return AggregateQueryNode(func, collection, field, condition)

    # ── conditions ────────────────────────────────────────────────────────────

    def _parse_condition(self):
        """Parse a (possibly compound) condition with AND / OR."""
        node = self._parse_single_condition()
        while self._current() and self._current().type in ('AND', 'OR'):
            logical = self._eat().type
            right   = self._parse_single_condition()
            node    = ConditionNode(node, logical=logical, right=right)
        return node

    def _parse_single_condition(self):
        """Parse one predicate, optionally prefixed with NOT."""
        negated = False
        if self._current() and self._current().type == 'NOT':
            self._eat('NOT')
            negated = True

        tok = self._current()
        if not tok or tok.type != 'IDENTIFIER':
            raise ParseError("Expected a field name at the start of a condition.", tok)
        left = self._eat().value

        op_tok = self._current()
        if not op_tok:
            raise ParseError("Expected an operator after the field name.")

        # ── comparison operators ──────────────────────────────────────────────
        if op_tok.type in ('GT', 'LT', 'EQ', 'GTE', 'LTE', 'NEQ'):
            operator = self._eat().type
            right    = self._parse_value()
            return ConditionNode(left, operator, right, negated=negated)

        # ── IN (v1, v2, …) ───────────────────────────────────────────────────
        elif op_tok.type == 'IN':
            self._eat('IN')
            self._eat('LPAREN')
            values = [self._parse_value()]
            while self._current() and self._current().type == 'COMMA':
                self._eat('COMMA')
                values.append(self._parse_value())
            self._eat('RPAREN')
            return ConditionNode(left, 'IN', values, negated=negated)

        # ── CONTAINS "substring" ─────────────────────────────────────────────
        elif op_tok.type == 'CONTAINS':
            self._eat('CONTAINS')
            right = self._parse_value()
            return ConditionNode(left, 'CONTAINS', right, negated=negated)

        # ── BETWEEN low AND high ─────────────────────────────────────────────
        elif op_tok.type == 'BETWEEN':
            self._eat('BETWEEN')
            low = self._parse_value()
            self._eat('AND')
            high = self._parse_value()
            return ConditionNode(left, 'BETWEEN', (low, high), negated=negated)

        # ── LIKE "pattern%" ──────────────────────────────────────────────────
        elif op_tok.type == 'LIKE':
            self._eat('LIKE')
            right = self._parse_value()
            return ConditionNode(left, 'LIKE', right, negated=negated)

        else:
            raise ParseError(
                f"Unknown or unsupported operator '{op_tok.value}'. "
                f"Supported: ==, !=, >, <, >=, <=, IN, CONTAINS, BETWEEN, LIKE",
                op_tok
            )

    def _parse_value(self):
        tok = self._current()
        if not tok:
            raise ParseError("Expected a value (number, string, or identifier) but reached end of query.")
        if tok.type in ('NUMBER', 'STRING', 'IDENTIFIER'):
            return self._eat().value
        raise ParseError(f"Expected a value, got token type {tok.type}.", tok)
