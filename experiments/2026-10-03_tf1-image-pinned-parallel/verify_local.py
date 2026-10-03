"""Bootstrap and image-pinned single-POST fixtures; no local simulator imports."""
import contextlib
import copy
import io
import math
import shutil
import tempfile
import types
from unittest.mock import patch
from transport import *
from common import literals,digest
from build import build
import transport
import verify

def reject(fn,*args):
    try:fn(*args)
    except (AssertionError,RuntimeError,ValueError,KeyError,FileExistsError,FileNotFoundError,TimeoutError):return
    raise AssertionError('invalid fixture accepted')

def bootstrap(tmp,p):
    spec=read(RESUME/'manifest.json');nb=read(source(p['smoke']));cell=codes(nb)
    assert len(cell)==4 and literals(cell[0])['COMP_SPEC']==spec
    values=literals(cell[0]);assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items()}==spec['helper_sha256']
    sys.path.append(str(FROZEN/'helpers'));import artifacts
    prep=ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_bundle_20260923T083421Z_d67ac3/submission_runtime_bundle'
    inputs=tmp/'inputs';bundle=inputs/'bundle';bundle.mkdir(parents=True)
    for n in ('payload','helpers','bundle_manifest.json'):(bundle/n).symlink_to(prep/n)
    (bundle/'runtime.tar.gz').write_bytes(b'fixture only')
    (bundle/spec['base_spec']['zip_name']).symlink_to(ROOT/'submissions'/spec['base_spec']['zip_name'])
    (inputs/'weights_input').symlink_to(FROZEN/'weights_input');work=tmp/'work';work.mkdir()
    fake=types.ModuleType('runtime');fake.save=save;fake.run=lambda *a,**k:None
    ns={};first=cell[0].replace("Path('/kaggle/working')",f'Path({str(work)!r})').replace("'/kaggle/input'",repr(str(inputs)))
    with patch.dict(sys.modules,{'runtime':fake}),patch.object(artifacts,'probe_offline',lambda:dict(fixture_only=True)):
        exec(first,ns)
    assert ns['state']['planned_matches']==0 and math.isclose(ns['DEADLINE']-ns['STARTED'],3600,abs_tol=1e-7)
    calls=[]
    def run(command,log,**kw):
        calls.append(command);log.write_text('fixture only')
        assert not any(str(x).endswith('fallback_validate.py') for x in command)
        if command[1].endswith('check_runtime.py'):shutil.copyfile(FROZEN/'environment.json',command[2])
        return .1
    ns['run']=run
    for c in cell[1:]:exec(c,ns)
    assert len(calls)==3 and ns['state']['matches']==[] and ns['state']['status']=='image_environment_smoke_complete'
    assert read(ns['OUT']/'agent_manifest.json')==expected_agent(spec)
    for n,h in expected_agent(spec).items():assert sha(ns['REPO']/'SubmissionAgent'/n)==h
    reject(exec,cell[3],ns)

def transport_tests(tmp,p):
    local=tmp/'transport';local.mkdir();job=p['smoke'];dest=local/job['name']/'launch';dest.mkdir(parents=True)
    save(local/'failure_recovery.json',read(HERE/'failure_recovery.json'))
    calls=[]
    pref=dict(checked_at=stamp(),job=job,kernel_id=0,docker_image=image())
    class Response:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def read(self):return json.dumps(dict(kernelId=123,versionNumber=1,url='https://www.kaggle.com/code/'+OWNER+'/'+job['slug'])).encode()
    def post(req):
        data=json.loads(req.data);calls.append(data)
        assert data['dockerImage']==image() and data['dockerImagePinningType']=='original'
        assert data['sessionTimeoutSeconds']==3600 and data['isPrivate'] and not data['enableGpu'] and not data['enableInternet']
        assert all(isinstance(c['source'],str) for c in json.loads(data['text'])['cells'])
        return Response()
    def saved(url,tok):
        if 'pull?' in url:
            request=calls[-1]
            return dict(metadata=dict(id=123,currentVersionNumber=1,**{k:v for k,v in request.items()
                if k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language','kernelDataSources','datasetDataSources','competitionDataSources','modelDataSources','dockerImage')}),blob=dict(source=request['text']))
        return dict(status='running')
    with patch.object(transport,'HERE',local),patch.object(transport,'get',saved),patch('urllib.request.urlopen',post):
        stale=copy.deepcopy(pref);stale['checked_at']='2000-01-01T00:00:00+00:00';reject(push,job,stale,'fixture-token')
        report=push(job,pref,'fixture-token');assert report['docker_image_verified'] and report['saved_code_cells_verified']
        reject(push,job,pref,'fixture-token');assert len(calls)==1
        status,_=current(job,'fixture-token');assert status['status']=='running'
        def changed(url,tok):
            result=saved(url,tok)
            if 'pull?' in url:result['metadata']['dockerImage']='changed'
            return result
        with patch.object(transport,'get',changed):reject(current,job,'fixture-token')
    # Exercise the authenticated 403 path itself, including imports and pagination.
    another=copy.deepcopy(job);another['name']='absence_fixture'
    def listing(url,tok):
        if 'pull?' in url:
            if job['slug'] in url:raise urllib.error.HTTPError(url,403,'Forbidden',{},io.BytesIO(b'{}'))
            return dict(metadata=dict(currentVersionNumber=2 if 'defence-ai4' in url else 1))
        if 'status?' in url:return dict(status='complete')
        return [dict(ref=OWNER+'/'+s) for s in ('defence-ai4','defence-ai11','defence-ai18')] if 'page=1' in url else []
    with patch.object(transport,'HERE',local),patch.object(transport,'get',listing):
        checked=preflight(another,'fixture-token');assert checked['absence_source']=='complete_authenticated_own_listing'

def scheduler_tests(tmp,p):
    import run_campaign as scheduler
    completed=set();attempted=set();seen=[]
    while len(completed)<19:
        ready=scheduler.ready_jobs(p,completed,[],attempted,False)
        assert 1<=len(ready)<=2 and len({j['lane'] for j in ready})==len(ready)
        for j in ready:
            seen.extend(j['original_indices']);attempted.add(j['batch']);completed.add(j['batch'])
    assert seen==list(range(12,160)) and len(set(seen))==148
    assert scheduler.ready_jobs(p,set(),[],set(),True)==[]
    first,second=p['jobs'][:2]
    assert scheduler.ready_jobs(p,set(),[first],{1},False)==[second]
    assert scheduler.ready_jobs(p,{2},[first],{1,2},False)==[p['jobs'][3]]
    assert scheduler.ready_jobs(p,set(),[],{1},False)==[second],'uncertain first job must never be sent again'
    reject(scheduler.ready_jobs,p,set(),p['jobs'][:3],set(),False)
    local=tmp/'scheduler';local.mkdir();save(local/'failure_recovery.json',read(HERE/'failure_recovery.json'))
    events=[]
    def push_fake(j,pref,tok):
        events.append(('push',j['batch']));d=local/j['name']/'launch';d.mkdir(parents=True,exist_ok=True)
        save(d/'launch_report.json',dict(status='saved_version_verified',job=j))
    statuses={1:'running',2:'running'}
    def current_fake(j,tok):return dict(status=statuses[j['batch']]),{}
    with patch.object(scheduler,'HERE',local),patch.object(transport,'HERE',local),patch.object(scheduler,'token',lambda:'fixture-token'), \
            patch.object(verify,'plan',lambda:(p,{})),patch.object(scheduler,'safety_check',lambda:p), \
            patch.object(scheduler,'preflight',lambda j,t:dict(job=j)),patch.object(scheduler,'push',push_fake), \
            patch.object(scheduler,'current',current_fake):
        result=scheduler.step();assert result['active_batches']==[1,2] and events==[('push',1),('push',2)]
        assert result['pending_batches']==list(range(3,20)),'newly accepted jobs are not still pending'
        result=scheduler.step();assert events==[('push',1),('push',2)],'running jobs not resubmitted'
        (local/'stop_after_current.flag').write_text('fixture only')
        result=scheduler.step();assert result['status']=='stopped_waiting_for_active_recovery' and len(events)==2
        (local/'stop_after_current.flag').unlink()
        statuses[2]='error';d=local/'batch02/recovered/files/fixture';d.mkdir(parents=True)
        save(d/'summary.json',dict(status='failed',matches=[],error_matches=1))
        save(local/'batch02/recovered/inventory.json',{})
        with patch.object(scheduler,'archive',lambda *a:d):
            result=scheduler.step();assert result['failed_batches']==[2] and result['active_batches']==[1] and len(events)==2
            assert read(local/'batch02/failure_report.json')['completed_prefix_promoted'] is False

def main():
    p=build();verify.plan()
    with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
        tmp=Path(d);bootstrap(tmp,p);transport_tests(tmp,p);scheduler_tests(tmp,p)
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1'))
    report=dict(status='passed',campaign_id=p['campaign_id'],actual_kaggle_post=False,actual_matches=0,
        implementation_sha256={f.name:sha(f) for f in sorted(HERE.glob('*.py'))},tests=[
        'all 19 performance notebooks and original 30 helpers remain byte-identical; unique indices12..159/19 whole-pair jobs',
        'smoke 4 cells with restore/import stubs activate same fixed L50 without simulator or matches',
        'explicit original dockerImage and CPU/private/offline/string source/timeout survive mocked saved readback',
        'stale preflight/duplicate POST/changed actual image rejected; authenticated 403 import/list pagination tested',
        'all 19 jobs/148 indices assigned once across two lanes; uncertain job blocks its lane and is never resubmitted',
        'two running jobs never resubmitted; stop request preserves active jobs; failed lane blocks all new starts',
        'no Ray/ASRC/torch imports'])
    save(HERE/'verification.json',report);print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
