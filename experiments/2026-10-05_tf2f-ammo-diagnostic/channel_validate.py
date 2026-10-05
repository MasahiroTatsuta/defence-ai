"""Kaggle-only: reuse immutable validate with observation-route and capture insertions."""
import ast
import inspect
import sys
from pathlib import Path
import json

def read(path): return json.loads(Path(path).read_text())


def main():
    import shared_validate
    dest = Path(sys.argv[1])
    mode = read(dest/'channel_mode.json')
    assert sys.argv[3] == mode
    sys.argv[3] = 'A' if mode == 'A' else 'TF2'
    case,enabled = read(dest/'capture_case.json'),read(dest/'capture_enabled.json')
    function = ast.parse(inspect.getsource(shared_validate.main)).body[0]
    counts = dict(imports=0,init=0,flush=0,close=0,install=0,metrics=0)
    class Insert(ast.NodeTransformer):
        def visit_ImportFrom(self,node):
            if node.module == 'shared_runtime':
                node.module = 'channel_runtime';counts['imports'] += 1
            return node
        def visit_Assign(self,node):
            node = self.generic_visit(node)
            if ast.unparse(node).startswith('runtime = SharedRuntime('):
                counts['init'] += 1
                return [node,*ast.parse('capture = Capture(dest,runtime,_case,_enabled)').body]
            return node
        def visit_Expr(self,node):
            node = self.generic_visit(node)
            code = ast.unparse(node)
            if code == 'runtime.flush(action_time, saved_actions)':
                counts['flush'] += 1
                return [node,*ast.parse('capture.flush(action_time)').body]
            if code == 'runtime.close(completed)':
                counts['close'] += 1
                return [node,*ast.parse('capture.close(completed)').body]
            if code.startswith("save(dest / 'instrumentation.json'"):
                counts['install'] += 1
                return [node,*ast.parse('capture.install()').body]
            return node
        def visit_Call(self,node):
            node = self.generic_visit(node)
            if isinstance(node.func,ast.Name) and node.func.id == 'save' and ast.unparse(node.args[0]) == "dest / 'metrics.json'":
                counts['metrics'] += 1
                node.args[1].keywords.append(ast.keyword(arg='channel_step_compute_seconds',value=ast.parse('runtime.channel_seconds',mode='eval').body))
            return node
    function = Insert().visit(function)
    assert counts == dict(imports=1,init=1,flush=1,close=1,install=1,metrics=1),counts
    from channel_capture import Capture
    namespace = dict(shared_validate.__dict__,Capture=Capture,_case=case,_enabled=enabled)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),
                 'shared_validate#NN-shot-channel-only','exec'),namespace)
    namespace['main']()


if __name__ == '__main__': main()
