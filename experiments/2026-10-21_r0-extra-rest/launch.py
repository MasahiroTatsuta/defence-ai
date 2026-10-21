"""固定版のCPU起動/実4セル確認/全出力回収。POST lockは各試行1回。"""
from datetime import datetime,timezone
import json
import hashlib
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from recover import codes,fetch
from build import notebook
from gates import prerequisites,resource_reservation
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from transport import API,get,token,fetch_files,open_api

TERMINAL={'complete','error','cancelAcknowledged'}


def query(slug):return urllib.parse.urlencode(dict(userName=OWNER,kernelSlug=slug))


def frozen():
    manifest=read(HERE/'build_manifest.json');proof=read(HERE/'verification.json')
    from build import inherited
    inherited()
    assert sha(HERE/'gates/primary.json')==read(HERE/'campaign.json')['inherited_primary_gate_sha256']
    assert proof['status']=='passed' and proof['build_manifest_sha256']==sha(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    assert manifest['budget_review_sha256']==sha(HERE/'budget_review.json')
    design=ROOT/'experiments/2026-10-21_r0-confirmation-design'
    assert manifest['design_manifest_sha256']==sha(design/'manifest.json')
    for name,pin in read(design/'manifest.json')['files_sha256'].items():assert sha(design/name)==pin
    for item in read(design/'binding.json')['packages'].values():assert sha(ROOT/item['path'])==item['zip_sha256']
    for name,pin in manifest['sources_sha256'].items():assert sha(HERE/name)==pin,'source changed: '+name
    for name,pin in manifest['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin
    files=[HERE/n for n in manifest['sources_sha256']]+[HERE/'campaign.json',HERE/'build_manifest.json',HERE/'verification.json']
    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str(p.relative_to(ROOT)) for p in files]],check=True,cwd=ROOT,stdout=subprocess.DEVNULL)
    for p in files:subprocess.run(['git','ls-files','--error-unmatch',str(p.relative_to(ROOT))],check=True,cwd=ROOT,stdout=subprocess.DEVNULL)
    return read(HERE/'campaign.json')


def listing(kind,credential,dest):
    rows=[]
    for page in range(1,21):
        opts=dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        chunk=get(API+'/'+kind+'/list?'+urllib.parse.urlencode(opts),credential)
        if not isinstance(chunk,list):raise ValueError('owner pagination invalid')
        save(dest/f'{kind}-page{page}.json',chunk)
        if not chunk:return rows
        rows.extend(chunk)
    raise ValueError('owner listing incomplete')


def live_slots(credential,dest):
    rows=listing('kernels',credential,dest);cachepath=HERE/'terminal_cache.json'
    cache=read(cachepath) if cachepath.exists() else {};active=[];pending=[];observations=[];errors=[]
    for row in rows:
        key=row['ref']+'|'+str(row['currentVersionNumber'])+'|'+str(row.get('lastRunTime'))
        if key not in cache:pending.append((key,row))
    def check(pair):
        key,row=pair
        try:status=get(API+'/kernels/status?'+query(row['ref'].split('/')[-1]),credential)
        except HTTPError as exc:
            status=dict(status='not_found' if exc.code==404 else 'connection_error',http_code=exc.code)
        except OSError as exc:status=dict(status='connection_error',reason=type(exc).__name__+': '+str(exc))
        return key,row,status
    for pair in pending:
        time.sleep(1.1)
        key,row,status=check(pair)
        observations.append(dict(ref=row['ref'],status=status))
        if status['status'] in TERMINAL or status['status']=='not_found':cache[key]=status['status']
        elif status['status']=='connection_error':
            errors.append(dict(ref=row['ref'],status=status));break
        else:active.append(dict(ref=row['ref'],status=status['status'],enableGpu=row['enableGpu']))
    save(cachepath,cache);save(dest/'live_status_observations.json',observations);save(dest/'active_sessions.json',active)
    if errors:raise ConnectionError('live session verification failed: '+str(errors))
    return rows,active


def metadata_matches(meta,spec):
    assert meta['currentVersionNumber']==1 and meta['isPrivate'] is True
    assert all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image']
    assert set(meta['kernelDataSources'])==set(spec['kernel_inputs'])
    assert meta['datasetDataSources']==[spec['dataset_input']]


def input_status(spec,ref,credential,snap):
    slug=ref.split('/')[-1]
    try:result=get(API+'/kernels/status?'+query(slug),credential)
    except HTTPError as exc:
        if exc.code!=404 or ref not in spec['archived_input_proofs']:raise
        # Saved v1 Inputs can remain available while live-session status returns 404.
        # Check current saved output manifests against exact retained-original hashes.
        files,_=fetch_files(OWNER,slug,credential)
        checked=[]
        for pin in spec['archived_input_proofs'][ref]:
            candidates=[r for r in files if ((r.get('fileName') or r.get('fileNameNullable',''))==pin['file_name'] if 'file_name' in pin else (r.get('fileName') or r.get('fileNameNullable','')).endswith(pin['suffix']))]
            if len(candidates)!=1:raise ValueError('archived saved output manifest missing/ambiguous')
            entry,=candidates
            with urllib.request.urlopen(entry.get('url') or entry['urlNullable'],timeout=60) as response:data=response.read(4*1024**2+1)
            if len(data)>4*1024**2 or hashlib.sha256(data).hexdigest()!=pin['sha256'] or ('bytes' in pin and len(data)!=pin['bytes']):
                raise ValueError('archived saved Input manifest SHA differs')
            name=entry.get('fileName') or entry['fileNameNullable'];(snap/(slug+'_'+Path(name).name)).write_bytes(data)
            checked.append(dict(file_name=name,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
        save(snap/(slug+'_output-list.json'),[{k:v for k,v in r.items() if 'url' not in k.lower()} for r in files])
        result=dict(status='archived_saved_output_verified',live_status_http_code=404,version=1,
            verified_files=checked,live_session_not_found=True,
            meaning='saved output proof, not an API complete status; full bundle SHA verified again on Kaggle')
    save(snap/(slug+'-status.json'),result)
    if result['status'] not in ('complete','archived_saved_output_verified'):raise ValueError('Input not terminal/verified saved output')
    return result


def preflight(job,states,stage_deadline,attempt):
    spec=frozen()
    if job['id'] not in spec['authorized_job_ids']:raise PermissionError('job not authorized by current request')
    first=prerequisites(spec,states,job['phase'])
    if job['id']!=first and not states[first].get('accepted_attempt'):raise ValueError('phase first pair not recovered')
    attempt=Path(attempt);dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True,exist_ok=True)
    if (dest/'execution.json').exists():raise ValueError('attempt execution frozen')
    if shutil.disk_usage(ROOT).free<12*1024**3:raise ValueError('10GiB free reserve plus recovery unavailable')
    remaining=(datetime.fromisoformat(stage_deadline)-datetime.now(timezone.utc)).total_seconds()
    if remaining<sum(map(len,job['blocks']))*1800+3600:raise ValueError('stage deadline lacks full job/setup reserve')
    reserve=resource_reservation(spec,states)
    if not reserve['fits']:raise ValueError('five GiB all-remaining reservation exceeded')
    credential=token();owned,active=live_slots(credential,snap)
    if len(active)>=5:raise BlockingIOError('five Notebook slots occupied')
    for ref in spec['kernel_inputs']:
        data=get(API+'/kernels/pull?'+query(ref.split('/')[1]),credential)
        save(snap/(ref.split('/')[1]+'.json'),data['metadata'])
        assert data['metadata']['currentVersionNumber']==1
        if ref==spec['kernel_inputs'][0]:assert data['metadata']['dockerImage']==spec['docker_image']
        input_status(spec,ref,credential,snap)
    datasets=listing('datasets',credential,snap);target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    assert target['currentVersionNumber']==1 and target['isPrivate']
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential);save(snap/'dataset-status.json',ready)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    numbers.extend(int(read(p)['slug'].removeprefix('defence-ai')) for p in (HERE/'runs').glob('*/job01/execution.json'))
    slug='defence-ai'+str(max(numbers)+1)
    gates={'cpu_smoke_001':spec['first_recovery_gate']}
    if job['id']!=first:
        a=HERE/states[first]['accepted_attempt'];gates[first]=dict(recovery_report_sha256=sha(a/'job01/recovery_report.json'),
            archive_inventory_sha256=sha(a/'job01/recovered/inventory.json'))
    phase_index=('primary','extra').index(job['phase'])
    if phase_index:
        phase=('primary','extra')[phase_index-1]
        gates['stage_gate']=dict(phase=phase,sha256=sha(HERE/'gates'/(phase+'.json')))
    gates['resource_diagnostic']=dict(completion_sha256=spec['resource_completion_sha256'],review_sha256=spec['resource_review_sha256'])
    release=dict(job_id=job['id'],stage_gate_passed=True,first_pair_gate_passed=True,resource_reserved=True,
        recovery_gates=gates,stage_deadline_utc=stage_deadline,all_raw_lease_bytes=job['all_raw_lease_bytes'],
        campaign_sha256=sha(HERE/'campaign.json'),resource_reservation=reserve,
        meaning='first job needs the verified diagnostic; later jobs also need their phase first pair')
    native_job=dict(job,notebook=str((attempt/'notebook.ipynb').relative_to(ROOT)),run_prefix='r0_extra_rest_'+job['id']+'_')
    slim=notebook(spec,native_job,release,attempt)
    save(dest/'execution.json',dict(status='preflight_passed',slug=slug,version=1,job_id=job['id'],job=job['job'],
        checked_at=stamp(),notebook_sha256=sha(attempt/'notebook.ipynb'),spec_sha256=sha(attempt/'spec.json'),
        release_sha256=sha(attempt/'release.json'),campaign_sha256=sha(HERE/'campaign.json'),session_timeout_seconds=28800,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))
    save(snap/'resource_reservation.json',reserve)
    return slim


def commit_attempt(attempt):
    paths=[attempt/n for n in ('notebook.ipynb','spec.json','release.json','job01/execution.json')]
    subprocess.run(['git','add','--',*[str(p.relative_to(ROOT)) for p in paths]],cwd=ROOT,check=True)
    subprocess.run(['git','commit','--quiet','-m','Freeze R0 extra-rest attempt '+attempt.name,'--',*[str(p.relative_to(ROOT)) for p in paths]],cwd=ROOT,check=True)


def current(attempt):
    attempt=Path(attempt);spec=read(attempt/'spec.json');dest=attempt/'job01';execution=read(dest/'execution.json');credential=token()
    pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential);meta=pulled['metadata'];metadata_matches(meta,spec)
    assert codes(json.loads(pulled['blob']['source']))==codes(read(attempt/'notebook.ipynb'))
    if (dest/'response.json').exists():assert read(dest/'response.json')['kernelId']==meta['id']
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(dest/'latest-metadata.json',meta);save(dest/'latest-status.json',status)
    return status


def push(attempt):
    frozen();attempt=Path(attempt);dest=attempt/'job01';execution=read(dest/'execution.json');spec=read(attempt/'spec.json')
    for name,pin in [('notebook.ipynb','notebook_sha256'),('spec.json','spec_sha256'),('release.json','release_sha256')]:assert sha(attempt/name)==execution[pin]
    fixed=[attempt/n for n in ('notebook.ipynb','spec.json','release.json','job01/execution.json')]
    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str(p.relative_to(ROOT)) for p in fixed]],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    request=dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[spec['dataset_input']],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=28800,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    credential=token();save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
        headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    with open_api(call,timeout=120) as response:result=json.loads(response.read())
    save(dest/'response.json',result)
    if result.get('error') or result.get('versionNumber')!=1:raise ValueError('POST not accepted; preserve lock')
    return current(attempt)


def recover(attempt):
    from audit import verify
    attempt=Path(attempt);dest=attempt/'job01';execution=read(dest/'execution.json');status=current(attempt)
    if status['status'] not in TERMINAL:raise ValueError('recovery requires terminal version')
    fetch(execution['slug'],dest/'recovered')
    if status['status']!='complete':raise ValueError('failed Notebook raw retained')
    report=verify(dest/'recovered',execution['job']);save(dest/'recovery_report.json',report)
    inv=dest/'recovered/inventory.json';size=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size
    assert size<=read(attempt/'spec.json')['jobs'][0]['all_raw_lease_bytes'],'all raw lease exceeded'
    return report,size


verified_tls()
socket.setdefaulttimeout(45)
