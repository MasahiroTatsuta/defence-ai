"""元deployの計算を1回だけ評価して記録。逆変換ASTで元関数との一致も検査。"""
import ast,copy

TARGETS={
 'parent.isLaunchableAt(self.lastTrackInfo[shotTarget])':'launchable',
 'flyingMsls < self.maxSimulShot':'simultaneous_ok',
 'r <= shotThreshold':'range_ok',
 'self.manager.getTime() - actionInfo.lastShotTimes[t.truth]':'elapsed_since_last',
 'self.manager.getTime() - actionInfo.lastShotTimes[t.truth] >= shotInterval':'cooldown_ok',
 'calcRNorm(parent, myMotion, t, False)':'RNorm',
}


def function(source):
    tree=ast.parse(source)
    return next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='deploy')


def transform(original):
    found=[]
    class Rewrite(ast.NodeTransformer):
        def visit(self,node):
            text=ast.unparse(node) if isinstance(node,ast.expr) else None
            result=super().visit(node)
            if text in TARGETS:
                name=TARGETS[text];found.append(name)
                return ast.copy_location(ast.Call(func=ast.Name(id='_d1_value',ctx=ast.Load()),args=[ast.Constant(name),result],keywords=[]),node)
            return result
    result=Rewrite().visit(copy.deepcopy(original))
    loop=next(n for n in result.body if isinstance(n,ast.For) and ast.unparse(n.target)=='(pIdx, parent)')
    index=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='myAction')
    loop.body.insert(index+1,ast.parse('_d1_begin(parentFullName,myAction,self.lastTrackInfo)').body[0])
    loop.body.append(ast.parse('_d1_done(shotTarget,flyingMsls,shotInterval,shotThreshold,myObs)').body[0])
    result=ast.fix_missing_locations(result)
    assert sorted(found)==sorted(TARGETS.values()),found
    class Undo(ast.NodeTransformer):
        def visit_Call(self,n):
            if isinstance(n.func,ast.Name) and n.func.id=='_d1_value':return self.visit(n.args[1])
            return self.generic_visit(n)
        def visit_Expr(self,n):
            if isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id in ('_d1_begin','_d1_done'):return None
            return self.generic_visit(n)
    reverted=Undo().visit(copy.deepcopy(result))
    assert ast.dump(reverted,include_attributes=False)==ast.dump(original,include_attributes=False)
    return result
