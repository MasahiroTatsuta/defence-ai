"""初期位置側への経路割当比較セルの方策・JSON・保存・集計を検証。対戦部分のみ記録済みfixtureを使用。"""
from contextlib import redirect_stdout
import importlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT/'experiments/2026-09-15_h4-direct-route/recovered/h4_route_20260915T134005Z_3095c0'
nb = json.loads((ROOT/'kaggle_nb/notebooks/h4_near_lane.ipynb').read_text())
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
for i, code in enumerate(codes):
    compile(code, f'cell{i+1}', 'exec')

with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)/'repo'
    repo.mkdir()
    for name in ('Agents','common','src','tests'):
        shutil.copytree(ROOT/name, repo/name, ignore=shutil.ignore_patterns('__pycache__'))
    (repo/'kaggle_nb').mkdir()
    for name in ('validate.py','kaggle_nb/run_matches.py'):
        shutil.copyfile(ROOT/name,repo/name)
    (repo/'ASRCAISim1').mkdir()
    (repo/'ASRCAISim1/__init__.py').write_text('')
    (repo/'ASRCAISim1/policy.py').write_text('class StandalonePolicy:\n    def __init__(self): pass\n')
    subprocess.run(['git','init','-q',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'-c','user.name=Notebook Test','-c',
                    'user.email=test@example.invalid','commit','-q','--allow-empty','-m','fixture'],check=True)
    prepare = codes[2].replace("Path('/kaggle/working/defence-ai')",f'Path({str(repo)!r})')
    prepare = prepare.replace("'/tmp/venv310/bin/python'",repr(sys.executable))
    prepare = prepare.replace("Path('/kaggle/working')",f'Path({tmp!r})')
    scope={}
    exec(compile(prepare,'prepare-cell','exec'),scope)
    assert list(scope['AGENTS'])==['A_h4','B_near_lane']
    sys.path.insert(0,str(repo))
    from gymnasium import spaces
    import gymnasium
    import numpy as np
    assert gymnasium.__version__=='1.2.2' and np.__version__=='1.26.4'
    modules={k:importlib.import_module('.'.join(v.parts)) for k,v in scope['AGENTS'].items()}
    params={k:json.loads((v/'args.json').read_text()) for k,v in scope['AGENTS'].items()}
    space=spaces.Dict({k:spaces.Discrete(n) for k,n in
                      {'turn':24,'speed':3,'alt':7,'target':6}.items()})
    def step(p,o):
        a=p.step(o,0.0,False,{},f"f{int(o['own'][8])}",None,space)
        assert space.contains(a) and all(type(v) is int for v in a.values()),a
        json.dumps({'actions':[{'data':{'1':a}}]})
        return a

    checked=0
    for logfile in (FIXTURE/'preflight').glob('*/*/0/log_0.json'):
        a=modules['A_h4'].getUserPolicy(params['A_h4'])
        b=modules['B_near_lane'].getUserPolicy(params['B_near_lane'])
        disabled=modules['B_near_lane'].getUserPolicy(dict(params['B_near_lane'],nearInitialLane=False))
        for snap in json.loads(logfile.read_text())['observations']:
            for o in snap['data'].values():
                o={k:np.asarray(v,dtype=np.float32) for k,v in o.items()}
                original=step(a,o);direct=step(b,o);off=step(disabled,o)
                assert off==original, 'Flag OFF must exactly reproduce H4'
                # 中央2機、警報中、境界付近は完全同一。
                if int(o['own'][8]) not in (1,4) or o['threat'][0]>0.5 or min(o['own'][5:8])<30:
                    assert direct==original
                for key in ('target','speed','alt'):
                    assert direct[key]==original[key],key
                checked+=1
    # 左右、固定、警報中の初期化、y=0、リセットを検証。
    def observation(idx,y,now=0,warning=0,x=-100):
        own=np.zeros(13,dtype=np.float32)
        own[0],own[1],own[5:8],own[8],own[9],own[10],own[11]=x,y,150,idx,8,now,1
        return dict(own=own,escorted=np.zeros(6),enemy=np.zeros(6),threat=np.array([warning,20.0]))
    for idx in (1,4):
        for y in (-20,0,20):
            p=modules['B_near_lane'].getUserPolicy(params['B_near_lane'])
            o=observation(idx,y)
            actual=step(p,o)
            lane=-90 if y<0 else (90 if y>0 else (-90 if idx==1 else 90))
            expected=p._nearestTurnIndex(math.degrees(math.atan2(lane-y,60)),24)
            assert actual['turn']==expected
            # 中央線をまたいでも当初の側を維持。
            later=observation(idx,-y,now=0.5)
            step(p,later)
            assert p.initial_lanes[f'f{idx}']==lane
            # 巻き戻しで前試合の状態を破棄し、新しい側を記録。
            p.flanked.add(f'f{idx}')
            step(p,observation(idx,-y,now=0))
            newlane=-90 if -y<0 else (90 if -y>0 else (-90 if idx==1 else 90))
            assert p.initial_lanes[f'f{idx}']==newlane and f'f{idx}' not in p.flanked
            p.flanked.add(f'f{idx}')
            p.step(o,0.0,True,{},f'f{idx}',None,space)
            assert p.initial_lanes[f'f{idx}']==lane and f'f{idx}' not in p.flanked
            # 初回が警報中でも、警報が終わった時点の位置ではなく初回位置で固定。
            p=modules['B_near_lane'].getUserPolicy(params['B_near_lane'])
            step(p,observation(idx,y,warning=1))
            step(p,observation(idx,-y,now=0.1))
            assert p.initial_lanes[f'f{idx}']==lane
            # 経由点通過後は基準H4と同じ追跡方向。
            step(p,observation(idx,lane,now=0.2,x=-40))
            assert f'f{idx}' in p.flanked
            q=observation(idx,lane,now=0.3,x=-30)
            q['escorted']=np.array([1,30,60,18,2,0.1])
            assert step(p,q)['turn']==14

    # 本番セル4を、実結果を返す子プロセスに接続して実行する。
    (repo/'validate.py').write_text('''
import argparse,json,os,shutil
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path');p.add_argument('--color');p.add_argument('--result-dir')
a,_=p.parse_known_args()
label=Path(a.myagent_module_path).name
dst=Path(a.result_dir)/'0'
shutil.copytree(Path(os.environ['H4_FIXTURE'])/'preflight/A_h4'/a.color/'0',dst)
if os.environ.get('H4_TEST_FAIL')==label:
    f=dst/'validation_results.json';r=json.loads(f.read_text());r['status']='error';f.write_text(json.dumps(r))
print('fixture preflight',label,a.color)
''')
    (repo/'kaggle_nb/run_matches.py').write_text('''
import argparse,json,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--myagent-module-path');p.add_argument('--num',type=int);p.add_argument('--json-out')
a,_=p.parse_known_args();assert a.num==100
label=Path(a.myagent_module_path).name
r=json.loads((Path(os.environ['H4_FIXTURE'])/'A_h4.json').read_text())
if os.environ.get('H4_BAD_BATCH')==label:r['matches'][0]['scores']['Red']=float('nan')
Path(a.json_out).write_text(json.dumps(r))
print('fixture batch',label)
''')
    os.environ['H4_FIXTURE']=str(FIXTURE)
    with redirect_stdout(io.StringIO()):exec(compile(codes[3],'evaluation-cell','exec'),scope)
    report=json.loads((scope['OUT']/'comparison.json').read_text())
    assert report['B_minus_A']==0
    assert '維持' in report['verdict']
    diagnostics=json.loads((scope['OUT']/'diagnostics.json').read_text())
    assert diagnostics['A_h4']==diagnostics['B_near_lane']
    assert diagnostics['A_h4']['wins']==149
    raw=json.loads((FIXTURE/'A_h4.json').read_text())['matches']
    assert diagnostics['A_h4']['wins_under900']==sum(x['outcome']=='win' and x['spentTime']<900 for x in raw)
    for envkey,label in [('H4_TEST_FAIL','B_near_lane'),('H4_BAD_BATCH','B_near_lane')]:
        scope['OUT']=Path(tmp)/envkey;scope['OUT'].mkdir()
        os.environ[envkey]=label
        try:
            with redirect_stdout(io.StringIO()):exec(compile(codes[3],'evaluation-cell','exec'),scope)
        except RuntimeError:
            assert not (scope['OUT']/'comparison.json').exists()
        else:raise AssertionError('Invalid result did not stop the experiment')
        finally:os.environ.pop(envkey,None)
    os.chdir(ROOT)
    print(f'PASS: {checked} real observations, actual Gymnasium/NumPy, 3 policies, JSON and action bounds.')
    print('PASS: flag OFF equivalence; inner/safety/shooting invariance; lane persistence/reset/waypoint tests; full cells 3/4; NaN and preflight errors.')
