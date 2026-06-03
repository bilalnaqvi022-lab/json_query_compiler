class Optimizer:
    def optimize(self, ast):
        """
        Very basic optimizer.
        Can be expanded later.
        """

        if not ast.condition:
            return ast

        ast.condition = self.optimize_condition(ast.condition)
        return ast

    def optimize_condition(self, condition):
        if not condition.logical:
            return condition

        left = self.optimize_condition(condition.left)
        right = self.optimize_condition(condition.right)

        # remove duplicate conditions
        if str(left.__dict__) == str(right.__dict__):
            return left

        condition.left = left
        condition.right = right

        return condition