"""Real recovered projection regression plus one-process four-cell fixtures."""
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

from build_notebook import build,HERE,ROOT,REFERENCE


def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,RuntimeError,ValueError,KeyError,TimeoutError):return
    raise AssertionError('invalid input accepted')


def projection_tests(tmp,spec):
    from baseline_verify import reference_check,stream_hash,verify_hashes,project
    real=REFERENCE/'matches/00_profiled_full'
    result=read(REFERENCE/'summary.json')
    checked=read(HERE.parent/'2026-10-02_tf1-time-diagnostic/recovery_verification.json')['match_check']
    assert reference_check(real,checked,spec)['exact_complete_replay']
    altered=dict(checked,score=checked['score']+.1)
    reject(reference_check,real,altered,spec)
    first=next(iter(gzip.open(real/'fallback.jsonl.gz','rt')))
    original=json.loads(first)
    changed=dict(original,adapter_seconds=original['adapter_seconds']+.1,measurement_seconds=original['measurement_seconds']+.1)
    assert project(original,'fallback.jsonl.gz')==project(changed,'fallback.jsonl.gz')
    for key,value in [('time',original['time']+1),('raw_nn_action',[{'target':999}]),('decision',{'chosen_target':999}),('rng_before_sha256','tampered')]:
        bad=dict(changed);bad[key]=value
        assert project(bad,'fallback.jsonl.gz')!=project(original,'fallback.jsonl.gz')
    target=tmp/'fallback.jsonl.gz'
    with gzip.open(real/'fallback.jsonl.gz','rt') as source,gzip.open(target,'wt') as out:
        for line in source:
            row=json.loads(line);row['adapter_seconds']+=.1;row['measurement_seconds']+=.1
            out.write(json.dumps(row,ensure_ascii=False)+'\n')
    expected=spec['profile_reference']['streams']['fallback.jsonl.gz']
    assert stream_hash(tmp,'fallback.jsonl.gz')==expected
    verify_hashes(tmp,{'fallback.jsonl.gz':expected})
    with gzip.open(target,'at') as out:out.write(first)
    reject(verify_hashes,tmp,{'fallback.jsonl.gz':expected})
    short=copy.deepcopy(expected);short['records']-=1
    reject(verify_hashes,real,{'fallback.jsonl.gz':short})
    reject(reference_check,real,checked,dict(spec,profile_reference=dict(spec['profile_reference'],fixed_files_sha256={'rng_initial.json':'0'*64})))
    bad=dict(original,measurement_seconds=float('nan'));reject(project,bad,'fallback.jsonl.gz')


def notebook_tests(tmp,codes,spec,helpers):
    import artifacts,baseline_verify,export_fallback
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(prep/n)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    (inputs/'weights_input').symlink_to(REFERENCE/'weights_input')
    work=tmp/'work';work.mkdir()
    first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    dummy=types.ModuleType('runtime');dummy.save=save;dummy.run=lambda *a,**kw:None
    ns={};calls=[];fault=None
    with patch.dict(sys.modules,{'runtime':dummy}),patch.object(artifacts,'probe_offline',lambda:dict(fixture_only=True)):
        exec(first,ns)
    assert ns['state']['planned_matches']==1 and ns['DEADLINE']-ns['STARTED']==10800
    def fake(command,log,**kw):
        log.write_text('fixture only\n')
        if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
        if command[1].endswith('check_runtime.py'):
            shutil.copyfile(REFERENCE/'environment.json',command[2]);return .1
        assert not calls and command[1].endswith('fallback_validate.py')
        assert kw['timeout']==1800 and command[3:5]==['26100211','A']
        assert command[command.index('--opponent-module-path')+1]=='Agents/BenchMark'
        assert command[command.index('--color')+1]=='Red'
        assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
        assert kw['env']['PYTHONHASHSEED']=='26100211'
        calls.append(spec['schedule'][0])
        if fault=='process':raise RuntimeError('fixture process failure')
        if fault=='helper':(ns['HELPERS']/'baseline_verify.py').write_text('tampered')
        if fault=='weight':(ns['REPO']/'SubmissionAgent/model.pth').write_bytes(b'tampered')
        return .1
    def checked(dest,card,comp):
        assert comp==spec and card==spec['schedule'][0]
        if fault=='replay':raise AssertionError('fixture full-stream mismatch')
        return dict(reference_replay=dict(exact_complete_replay=True,fixture_only=True))
    ns['run']=fake
    with patch.object(baseline_verify,'check_baseline',checked),patch.object(export_fallback,'export',lambda *a:[]):
        for s in codes[1:]:exec(s,ns)
        assert calls==spec['schedule'] and ns['state']['status']=='baseline_diagnostic_complete_pending_recovery'
        assert len(ns['state']['matches'])==1 and ns['state']['performance_samples_added']==0
        reject(exec,codes[3],ns)
        for fault in ('process','replay','helper','weight','budget'):
            calls.clear();ns['OUT']=tmp/('failure_'+fault);ns['OUT'].mkdir()
            ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None)
            ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 10800)
            reject(exec,codes[3],ns)
            assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
            if fault=='budget':assert not calls and ns['state']['error_matches']==0
            (ns['HELPERS']/'baseline_verify.py').write_text(helpers['baseline_verify.py'])


def main():
    codes,spec,helpers=build()
    with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
        tmp=Path(d);projection_tests(tmp,spec);notebook_tests(tmp,codes,spec,helpers)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',plan_id=spec['plan_id'],actual_kaggle_matches=0,actual_kaggle_post=False,tests=[
        'old 100-artifact inventory, reference provenance, real complete match and original 30 helper hashes verified',
        'real fallback full stream with BOTH wall timers changed still matches the fixed reference',
        'NN/time/decision/RNG changes, missing/extra rows, result/RNG hash mismatch and NaN rejected',
        'actual four cells with one stub process: original validation, seed/opponent/color/1800/3sec/7.5GiB',
        'process/replay/helper/weight/budget failure saved; duplicate cell rejected; performance zero',
        'no local simulator/Ray/torch'])
    save(HERE/'verification.json',report);print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
