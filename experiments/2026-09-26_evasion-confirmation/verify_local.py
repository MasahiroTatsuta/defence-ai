"""標準ライブラリのみ。実ログ検査、seed単位SE、4セル/84戦順序と停止保存を検証。"""
import ast
import contextlib
import copy
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import statistics
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build,HERE,ROOT,PREVIOUS,ARCHIVE
sys.path.extend([str(PREVIOUS),str(ROOT/'experiments/2026-09-24_h4-trace'),str(ARCHIVE/'helpers')])
from analyze import analyze
from check_outputs import check_outputs,check_anchor,check_pair
from trace_io import save
from check_result import check_result


def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,TimeoutError,KeyError):return
    raise AssertionError('invalid case accepted')


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def stats_tests(spec):
    rows=[]
    for phase,seed,color,v in spec['schedule']:
        i=spec['seeds'].index(seed) if phase=='evaluation' else 0
        score=.45+(i%5)*.01+(0 if color=='Red' else .05)+(0 if v=='A' else .04+i*.004)
        rows.append(dict(phase=phase,seed=seed,color=color,variant=v,score=score,outcome='win',own_escort_alive=True,own_fighters_alive=2))
    state=dict(matches=rows,status='evasion_complete_pending_recovery',error_matches=0,anchor_checks=[True]*4,
        paired_checks=[dict(seed=s,color=c,matched=True) for s in spec['seeds'] for c in ('Red','Blue')])
    report=analyze(state,spec);assert report['complete'] and report['primary']['decision']=='candidate_pending_recovery'
    ds=[.04+i*.004 for i in range(20)]
    assert math.isclose(report['primary']['mean'],statistics.mean(ds))
    assert math.isclose(report['primary']['se'],statistics.stdev(ds)/math.sqrt(20))
    assert report['groups']['C']['fighter_losses']==80 and report['groups']['A']['matches']==40
    # 再現戦の成績は任意でも主指標に入らない。
    changed=copy.deepcopy(state)
    for r in changed['matches']:
        if r['phase']=='anchor':r['score']=.999
    assert analyze(changed,spec)==report
    for mode in ('partial','error','status','anchor','pair'):
        bad=copy.deepcopy(state)
        if mode=='partial':bad['matches'].pop()
        elif mode=='error':bad['error_matches']=1
        elif mode=='status':bad['status']='failed'
        elif mode=='anchor':bad['anchor_checks'].pop()
        else:bad['paired_checks'].pop()
        assert analyze(bad,spec)['primary']['decision']=='pending'
    for value in (float('nan'),float('inf'),-1,1.1):
        bad=copy.deepcopy(state);bad['matches'][-1]['score']=value;reject(analyze,bad,spec)
    bad=copy.deepcopy(state);bad['matches'].append(bad['matches'][-1]);reject(analyze,bad,spec)
    # 同一差はSE=0として保留、逆符号なら悪化、符号が不安定なら保留。
    for mode,expected in [('zero','pending_zero_se'),('worse','worse'),('uncertain','inconclusive'),('side','pending_side_regression'),('side_zero','pending_zero_se')]:
        bad=copy.deepcopy(state)
        for r in bad['matches']:
            if r['phase']!='evaluation':continue
            i=spec['seeds'].index(r['seed']);r['score']=.5
            if r['variant']=='C':
                r['score']+={'zero':.125,'worse':-.04-i*.004,'uncertain':.1*(-1 if i%2 else 1),
                    'side':(-.04-i*.001 if r['color']=='Red' else .3+i*.0015),
                    'side_zero':(-.125 if r['color']=='Red' else .3+i*.0015)}[mode]
        assert analyze(bad,spec)['primary']['decision']==expected,mode


def logs_tests(spec,tmp):
    # 未変更wrapperの実A/C・両陣営を、今回の追加チェッカーで検査。
    summary=json.loads((ARCHIVE/'summary.json').read_text())
    for r in summary['matches']:
        if r['seed']!=24092401 or r['repeat']:continue
        if r['variant'] not in ('A','C'):continue
        dest=ARCHIVE/r['directory'];checked=check_outputs(dest,r)
        assert checked['trace']==r['trace'] and checked['decision']==r['decision']
        assert check_anchor(dest,spec['baseline'][f"{r['variant']}_{r['color']}"])
    for color in ('Red','Blue'):
        assert check_pair(ARCHIVE/f'matches/A_24092401_{color}_0',ARCHIVE/f'matches/C_24092401_{color}_0')
    dest=tmp/'corrupt';shutil.copytree(ARCHIVE/'matches/C_24092401_Red_0',dest)
    expected=spec['baseline']['C_Red'];data=json.loads((dest/'decision_manifest.json').read_text())
    data['sha256']='wrong';save(dest/'decision_manifest.json',data);reject(check_anchor,dest,expected)
    config=json.loads((dest/'initial_config.json').read_text());config['extra_unplanned_change']=1
    save(dest/'initial_config.json',config);reject(check_pair,ARCHIVE/'matches/A_24092401_Red_0',dest)


def notebook_tests(tmp,codes,spec):
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    inputs=tmp/'input';bundle=inputs/'bundle';bundle.mkdir(parents=True);source=prep/'submission_runtime_bundle'
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(source/n)
    name='learner50_20260923_candidate.zip';(bundle/name).symlink_to(ROOT/'submissions'/name)
    work=tmp/'work';work.mkdir()
    code=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("find_inputs('/kaggle/input',",f'find_inputs({str(inputs)!r},')
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.dict(sys.modules,{'runtime':runtime}),patch('socket.create_connection',side_effect=OSError('fixture offline')):
        ns={};execute(code,ns)
    assert ns['state']['planned_matches']==84 and ns['DEADLINE']-ns['STARTED']==8*3600
    calls=[]
    def fake(command,logfile,**kwargs):
        logfile.write_text('fixture only\n');assert kwargs['deadline']==ns['DEADLINE']
        if command[1].endswith('restore_runtime.py'):return .1
        if command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copy2(ARCHIVE/'environment.json',Path(command[2]));return .1
        dest=Path(command[2]);seed=int(command[3]);v=command[4];c=command[command.index('--color')+1]
        phase=dest.name.split('_')[0]
        assert command[1].endswith('compare_validate.py') and kwargs['timeout']==600
        assert kwargs['env']['PYTHONHASHSEED']==str(seed)
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        src=ARCHIVE/f'matches/{v}_24092401_{c}_0'
        shutil.copytree(src/'0',dest/'0')
        for n in ('metrics.json','trace_manifest.json','rng_initial.json','decision_manifest.json','initial_config.json'):shutil.copy2(src/n,dest/n)
        calls.append([phase,seed,c,v]);return .1
    # 対戦自体はスタブ。今回の実ログチェッカーは上で原本に対して独立実行済み。
    def checked(dest,row):
        return dict(trace=json.loads((dest/'trace_manifest.json').read_text()),decision=json.loads((dest/'decision_manifest.json').read_text()),
            own_escort_alive=row['outcome']!='loss',own_fighters_alive=3,warning_actions=1)
    ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns)
    with patch('check_outputs.check_outputs',checked):execute(codes[3],ns)
    assert calls==spec['schedule']
    assert ns['state']['status']=='evasion_complete_pending_recovery' and len(ns['state']['matches'])==84
    assert ns['state']['anchor_checks']==[True]*4 and len(ns['state']['paired_checks'])==40
    assert json.loads((ns['OUT']/'analysis.json').read_text())['evaluation_matches']==80
    reject(execute,codes[3],ns)
    for mode in ('anchor','pair','error','budget','helper'):
        ns['OUT']=tmp/mode;ns['OUT'].mkdir();ns['DEADLINE']=time.monotonic()+(1 if mode=='budget' else 28800)
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        count=0
        def failing(command,logfile,**kwargs):
            nonlocal count
            count+=1
            if mode=='error' and count==6:raise RuntimeError('fixture failure')
            answer=fake(command,logfile,**kwargs);dest=Path(command[2])
            if mode=='anchor' and count==1:
                p=dest/'decision_manifest.json';d=json.loads(p.read_text());d['sha256']='wrong';save(p,d)
            if mode=='pair' and count==6:
                p=dest/'rng_initial.json';d=json.loads(p.read_text());d['seed']=-1;save(p,d)
            if mode=='helper' and count==1:(ns['HELPERS']/'analyze.py').write_text('tampered fixture')
            return answer
        ns['run']=failing
        with patch('check_outputs.check_outputs',checked):reject(execute,codes[3],ns)
        expected={'anchor':('anchor_mismatch',1,0),'pair':('pair_mismatch',6,0),'error':('failed',5,1),
            'budget':('failed',0,0),'helper':('failed',0,1)}[mode]
        assert (ns['state']['status'],len(ns['state']['matches']),ns['state']['error_matches'])==expected,mode
        assert json.loads((ns['OUT']/'analysis.json').read_text())['primary']['decision']=='pending'
        assert json.loads((ns['OUT']/'summary.json').read_text())==ns['state']


def main():
    codes,spec=build();stats_tests(spec)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);logs_tests(spec,tmp);notebook_tests(tmp,codes,spec)
    md=(ROOT/'kaggle_nb/notebooks/evasion_confirmation_cells.md').read_text()
    for code in codes:assert '\n'+code.rstrip()+'\n```' in md
    base=json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    old=[''.join(c['source']) for c in base['cells'] if c['cell_type']=='code']
    assert codes[1:3]==old[1:3]
    for n in ('trace_io.py','compare_trace.py','guard_core.py','instrument_deploy.py','experiment_runtime.py','compare_results.py','compare_validate.py'):
        assert spec['helper_sha256'][n]==hashlib.sha256((ARCHIVE/'helpers'/n).read_bytes()).hexdigest()
    assert not any(k in sys.modules for k in ('torch','ray','ASRCAISim1','numpy'))
    print('PASS: real A/C four anchors and paired initial config; clustered SE and decision gates; 4-cell/84-match fixture; baseline/pair/error/budget/hash stop retention; Notebook parity. No simulator/Ray/torch/NumPy loaded.')


if __name__=='__main__':main()
