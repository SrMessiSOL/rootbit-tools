"""Preserve scalar error order when expanding a later call into statements."""
import ast


class OrderedCalls(ast.NodeTransformer):
    def __init__(self, root, named, expand, bind):
        self.expand = expand
        self.bind = bind
        # Mark each containing subtree once, including the outermost call.
        self.contains = set()
        for node in reversed(list(ast.walk(root))):
            if named(node) or any(child in self.contains for child in ast.iter_child_nodes(node)):
                self.contains.add(node)

    def sequence(self, operands):
        last = max((i for i, item in enumerate(operands) if item in self.contains), default=-1)
        for i, operand in enumerate(operands):
            value = self.visit(operand)
            # Leaf reads cannot fail or mutate state. Earlier arithmetic and
            # scalar calls must finish before a later call can run its guards.
            if i < last and isinstance(value, (ast.BinOp, ast.Call)):
                value = self.bind(value)
            operands[i] = value
        return operands

    def visit_BinOp(self, node):
        node.left, node.right = self.sequence([node.left, node.right])
        return node

    def visit_Compare(self, node):
        node.left, *node.comparators = self.sequence([node.left, *node.comparators])
        return node

    def visit_Call(self, node):
        node.args = self.sequence(node.args)
        return self.expand(node)
