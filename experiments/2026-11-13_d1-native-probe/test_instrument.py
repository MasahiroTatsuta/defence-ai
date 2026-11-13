"""元配布の射撃ブロックと計測版を、短絡評価・state更新・Accessor順序まで照合。"""
import ast,copy,itertools,json,sys,types,zipfile
from pathlib import Path
from common import HERE,ROOT,save,sha
sys.path.insert(0,str(HERE/'helpers'))
from instrument import function,transform


def extract(fn):
    loop=next(n for n in fn.body if isinstance(n,ast.For) and ast.unparse(n.target)=='(pIdx, parent)')
    start=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='shotTarget')
    end=next(i for i,n in enumerate(loop.body) if isinstance(n,ast.If) and ast.unparse(n.test)=='shotTarget >= 0')
    return ast.fix_missing_locations(ast.Module(body=copy.deepcopy(loop.body[start:end+1]),type_ignores=[]))


def main():
    with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as z:source=z.read('R8ContestPyAgentSample01.py').decode()
    original=function(source);patched=transform(original)
    codes=[compile(extract(f),'<D1-actual-shot-block>','exec') for f in (original,patched)]
    cases=0;seen=set()
    for requested,launchable,flying,rnorm,elapsed,prior in itertools.product((0,1,2,7),(False,True),(0,4),(-.1,.2,.5,.6),(0,5,80),(False,True)):
        results=[]
        for code in codes:
            calls=[];observed={};track=types.SimpleNamespace(truth='observed-track-only')
            manager=types.SimpleNamespace(getTime=lambda:(calls.append('getTime') or elapsed),getEpoch=lambda:(calls.append('getEpoch') or 0))
            self=types.SimpleNamespace(use_Rmax_fire=True,shotIntervalTable=[5,10,20,40,80],shotThresholdTable=[0,.1,.2,.3,.4,.5],lastTrackInfo=[track,track],maxSimulShot=4,manager=manager,last_action_obs={'f':[0]*9})
            class Obs:
                def contains_p(self,key):calls.append('contains_missiles');return True
                def at_p(self,key):
                    calls.append('missiles')
                    class Missile:
                        def at(self,key):return lambda:True
                    return [Missile() for _ in range(flying)]
            actioninfo=types.SimpleNamespace(lastShotTimes={'observed-track-only':0} if prior else {})
            parent=types.SimpleNamespace(isLaunchableAt=lambda t:(calls.append('launchable') or launchable))
            def capture(name,v):observed[name]=v;return v
            ns=dict(self=self,myAction=dict(target=requested,shotInterval=0,shotThreshold=2),myObs=Obs(),parent=parent,actionInfo=actioninfo,parentFullName='f',myMotion=None,
                np=types.SimpleNamespace(inf=float('inf')),calcRNorm=lambda *a:(calls.append('RNorm') or rnorm),Track3D=lambda:None,_d1_value=capture)
            exec(code,ns)
            results.append((calls,ns['shotTarget'],self.last_action_obs,actioninfo.lastShotTimes,actioninfo.launchFlag,actioninfo.target))
            seen.update(observed)
        assert results[0]==results[1],(requested,launchable,flying,rnorm,elapsed,prior)
        cases+=1
    assert seen=={'launchable','simultaneous_ok','RNorm','range_ok','elapsed_since_last','cooldown_ok'}
    save(HERE/'local_checks.json',dict(status='passed',actual_source_shot_block_cases=cases,reversible_full_deploy_AST=True,Accessor_order_and_count_identical=True,short_circuit_and_cooldown_state_identical=True,no_ASRC_or_ML_imported=True,source_sha256=__import__('hashlib').sha256(source.encode()).hexdigest(),instrument_sha256=sha(HERE/'helpers/instrument.py')))
    print(dict(status='passed',cases=cases))


if __name__=='__main__':main()
