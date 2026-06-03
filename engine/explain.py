class ExplainPlan:
    def build(self, ast):
        steps = []

        steps.append(f"Load collection: {ast.collection}")

        if ast.condition:
            steps.append("Apply WHERE filter")

        if ast.fields:
            steps.append("Apply SELECT projection")

        if getattr(ast, 'order_by', None):
            steps.append("Apply ORDER BY")

        if getattr(ast, 'limit', None):
            steps.append(f"Apply LIMIT {ast.limit}")

        return steps