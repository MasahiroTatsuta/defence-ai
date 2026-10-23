"""実ZIP専用の固定版POST・保存4セル照合・全出力回収。"""
from datetime import datetime,timezone
import ast,json,re,shutil,socket,subprocess,sys,time,urllib.parse,urllib.request
from pathlib import Path
from urllib.error import HTTPError
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from recover import codes,fetch
from build import notebook
from transport import API,get,token,fetch_files,open_api
TERMINAL={'complete','error','cancelAcknowledged'}

def frozen():
    m=read(HERE/'build_manifest.json');proof=read(HERE/'verification.json');spec=read(HERE/'campaign.json')
    assert proof['status']=='passed' and proof['build_manifest_sha256']==sha(HERE/'build_manifest.json')
    assert m['campaign_sha256']==sha(HERE/'campaign.json')
    assert (spec['phase'],spec['planned_matches']) in [('exploration',160),('confirmation',360)]
    assert spec['authorized_job_ids']==[j['id'] for j in spec['jobs']]
    assert sha(HERE/'implementation/plan.json')==spec['plan_sha256']
    for name,pin in m['sources_sha256'].items():assert sha(HERE/name)==pin,name
    for name,pin in m['implementation_files'].items():assert sha(HERE/'implementation'/name)==pin,name
    for name,pin in m['data_sha256'].items():assert sha(HERE/name)==pin,name
    for name,pin in m['external_sources_sha256'].items():assert sha(ROOT/name)==pin,name
    package=read(HERE/'package.json');assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    files=[HERE/n for n in m['sources_sha256']]+[HERE/'campaign.json',HERE/'package.json',HERE/'build_manifest.json',HERE/'verification.json']
    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str(f.relative_to(ROOT)) for f in files]],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return spec


def resource(spec,state):
    from resources import reserve
    return reserve(spec,state)


def metadata_matches(meta,spec,release):
    assert meta['currentVersionNumber']==1 and meta['isPrivate']
    assert all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and meta['datasetDataSources']==[spec['dataset_input']]
    refs=spec['kernel_inputs']+[g['kernel_ref'] for g in release['gates'].values()]
    assert set(meta['kernelDataSources'])==set(refs)
    assert meta['language']=='python' and meta['kernelType']=='notebook'


def dependency_proofs(job,state):
    proofs={}
    for identity in job['requires']:
        prior=state['jobs'][identity];assert prior.get('accepted_attempt')
        a=HERE/prior['accepted_attempt'];path=a/'job01/recovery_report.json';report=read(path)
        assert sha(path)==prior['accepted_report_sha256'] and report['status']=='api_and_all_files_verified'
        assert sha(a/'job01/recovered/inventory.json')==report['archive_inventory_sha256']
        assert sha(report['verified_rows_file'])==report['verified_rows_sha256']
        proofs[identity]=sha(path)
    return proofs


def preflight(job,state,attempt):
    spec=frozen();dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True)
    assert datetime.now(timezone.utc)<datetime.fromisoformat(spec['stage_deadline_utc'])
    assert shutil.disk_usage(ROOT).free>=spec['budget']['min_free_bytes']
    reserve=resource(spec,state);assert reserve['fits']
    if job['kind']!='pilot':assert read(HERE/'pilot_resource_gate.json')['status']=='passed'
    gates=spec['inherited_input_gates'].copy()
    prerequisites=dependency_proofs(job,state)
    credential=token();owned,active=live_slots(credential,snap)
    if len(active)>=5:raise BlockingIOError('five live Kaggle slots occupied')
    for ref in spec['kernel_inputs']:
        data=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential);save(snap/(ref.split('/')[-1]+'.json'),data['metadata'])
        assert data['metadata']['currentVersionNumber']==1
        if ref==spec['kernel_inputs'][0]:assert data['metadata']['dockerImage']==spec['docker_image']
        input_status(spec,ref,credential,snap)
    for gate in gates.values():
        ref=gate['kernel_ref'];pulled=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)
        assert pulled['metadata']['currentVersionNumber']==1
        save(snap/(ref.split('/')[-1]+'-metadata.json'),pulled['metadata'])
        input_status(spec,ref,credential,snap)
    datasets=listing('datasets',credential,snap);target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    assert target['currentVersionNumber']==1 and target['isPrivate']
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential);save(snap/'dataset-status.json',ready)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    numbers += [int(read(f)['slug'].removeprefix('defence-ai')) for f in (HERE/'runs').glob('*/job01/execution.json')]
    release=dict(gates=gates,host_prerequisite_reports=prerequisites,resource_reservation=reserve,allocation=dict(status='reserved',plan_sha256=spec['plan_sha256'],build_manifest_sha256=spec['implementation_build_sha256'],total_reserved_bytes=reserve['total_reserved_bytes'],components=reserve['components'],deadline_utc=spec['stage_deadline_utc']));notebook(spec,job,release,attempt)
    save(dest/'execution.json',dict(status='preflight_passed',slug='defence-ai'+str(max(numbers)+1),version=1,job=job['job'],job_id=job['id'],checked_at=stamp(),notebook_sha256=sha(attempt/'notebook.ipynb'),spec_sha256=sha(attempt/'spec.json'),release_sha256=sha(attempt/'release.json'),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))
    save(snap/'resource_reservation.json',reserve)


def commit_attempt(attempt):
    paths=[str((attempt/n).relative_to(ROOT)) for n in ('notebook.ipynb','spec.json','job.json','release.json','job01/execution.json')]
    subprocess.run(['git','add','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze fixed Rcap performance attempt '+attempt.name,'--',*paths],cwd=ROOT,check=True)


def current(attempt):
    attempt=Path(attempt);dest=attempt/'job01';execution=read(dest/'execution.json');spec=read(attempt/'spec.json');credential=token()
    pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential);metadata_matches(pulled['metadata'],spec,read(attempt/'release.json'))
    assert codes(json.loads(pulled['blob']['source']))==codes(read(attempt/'notebook.ipynb'))
    if (dest/'response.json').exists():assert pulled['metadata']['id']==read(dest/'response.json')['kernelId']
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(dest/'latest-metadata.json',pulled['metadata']);save(dest/'latest-status.json',status);return status


def push(attempt):
    spec=frozen();dest=attempt/'job01';e=read(dest/'execution.json');release=read(attempt/'release.json')
    assert e['notebook_sha256']==sha(attempt/'notebook.ipynb') and e['spec_sha256']==sha(attempt/'spec.json') and e['release_sha256']==sha(attempt/'release.json')
    subprocess.run(['git','diff','--exit-code','HEAD','--',str(attempt.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    refs=spec['kernel_inputs']+[g['kernel_ref'] for g in release['gates'].values()]
    request=dict(id=0,slug=OWNER+'/'+e['slug'],newTitle=e['slug'],text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=[spec['dataset_input']],kernelDataSources=refs,competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=28800,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    credential=token();save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    with open_api(call,timeout=120) as response:result=json.loads(response.read())
    save(dest/'response.json',result);assert not result.get('error') and result.get('versionNumber')==1
    return current(attempt)


def recover(attempt):
    attempt=Path(attempt);dest=attempt/'job01';e=read(dest/'execution.json');status=current(attempt)
    assert status['status'] in TERMINAL
    fetch(e['slug'],dest/'recovered')
    if status['status']!='complete':raise ValueError('failed Notebook raw retained')
    from audit import verify
    report=verify(attempt);save(dest/'recovery_report.json',report)
    inv=dest/'recovered/inventory.json';size=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size
    assert size<=read(attempt/'job.json')['all_raw_lease_bytes']
    return report,size


verified_tls()
socket.setdefaulttimeout(45)

from platform_api import query,listing,live_slots,input_status
