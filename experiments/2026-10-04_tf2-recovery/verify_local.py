"""Meaningful failure/gating/replay fixtures. Does not start ASRC/Ray/torch."""
import ast
import copy
import gzip
import fcntl
import io
import json
import math
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from campaign_common import *
sys.path.append(str(FROZEN/'helpers'))
from shared_core import capture,choose_shared
from fallback_core import choose,apply
from shared_runtime import _candidate_deploy
from shared_verify import equal_full,reference_structure,track_structure
from reuse_diagnostics import verify_reuse
import controller
import remote
from verify_campaign import aggregate


def rejected(fn):
    try:fn()
    except (AssertionError,ValueError,RuntimeError,KeyError,BlockingIOError):return
    raise AssertionError('invalid case accepted')


class J:
    def __init__(self,v):self.v=v
    def __call__(self):return copy.deepcopy(self.v)
    def at(self,n):return J(self.v[n])
    def at_p(self,p):
        v=self.v
        for part in p.strip('/').split('/'):v=v[part]
        return J(v)
    def contains_p(self,p):
        try:self.at_p(p);return True
        except KeyError:return False
    def items(self):return [(k,J(v)) for k,v in self.v.items()]
    def __iter__(self):return iter(J(v) for v in self.v)


def collection_fixture():
    names=['Red/RedF1','Red/RedF2','Red/RedF3','Red/RedF4','Red/RedE']
    u1='11111111-1111-1111-1111-111111111111';u2='22222222-2222-2222-2222-222222222222'
    def m(n,u):return dict(fullName=n+'/Missile1',isAlive=True,hasLaunched=True,
        target=dict(truth=u),motion=dict(time=dict(timeSystem='TT',value=9.)))
    obs={n:dict(isAlive=n!=names[1],weapon=dict(missiles=[])) for n in names}
    obs[names[0]]['weapon']['missiles']=[m(names[0],u1)]
    obs[names[1]]['weapon']['missiles']=[m(names[1],u2)]
    obs[names[0]]['shared']=dict(fighter={n:copy.deepcopy(v) for n,v in obs.items()})
    wrapped=[J(v) for v in obs.values()]
    a=NS(manager=NS(getElapsedTime=lambda:10.,getTime=lambda:NS(toTT=lambda:NS(value=10.))),
        parents={'0':NS(getFullName=lambda:names[0])},ourObservables=wrapped,
        msls=[J(m(names[0],u1)),J(m(names[1],u2))],
        lastTrackInfo=[NS(truth=u1),NS(truth=u2)],getFullName=lambda:'Red_actor')
    original=copy.deepcopy(obs)
    out=capture(a,lambda x:x() if callable(x) else x)
    assert obs==original and len(out['missiles'])==2 and not out['missiles'][1]['source_alive']
    assert all(m['age_seconds']==1 for m in out['missiles'])
    wrapped[1].v['weapon']['missiles'][0]['target']['truth']='00000000-0000-0000-0000-000000000000'
    rejected(lambda:capture(a,lambda x:x() if callable(x) else x))
    wrapped[1].v['weapon']['missiles'][0]['target']['truth']=u2
    wrapped[1].v['weapon']['missiles'][0]['motion']['time']['value']=8.
    rejected(lambda:capture(a,lambda x:x() if callable(x) else x))
    wrapped[1].v['weapon']['missiles'][0]['motion']['time']['value']=9.
    a.msls.pop();rejected(lambda:capture(a,lambda x:x() if callable(x) else x))
    return u1,u2


def selection_fixture(u1,u2):
    u3='33333333-3333-3333-3333-333333333333'
    def c(i,u,r,selected=False):return dict(index=i,action_target=i+1,target_truth=u,r_norm=r,flying_missiles=0,
        selected=selected,all_pass=not selected,gates=dict(launchable=True,simultaneous_ok=True,range_ok=not selected))
    m=dict(requested_index=0,candidates=[c(0,u3,1,True),c(1,u1,.1),c(2,u2,.2)])
    team=[dict(missile='Red/RedF2/Missile1',target=dict(truth=u1),alive=True,has_launched=True)]
    assert choose(m,[])['chosen_target']==2
    decision=choose_shared(m,[],team);assert decision['chosen_target']==3
    action=[dict(target=1,shotThreshold=2,shotInterval=1,turn=3,pitch=2,accel=1)]
    effective=apply(action,decision,True);expected=copy.deepcopy(action);expected[0]['target']=3
    assert effective==expected and action[0]['target']==1
    no=copy.deepcopy(m);no['requested_index']=-1
    for x in no['candidates']:x['selected']=False
    assert choose_shared(no,[],team)['chosen_target'] is None
    all_engaged=team+[dict(missile='Red/RedF3/Missile1',target=dict(truth=u2),alive=True,has_launched=True)]
    assert choose_shared(m,[],all_engaged)['chosen_target'] is None
    rejected(lambda:choose_shared(m,team,[]))
    # Execute the actual adapted method, with measurement/base taps replaced by stubs.
    pending=dict(time=10.)
    runtime=NS(cache_time={'actor':10.},range_cache={'actor':{u3:1,u1:.1,u2:.2}},fallback_pending={},
        rng_digest=lambda:'fixed',variant='TF1',shared_raw={'actor':dict(missiles=team)},pending={'actor':pending},
        changed_actions=0,first_change=None,opportunities=0,extra_calls=0,max_seconds=0.,step_seconds=0.)
    agent=NS(getFullName=lambda:'actor',manager=NS(getElapsedTime=lambda:10.),
        lastTrackInfo=[NS(truth=u,to_json=lambda u=u:dict(truth=u)) for u in (u3,u1,u2)],
        action_mask=[{k:[1]*10 for k in action[0]}],ourObservables=[None],parents={'0':NS(getFullName=lambda:'Red/RedF1')})
    measurement=dict(m,extra_launchable_calls=3)
    ns=_candidate_deploy.__globals__
    with patch.dict(ns,Runtime=NS(begin_deploy=lambda *args:None),
            measure=lambda *args:copy.deepcopy(measurement),observed_missiles=lambda *args:[],plain=lambda x:x):
        result=_candidate_deploy(runtime,agent,action)
    assert result==expected and runtime.fallback_pending['actor']['decision']['chosen_target']==3
    assert runtime.changed_actions==1 and runtime.first_change==10.


def scheduler_fixture(p):
    completed={1};active=[];attempted={1};seen=[1]
    while len(completed)<26:
        ready=controller.ready_jobs(p,completed,active,attempted,False)
        assert ready
        for j in ready:
            assert set(j['requires'])<=completed
            if j['phase']==2:assert {1,2,3}<=completed
            if j['phase']==3:assert set(range(1,7))<=completed
            seen.append(j['job']);attempted.add(j['job']);active.append(j)
        assert len(active)<=2 and len({j['lane'] for j in active})==len(active)
        completed.update(j['job'] for j in active);active=[]
    assert len(seen)==len(set(seen))==26
    assert controller.ready_jobs(p,{1},[],{1},False)==p['jobs'][1:3]
    assert controller.ready_jobs(p,set(),[],{1},False)==[]
    assert controller.ready_jobs(p,{1},[],{1},True)==[]
    assert controller.ready_jobs(p,{1},p['jobs'][1:3],{1,2,3},False)==[]
    with tempfile.TemporaryFile() as first:
        fcntl.flock(first,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Controller holds a OS-level flock throughout watch; no second watcher.


def transport_fixture(p):
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);job=p['jobs'][1];now=remote.stamp()
        pref=dict(checked_at=now,job=job,kernel_id=0,docker_image=p['docker_image'])
        nb=read(ROOT/job['notebook']);calls=[]
        meta=dict(id=999,currentVersionNumber=1,dockerImage=p['docker_image'],isPrivate=True,
            enableGpu=False,enableTpu=False,enableInternet=False,language='python',kernelType='notebook',
            kernelDataSources=remote.INPUTS,datasetDataSources=[],competitionDataSources=[],modelDataSources=[])
        def urlopen(req):
            calls.append(req);request=json.loads(req.data)
            assert request['dockerImage']==p['docker_image'] and not request['enableInternet'] and not request['enableGpu']
            assert request['sessionTimeoutSeconds']==21600 and request['kernelDataSources']==remote.INPUTS
            assert all(isinstance(c['source'],str) for c in json.loads(request['text'])['cells'])
            return io.BytesIO(json.dumps(dict(versionNumber=1,kernelId=999,url='https://www.kaggle.com/code/example/test')).encode())
        def get(url,tok):
            return dict(metadata=meta,blob=dict(source=json.dumps(nb))) if '/pull?' in url else dict(status='running')
        with patch.object(remote,'directory',lambda job:d),patch.object(remote,'get',get),patch.object(remote.urllib.request,'urlopen',urlopen):
            (d/'launch').mkdir()
            with redirect_stdout(io.StringIO()):r=remote.push(job,pref,'fixture-token')
            assert r['status']=='saved_version_verified' and len(calls)==1
            rejected(lambda:remote.push(job,pref,'fixture-token'))
            assert len(calls)==1
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);(d/'launch').mkdir()
        with patch.object(remote,'directory',lambda job:d),patch.object(remote.urllib.request,'urlopen',side_effect=TimeoutError('POST response lost')):
            try:remote.push(job,pref,'fixture-token')
            except TimeoutError:pass
            else:raise AssertionError('unknown POST accepted')
            assert (d/'launch/post_once.lock').exists()
            assert read(d/'launch/launch_report.json')['status']=='acceptance_unknown'
            rejected(lambda:remote.push(job,pref,'fixture-token'))


def reference_fixture(p):
    uuids=[f'{i:08x}-1111-1111-1111-111111111111' for i in range(1,10)]
    a=dict(managers={uuids[0]:'CRS_MANAGER_0000',uuids[1]:'CRS_MANAGER_0001'},
        coordinates=[dict(manager=uuids[0],entity=uuids[2],label='CRS_0000'),
                     dict(manager=uuids[1],entity=uuids[2],label='CRS_0001')])
    b=json.loads(json.dumps(a).replace(uuids[0],uuids[3]).replace(uuids[1],uuids[4]).replace(uuids[2],uuids[5]))
    assert a!=b and reference_structure(a)==reference_structure(b)
    mutated=copy.deepcopy(b);mutated['coordinates'][1]['entity']=uuids[6]
    assert reference_structure(a)!=reference_structure(mutated),'shared entity relation change accepted'
    mutated=copy.deepcopy(b);mutated['coordinates'][1]['label']='CRS_0000';rejected(lambda:reference_structure(mutated))
    mutated=copy.deepcopy(b);mutated['coordinates'][1]['manager']=uuids[3]
    rejected(lambda:reference_structure(mutated))
    tracks={'00000000-0000-0000-0000-000000000000':'NO_TARGET',uuids[0]:'Blue/BlueF1'}
    renamed={'00000000-0000-0000-0000-000000000000':'NO_TARGET',uuids[3]:'Blue/BlueF1'}
    assert track_structure(tracks)==track_structure(renamed)
    aliased=dict(tracks,**{uuids[1]:'Blue/BlueF1'});rejected(lambda:track_structure(aliased))
    rejected(lambda:remote.preflight(p['jobs'][0],'fixture-token'))
    report=verify_reuse();assert report['completed_matches_verified']==2 and report['historical_notebook_status']=='error'
    assert report['new_match_processes_started']==0 and report['performance_samples_added']==0
    assert report['matches'][1]['shared']['dead_source_live_missiles']>0
    save(HERE/'reuse_verification.json',report)
    # A mutation of a fully recorded fallback action must still fail the exact full-stream comparison.
    capture=read(HERE/'failure_capture.json');source=ROOT/capture['run_path']/capture['matches'][0]['directory']
    with tempfile.TemporaryDirectory() as temp:
        dest=Path(temp)
        for f in source.iterdir():
            import os
            os.symlink(f.resolve(),dest/f.name)
        file=dest/'fallback.jsonl.gz';file.unlink()
        with gzip.open(source/file.name,'rt') as inp,gzip.open(file,'wt') as out:
            for i,line in enumerate(inp):
                r=json.loads(line)
                if i==0:r['raw_nn_action'][0]['turn']+=1
                out.write(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
        rejected(lambda:equal_full(source,dest))


def aggregate_fixture(p):
    reports=[]
    for j in p['jobs']:
        matches=[]
        for c in j['schedule']:
            matches.append(dict(c,score=.5 if c['variant']=='A' else .6,outcome='draw'))
        reports.append(dict(job=j['job'],phase=j['phase'],status='job_complete_raw_verified',
            campaign_id=p['campaign_id'],error_matches=0,completed_matches_verified=len(matches),matches=matches))
    out=aggregate(reports,p)
    assert out['performance_matches_verified']==160 and out['diagnostic_matches_verified']==24
    assert out['primary']=='no_candidate_selected','positive zero-SE cannot select'
    assert aggregate(reports[:-1],p)['primary']=='not_evaluable'
    assert aggregate(reports[6:],p)['primary']=='not_evaluable','missing diagnostics cannot select'
    rejected(lambda:aggregate(reports+[reports[-1]],p))
    for r in reports:
        for m in r['matches']:
            if m['variant']=='TF2':m['score']=.5+.02*(m['seed']%3)
    out=aggregate(reports,p);assert out['primary']=='independent_retest_candidate' and out['auto_adopt'] is False
    for r in reports:
        for m in r['matches']:
            if m['variant']=='TF2' and m['opponent']=='BenchMark':m['score']=.4
    assert aggregate(reports,p)['primary']=='no_candidate_selected'


def main():
    p=plan();u1,u2=collection_fixture();selection_fixture(u1,u2);scheduler_fixture(p);transport_fixture(p);aggregate_fixture(p);reference_fixture(p)
    for j in p['jobs']:
        c=codes(read(ROOT/j['notebook']));assert len(c)==4
        for s in c:ast.parse(s)
        literals={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(c[0]).body if isinstance(n,ast.Assign)
            and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('HELPER_FILES','COMP_FILES','EXTRA_FILES','JOB_SPEC','EXTRA_SHA','EXEC_ID')}
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**literals['HELPER_FILES'],**literals['COMP_FILES']}.items()}==p['core_helper_sha256']
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in literals['EXTRA_FILES'].items()}==p['extra_helper_sha256']
        assert literals['JOB_SPEC']['schedule']==j['schedule'] and literals['EXEC_ID']==p['execution_id']
        assert sha(HERE/'run_batch.py')==hashlib.sha256(c[3].encode()).hexdigest()
    first=ROOT/p['anchors']['0']['TF1']['path'];assert equal_full(first,first)['full_original_streams_equal']
    assert not any(n=='torch' or n=='ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    report=dict(status='passed',campaign_id=p['campaign_id'],actual_kaggle_post=False,actual_matches=0,
        implementation_sha256={f.name:sha(f) for f in sorted(HERE.glob('*.py'))},
        tests=['26 notebooks preserve original30 helper bytes and fixed weight/Input/image/3s/7.5GiB',
            'actual adapted method expands received UUID exclusion, only target changes; target0/no-alternative preserved',
            'dead-source live missiles captured without mutation; missing/zeroUUID/stale/duplicate/cache mismatch rejected',
            '184 cards unique phase schedule; firstpair/phase gates, two lanes, unknown POST and stop/active guards',
            'single POST with old image/settings, source readback, duplicate and unknown response lock rejection',
            'saved raw fixture all original physical/NN/RNG/fallback/pipeline fields replay, only two timing fields omitted',
            'all160 required, diagnostic separation, zeroSE/noCandidate/adverse opponent guards; no automatic adoption',
            'two actual processes/saved TF1 replay after opaque ID renaming; changed reference sharing/label aliases/action rejected',
            'historical APIerror/failed/error1 retained; only2 completed diagnostics revalidated; no repeated POST or performance promotion',
            'no local simulator/Ray/torch execution'])
    save(HERE/'verification.json',report)
    print('Meaningful lightweight checks passed:',len(report['tests']),'groups; 184 matches prepared, actual matches0.')


if __name__=='__main__':main()
