"""Notebook orchestration, paired statistics and one-POST fixtures; no simulator."""
import ast
import contextlib
import copy
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import time
import types
import urllib.error
from unittest.mock import patch

from build_notebooks import HERE, ROOT, DIAG, build
from fresh_analysis import analyze, estimate, evidence, validate_part
import api


def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def reject(fn,*args,**kwargs):
    try:fn(*args,**kwargs)
    except (AssertionError,RuntimeError,ValueError,KeyError,TimeoutError,FileExistsError,FileNotFoundError):return
    raise AssertionError('invalid case accepted')


def notebook_tests(tmp,spec,helpers):
    frozen=DIAG/'recovered/files/cpu_tf1_diagnostic_20261002T063814Z_d8e798'
    sys.path.append(str(frozen/'helpers'))
    import artifacts
    import fallback_verify
    import export_fallback
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(prep/n)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    (inputs/'weights_input').symlink_to(frozen/'weights_input')
    base=frozen/'matches/02_C02_26093025_Red_H4_A'
    fixture_runtime=types.ModuleType('runtime');fixture_runtime.save=save;fixture_runtime.run=lambda *a,**kw:None
    states=[]
    for part in range(1,5):
        nb=read(api.notebook(part));codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
        markdown=(ROOT/f'kaggle_nb/notebooks/cpu_tf1_fresh_part{part}_cells.md').read_text()
        assert all(f'```python\n{s.rstrip()}\n```' in markdown for s in codes)
        for s in codes:ast.parse(s)
        work=tmp/f'work{part}';work.mkdir()
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
        ns={};calls=[];fault=None
        with patch.dict(sys.modules,{'runtime':fixture_runtime}),patch.object(artifacts,'probe_offline',lambda:dict(fixture_only=True)),contextlib.redirect_stdout(io.StringIO()):
            exec(first,ns)
        assert math.isclose(ns['DEADLINE']-ns['STARTED'],21600,abs_tol=1e-7) and ns['state']['part']==part
        assert ns['state']['planned_matches']==40
        def fake(command,logfile,**kw):
            logfile.write_text('fixture only\n')
            if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
            if command[1].endswith('check_runtime.py'):
                shutil.copyfile(frozen/'environment.json',command[2]);return .1
            assert command[1].endswith('fallback_validate.py') and kw['timeout']==600
            assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
            assert kw['env']['PYTHONHASHSEED']==command[3]
            dest=Path(command[2]);index=int(dest.name.split('_')[0]);card=spec['parts'][part-1]['schedule'][index]
            assert command[3]==str(card['seed']) and command[4]==card['variant']
            assert command[command.index('--color')+1]==card['color']
            assert command[command.index('--opponent-module-path')+1]==('H4' if card['opponent']=='H4' else 'Agents/BenchMark')
            calls.append(card)
            if fault=='process':raise RuntimeError('fixture process failure')
            (dest/'0').mkdir()
            result=read(base/'0/validation_results.json');result['own']=card['color']
            detail=next(iter(result['details'].values()))
            detail['scores'][card['color']]=.4+(.1+((card['seed']%5)-2)*.005 if card['variant']=='TF1' else 0)
            save(dest/'0/validation_results.json',result)
            metrics=read(base/'metrics.json')
            if fault=='time':metrics['team_action_seconds'][card['color']][0]=3.
            save(dest/'metrics.json',metrics)
            for n in ('trace.jsonl.gz','decisions.jsonl.gz','fallback.jsonl.gz','weapon_pipeline.jsonl.gz','fallback_manifest.json'):
                (dest/n).write_bytes(b'fixture only; never actual simulation evidence')
            if fault=='helper':(ns['HELPERS']/'fallback_core.py').write_text('tampered')
            return .1
        def fake_match(dest,row,anchor):
            if fault=='gate':raise AssertionError('fixture gate failure')
            return dict(fallback=dict(fixture_only=True,changed_actions=0,first_change_time=None,
                observed_missile_targets_verified=True,queue_missing_samples=0,max_conservative_action_seconds=.3))
        def fake_pair(a,b):
            assert a.name.endswith('_A') and b.name.endswith('_TF1'),'pair direction changed with process order'
            if fault=='pair':raise AssertionError('fixture pair failure')
            return dict(first_change_time=None,matched_before_interference=True,exact_physical_frames_compared=1,
                full_match_equal_if_unchanged=True)
        ns['run']=fake
        with patch.object(fallback_verify,'check_match',fake_match),patch.object(fallback_verify,'pair_check',fake_pair), \
                patch.object(export_fallback,'export',lambda *a:[]),contextlib.redirect_stdout(io.StringIO()):
            for code in codes[1:]:exec(code,ns)
            assert calls==spec['parts'][part-1]['schedule']
            validate_part(ns['state'],spec)
            from verify_results import verify_part
            assert verify_part(ns['OUT'],spec)==ns['state']
            states.append(copy.deepcopy(ns['state']))
            reject(exec,codes[3],ns)
            if part==1:
                for target in (ns['OUT']/ns['state']['matches'][0]['directory']/'fallback_manifest.json',
                        ns['HELPERS']/'fallback_core.py',ns['REPO']/'SubmissionAgent/model.pth'):
                    original=target.read_bytes()
                    target.write_bytes(b'tampered')
                    reject(verify_part,ns['OUT'],spec)
                    target.write_bytes(original)
                for fault in ('process','gate','pair','budget','helper','time'):
                    calls.clear();ns['OUT']=tmp/('failure_'+fault);ns['OUT'].mkdir()
                    ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None,part=1)
                    ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 21600)
                    reject(exec,codes[3],ns)
                    assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
                    if fault=='budget':assert not calls and ns['state']['error_matches']==0
                    if fault=='pair':assert len(ns['state']['matches'])==1
                    (ns['HELPERS']/'fallback_core.py').write_text(helpers['fallback_core.py'])
    return states


def analysis_tests(states,spec):
    report=analyze(states,spec,recovered=True)
    assert report['status']=='complete_recovered' and report['selection_candidates']==['TF1']
    assert report['comparisons']['H4']['delta']['n']==20
    expected=estimate([.1+((s%5)-2)*.005 for s in spec['seeds']])
    delta=report['comparisons']['H4']['delta']
    assert abs(delta['mean']-expected['mean'])<1e-12 and abs(delta['se']-expected['se'])<1e-12
    assert analyze(states[:3],spec,recovered=True)['primary']=='not_evaluable'
    assert analyze(states,spec)['primary']=='not_evaluable'
    for kind in ('error','duplicate','missing','nan','old_seed','order','time','weight','hash_path'):
        bad=copy.deepcopy(states)
        if kind=='error':bad[0]['error_matches']=1
        if kind=='duplicate':bad[1]=copy.deepcopy(bad[0])
        if kind=='missing':bad[0]['matches'].pop()
        if kind=='nan':bad[0]['matches'][0]['score']=float('nan')
        if kind=='old_seed':bad[0]['matches'][0]['seed']=26100200
        if kind=='order':bad[0]['matches'].reverse()
        if kind=='time':bad[0]['matches'][0]['fallback']['max_conservative_action_seconds']=3.
        if kind=='weight':bad[0]['matches'][0]['weight_sha256']='0'*64
        if kind=='hash_path':bad[0]['matches'][0]['files_sha256']['../outside']='0'*64
        assert analyze(bad,spec,recovered=True)['primary']=='not_evaluable',kind
    for mode in ('constant_positive','adverse_color','adverse_opponent'):
        bad=copy.deepcopy(states)
        for state in bad:
            for r in state['matches']:
                if r['variant']=='TF1':
                    if mode=='constant_positive':r['score']=.5
                    if mode=='adverse_color' and r['color']=='Blue':r['score']=.38
                    if mode=='adverse_color' and r['color']=='Red':r['score']=.8+(r['seed']%5)*.001
                    if mode=='adverse_opponent' and r['opponent']=='BenchMark':r['score']=.38
        assert analyze(bad,spec,recovered=True)['selection_candidates']==[],mode
    assert evidence(dict(mean=.1,se=0))=='uncertain_zero_se'
    assert evidence(dict(mean=-.1,se=0))=='negative_zero_se'
    assert evidence(dict(mean=.02,se=.01))=='positive_2se'
    assert evidence(dict(mean=-.02,se=.01))=='negative_2se'


def api_tests(tmp,spec):
    local=tmp/'api';local.mkdir();dest=local/'part1_launch';dest.mkdir()
    save(local/'manifest.json',spec)
    verification=dict(status='passed',plan_id=spec['plan_id'],notebook_sha256={str(i):api.sha(api.notebook(i)) for i in range(1,5)})
    save(local/'verification.json',verification)
    calls=[];expected_part=1
    def pre_get(url,tok):
        if 'kernels/pull?' in url:
            if 'defence-ai15' in url:raise urllib.error.HTTPError(url,403,'Forbidden',{},io.BytesIO(b'{}'))
            return dict(metadata=dict(currentVersionNumber=2 if 'defence-ai4' in url else 1))
        if 'kernels/status?' in url:return dict(status='complete')
        return [dict(ref=api.OWNER+'/'+s) for s in ('defence-ai4','defence-ai11','defence-ai14')] if 'page=1' in url else []
    class Response:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def read(self):return json.dumps(dict(kernelId=123,versionNumber=expected_part,url='https://www.kaggle.com/code/masahirotatsuta/defence-ai15')).encode()
    def post(req):
        assert req.method=='POST'
        data=json.loads(req.data);calls.append(data)
        assert data['id']==(0 if expected_part==1 else 123) and data['sessionTimeoutSeconds']==21600
        assert data['isPrivate'] and not data['enableInternet'] and not data['enableGpu']
        assert all(isinstance(c['source'],str) for c in json.loads(data['text'])['cells'])
        return Response()
    def saved_get(url,tok):
        if 'pull?' in url:
            request=calls[-1]
            return dict(metadata=dict(id=123,currentVersionNumber=expected_part,**{k:v for k,v in request.items()
                if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language','kernelDataSources','datasetDataSources','competitionDataSources','modelDataSources')}),blob=dict(source=request['text']))
        return dict(status='running')
    with patch.object(api,'HERE',local),patch.object(api,'get',pre_get),contextlib.redirect_stdout(io.StringIO()):
        pref,nb=api.preflight(1,dest,'fixture-token')
        assert pref['absence_source']=='complete_authenticated_own_listing'
        pref['checked_at']='2000-01-01T00:00:00+00:00'
        reject(api.launch,1,dest,'fixture-token',pref,copy.deepcopy(nb))
        pref['checked_at']=datetime.now(timezone.utc).isoformat()
        with patch.object(api,'get',saved_get),patch('urllib.request.urlopen',post):
            api.launch(1,dest,'fixture-token',pref,copy.deepcopy(nb))
            reject(api.launch,1,dest,'fixture-token',pref,copy.deepcopy(nb))
            assert len(calls)==1 and read(dest/'launch_report.json')['status']=='saved_version_verified'
        # No later part is allowed until the preceding raw parts have been recovered.
        nextdest=local/'part2_launch';nextdest.mkdir()
        reject(api.preflight,2,nextdest,'fixture-token')
        save(local/'part1_recovery_report.json',dict(part_integrity='passed',plan_id=spec['plan_id'],verified_parts=[1]))
        def previous_get(url,tok):
            if 'kernels/pull?' in url and 'defence-ai15' in url:
                request=calls[0]
                return dict(metadata=dict(id=123,currentVersionNumber=1,**{k:v for k,v in request.items()
                    if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language','kernelDataSources','datasetDataSources','competitionDataSources','modelDataSources')}),blob=dict(source=request['text']))
            return pre_get(url,tok)
        with patch.object(api,'get',previous_get):
            pref2,nb2=api.preflight(2,nextdest,'fixture-token')
            assert pref2['kernel_id']==123 and pref2['expected_version']==2
        expected_part=2
        with patch.object(api,'get',saved_get),patch('urllib.request.urlopen',post):
            api.launch(2,nextdest,'fixture-token',pref2,copy.deepcopy(nb2))
            assert len(calls)==2 and read(nextdest/'launch_report.json')['version']==2
            reject(api.launch,2,nextdest,'fixture-token',pref2,copy.deepcopy(nb2))
            assert len(calls)==2


def main():
    spec,helpers=build()
    with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
        tmp=Path(d)
        states=notebook_tests(tmp,spec,helpers)
        analysis_tests(states,spec)
        api_tests(tmp,spec)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',plan_id=spec['plan_id'],actual_kaggle_matches=0,actual_kaggle_post=False,
        notebook_sha256={str(i):api.sha(api.notebook(i)) for i in range(1,5)},tests=[
        'diagnosed helper hashes unchanged; 4 notebooks and Markdown cells match',
        'all 4 cells with 160 simulated subprocesses; both execution orders pair A with TF1 correctly',
        'all four recovery parts verify with stub simulation evidence; raw/helper/weight tampering refused',
        'process/gate/pair/budget/helper/time failures persist without completing the part; duplicate cell refused',
        '20 seed-unit paired SE matches independent values; missing/error/duplicate/NaN/old/order/weight rejected',
        'adverse opponent/color and zero-SE prevent advancement; equality at 2SE checked',
        '403 absence authenticated; one POST only, 6h/settings/string source/saved version verified',
        'stale preflight and missing preceding recovery reject launch; verified part2 updates same kernel/version',
        'no simulator/Ray/torch imports'])
    save(HERE/'verification.json',report)
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
