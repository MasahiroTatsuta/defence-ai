"""82件の実ログ再検査と50件の代用実行。実シミュレータは起動しない。"""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
from unittest.mock import patch

from build_notebook import build,ROOT,HERE,OLD,REPLAY,ARCHIVE,REPLAY_ARCHIVE,read,digest
sys.path.append(str(REPLAY_ARCHIVE/'helpers'))
import artifacts
import check_outputs as outputs
import resume_verified
from resume_verified import restore,locate
from analyze_resume import analyze
from trace_io import save


def reject(fn):
    try:fn()
    except (AssertionError,RuntimeError,ValueError,TimeoutError,FileNotFoundError):return
    raise AssertionError('invalid input accepted')


def execute(code,ns):
    with contextlib.redirect_stdout(io.StringIO()):exec(code,ns)


def main():
    codes,spec=build()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory);inputs=tmp/'inputs';bundle=inputs/'preparation';bundle.mkdir(parents=True)
        prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
        for name in ('payload','helpers','bundle_manifest.json'):(bundle/name).symlink_to(prep/name)
        (bundle/'runtime.tar.gz').write_bytes(b'fixture: no actual runtime restored')
        (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
        for key,folder in (('old',OLD),('replay',REPLAY)):
            source=spec['sources'][key];inventory=read(folder/'recovery_inventory.json');base=inputs/source['run_id']
            for name in set(source['files'])|{n for n in inventory if n.startswith('weights_input/')}:
                p=base/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(ROOT/inventory[name]['stored'])
        # 本物の原本へのsymlinkを外してから改変し、保存版/内容の取り違えを拒否する。
        for key in ('old','replay'):
            p=inputs/spec['sources'][key]['run_id']/'summary.json';original=p.resolve();p.unlink();p.write_text('{}')
            reject(lambda:locate(inputs,spec['sources'][key]));p.unlink();p.symlink_to(original)
        src=spec['sources']['replay'];p=inputs/src['run_id']/'matches/evaluation_BenchMark_26092915_Blue_L50/trace_manifest.json'
        original=p.resolve();p.unlink();p.write_text('{}');reject(lambda:locate(inputs,src));p.unlink();p.symlink_to(original)
        work=tmp/'work';work.mkdir()
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
        fourth=codes[3].replace("'/kaggle/input'",repr(str(inputs)))
        runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *a,**kw:None
        with patch.object(artifacts,'probe_offline',lambda:{'fixture':True}),patch.dict(sys.modules,{'runtime':runtime}):
            ns={};execute(first,ns)
        assert ns['BUNDLE']==bundle and ns['state']['planned_matches']==132
        assert ns['state']['weight_input']['kind']=='directory'
        initial=None
        def actual_restore(*args):
            nonlocal initial
            result=restore(*args)
            initial=copy.deepcopy(args[2])
            assert len(initial['matches'])==82 and len(initial['paired_checks'])==27 and initial['excluded_replays']==12
            assert analyze(initial,spec)['primary']=='not_evaluable'
            assert initial['matches'][0]['provenance']['origin_run']==read(ARCHIVE/'summary.json')['previous_run']
            assert initial['matches'][33]['provenance']['origin_run']==ARCHIVE.name
            assert initial['matches'][81]['provenance']['origin_run']==REPLAY_ARCHIVE.name
            assert (args[1]/'previous_failures/action_timeout/metrics.json').exists()
            assert (args[1]/'previous_failures/missile_logging/trace.jsonl.gz').exists()
            assert len(list((args[1]/'replay_evidence').iterdir()))==12
            print('PASS: actual 82 matches + 12 replay proofs; origins 33/48/1; 27 pairs; previous failures retained',flush=True)
            return result
        calls=[];fault=None;actual_check_pair=outputs.check_pair
        def fake(cmd,logfile,**kw):
            if cmd[1].endswith('restore_runtime.py') or cmd[1:3]==['-m','pip']:
                logfile.write_text('fixture');return .1
            if cmd[1].endswith('check_runtime.py'):shutil.copyfile(ARCHIVE/'environment.json',cmd[2]);return .1
            dest=Path(cmd[2]);phase,opponent,seed,color,candidate=dest.name.split('_')
            assert cmd[4]=='A' and kw['timeout']==600 and kw['deadline']==ns['DEADLINE']
            assert kw['env']['PYTHONHASHSEED']==seed and kw['env']['CUDA_VISIBLE_DEVICES']==''
            assert cmd[cmd.index('--time-out')+1]=='3.0' and cmd[cmd.index('--memory-limit')+1]=='7.5'
            assert digest((ns['REPO']/'SubmissionAgent/model.pth').read_bytes())==spec['weight_manifest']['candidates'][candidate]['sha256']
            assert digest((ns['REPO']/'SubmissionAgent/__init__.py').read_bytes())==spec['agent_sha256']['eager_dependency']
            calls.append([phase,int(seed),color,opponent,candidate])
            if fault=='process_error':raise RuntimeError('fixture process failure')
            source=REPLAY_ARCHIVE/'matches'/('evaluation_BenchMark_26092915_Blue_L50' if seed=='26092915' and color=='Blue' and opponent=='BenchMark'
                else f'evaluation_{opponent}_26092914_{color}_L50')
            for name in ('0/validation_results.json','metrics.json','rng_initial.json','initial_config.json','trace_manifest.json','match.log'):
                p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,p)
            if fault=='warm_model':
                p=dest/'metrics.json';v=read(p);v['cold_model_verified']=False;save(p,v)
            if fault=='helper':(ns['HELPERS']/'cold_action_timing.py').write_text('tampered')
            if fault=='pair':(dest/'rng_initial.json').write_text('{}')
            return .1
        ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns)
        # restore()はimport済みの実チェッカーを保持。新規50対戦の物理ログ検査だけ代用。
        with patch.object(resume_verified,'restore',actual_restore),patch.object(outputs,'check_outputs',lambda *a:{}):
            exec(fourth,ns)
        assert calls==spec['schedule'][82:] and len(calls)==50
        assert len(ns['state']['matches'])==132 and len({r['directory'] for r in ns['state']['matches']})==132
        assert len(ns['state']['paired_checks'])==44 and ns['state']['error_matches']==0
        report=read(ns['OUT']/'analysis.json');assert report['status']=='complete_pending_recovery'
        assert report['origin_counts']==dict(original33=33,original48=48,replay_new1=1,current=50)
        assert report['auto_adopt'] is False
        for mutation in ('duplicate','missing','origin','code','order','failed','proof'):
            bad=copy.deepcopy(ns['state'])
            if mutation=='duplicate':bad['matches'].append(bad['matches'][-1])
            if mutation=='missing':bad['matches'].pop()
            if mutation=='origin':del bad['matches'][100]['provenance']
            if mutation=='code':bad['matches'][81]['provenance']['agent_init_sha256']='changed'
            if mutation=='order':bad['matches'][0],bad['matches'][1]=bad['matches'][1],bad['matches'][0]
            if mutation=='failed':bad['status']='failed';bad['error_matches']=1
            if mutation=='proof':bad['resume_verified']=False
            checked=analyze(bad,spec);assert checked['primary']=='not_evaluable' and not checked['selection_candidates'],mutation
        helper=ns['HELPERS']/'cold_action_timing.py';good=helper.read_bytes()
        for fault in ('process_error','warm_model','helper','budget','pair'):
            ns['OUT']=tmp/fault;ns['OUT'].mkdir();ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
            ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 21600)
            def quick_restore(root,out,state,s,b):
                state.update(copy.deepcopy(initial))
                # この代用実行では既存2件は旧fixture出力を参照する。
                for row in state['matches']:row['directory']=str(work/next(work.iterdir()).name/row['directory'])
            with patch.object(resume_verified,'restore',quick_restore),patch.object(outputs,'check_outputs',lambda *a:{}):
                reject(lambda:execute(fourth,ns))
            assert ns['state']['status']=='failed'
            assert len(ns['state']['matches'])==(83 if fault=='pair' else 82)
            assert read(ns['OUT']/'analysis.json')['primary']=='not_evaluable'
            helper.write_bytes(good)
    assert not any(n in sys.modules for n in ('torch','ray','tensorflow','ASRCAISim1'))
    md=(ROOT/'kaggle_nb/notebooks/cpu_weight_resume50_cells.md').read_text();assert all('\n'+c.rstrip()+'\n```' in md for c in codes)
    print('PASS: four cells / 82 inherited + 50 fixture / 44 groups; no duplicates; input/provenance/error/budget/pair guards. No real simulator/torch loaded.',flush=True)


if __name__=='__main__':main()
