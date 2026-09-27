"""実deployスタブ/実ログ/4セルfixtureで16戦診断を検証。実torch/Ray/ASRCは使わない。"""
import ast
import contextlib
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import random
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build,HERE,ROOT,ARCHIVE
sys.path.extend([str(ARCHIVE/'helpers'),str(ROOT/'experiments/2026-09-24_h4-trace')])
from threshold_core import apply_threshold
from experiment_runtime import Runtime
from check_outputs import check_outputs,check_anchor,check_pair
from analyze import analyze
from trace_io import save
from inspect_decisions import check_decisions


def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,ValueError,RuntimeError,TimeoutError,KeyError,TypeError):return
    raise AssertionError('invalid case accepted')


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def core_tests():
    rng=random.getstate()
    for target in range(6):
        for threshold in range(6):
            action=[dict(turn=8,pitch=2,target=target,shotInterval=4,shotThreshold=threshold)]
            before=copy.deepcopy(action);out,reason=apply_threshold(action)
            assert action==before and out is not action
            expected=copy.deepcopy(action)
            if target:expected[0]['shotThreshold']=5
            assert out==expected and reason==('shot_threshold_max' if target else 'no_target')
    for a in ([],[{},{}],[dict(target=-1,shotThreshold=0)],[dict(target=6,shotThreshold=0)],
              [dict(target=1,shotThreshold=6)],[dict(target=1.2,shotThreshold=0)]):reject(apply_threshold,a)
    assert random.getstate()==rng


def deploy_tests(tmp):
    # 前回の実deploy本体の9分岐fixtureを再利用。元のAと、しきい値変更Dをそれぞれ実行。
    old=ROOT/'experiments/2026-09-25_guard-comparison/verify_local.py'
    text=old.read_text().replace('from build_notebook import build,HERE,ROOT,TRACE,ARCHIVE',
        f"ROOT=Path({str(ROOT)!r});HERE=ROOT/'experiments/2026-09-25_guard-comparison';TRACE=ROOT/'experiments/2026-09-24_h4-trace';ARCHIVE=TRACE/'recovered/h4_trace_20260924T155830Z_7bb3a2'")
    start=text.index('    # 本体と同じ水平座標変換');end=text.index('\n\ndef execute(',start)
    text=text[:start]+text[end:]
    for variant in ('A','D'):
        source=text
        if variant=='D':
            source=source.replace("Runtime(dest,'A',DummyRecorder())","Runtime(dest,'D',DummyRecorder())")
            source=source.replace('shotThresholdTable=[.5,.8]','shotThresholdTable=[0.,.1,.2,.3,.4,.5]')
            source=source.replace("runtime.views['agent']=view();runtime.after_policy(action,False,'agent',Space())", "runtime.views['agent']=view();applied=runtime.after_policy(action,False,'agent',Space())")
            source=source.replace("ns['deploy'](agent,copy.deepcopy(action))", "ns['deploy'](agent,copy.deepcopy(applied))")
            source=source.replace("runtime.flush(0,{'agent':action})", "runtime.flush(0,{'agent':applied})")
            source=source.replace("        gates=runtime.pending['agent']['gates'];", '''        if case=='fire':
            probe=make(case,[])
            probe_ns=dict(np=np,cos=math.cos,sin=math.sin,atan2=math.atan2,Track3D=Track,calcRNorm=lambda *a:.1)
            exec(compile(original,'<original baseline shot>','exec'),probe_ns)
            probe_ns['deploy'](probe,copy.deepcopy(action))
            assert probe.actionInfos['Red/RedF1'].launchFlag is False
        gates=runtime.pending['agent']['gates'];''')
        ns={'__name__':'fixture_definitions','__file__':str(old)};exec(compile(source,'<deploy fixtures>','exec'),ns)
        dest=tmp/variant;dest.mkdir();ns['deploy_tests'](dest)
        # installの旧C分岐へ入らず、Dでも回避設定がTrueのままであることを検査。
        install_text=source.replace("for variant in ('A','B','C'):","for variant in ('A','D'):")
        ns2={'__name__':'fixture_definitions','__file__':str(old)};exec(compile(install_text,'<installation fixture>','exec'),ns2)
        ns2['installation_tests']()
    # done、Policy resetによるpending/callsクリア、不正variantも確認。
    class Recorder:ids={}
    class Space:
        def contains(self,a):return 0<=a[0]['shotThreshold']<=5
    dest=tmp/'reset';dest.mkdir();rt=Runtime(dest,'D',Recorder())
    rt.views['agent']=dict(time=0)
    action=[dict(turn=1,pitch=2,target=1,shotInterval=3,shotThreshold=0)]
    assert rt.after_policy(action,False,'agent',Space())[0]['shotThreshold']==5 and rt.changed_actions==1
    assert rt.after_policy(None,True,'agent',Space()) is None
    rt.reset_policy();assert not rt.pending and rt.calls==0
    rt.close(False)
    reject(Runtime,tmp/'invalid','C',Recorder())


def actual_logs(spec):
    cached={}
    for seed in spec['seeds']:
        for color in ('Red','Blue'):
            p=ARCHIVE/f'matches/evaluation_A_{seed}_{color}'
            row=dict(seed=seed,color=color,variant='A')
            checked=check_outputs(p,row);cached[seed,color]=checked
            assert check_anchor(p,spec['baseline'][f'{seed}_{color}']) and check_pair(p,p)
            assert checked['decision']['changed_actions']==0
    return cached


def candidate_log_test(tmp):
    # 実Aログの1stepをD用の検査fixtureへ変換。力学の対戦再現ではなく、新チェック分岐の検査。
    src=ARCHIVE/'matches/evaluation_A_26092604_Blue'
    with gzip.open(src/'trace.jsonl.gz','rt') as p,gzip.open(src/'decisions.jsonl.gz','rt') as d:
        previous=json.loads(next(p))
        for physical_line,decision_line in zip(p,d):
            frame=json.loads(physical_line);record=json.loads(decision_line)
            rs=list(record['agents'].values())
            # 距離しきい値を上げても同stepの後続ゲート結果を捏造せずに済むサンプルを選ぶ。
            compatible=not any(r['gates'].get('range_ok') is False and r['gates']['r_norm']<=.5 for r in rs)
            changes=sum(r['original_action'][0]['target']>0 and r['original_action'][0]['shotThreshold']!=5 for r in rs)
            if compatible and changes:break
            previous=frame
        else:raise AssertionError('no suitable decision fixture')
    for name,r in record['agents'].items():
        r['variant']='D';r['guard']=None
        r['applied_action'],r['reason']=apply_threshold(r['original_action'])
        r['changed']=r['applied_action']!=r['original_action']
        if r['applied_action'][0]['target']>0:r['gate_limits']['shot_threshold']=.5
        frame['actions'][name]=copy.deepcopy(r['applied_action'])
    dest=tmp/'candidate_log';dest.mkdir()
    encode=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
    def write():
        raw=encode(record)
        with gzip.open(dest/'trace.jsonl.gz','wb') as f:f.write(encode(previous)+encode(frame))
        with gzip.open(dest/'decisions.jsonl.gz','wb') as f:f.write(raw)
        save(dest/'decision_manifest.json',dict(completed=True,canonicalization_version=2,variant='D',frames=1,
            policy_calls=len(record['agents']),changed_actions=changes,return_actions=0,mws_priority_actions=0,
            sha256=hashlib.sha256(raw).hexdigest(),uncompressed_bytes=len(raw)))
    write();row=dict(color='Blue',variant='D',trace=dict(steps=1))
    checked=check_decisions(dest,row);assert checked['changed_actions']==changes
    name=next(k for k,r in record['agents'].items() if r['changed'])
    # actionの物理ログ対応とhashを維持しても、意図しないturn変更は拒否される。
    record['agents'][name]['applied_action'][0]['turn']=(record['agents'][name]['applied_action'][0]['turn']+1)%11
    frame['actions'][name]=copy.deepcopy(record['agents'][name]['applied_action']);write()
    reject(check_decisions,dest,row)


def notebook_tests(tmp,codes,spec,cached):
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3'
    inputs=tmp/'input';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(prep/'submission_runtime_bundle'/n)
    name='learner50_20260923_candidate.zip';(bundle/name).symlink_to(ROOT/'submissions'/name)
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("find_inputs('/kaggle/input',",f'find_inputs({str(inputs)!r},')
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.dict(sys.modules,{'runtime':runtime}),patch('socket.create_connection',side_effect=OSError('fixture offline')):
        ns={};execute(first,ns)
    assert ns['state']['planned_matches']==16 and ns['DEADLINE']-ns['STARTED']==10800
    calls=[]
    def fake(cmd,logfile,**kw):
        logfile.write_text('fixture only\n');assert kw['deadline']==ns['DEADLINE']
        if cmd[1].endswith('restore_runtime.py') or cmd[1:3]==['-m','pip']:return .1
        if cmd[1].endswith('check_runtime.py'):shutil.copy2(ARCHIVE/'environment.json',Path(cmd[2]));return .1
        dest=Path(cmd[2]);seed=int(cmd[3]);v=cmd[4];c=cmd[cmd.index('--color')+1];repeat=int(dest.name.rsplit('_',1)[1])
        assert cmd[1].endswith('compare_validate.py') and kw['timeout']==600 and kw['env']['PYTHONHASHSEED']==str(seed)
        assert cmd[cmd.index('--time-out')+1]=='3.0' and cmd[cmd.index('--memory-limit')+1]=='7.5'
        src=ARCHIVE/f'matches/evaluation_A_{seed}_{c}'
        shutil.copytree(src/'0',dest/'0')
        for n in ('metrics.json','trace_manifest.json','rng_initial.json','decision_manifest.json','initial_config.json'):shutil.copy2(src/n,dest/n)
        p=dest/'decision_manifest.json';d=json.loads(p.read_text());d['variant']=v
        if v=='D':d['changed_actions']=10
        save(p,d);calls.append([v,seed,c,repeat]);return .1
    def checked(dest,row):
        answer=copy.deepcopy(cached[row['seed'],row['color']]);answer['trace']=json.loads((dest/'trace_manifest.json').read_text())
        answer['decision']=json.loads((dest/'decision_manifest.json').read_text());return answer
    ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns)
    with patch('check_outputs.check_outputs',checked):execute(codes[3],ns)
    assert calls==spec['schedule'] and ns['state']['status']=='shot_complete_pending_recovery'
    report=json.loads((ns['OUT']/'analysis.json').read_text());assert report['complete'] and report['candidate_action_exercised']
    assert report['groups']['D']['changed_actions']==40 and report['groups']['A']['changed_actions']==0
    assert report['groups']['A']['unique_conditions']==4 and 'se' not in str(report['groups'].keys())
    assert len(ns['state']['reproducibility'])==len(ns['state']['initial_pairs'])==8
    saved=copy.deepcopy(ns['state']);reject(execute,codes[3],ns)
    for mode in ('baseline','repeat','initial','error','budget','helper'):
        ns['OUT']=tmp/mode;ns['OUT'].mkdir();ns['DEADLINE']=time.monotonic()+(1 if mode=='budget' else 10800)
        ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None);count=0
        def failing(cmd,logfile,**kw):
            nonlocal count
            count+=1
            if mode=='error' and count==10:raise RuntimeError('fixture battle failure')
            elapsed=fake(cmd,logfile,**kw);dest=Path(cmd[2])
            if (mode=='baseline' and count==1) or (mode=='repeat' and count==10):
                p=dest/'decision_manifest.json';d=json.loads(p.read_text());d['sha256']='wrong';save(p,d)
            if mode=='initial' and count==9:
                p=dest/'initial_config.json';d=json.loads(p.read_text());d['unexpected']=1;save(p,d)
            if mode=='helper' and count==1:(ns['HELPERS']/'threshold_core.py').write_text('fixture tampering')
            return elapsed
        ns['run']=failing
        with patch('check_outputs.check_outputs',checked):reject(execute,codes[3],ns)
        expected={'baseline':('baseline_mismatch',1,0),'repeat':('reproducibility_failed',10,0),'initial':('initial_pair_mismatch',9,0),
            'error':('failed',9,1),'budget':('failed',0,0),'helper':('failed',0,1)}[mode]
        assert (ns['state']['status'],len(ns['state']['matches']),ns['state']['error_matches'])==expected,mode
        assert json.loads((ns['OUT']/'summary.json').read_text())==ns['state']
        assert json.loads((ns['OUT']/'analysis.json').read_text())['decision']=='pending'
    # 反復1の成績は記述集計に入れず、欠損/エラー/0変更では採用根拠としない。
    changed=copy.deepcopy(saved)
    for r in changed['matches']:
        if r['repeat']==1:r['score']=.999
    assert analyze(saved,spec)['groups']==analyze(changed,spec)['groups']
    bad=copy.deepcopy(saved);bad['matches'].pop();assert not analyze(bad,spec)['complete']
    bad=copy.deepcopy(saved);bad['error_matches']=1;assert not analyze(bad,spec)['complete']
    bad=copy.deepcopy(saved)
    for r in bad['matches']:r['decision']['changed_actions']=0
    assert not analyze(bad,spec)['candidate_action_exercised']


def main():
    codes,spec=build();core_tests()
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);deploy_tests(tmp);candidate_log_test(tmp);cached=actual_logs(spec);notebook_tests(tmp,codes,spec,cached)
    md=(ROOT/'kaggle_nb/notebooks/shot_threshold_diagnostics_cells.md').read_text()
    for c in codes:assert '\n'+c.rstrip()+'\n```' in md
    base=json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    old=[''.join(c['source']) for c in base['cells'] if c['cell_type']=='code'];assert codes[1:3]==old[1:3]
    assert not any(m in sys.modules for m in ('torch','ray','ASRCAISim1'))
    print('PASS: one-field action/RNG/reset; actual deploy 9 branches for A/D; evasion remains enabled; real four A logs and ammo checks; 4-cell/16-match fixture and six failure gates; repeat-excluded descriptive report. No real torch/Ray/simulator loaded.')


if __name__=='__main__':main()
