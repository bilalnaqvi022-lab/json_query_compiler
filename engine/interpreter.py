"""
========================================================
 JQL — Interpreter / Query Engine
 Member 3 Contribution
========================================================
 Walks the AST and evaluates it against a JSON dataset.

 Capabilities added over v1
 ──────────────────────────
  Operators   : GT LT EQ GTE LTE NEQ IN CONTAINS BETWEEN LIKE
  Logic       : AND  OR  NOT
  Aggregates  : COUNT SUM AVG MIN MAX
  Projection  : SELECT field list + dot-path access
  Sorting     : ORDER BY one or more fields, ASC / DESC
  Slicing     : LIMIT n
  Dedup       : DISTINCT
  Nested fields: address.zip, profile.score, etc.
  Type-safe compare: numbers stay numbers, strings stay strings
  Graceful missing fields: condition returns False instead of crash
========================================================
"""

import fnmatch
from compiler.ast_nodes import QueryNode, AggregateQueryNode, ConditionNode


# ── QueryError ────────────────────────────────────────────────────────────────
class QueryError(Exception):
    pass


# ── Interpreter ───────────────────────────────────────────────────────────────
class Interpreter:
    """
    Execute a parsed AST against an in-memory JSON dataset.

    Usage:
        result = Interpreter(ast, data).run()

    `data` is expected to be a dict whose top-level keys are
    collection names and whose values are lists of dicts.
    """

    def __init__(self, ast, data: dict):
        self.ast  = ast
        self.data = data

    # ── entry point ───────────────────────────────────────────────────────────

    def run(self):
        if isinstance(self.ast, AggregateQueryNode):
            return self._run_aggregate()
        elif isinstance(self.ast, QueryNode):
            return self._run_query()
        raise QueryError("Unrecognised AST root node type.")

    # ── GET query pipeline ────────────────────────────────────────────────────

    def _run_query(self) -> list:
        node = self.ast

        # 1. Load collection
        rows = self._load_collection(node.collection)

        # 2. Filter (WHERE)
        if node.condition:
            rows = [r for r in rows if self._eval_condition(r, node.condition)]

        # 3. Project (SELECT / dot-path shorthand)
        if node.fields:
            rows = [self._project(r, node.fields) for r in rows]

        # 4. Deduplicate (DISTINCT)
        if node.distinct:
            rows = self._distinct(rows)

        # 5. Sort (ORDER BY)
        if node.order_by:
            rows = self._order_by(rows, node.order_by)

        # 6. Slice (LIMIT)
        if node.limit is not None:
            rows = rows[: node.limit]

        return rows

    # ── aggregate pipeline ────────────────────────────────────────────────────

    def _run_aggregate(self):
        node = self.ast
        rows = self._load_collection(node.collection)

        if node.condition:
            rows = [r for r in rows if self._eval_condition(r, node.condition)]

        if node.func == 'COUNT':
            return len(rows)

        # Gather numeric values for the target field
        values = []
        for row in rows:
            try:
                v = self._get_field(row, node.field)
                if isinstance(v, (int, float)):
                    values.append(v)
            except QueryError:
                pass   # skip rows where the field is missing

        if not values:
            return None   # nothing to aggregate

        if node.func == 'SUM':
            return round(sum(values), 4)
        if node.func == 'AVG':
            return round(sum(values) / len(values), 4)
        if node.func == 'MIN':
            return min(values)
        if node.func == 'MAX':
            return max(values)

        raise QueryError(f"Unknown aggregate function '{node.func}'.")

    # ── helpers ───────────────────────────────────────────────────────────────

    def _load_collection(self, name: str) -> list:
        col = self.data.get(name)
        if col is None:
            available = ', '.join(self.data.keys())
            raise QueryError(
                f"Collection '{name}' not found. "
                f"Available collections: {available}"
            )
        if not isinstance(col, list):
            raise QueryError(f"'{name}' is not a list/collection.")
        return list(col)   # defensive copy

    def _get_field(self, item: dict, field_path: str):
        """
        Resolve a (possibly dot-nested) field path on a record dict.
        Raises QueryError if any segment is missing.
        """
        parts = field_path.split('.')
        value = item
        for part in parts:
            if not isinstance(value, dict) or part not in value:
                raise QueryError(f"Field '{field_path}' not found in record.")
            value = value[part]
        return value

    def _project(self, item: dict, fields: list[str]) -> dict:
        """
        Return a new dict containing only the requested fields.
        Dot-paths are flattened to their last segment as the output key.
        Example: SELECT address.zip → {'zip': '12345'}
        """
        result = {}
        for field in fields:
            parts = field.split('.')
            out_key = parts[-1]    # e.g. "zip" from "address.zip"
            result[out_key] = self._get_field(item, field)
        return result

    def _distinct(self, rows: list) -> list:
        """Remove duplicate rows (dict equality via sorted-item fingerprint)."""
        seen   = set()
        unique = []
        for row in rows:
            fingerprint = str(sorted(row.items()) if isinstance(row, dict) else row)
            if fingerprint not in seen:
                seen.add(fingerprint)
                unique.append(row)
        return unique

    def _order_by(self, rows: list, order_nodes: list) -> list:
        """
        Sort rows by one or more fields.
        Applied in reverse order so the first ORDER BY field is most significant.
        Handles None values by pushing them to the end.
        """
        for ob in reversed(order_nodes):
            reverse = (ob.direction == 'DESC')

            def sort_key(row, field=ob.field):
                try:
                    v = self._get_field(row, field)
                    # Put None last regardless of direction
                    return (0, v) if v is not None else (1, None)
                except QueryError:
                    return (1, None)

            rows = sorted(rows, key=sort_key, reverse=reverse)
        return rows

    # ── condition evaluation ──────────────────────────────────────────────────

    def _eval_condition(self, item: dict, cond: ConditionNode) -> bool:
        """Recursively evaluate a ConditionNode against a single record."""

        # ── Compound (logical) node ───────────────────────────────────────────
        if cond.logical:
            left_val  = self._eval_condition(item, cond.left)
            right_val = self._eval_condition(item, cond.right)
            if cond.logical == 'AND':
                result = left_val and right_val
            else:
                result = left_val or right_val
            return not result if cond.negated else result

        # ── Leaf (comparison) node ────────────────────────────────────────────
        try:
            field_val = self._get_field(item, cond.left)
        except QueryError:
            return False   # missing field → condition is false

        result = self._compare(field_val, cond.operator, cond.right)
        return not result if cond.negated else result

    def _compare(self, field_val, operator: str, cmp_val) -> bool:
        """
        Apply a single comparison operator.

        Type coercion rules:
          • number ↔ number  → numeric comparison
          • everything else  → string comparison (case-insensitive for EQ/NEQ)
        """

        # ── IN ────────────────────────────────────────────────────────────────
        if operator == 'IN':
            return field_val in cmp_val

        # ── CONTAINS ─────────────────────────────────────────────────────────
        if operator == 'CONTAINS':
            return str(cmp_val).lower() in str(field_val).lower()

        # ── BETWEEN ──────────────────────────────────────────────────────────
        if operator == 'BETWEEN':
            low, high = cmp_val
            return low <= field_val <= high

        # ── LIKE ─────────────────────────────────────────────────────────────
        if operator == 'LIKE':
            # Translate SQL wildcards to fnmatch wildcards
            pattern = str(cmp_val).replace('%', '*').replace('_', '?')
            return fnmatch.fnmatch(str(field_val).lower(), pattern.lower())

        # ── Numeric comparisons ───────────────────────────────────────────────
        if isinstance(field_val, (int, float)) and isinstance(cmp_val, (int, float)):
            ops = {
                'GT' : lambda a, b: a >  b,
                'LT' : lambda a, b: a <  b,
                'EQ' : lambda a, b: a == b,
                'GTE': lambda a, b: a >= b,
                'LTE': lambda a, b: a <= b,
                'NEQ': lambda a, b: a != b,
            }
            if operator not in ops:
                raise QueryError(f"Unknown operator '{operator}'.")
            return ops[operator](field_val, cmp_val)

        # ── String comparisons (case-insensitive EQ / NEQ) ────────────────────
        fv = str(field_val)
        cv = str(cmp_val)
        fv_l, cv_l = fv.lower(), cv.lower()

        if operator == 'EQ' : return fv_l == cv_l
        if operator == 'NEQ': return fv_l != cv_l
        if operator == 'GT' : return fv    >  cv
        if operator == 'LT' : return fv    <  cv
        if operator == 'GTE': return fv    >= cv
        if operator == 'LTE': return fv    <= cv

        raise QueryError(f"Unknown operator '{operator}'.")
