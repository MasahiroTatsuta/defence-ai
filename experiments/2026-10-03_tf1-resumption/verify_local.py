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

from build_notebooks import build
from common import *
from verify_results import validate_batch, verify_batch
from resumption_analysis import analyze
import api


def reject(fn,*args,**kwargs):
    try:fn(*args,**kwargs)
    except (AssertionError,RuntimeError,ValueError,KeyError,TimeoutError,FileExistsError,FileNotFoundError):return
    raise AssertionError('invalid case accepted')

DIAG=ROOT/'experiments/2026-10-02_target-fallback-implementation'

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
    for part in range(1,20):
        nb=read(notebook(part));codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
        markdown=(Path(str(notebook(part).with_suffix(''))+'_cells.md')).read_text()
        assert all(f'```python\n{s.rstrip()}\n```' in markdown for s in codes)
        for s in codes:ast.parse(s)
        work=tmp/f'work{part}';work.mkdir()
        first=codes[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
        ns={};calls=[];fault=None
        with patch.dict(sys.modules,{'runtime':fixture_runtime}),patch.object(artifacts,'probe_offline',lambda:dict(fixture_only=True)),contextlib.redirect_stdout(io.StringIO()):
            exec(first,ns)
        assert math.isclose(ns['DEADLINE']-ns['STARTED'],21600,abs_tol=1e-7) and ns['state']['batch']==part
        assert ns['state']['planned_matches']==spec['batches'][part-1]['planned_matches']
        def fake(command,logfile,**kw):
            logfile.write_text('fixture only\n')
            if command[1].endswith('restore_runtime.py') or command[1:3]==['-m','pip']:return .1
            if command[1].endswith('check_runtime.py'):
                shutil.copyfile(frozen/'environment.json',command[2]);return .1
            assert command[1].endswith('fallback_validate.py') and kw['timeout']==1800
            assert command[command.index('--time-out')+1]=='3.0' and command[command.index('--memory-limit')+1]=='7.5'
            assert kw['env']['PYTHONHASHSEED']==command[3]
            dest=Path(command[2]);index=int(dest.name.split('_')[0]);card=spec['batches'][part-1]['schedule'][index]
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
            assert calls==spec['batches'][part-1]['schedule']
            validate_batch(ns['state'],spec)
            from verify_results import verify_batch
            assert verify_batch(ns['OUT'],spec)==ns['state']
            states.append(copy.deepcopy(ns['state']))
            reject(exec,codes[3],ns)
            if part==1:
                for target in (ns['OUT']/ns['state']['matches'][0]['directory']/'fallback_manifest.json',
                        ns['HELPERS']/'fallback_core.py',ns['REPO']/'SubmissionAgent/model.pth'):
                    original=target.read_bytes()
                    target.write_bytes(b'tampered')
                    reject(verify_batch,ns['OUT'],spec)
                    target.write_bytes(original)
                for fault in ('process','gate','pair','budget','helper','time'):
                    calls.clear();ns['OUT']=tmp/('failure_'+fault);ns['OUT'].mkdir()
                    ns['state']=dict(status='ready_to_evaluate',matches=[],error_matches=0,active_match=None,batch=1)
                    ns['DEADLINE']=time.monotonic()+(1 if fault=='budget' else 21600)
                    reject(exec,codes[3],ns)
                    assert ns['state']['status']=='failed' and read(ns['OUT']/'summary.json')==ns['state']
                    if fault=='budget':assert not calls and ns['state']['error_matches']==0
                    if fault=='pair':assert len(ns['state']['matches'])==1
                    (ns['HELPERS']/'fallback_core.py').write_text(helpers['fallback_core.py'])
    return states


def analysis_tests(states,spec):
    legacy=copy.deepcopy(read(HERE/'legacy_import.json'))
    batches=[]
    def score(r):return .4+(.1+((r['seed']%5)-2)*.005 if r['variant']=='TF1' else 0)
    for r in legacy['matches']:r['score']=score(r)
    for state in states:
        rows=copy.deepcopy(state['matches'])
        for r in rows:
            r['provenance']=dict(source_kind='resumption_batch',batch=state['batch'],run_id=state['run_id'])
        batches.append(dict(status='batch_complete_recovered',plan_id=spec['plan_id'],batch=state['batch'],
            run_id=state['run_id'],completed_matches_verified=len(rows),error_matches=0,matches=rows))
    report=analyze(legacy,batches,spec,recovered=True)
    assert report['status']=='complete_recovered' and report['selection_candidates']==['TF1']
    expected=estimate([.1+((s%5)-2)*.005 for s in spec['seeds']])
    delta=report['comparisons']['H4']['delta']
    assert delta['n']==20 and abs(delta['mean']-expected['mean'])<1e-12 and abs(delta['se']-expected['se'])<1e-12
    # An independently assembled original-format fixture must give exactly the same statistics.
    import fresh_analysis
    old=read(FRESH/'manifest.json');rows=legacy['matches']+[r for b in batches for r in b['matches']]
    original_states=[]
    for part in range(1,5):
        partrows=copy.deepcopy(rows[(part-1)*40:part*40]);pairs=[]
        for i,r in enumerate(partrows):
            r['directory']=f"matches/{i:02d}_{r['seed']}_{r['color']}_{r['opponent']}_{r['variant']}"
            if i<12 and part==1:
                r['fallback'].update(changed_actions=0,first_change_time=None)
        for a,b in zip(partrows[::2],partrows[1::2]):
            pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],
                matched_before_interference=True,first_change_time=None,full_match_equal_if_unchanged=True))
        original_states.append(dict(part=part,plan_id=old['plan_id'],comparison=old,
            run_id=f'cpu_tf1_fresh_p{part}_fixture',status='part_complete_pending_recovery',error_matches=0,
            active_match=None,planned_matches=40,auto_adopt=False,performance_samples_added=0,matches=partrows,pair_checks=pairs))
    comparison=fresh_analysis.analyze(original_states,old,recovered=True)
    assert comparison['status']=='complete_recovered',comparison
    assert all(report[k]==comparison[k] for k in ('groups','comparisons','adverse_signal','selection_candidates','primary'))
    assert analyze(legacy,batches[:18],spec,recovered=True)['primary']=='not_evaluable'
    assert analyze(legacy,batches,spec)['primary']=='not_evaluable'
    for kind in ('duplicate_batch','double_legacy','missing','nan','order','weight','index','stale_plan','error','time','provenance','old_success'):
        l=copy.deepcopy(legacy);b=copy.deepcopy(batches)
        if kind=='duplicate_batch':b[1]=copy.deepcopy(b[0])
        if kind=='double_legacy':l['matches']+=copy.deepcopy(l['matches'])
        if kind=='missing':b[-1]['matches'].pop()
        if kind=='nan':b[0]['matches'][0]['score']=float('nan')
        if kind=='order':b[0]['matches'].reverse()
        if kind=='weight':l['matches'][0]['weight_sha256']='0'*64
        if kind=='index':b[0]['matches'][0]['original_index']=0
        if kind=='stale_plan':b[0]['plan_id']='0'*64
        if kind=='error':b[0]['error_matches']=1
        if kind=='time':b[0]['matches'][0]['fallback']['max_conservative_action_seconds']=3.
        if kind=='provenance':b[0]['matches'][0]['provenance']['source_kind']='diagnostic'
        if kind=='old_success':l['historical_run_status']='complete'
        assert analyze(l,b,spec,recovered=True)['primary']=='not_evaluable',kind
    for mode in ('constant_positive','adverse_color','adverse_opponent'):
        l=copy.deepcopy(legacy);b=copy.deepcopy(batches)
        for r in l['matches']+[r for s in b for r in s['matches']]:
            if r['variant']=='TF1':
                if mode=='constant_positive':r['score']=.5
                if mode=='adverse_color':r['score']=.38 if r['color']=='Blue' else .8+(r['seed']%5)*.001
                if mode=='adverse_opponent' and r['opponent']=='BenchMark':r['score']=.38
        assert analyze(l,b,spec,recovered=True)['selection_candidates']==[],mode
    assert evidence(dict(mean=.02,se=.01))=='positive_2se'
    assert evidence(dict(mean=-.02,se=.01))=='negative_2se'
    assert evidence(dict(mean=.1,se=0))=='uncertain_zero_se'


def recovery_tests(tmp,states,spec):
    import verify_results
    local=tmp/'recovery';local.mkdir();batch=1;state=states[0]
    dest=local/'batch01_recovered';dest.mkdir();(dest/'files').mkdir()
    run=tmp/'work1'/state['run_id'];(dest/'files'/run.name).symlink_to(run)
    meta=dict(id=123,currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,
        enableInternet=False,language='python',kernelType='notebook',kernelDataSources=api.INPUTS,
        datasetDataSources=[],competitionDataSources=[],modelDataSources=[])
    save(dest/'kernel-metadata.json',meta);save(dest/(api.SLUG+'.ipynb'),read(notebook(1)))
    (dest/'kernel-log.json').write_text('[]');(dest/'kernel-log.txt').write_text('fixture only')
    launch=local/'batch01_launch';launch.mkdir()
    save(launch/'launch_report.json',dict(status='saved_version_verified',plan_id=spec['plan_id'],kernel_id=123,version=1))
    check=local/'batch01_recovery_checks';check.mkdir();save(check/'status.json',dict(status='complete'))
    names=[run.name+'/'+str(p.relative_to(run)) for p in run.rglob('*') if p.is_file() and '/__pycache__/' not in str(p)]
    save(check/'output-index.json',[dict(fileName=n) for n in names])
    (check/'run-id.txt').write_text(run.name+'\n')
    inventory={n:dict(bytes=(dest/'files'/n).stat().st_size,sha256=sha(dest/'files'/n)) for n in names}
    for n in (api.SLUG+'.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt'):
        inventory['api/'+n]=dict(bytes=(dest/n).stat().st_size,sha256=sha(dest/n))
    save(check/'inventory.json',inventory)
    sys.path.append(str(FROZEN/'helpers'));import fallback_verify,export_fallback
    with patch.object(verify_results,'HERE',local),patch.object(fallback_verify,'check_match',lambda *a:dict(fallback=state['matches'][0]['fallback'])), \
            patch.object(fallback_verify,'pair_check',lambda *a:{k:v for k,v in state['pair_checks'][0].items() if k not in ('seed','color','opponent')}):
        report=verify_results.verify_recovery(1,spec)
        assert report['completed_matches_verified']==8 and [r['original_index'] for r in report['matches']]==list(range(12,20))
        assert all(r['provenance']['kernel_id']==123 and r['provenance']['version']==1 for r in report['matches'])
        save(check/'status.json',dict(status='error'));reject(verify_results.verify_recovery,1,spec)
        save(check/'status.json',dict(status='complete'))
        altered=copy.deepcopy(meta);altered['currentVersionNumber']=2;save(dest/'kernel-metadata.json',altered)
        reject(verify_results.verify_recovery,1,spec);save(dest/'kernel-metadata.json',meta)
        target=run/state['matches'][0]['directory']/'trace.jsonl.gz';raw=target.read_bytes()
        target.write_bytes(b'corrupt');reject(verify_results.verify_recovery,1,spec);target.write_bytes(raw)
        altered=copy.deepcopy(inventory);altered.pop(names[0]);save(check/'inventory.json',altered)
        reject(verify_results.verify_recovery,1,spec);save(check/'inventory.json',inventory)
    # Do not mutate preserved historical artifacts to exercise importer rejection.
    original_sha=verify_results.sha
    for target in (FRESH/'part1_failure_verification.json',FRESH/'part1_recovery_inventory.json'):
        with patch.object(verify_results,'sha',lambda p: '0'*64 if Path(p)==target else original_sha(p)):
            reject(verify_results.import_legacy,spec)


def api_tests(tmp,spec):
    import verify_results
    local=tmp/'api';local.mkdir();dest=local/'batch01_launch';dest.mkdir()
    save(local/'manifest.json',spec)
    save(local/'verification.json',dict(status='passed',plan_id=spec['plan_id'],implementation_sha256={},
        notebook_sha256={str(i):sha(notebook(i)) for i in range(1,20)}))
    calls=[];expected_part=1;fail_response=False
    def aggregate(through,spec):
        if through and not (local/'fixture_prior_verified').exists():raise FileNotFoundError('previous recovery missing')
        return dict(verified_batches=list(range(1,through+1)),completed_matches=12+sum(b['planned_matches'] for b in spec['batches'][:through]))
    def pre_get(url,tok):
        if 'kernels/pull?' in url:
            if api.SLUG in url:raise urllib.error.HTTPError(url,403,'Forbidden',{},io.BytesIO(b'{}'))
            return dict(metadata=dict(currentVersionNumber=2 if 'defence-ai4' in url else 1))
        if 'kernels/status?' in url:return dict(status='complete')
        return [dict(ref=api.OWNER+'/'+s) for s in ('defence-ai4','defence-ai11','defence-ai17')] if 'page=1' in url else []
    class Response:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def read(self):return json.dumps(dict(kernelId=123,versionNumber=expected_part,url='https://www.kaggle.com/code/'+api.OWNER+'/'+api.SLUG)).encode()
    def post(req):
        data=json.loads(req.data);calls.append(data)
        assert req.method=='POST' and data['id']==(0 if expected_part==1 else 123)
        assert data['sessionTimeoutSeconds']==21600 and data['isPrivate'] and not data['enableInternet'] and not data['enableGpu']
        assert all(isinstance(c['source'],str) for c in json.loads(data['text'])['cells'])
        if fail_response:raise TimeoutError('fixture acceptance unknown')
        return Response()
    def saved_get(url,tok):
        if 'pull?' in url:
            request=calls[-1]
            return dict(metadata=dict(id=123,currentVersionNumber=expected_part,**{k:v for k,v in request.items()
                if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language','kernelDataSources','datasetDataSources','competitionDataSources','modelDataSources')}),blob=dict(source=request['text']))
        return dict(status='running')
    with patch.object(api,'HERE',local),patch.object(api,'get',pre_get),patch.object(verify_results,'aggregate_recovered',aggregate),contextlib.redirect_stdout(io.StringIO()):
        pref,nb=api.preflight(1,dest,'fixture-token');assert pref['absence_source']=='complete_authenticated_own_listing'
        pref['checked_at']='2000-01-01T00:00:00+00:00';reject(api.launch,1,dest,'fixture-token',pref,copy.deepcopy(nb))
        pref['checked_at']=datetime.now(timezone.utc).isoformat()
        altered=copy.deepcopy(nb);altered['cells'][-1]['source']=['raise RuntimeError()\n']
        reject(api.launch,1,dest,'fixture-token',pref,altered);assert not calls
        with patch.object(api,'get',saved_get),patch('urllib.request.urlopen',post):
            api.launch(1,dest,'fixture-token',pref,copy.deepcopy(nb))
            reject(api.launch,1,dest,'fixture-token',pref,copy.deepcopy(nb))
            assert len(calls)==1 and read(dest/'launch_report.json')['status']=='saved_version_verified'
        nextdest=local/'batch02_launch';nextdest.mkdir();reject(api.preflight,2,nextdest,'fixture-token')
        (local/'fixture_prior_verified').touch()
        def previous_get(url,tok):
            if 'kernels/pull?' in url and api.SLUG in url:
                request=calls[0]
                return dict(metadata=dict(id=123,currentVersionNumber=1,**{k:v for k,v in request.items()
                    if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language','kernelDataSources','datasetDataSources','competitionDataSources','modelDataSources')}),blob=dict(source=request['text']))
            return pre_get(url,tok)
        with patch.object(api,'get',previous_get):pref2,nb2=api.preflight(2,nextdest,'fixture-token')
        expected_part=2;fail_response=True
        with patch.object(api,'get',saved_get),patch('urllib.request.urlopen',post):
            reject(api.launch,2,nextdest,'fixture-token',pref2,copy.deepcopy(nb2))
            assert read(nextdest/'launch_report.json')['status']=='acceptance_unknown'
            reject(api.launch,2,nextdest,'fixture-token',pref2,copy.deepcopy(nb2));assert len(calls)==2


def main():
    spec,helpers=build()
    legacy=read(HERE/'legacy_import.json')
    assert legacy['plan_id']==spec['plan_id'] and legacy['reused_completed_matches']==12
    with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
        tmp=Path(d);states=notebook_tests(tmp,spec,helpers)
        analysis_tests(states,spec);recovery_tests(tmp,states,spec);api_tests(tmp,spec)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',plan_id=spec['plan_id'],resume_protocol_id=spec['resume_protocol_id'],
        actual_kaggle_matches=0,actual_kaggle_post=False,stub_subprocess_matches=148,
        legacy_matches_revalidated=12,notebook_sha256={str(i):sha(notebook(i)) for i in range(1,20)},
        implementation_sha256={p.name:sha(p) for p in sorted(HERE.glob('*.py'))},tests=[
        '19 self-contained notebooks/Markdown; all original 30 helper, candidate, weights, gates unchanged',
        'all four cells run under subprocess stubs for 148 cards in original order, including last 4-card batch',
        '1800s outer/21600s notebook/3s action/7.5GiB RSS, correct opponent/color/seed and A-to-TF1 pair direction',
        'process/gate/pair/budget/helper/time failure persist; duplicate cell rejected',
        'raw/helper/weight corruption rejected; full saved API/version/output inventory provenance rechecked',
        'legacy failure/inventory tampering rejected without mutating old data; no double legacy/card/batch counted',
        '20 seed SE and original-format 160-card statistics agree exactly; partial/NaN/order/weight/stale/error rejected',
        'negative opponent/color, zero-SE and 2SE boundary retain original selection rules; no auto adoption',
        '403 authenticated absence; stale/substituted source/missing prior recovery refused',
        'one POST lock and saved settings/source verified; unknown POST acceptance never retried',
        'no simulator/Ray/torch imports; these fixtures do not prove submission compatibility'])
    save(HERE/'verification.json',report);print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
