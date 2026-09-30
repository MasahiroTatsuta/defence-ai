"""実行版deployの式を一度だけ評価し、値を返すログ関数で包む。条件順・短絡を維持。"""
import ast
import copy


def instrument(source):
    tree=ast.parse(source)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='R8ContestPyAgentSample01')
    fn=copy.deepcopy(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='deploy'))
    expected={
        'shotTarget >= 0':'target_requested',
        'shotTarget < len(self.lastTrackInfo)':'track_available',
        'parent.isLaunchableAt(self.lastTrackInfo[shotTarget])':'launchable',
        'flyingMsls < self.maxSimulShot':'simultaneous_ok',
        'r <= shotThreshold':'range_ok',
        'self.manager.getTime() - actionInfo.lastShotTimes[t.truth] >= shotInterval':'interval_ok',
        'calcRNorm(parent, myMotion, t, False)':'r_norm',
        'self.manager.getTime() - actionInfo.lastShotTimes[t.truth]':'elapsed_since_shot',
    }
    counts={k:0 for k in expected}
    class Wrap(ast.NodeTransformer):
        def visit(self,node):
            if isinstance(node,ast.expr):
                code=ast.unparse(node)
                if code in expected:
                    # shotTarget>=0 は射撃の最終決定にも現れる。全て同値で2回目は同じキーで保存。
                    counts[code]+=1
                    node=self.generic_visit(node)
                    label='fire_accepted' if code=='shotTarget >= 0' and counts[code]==2 else expected[code]
                    call=ast.Call(func=ast.Attribute(value=ast.Name(id='_guard_runtime',ctx=ast.Load()),attr='tap',ctx=ast.Load()),
                        args=[ast.Name(id='self',ctx=ast.Load()),ast.Constant(label),node],keywords=[])
                    return ast.copy_location(call,node)
            return super().visit(node)
    fn=Wrap().visit(fn)
    assert all(v==(2 if k=='shotTarget >= 0' else 1) for k,v in counts.items()),counts
    # 初期化と記録の補足は乱数/射撃APIを呼ばない。
    fn.body.insert(0,ast.parse('_guard_runtime.begin_deploy(self, action)').body[0])
    # flyingMslsはループ完了後の値を、shotTargetのifより前で記録。
    for index,node in enumerate(fn.body):
        if isinstance(node,ast.For) and ast.unparse(node.target)=='(pIdx, parent)':
            loop=node;break
    else:raise AssertionError('parent loop not found')
    for index,node in enumerate(loop.body):
        if isinstance(node,ast.If) and isinstance(node.test,ast.BoolOp) and '_guard_runtime.tap' in ast.unparse(node.test):
            loop.body.insert(index,ast.parse('_guard_runtime.tap(self, "flying_missiles", flyingMsls)').body[0]);break
    else:raise AssertionError('shot condition not found')
    module=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    return module,counts


def install_deploy(module,runtime):
    from pathlib import Path
    tree,counts=instrument(Path(module.__file__).read_text())
    namespace=dict(module.__dict__,_guard_runtime=runtime)
    exec(compile(tree,module.__file__+'#diagnostic','exec'),namespace)
    module.R8ContestPyAgentSample01.deploy=namespace['deploy']
    return counts
