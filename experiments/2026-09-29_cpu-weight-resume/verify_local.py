"""実ログと破壊済みAssetの代用で記録修正/再現ゲート/33戦引継ぎを検証する。"""
import contextlib
import copy
import gzip
import hashlib
import importlib.util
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

from build_notebook import build, ROOT, HERE, PREVIOUS, ARCHIVE, RUN_ID
sys.path.append(str(ARCHIVE/'helpers'))
from trace_io import Recorder, encoded, save
from missile_state import missile_snapshot
from check_outputs import check_outputs
from check_result import check_result
from replay_check import check_replay
from resume_state import restore_prefix
from select_runtime_bundle import select_runtime_bundle
import artifacts
import select_runtime_bundle as bundle_selector


def read(path): return json.loads(Path(path).read_text())


def reject(fn, *args):
    try: fn(*args)
    except (AssertionError, ValueError, RuntimeError, TimeoutError, KeyError): return
    raise AssertionError('invalid case accepted')


def execute(code, ns):
    with contextlib.redirect_stdout(io.StringIO()): exec(code, ns)


def recorder_test(tmp):
    class Missile:
        def __init__(self, name, launched, alive):
            self.name=name; self.hasLaunched=launched; self.alive=alive
            self.launchedT=types.SimpleNamespace(toTT=lambda:types.SimpleNamespace(value=218.0))
        def getFullName(self): return self.name
        def getTeam(self): return 'Blue'
        def isAlive(self): return self.alive
        def pos(self): return [1,2,3]
        def vel(self): return [4,5,6]
        def observables(self):
            return dict(hasLaunched=self.hasLaunched, launchedT=dict(timeSystem='TT',value=218.0), mode='GUIDED',target={}) if self.alive else dict(fullName=self.name,isAlive=False)
        def getUUIDForTrack(self): return '00000000-0000-0000-0000-000000000000'
    assets=[Missile('live',True,True),Missile('dead',True,False),Missile('unlaunched_dead',False,False)]
    manager=types.SimpleNamespace(getAssets=lambda:[lambda a=a:a for a in assets],getAgents=lambda:[],getElapsedTime=lambda:219.0)
    module_spec=importlib.util.spec_from_file_location('original_trace',ARCHIVE/'helpers/trace_io.py')
    original=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(original)
    before=random.getstate(); olddir=tmp/'old';newdir=tmp/'new';olddir.mkdir();newdir.mkdir()
    old=original.Recorder(olddir,type('Fighter',(),{}),Missile);new=Recorder(newdir,type('Fighter',(),{}),Missile)
    a=old.snapshot(manager);b=new.snapshot(manager);old.close(True);new.close(True)
    assert set(a['missiles'])=={'live'} and set(b['missiles'])=={'live','dead'}
    assert a['missiles']['live']==b['missiles']['live']
    assert b['missiles']['dead']['launched_time']==dict(timeSystem='TT',value=218.0)
    assert random.getstate()==before
    assets[1].hasLaunched=False;assert missile_snapshot(assets[1],lambda x:x) is None


def recovered_fixture(tmp, spec):
    original=ARCHIVE/'matches'/spec['resume']['failed_card']
    row=dict(check_result(original,'Blue'),seed=26092911,variant='A')
    reject(check_outputs,original,row)  # 実失敗をローカルで再現。
    replay=tmp/'replay';shutil.copytree(original,replay)
    digest=hashlib.sha256();size=0
    # 欠落した破壊済み1発を仮想注入。これは実シミュレータの再現成功ではない。
    with gzip.open(original/'trace.jsonl.gz','rb') as src,gzip.open(replay/'trace.jsonl.gz','wb') as dst:
        for line in src:
            frame=json.loads(line)
            if frame['state']['time']>=219:
                frame['state']['missiles']['Blue/BlueF1/Missile1']=dict(team='Blue',alive=False,pos=[0,0,0],vel=[0,0,0],target=None,mode=None,launched_time=dict(timeSystem='TT',value=218.0))
            data=encoded(frame)+b'\n';digest.update(data);size+=len(data);dst.write(data)
    manifest=read(replay/'trace_manifest.json');manifest.update(trace_sha256=digest.hexdigest(),uncompressed_bytes=size,missile_recording_version=2);save(replay/'trace_manifest.json',manifest)
    checked=check_outputs(replay,row);assert checked['own_missiles_fired']==1
    assert check_replay(original,replay)['status']=='passed'
    p=replay/'0/validation_results.json';good=p.read_bytes();bad=json.loads(good);bad['win']=1;bad['loss']=0;save(p,bad)
    reject(check_replay,original,replay);p.write_bytes(good)
    p=replay/'decision_manifest.json';good=p.read_bytes();bad=json.loads(good);bad['sha256']='changed';save(p,bad)
    reject(check_replay,original,replay);p.write_bytes(good)
    return replay,checked


def notebook_test(tmp,codes,spec,replay,replay_checked):
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for name in ('payload','helpers','bundle_manifest.json'): (bundle/name).symlink_to(prep/name)
    (bundle/'learner50_20260923_candidate.zip').symlink_to(ROOT/'submissions/learner50_20260923_candidate.zip')
    (bundle/'runtime.tar.gz').write_bytes(b'fixture: actual runtime restoration is stubbed')
    (inputs/spec['weight_zip_name']).symlink_to(ROOT/'checkpoints/2026-09-29_cpu-weight-comparison'/spec['weight_zip_name'])
    old_input=inputs/RUN_ID;inventory=read(PREVIOUS/'recovery_inventory.json')
    for name in spec['resume']['files']:
        p=old_input/name;p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(ROOT/inventory[name]['stored'])
    # Input改変は原本へのsymlinkを外してから行う。検査前に止まることを確認。
    p=old_input/'comparison_spec.json';target=p.resolve();p.unlink();p.write_text('{}')
    reject(restore_prefix,inputs,tmp/'unused',{},spec);p.unlink();p.symlink_to(target)
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    fourth=codes[3].replace("'/kaggle/input'",repr(str(inputs)))
    runtime=types.ModuleType('runtime');runtime.save=save;runtime.run=lambda *args,**kw:None
    original_find = artifacts.find_inputs
    def dirty_first(root, filename):
        found = list(original_find(root, filename))
        if filename == 'bundle_manifest.json':
            found.sort(key=lambda p: p.parent.name != RUN_ID)
        return iter(found)
    # 旧セルを実行して今回のFileExistsErrorを再現。ディレクトリ列挙順だけを反転する。
    old_notebook = HERE/'recovered/cpu_weights_resume_20260929T120150Z_bdf457/defence-ai9.ipynb'
    old_first = next(''.join(c['source']) for c in read(old_notebook)['cells'] if c['cell_type']=='code')
    old_first = old_first.replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    with patch.dict(sys.modules,{'runtime':runtime}),patch('socket.create_connection',side_effect=OSError('fixture offline')),patch('artifacts.find_inputs',dirty_first):
        failed={}
        try: execute(old_first,failed)
        except FileExistsError: pass
        else: raise AssertionError('original bundle collision did not reproduce')
        assert failed['BUNDLE']==old_input and failed['state']['status']=='failed'
        assert not failed['state']['matches']
        with patch.object(bundle_selector,'find_inputs',dirty_first):
            ns={};execute(first,ns)
    assert ns['BUNDLE']==bundle and ns['state']['status']=='zip_prepared'
    assert any(x['path']==str(old_input) and x['reason']=='runtime_archive_missing' for x in ns['state']['runtime_bundle_selection'])
    # 両方の列挙順で同じ準備bundleを選ぶ。アーカイブがあっても展開済みAgentは拒否。
    for order in ([old_input/'bundle_manifest.json',bundle/'bundle_manifest.json'],[bundle/'bundle_manifest.json',old_input/'bundle_manifest.json']):
        with patch.object(bundle_selector,'find_inputs',lambda *args:iter(order)):
            assert select_runtime_bundle(inputs,ns['SPEC'])[0]==bundle
    (old_input/'runtime.tar.gz').write_bytes(b'not a preparation bundle')
    assert select_runtime_bundle(inputs,ns['SPEC'])[0]==bundle
    (old_input/'runtime.tar.gz').unlink()
    (bundle/'runtime.tar.gz').unlink();reject(select_runtime_bundle,inputs,ns['SPEC'])
    (bundle/'runtime.tar.gz').write_bytes(b'fixture: actual runtime restoration is stubbed')
    # 真の候補が複数ある場合も先頭を選ばない。
    with patch.object(bundle_selector,'find_inputs',lambda *args:iter([bundle/'bundle_manifest.json']*2)):
        reject(select_runtime_bundle,inputs,ns['SPEC'])
    print('PASS: original FileExistsError; runtime selection in both orders; dirty/missing/ambiguous bundle rejection',flush=True)
    calls=[]
    def fake(cmd,logfile,**kw):
        logfile.write_text('fixture only\n')
        if cmd[1].endswith('restore_runtime.py') or cmd[1:3]==['-m','pip']:return .1
        if cmd[1].endswith('check_runtime.py'):shutil.copyfile(ARCHIVE/'environment.json',cmd[2]);return .1
        dest=Path(cmd[2]);phase,opponent,seed,color,candidate=dest.name.split('_')
        assert kw['timeout']==600 and kw['deadline']==ns['DEADLINE'] and kw['env']['CUDA_VISIBLE_DEVICES']==''
        assert cmd[4]=='A' and cmd[cmd.index('--time-out')+1]=='3.0' and cmd[cmd.index('--memory-limit')+1]=='7.5'
        assert kw['env']['PYTHONHASHSEED']==seed
        weight=ns['REPO']/'SubmissionAgent/model.pth'
        assert hashlib.sha256(weight.read_bytes()).hexdigest()==spec['weight_manifest']['candidates'][candidate]['sha256']
        calls.append([phase,int(seed),color,opponent,candidate])
        src=replay if dest.name==spec['resume']['failed_card'] else ARCHIVE/f'matches/smoke_H4_26092900_{color}_L50'
        shutil.copytree(src/'0',dest/'0')
        for name in ('metrics.json','rng_initial.json','initial_config.json','trace_manifest.json','decision_manifest.json'):
            shutil.copyfile(src/name,dest/name)
        if dest.name==spec['resume']['failed_card']:
            shutil.copyfile(replay/'trace.jsonl.gz',dest/'trace.jsonl.gz')
        # 同じカードの3候補に同じ初期条件を与えるfixture。
        if opponent=='BenchMark' and seed=='26092911' and color=='Blue':
            for name in ('rng_initial.json','initial_config.json','trace_manifest.json'):
                shutil.copyfile(replay/name,dest/name)
        return .1
    def checked(dest,row):
        return copy.deepcopy(replay_checked) if Path(dest).name==spec['resume']['failed_card'] else {}
    ns['run']=fake;execute(codes[1],ns);execute(codes[2],ns)
    # restore_prefixは本物の33戦チェッカーを保持。新規対戦だけを代用する。
    with patch('check_outputs.check_outputs',checked): execute(fourth,ns)
    assert calls==spec['schedule'][33:] and len(calls)==99
    assert ns['state']['status']=='weights_complete_pending_recovery' and ns['state']['replay_verified']
    assert len(ns['state']['matches'])==132 and len(ns['state']['paired_checks'])==44
    assert ns['state']['previous_error_matches']==1 and ns['state']['error_matches']==0
    assert read(ns['OUT']/'analysis.json')['status']=='complete_pending_recovery'
    assert read(ns['OUT']/'resume_source_summary.json')['status']=='failed'
    initial=copy.deepcopy(ns['state']);initial['matches']=initial['matches'][:33];initial['paired_checks']=initial['paired_checks'][:11]
    initial['replay_verified']=False;initial['status']='ready_to_evaluate'
    for mode in ('battle_error','replay_error','budget','helper'):
        ns['OUT']=tmp/mode;ns['OUT'].mkdir();ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
        ns['DEADLINE']=time.monotonic()+(1 if mode=='budget' else 28800);count=0
        helper=ns['HELPERS']/'missile_state.py';old_bytes=helper.read_bytes()
        def restored(root,out,state,s):state.update(copy.deepcopy(initial));return ARCHIVE/'matches'/spec['resume']['failed_card']
        def failing(cmd,logfile,**kw):
            nonlocal count
            count+=1
            if mode=='battle_error':raise RuntimeError('fixture failure')
            value=fake(cmd,logfile,**kw)
            if mode=='replay_error':
                p=Path(cmd[2])/'decision_manifest.json';v=read(p);v['sha256']='wrong';save(p,v)
            if mode=='helper':helper.write_text('tampered')
            return value
        ns['run']=failing
        with patch('resume_state.restore_prefix',restored),patch('check_outputs.check_outputs',checked):reject(execute,fourth,ns)
        assert ns['state']['status']=='failed' and len(ns['state']['matches'])==33
        assert count==(0 if mode=='budget' else 1)
        assert read(ns['OUT']/'analysis.json')['primary']=='not_evaluable'
        helper.write_bytes(old_bytes)


def main():
    codes,spec=build()
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory);recorder_test(tmp);replay,checked=recovered_fixture(tmp,spec)
        print('PASS: cleared-observables recorder; actual failure; synthetic missing launch; replay mismatch gates',flush=True)
        notebook_test(tmp,codes,spec,replay,checked)
    text=(ROOT/'kaggle_nb/notebooks/cpu_weight_resume_cells.md').read_text()
    assert all('\n'+c.rstrip()+'\n```' in text for c in codes)
    assert not any(m in sys.modules for m in ('torch','ray','ASRCAISim1','tensorflow'))
    print('PASS: original 33-match validation; four cells; 99 new fixture matches; no duplication; replay/battle/budget/hash stop retention. No simulator/torch/Ray loaded.')


if __name__=='__main__':main()
