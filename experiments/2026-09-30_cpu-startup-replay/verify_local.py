"""実ログ12戦と新規対戦の代用で検査。実torch/ASRC/Rayは起動しない。"""
import contextlib
import copy
import gzip
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build,ROOT,HERE,PREVIOUS,ARCHIVE,RUN_ID,read,digest
sys.path.append(str(ARCHIVE/'helpers'))
import artifacts
import check_outputs as outputs
from check_result import check_result
from trace_io import save
from cold_action_timing import ColdActionTiming
from full_replay_check import check_full_replay
from replay_inputs import prepare_references


def reject(fn):
    try:fn()
    except (AssertionError,RuntimeError,ValueError,TimeoutError):return
    raise AssertionError('invalid case accepted')


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def timer_test():
    policy=types.SimpleNamespace(model=None,model_weight='fixed');calls=[]
    def action(args,limit):
        calls.append((args[-1],limit));policy.model='loaded';return {'unchanged':[1,2,3]}
    modules={n:types.ModuleType(n) for n in ('sympy','torch.fx.experimental.symbolic_shapes')}
    with patch.dict(sys.modules,modules),patch('cold_action_timing.tracemalloc.is_tracing',lambda:True):
        timer=ColdActionTiming(action,TimeoutError,'Blue');args=({'own':policy},'Blue')
        assert timer(args,3.0)==timer(args,3.0)=={'unchanged':[1,2,3]}
        assert timer.cold_model_verified and len(timer.wall['Blue'])==2
        reject(lambda:ColdActionTiming(action,TimeoutError,'Blue')(args,3.0))
        policy.model=None
        reject(lambda:ColdActionTiming(action,TimeoutError,'Blue')(args,4.0))
        def fail(args,limit):raise TimeoutError('fixture')
        timer=ColdActionTiming(fail,TimeoutError,'Blue');reject(lambda:timer(args,3.0))
        assert timer.failures[0]['timeout'] and timer.cold_model_verified
        assert len(calls)==2


def replay_rejection_test(tmp,spec):
    source=ARCHIVE/'matches'/spec['schedule'][0]['name'];dest=tmp/'mutated';shutil.copytree(source,dest)
    assert check_full_replay(source,dest)['full_trajectory_equal']
    for name,key in [('trace_manifest.json','trace_sha256'),('decision_manifest.json','sha256'),('trace_manifest.json','frames')]:
        p=dest/name;good=p.read_bytes();value=read(p);value[key]='changed';save(p,value)
        reject(lambda:check_full_replay(source,dest));p.write_bytes(good)
    p=dest/'0/validation_results.json';good=p.read_bytes();value=read(p)
    next(iter(value['details'].values()))['scores']['Blue']+=.01;save(p,value)
    reject(lambda:check_full_replay(source,dest));p.write_bytes(good)
    p=dest/'rng_initial.json';good=p.read_bytes();p.write_text('{}');reject(lambda:check_full_replay(source,dest));p.write_bytes(good)
    # 内容だけ改変し目録を変えない場合も、全経路hashの再計算段階で拒否。
    p=dest/'trace.jsonl.gz';data=gzip.decompress(p.read_bytes());p.write_bytes(gzip.compress(data.replace(b'"time":0.0',b'"time":0.1',1)))
    row=check_result(dest,spec['schedule'][0]['color']);row.update(seed=26092914,variant='A')
    reject(lambda:outputs.check_outputs(dest,row))


def notebook_test(tmp,codes,comp,spec):
    inputs=tmp/'inputs';bundle=inputs/'preparation';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for name in ('payload','helpers','bundle_manifest.json'):(bundle/name).symlink_to(prep/name)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
    previous=inputs/RUN_ID;previous.mkdir();inventory=read(PREVIOUS/'recovery_inventory.json')
    for name,item in inventory.items():
        if name in spec['reference_files'] or name.startswith('weights_input/') or name=='bundle_manifest.json':
            p=previous/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(ROOT/item['stored'])
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    fourth=codes[3].replace("'/kaggle/input'",repr(str(inputs)))
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
    with patch.object(artifacts,'probe_offline',lambda:{'fixture':True}),patch.dict(sys.modules,{'runtime':runtime}):
        ns={};execute(first,ns)
    assert ns['BUNDLE']==bundle and ns['state']['weight_input']['kind']=='directory'
    assert ns['REPLAY_SPEC']==spec and ns['state']['planned_matches']==13
    # 参照Outputの欠損/改変をコピー前に拒否する。
    p=previous/'summary.json';target=p.resolve();p.unlink();p.write_text('{}')
    reject(lambda:prepare_references(inputs,tmp/'unused',spec));p.unlink();p.symlink_to(target)
    calls=[];fault=None;failed_name=spec['schedule'][-1]['name']
    real_check_result=ns['check_result'];real_outputs=outputs.check_outputs
    def fake(cmd,logfile,**kw):
        if cmd[1].endswith('restore_runtime.py') or cmd[1:3]==['-m','pip']:
            logfile.write_text('fixture only');return .1
        if cmd[1].endswith('check_runtime.py'):shutil.copyfile(ARCHIVE/'environment.json',cmd[2]);return .1
        dest=Path(cmd[2]);card=next(c for c in spec['schedule'] if c['name']==dest.name)
        assert kw['timeout']==600 and kw['deadline']==ns['DEADLINE']
        assert kw['env']['CUDA_VISIBLE_DEVICES']=='' and kw['env']['PYTHONHASHSEED']==str(card['seed'])
        assert cmd[cmd.index('--time-out')+1]=='3.0' and cmd[cmd.index('--memory-limit')+1]=='7.5'
        assert digest((ns['REPO']/'SubmissionAgent/__init__.py').read_bytes())==spec['agent_sha256']['eager_dependency']
        assert digest((ns['REPO']/'SubmissionAgent/model.pth').read_bytes())==comp['weight_manifest']['candidates'][card['candidate']]['sha256']
        calls.append(dest.name)
        if fault=='process_error':raise RuntimeError('fixture process error')
        source=ARCHIVE/'matches'/dest.name
        for path in source.rglob('*'):
            if path.is_file() and path.name not in ('agent_manifest.json','active_checkpoint.json'):
                p=dest/path.relative_to(source);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,p)
        m=read(dest/'metrics.json');m['cold_model_verified']=fault!='warm_model';save(dest/'metrics.json',m)
        if fault=='mismatch':
            p=dest/'0/validation_results.json';v=read(p);next(iter(v['details'].values()))['scores']['Blue']+=.01;save(p,v)
        if fault=='helper':(ns['HELPERS']/'cold_action_timing.py').write_text('modified')
        return .1
    def checked_result(dest,color):
        if Path(dest).name==failed_name:
            # 失敗カードの新しい完走経路は存在しないので、この1戦だけ完走結果を代用。
            return dict(color=color,score=.5,outcome='draw')
        return real_check_result(dest,color)
    def checked_outputs(dest,row):
        if Path(dest).name==failed_name:return {'fixture_only':True}
        return real_outputs(dest,row)
    ns['run']=fake;ns['check_result']=checked_result
    execute(codes[1],ns);execute(codes[2],ns)
    with patch.object(outputs,'check_outputs',checked_outputs):execute(fourth,ns)
    assert calls==[c['name'] for c in spec['schedule']]
    assert ns['state']['status']=='full_replays_complete_pending_recovery'
    assert len(ns['state']['matches'])==13 and len(ns['state']['replay_checks'])==12
    assert ns['state']['previous_timeout_completed']
    report=read(ns['OUT']/'replay_analysis.json')
    assert report['auto_adopt'] is False and report['performance']=='not_evaluable' and report['original_comparison_matches']==81
    assert report['remaining_original_comparison_matches']==51
    print('PASS: real 12 reference/full-replay checks; fourth-cell fixture 13 matches; fixed two-Output inputs',flush=True)
    # 以後は参照12戦の再読込を省き、runnerの中断/保全を検査する。
    references=ns['REFERENCES'];helper=ns['HELPERS']/'cold_action_timing.py';good=helper.read_bytes()
    for fault in ('process_error','mismatch','warm_model','helper','budget'):
        ns['OUT']=tmp/fault;ns['OUT'].mkdir();ns['state']=dict(status='ready_to_evaluate',matches=[],active_match=None)
        ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 10800)
        with patch('replay_inputs.prepare_references',lambda *a:references),patch.object(outputs,'check_outputs',lambda *a:{}):
            reject(lambda:execute(fourth,ns))
        assert ns['state']['status']=='failed' and ns['state']['matches']==[]
        assert read(ns['OUT']/'replay_analysis.json')['auto_adopt'] is False
        helper.write_bytes(good)


def main():
    codes,comp,spec=build();timer_test()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory);replay_rejection_test(tmp,spec);notebook_test(tmp,codes,comp,spec)
    assert not any(m in sys.modules for m in ('torch','ray','tensorflow','ASRCAISim1'))
    md=(ROOT/'kaggle_nb/notebooks/cpu_startup_replay_cells.md').read_text()
    assert all('\n'+c.rstrip()+'\n```' in md for c in codes)
    print('PASS: cold load / continued timing / timeout; trace/result/RNG mutation; budget/helper/error gates; Notebook/cell agreement. No actual simulator/torch loaded.')


if __name__=='__main__':main()
