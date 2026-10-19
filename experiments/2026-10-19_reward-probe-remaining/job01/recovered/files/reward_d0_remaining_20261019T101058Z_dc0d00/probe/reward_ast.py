"""既知Python報酬式のAugAssignを1回評価のまま計測する。"""
import ast
import copy
import hashlib


def instrument(source, class_name, expected_sha256, original_class, namespace, tap):
    if hashlib.sha256(source.encode()).hexdigest() != expected_sha256:
        raise ValueError('reward Python source changed')
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    methods, labels = {}, []
    allowed = {'onInnerStepEnd', 'onStepEnd', 'onCrash', 'onHit'}
    for original in cls.body:
        if not isinstance(original, ast.FunctionDef) or original.name not in allowed:
            continue
        fn = copy.deepcopy(original)
        if any(isinstance(n, ast.Name) and n.id.startswith('_d0_') for n in ast.walk(fn)):
            raise ValueError('reserved instrumentation local name')

        class Transform(ast.NodeTransformer):
            def visit_Call(self, node):
                if isinstance(node.func, ast.Name) and node.func.id == 'super':
                    if node.args or node.keywords:
                        raise ValueError('unsupported super call')
                    node.args = [ast.Name('_d0_original_class', ast.Load()), ast.Name('self', ast.Load())]
                return self.generic_visit(node)

            def visit_AugAssign(self, node):
                if not (isinstance(node.target, ast.Subscript) and
                        ast.unparse(node.target.value) == 'self.reward'):
                    return self.generic_visit(node)
                if not isinstance(node.op, (ast.Add, ast.Sub)):
                    raise ValueError('unsupported reward write')
                # AugAssignの順序：map取得→key→旧値→RHS→演算→setitem。
                # キーやRHS、native getterを計測のために再実行しない。
                label = f'{original.name}:{node.lineno}:{ast.unparse(node.value)}'
                labels.append(label)
                code = '''_d0_map = self.reward
_d0_key = KEY
_d0_before = _d0_map[_d0_key]
_d0_operand = RHS
_d0_after = _d0_before OP _d0_operand
_d0_map[_d0_key] = _d0_after
_d0_tap(self, _d0_key, _d0_operand, SIGN, LABEL, _d0_before, _d0_after)
'''
                statements = ast.parse(code.replace(' OP ', ' + ' if isinstance(node.op, ast.Add) else ' - ')).body

                class Bind(ast.NodeTransformer):
                    def visit_Name(self, n):
                        if n.id == 'KEY': return copy.deepcopy(node.target.slice)
                        if n.id == 'RHS': return copy.deepcopy(node.value)
                        if n.id == 'SIGN': return ast.Constant('+' if isinstance(node.op, ast.Add) else '-')
                        if n.id == 'LABEL': return ast.Constant(label)
                        return n
                return [Bind().visit(n) for n in statements]

        fn = Transform().visit(fn)
        module = ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[]))
        scope = dict(namespace, _d0_tap=tap, _d0_original_class=original_class)
        exec(compile(module, '<reward-probe>', 'exec'), scope)
        methods[fn.name] = scope[fn.name]
    if not labels:
        raise ValueError('no reward operations found')
    return methods, labels
