"""Use frozen shared_validate bytecode with only sidecar insertion points."""
import ast
import json
from pathlib import Path
import sys
import shared_validate


def main():
    dest = Path(sys.argv[1])
    case = json.loads((dest / 'capture_case.json').read_text())
    enabled = json.loads((dest / 'capture_enabled.json').read_text())
    tree = ast.parse(Path(shared_validate.__file__).read_text())
    function = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'main')
    counts = dict(init=0, install=0, flush=0, close=0)
    class Insert(ast.NodeTransformer):
        def visit_Assign(self, node):
            node = self.generic_visit(node)
            if isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'runtime':
                counts['init'] += 1
                return [node, *ast.parse('capture = Capture(dest, runtime, _case, _enabled)').body]
            return node
        def visit_Expr(self, node):
            node = self.generic_visit(node)
            code = ast.unparse(node)
            if code == 'runtime.flush(action_time, saved_actions)':
                counts['flush'] += 1
                return [node, *ast.parse('capture.flush(action_time)').body]
            if code == 'runtime.close(completed)':
                counts['close'] += 1
                return [node, *ast.parse('capture.close(completed)').body]
            if code.startswith("save(dest / 'instrumentation.json'"):
                counts['install'] += 1
                return [node, *ast.parse('capture.install()').body]
            return node
    function = Insert().visit(function)
    assert counts == dict(init=1, install=1, flush=1, close=1), counts
    from capture_runtime import Capture
    namespace = dict(shared_validate.__dict__, Capture=Capture, _case=case, _enabled=enabled)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])),
                 'shared_validate#read-only-feedback-sidecar', 'exec'), namespace)
    namespace['main']()


if __name__ == '__main__':
    main()
