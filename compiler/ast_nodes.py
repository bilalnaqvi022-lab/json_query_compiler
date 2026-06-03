"""
========================================================
 JQL — AST Node Definitions
 Member 2 Contribution
========================================================
 Defines every node type that can appear in the
 Abstract Syntax Tree produced by the Parser.

 Node hierarchy
 ──────────────
  QueryNode          ← GET …
  AggregateQueryNode ← COUNT / SUM / AVG / MIN / MAX …
  ConditionNode      ← leaf comparison  OR  logical combo
  OrderByNode        ← single ORDER BY field + direction
========================================================
"""

from __future__ import annotations
from typing import Any


# ── QueryNode ─────────────────────────────────────────────────────────────────
class QueryNode:
    """
    Root node for a GET query.

    Attributes
    ----------
    collection : str
        Name of the top-level key in the JSON data to query.
    fields : list[str] | None
        Field names to include in the output.
        None  → return every field.
        list  → return only those fields (supports dot-paths).
    condition : ConditionNode | None
        WHERE filter tree, or None for no filtering.
    order_by : list[OrderByNode] | None
        Ordered list of sort keys, or None.
    limit : int | None
        Maximum number of rows to return, or None.
    distinct : bool
        If True, deduplicate output rows.
    """

    def __init__(
        self,
        collection : str,
        fields     : list[str] | None       = None,
        condition  : 'ConditionNode | None' = None,
        order_by   : 'list[OrderByNode] | None' = None,
        limit      : int | None             = None,
        distinct   : bool                   = False,
    ):
        self.collection = collection
        self.fields     = fields
        self.condition  = condition
        self.order_by   = order_by
        self.limit      = limit
        self.distinct   = distinct

    def __repr__(self):
        parts = [f"collection={self.collection!r}"]
        if self.fields:    parts.append(f"fields={self.fields}")
        if self.condition: parts.append(f"condition={self.condition}")
        if self.order_by:  parts.append(f"order_by={self.order_by}")
        if self.limit:     parts.append(f"limit={self.limit}")
        if self.distinct:  parts.append("distinct=True")
        return f"QueryNode({', '.join(parts)})"


# ── AggregateQueryNode ────────────────────────────────────────────────────────
class AggregateQueryNode:
    """
    Root node for aggregate (scalar) queries.

    Attributes
    ----------
    func : str
        One of 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX'.
    collection : str
        Name of the collection to aggregate.
    field : str | None
        Dot-path to the numeric field.
        Required for SUM / AVG / MIN / MAX; ignored for COUNT.
    condition : ConditionNode | None
        Optional WHERE filter applied before aggregation.
    """

    def __init__(
        self,
        func       : str,
        collection : str,
        field      : str | None             = None,
        condition  : 'ConditionNode | None' = None,
    ):
        self.func       = func
        self.collection = collection
        self.field      = field
        self.condition  = condition

    def __repr__(self):
        return (f"AggregateQueryNode(func={self.func!r}, "
                f"collection={self.collection!r}, field={self.field!r})")


# ── ConditionNode ─────────────────────────────────────────────────────────────
class ConditionNode:
    """
    A node in the WHERE condition tree.

    Two modes
    ─────────
    1. Leaf (comparison):
       left     = field name (str, supports dot-paths)
       operator = 'GT' | 'LT' | 'EQ' | 'GTE' | 'LTE' | 'NEQ'
                | 'IN' | 'CONTAINS' | 'BETWEEN' | 'LIKE'
       right    = scalar value, list (IN), or (low, high) tuple (BETWEEN)
       logical  = None

    2. Compound (logical combination):
       left     = ConditionNode
       logical  = 'AND' | 'OR'
       right    = ConditionNode
       operator = None

    negated : bool
       When True the result of evaluating this node is flipped (NOT).
    """

    def __init__(
        self,
        left     : Any,
        operator : str | None = None,
        right    : Any        = None,
        logical  : str | None = None,
        negated  : bool       = False,
    ):
        self.left     = left
        self.operator = operator
        self.right    = right
        self.logical  = logical
        self.negated  = negated

    def __repr__(self):
        if self.logical:
            neg = "NOT " if self.negated else ""
            return f"ConditionNode({neg}{self.left} {self.logical} {self.right})"
        neg = "NOT " if self.negated else ""
        return f"ConditionNode({neg}{self.left!r} {self.operator} {self.right!r})"


# ── OrderByNode ───────────────────────────────────────────────────────────────
class OrderByNode:
    """
    A single sort key for ORDER BY.

    Attributes
    ----------
    field     : str   Dot-path of the field to sort on.
    direction : str   'ASC' (default) or 'DESC'.
    """

    def __init__(self, field: str, direction: str = 'ASC'):
        self.field     = field
        self.direction = direction.upper()

    def __repr__(self):
        return f"OrderByNode({self.field!r} {self.direction})"
