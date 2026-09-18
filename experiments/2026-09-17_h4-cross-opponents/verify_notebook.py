"""セル3/4を一時リポジトリで検査。対戦だけはfixtureに置換する。"""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
FIXTURE=ROOT/'experiments/2026-09-16_h4-overnight/recovered/h4_overnight_20260916T121009Z_86750e'
nb=json.loads((ROOT/'kaggle_nb/notebooks/h4_cross_opponents.ipynb').read_text())
codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
with tempfile.TemporaryDirectory() as tmp:
    repo=Path(tmp)/'repo';repo.mkdir()
    for name in ('Agents','common','src','tests'):
        shutil.copytree(ROOT/name,repo/name,ignore=shutil.ignore_patterns('__pycache__'))
    (repo/'kaggle_nb').mkdir()
    for name in ('validate.py','kaggle_nb/run_matches.py'):
        shutil.copyfile(ROOT/name,repo/name)
    (repo/'ASRCAISim1').mkdir()
    (repo/'ASRCAISim1/__init__.py').write_text('')
    (repo/'ASRCAISim1/policy.py').write_text('class StandalonePolicy:\n    def __init__(self):pass\n')
    subprocess.run(['git','init','-q',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'-c','user.name=Notebook Test','-c','user.email=test@example.invalid',
                    'commit','-q','--allow-empty','-m','fixture'],check=True)
    prepare=codes[2].replace("Path('/kaggle/working/defence-ai')",f'Path({str(repo)!r})')
    prepare=prepare.replace("'/tmp/venv310/bin/python'",repr(sys.executable))
    prepare=prepare.replace("Path('/kaggle/working')",f'Path({tmp!r})')
    scope=dict(SESSION_STARTED_AT=time.time(),SESSION_BUDGET_SECONDS=8*3600)
    exec(compile(prepare,'prepare','exec'),scope)
    for label,path in scope['AGENTS'].items():
        for name in scope['EXPECTED_H4']:
            assert (path/name).read_bytes()==(FIXTURE/'A_h4'/name).read_bytes()
    (repo/'validate.py').write_text('''
import argparse,os,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for name in ('myagent-module-path','opponent-module-path','color','result-dir'):p.add_argument('--'+name)
a,_=p.parse_known_args();label=Path(a.myagent_module_path).name
assert (label=='A_benchmark' and a.opponent_module_path=='Agents/BenchMark') or (label=='B_legacy' and a.opponent_module_path=='Agents/RuleBasedV1') or (label=='C_mirror' and Path(a.opponent_module_path).name=='A_benchmark')
shutil.copytree(Path(os.environ['CROSS_FIXTURE'])/'preflight/A_h4'/a.color/'0',Path(a.result_dir)/'0')
''')
    (repo/'kaggle_nb/run_matches.py').write_text('''
import argparse,json,os
from pathlib import Path
p=argparse.ArgumentParser()
for name in ('myagent-module-path','opponent-module-path','json-out'):p.add_argument('--'+name)
p.add_argument('--num',type=int)
a,_=p.parse_known_args();label=Path(a.myagent_module_path).name
assert (label=='A_benchmark' and a.opponent_module_path=='Agents/BenchMark') or (label=='B_legacy' and a.opponent_module_path=='Agents/RuleBasedV1') or (label=='C_mirror' and Path(a.opponent_module_path).name=='A_benchmark')
rows=[]
for c in ('Red','Blue'):
 for i in range(a.num):
  score=(0.4 if i%2 else 0.6) if label=='C_mirror' else (0.5 if i%2 else 0.7)
  rows.append(dict(color=c,scores={c:score,('Red' if c=='Blue' else 'Blue'):1-score},status='success',outcome='win' if score>0.5 else ('draw' if score==0.5 else 'loss')))
if os.environ.get('CROSS_FAIL'):rows[0]['error']=True
Path(a.json_out).write_text(json.dumps(dict(matches=rows)))
''')
    os.environ['CROSS_FIXTURE']=str(FIXTURE)
    evaluate=codes[3].replace('time.sleep(min(2,','time.sleep(min(0.01,')
    with redirect_stdout(io.StringIO()):exec(compile(evaluate,'evaluate','exec'),scope)
    result=json.loads((scope['OUT']/'cross_opponents.json').read_text())
    summary=json.loads((scope['OUT']/'summary.json').read_text())
    assert summary['status']=='complete' and summary['complete_main_matches']==600
    assert result['complete'] and not result['adoption_decision']
    for label,r in result['results'].items():
        assert r['total']['n']==200 and not r['color_diagnostic_flag']
        assert r['by_color']['Red']['n']==r['by_color']['Blue']['n']==100
    assert result['results']['C_mirror']['total']['mean']==0.5
    assert not result['results']['C_mirror']['mirror_diagnostic_flag']
    for mode in ('error','budget'):
        scope['OUT']=Path(tmp)/mode;scope['OUT'].mkdir()
        if mode=='error':os.environ['CROSS_FAIL']='1'
        else:scope['SESSION_STARTED_AT']=time.time()-8*3600
        try:
            with redirect_stdout(io.StringIO()):exec(compile(evaluate,'evaluate','exec'),scope)
        except RuntimeError:
            assert mode=='error'
        else:
            assert mode=='budget'
        assert not (scope['OUT']/'cross_opponents.json').exists()
        summary=json.loads((scope['OUT']/'summary.json').read_text())
        assert summary['status']==('error' if mode=='error' else 'budget_stopped')
        os.environ.pop('CROSS_FAIL',None)
    os.chdir(ROOT)
    print('PASS: fixed H4 bytes, real Gym/JSON guards, correct opponents, 600-match cells, mirror and color summaries, errors and budget stops.')
