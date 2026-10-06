"""Kaggle-only insertions into the immutable cold-start validator."""
import ast
import inspect
from pathlib import Path
import sys


def transformed():
    import fallback_validate
    function = ast.parse(inspect.getsource(fallback_validate.main)).body[0]
    counts = dict(imports=0, modes=0, init=0, install=0, close=0)
    class Insert(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if node.module == 'fallback_runtime':
                node.module = 'ep1_runtime'
                assert node.names[0].name == 'FallbackRuntime'
                node.names[0].name = 'Ep1Runtime'
                node.names[0].asname = 'FallbackRuntime'
                counts['imports'] += 1
            return node
        def visit_Assert(self, node):
            if ast.unparse(node.test) == "variant in ('A', 'TF1')":
                node.test = ast.parse("variant in ('A_reference','EP1_readonly','A','EP1')",mode='eval').body
                counts['modes'] += 1
            return node
        def visit_Assign(self, node):
            node = self.generic_visit(node)
            if ast.unparse(node).startswith('runtime = FallbackRuntime('):
                counts['init'] += 1
                return [node, *ast.parse('capture = Capture(dest,runtime)').body]
            return node
        def visit_Expr(self, node):
            node = self.generic_visit(node)
            code = ast.unparse(node)
            if code.startswith("save(dest / 'instrumentation.json'"):
                counts['install'] += 1
                return [node, *ast.parse('capture.install()').body]
            if code == 'runtime.close(completed)':
                counts['close'] += 1
                return [node, *ast.parse('capture.close(completed)').body]
            return node
    function = Insert().visit(function)
    assert counts == dict(imports=1,modes=1,init=1,install=1,close=1), counts
    return ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), fallback_validate


def main():
    from nn_capture import Capture
    tree, original = transformed()
    namespace = dict(original.__dict__, Capture=Capture)
    exec(compile(tree, 'fallback_validate#EP1-and-common-full-NN-evidence', 'exec'), namespace)
    namespace['main']()


if __name__ == '__main__': main()
