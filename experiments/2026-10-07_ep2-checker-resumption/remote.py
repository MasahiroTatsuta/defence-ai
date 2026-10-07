"""Image-pinned single-POST transport and GET-only archival, stdlib only."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RESUME=ROOT/'experiments/2026-10-03_tf1-resumption'
sys.path.insert(0,str(RESUME))
from common import read,save,sha,code_hashes,codes,FROZEN,expected_agent
import api as old_api
from fetch_kernel import API,get,token,fetch_files

OWNER=old_api.OWNER
INPUTS=old_api.INPUTS

def stamp():return datetime.now(timezone.utc).isoformat()
def image():return read(HERE/'campaign.json')['docker_image']
def settings(meta,job):
    expected=job.get('kernel_inputs',INPUTS)
    assert meta['kernelDataSources']==expected
    stripped=dict(meta,kernelDataSources=INPUTS)
    old_api.settings(stripped)
def query(slug):return old_api.query(slug)
def directory(job):return HERE/job['name']
def source(job):return ROOT/job['notebook']
def require_saved():
    from campaign_common import plan
    p=plan();verified=read(HERE/'verification.json')
    assert verified['status']=='passed' and verified['campaign_id']==p['campaign_id']
    paths=[*HERE.glob('*.py'),HERE/'campaign.json',HERE/'execution.json',HERE/'verification.json',HERE/'inheritance.json']
    paths.extend(source(j) for j in p['jobs'])
    paths.extend(ROOT/n for n in p['local_dependencies_sha256'])
    for path in paths:
        rel=str(path.relative_to(ROOT))
        subprocess.run(['git','ls-files','--error-unmatch',rel],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',rel],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    for n,h in verified['implementation_sha256'].items():assert sha(HERE/n)==h,n
    for n,h in p['core_helper_sha256'].items():assert sha(FROZEN/'helpers'/n)==h,n
    assert sha(HERE/'execution.json')==p['execution_sha256']


def preflight(job,tok):
    assert not job.get('reuse_completed_diagnostics'),'completed diagnostics are never resubmitted'
    socket.setdefaulttimeout(30);dest=directory(job)/'launch';dest.mkdir(parents=True,exist_ok=True)
    assert sha(source(job))==job['notebook_sha256']
    report=dict(checked_at=stamp(),job=job,kernel=OWNER+'/'+job['slug'],inputs={},docker_image=image())
    for slug,version in [('defence-ai4',2),('defence-ai11',1)]+[(x.split('/')[-1],1) for x in job.get('kernel_inputs',INPUTS)[2:]]:
        meta=get(API+'/kernels/pull?'+query(slug),tok)['metadata'];status=get(API+'/kernels/status?'+query(slug),tok)
        save(dest/(slug+'-metadata.json'),meta);save(dest/(slug+'-status.json'),status)
        assert meta['currentVersionNumber']==version and status['status']==('error' if slug=='defence-ai70' else 'complete')
        report['inputs'][slug]=version
    try:get(API+'/kernels/pull?'+query(job['slug']),tok)
    except urllib.error.HTTPError as exc:
        assert exc.code in (403,404)
        save(dest/'target-error.json',dict(http_status=exc.code))
    else:raise RuntimeError('target slug already exists; never overwrite or retry blindly')
    owned=[]
    for page in range(1,21):
        rows=get(API+'/kernels/list?'+urllib.parse.urlencode(dict(group='profile',user=OWNER,page=page,pageSize=100)),tok)
        assert isinstance(rows,list);save(dest/f'own-list-{page}.json',rows)
        if not rows:break
        owned.extend(rows)
    else:raise RuntimeError('incomplete owned listing')
    refs={r['ref'] for r in owned}
    assert set(INPUTS+[OWNER+'/defence-ai37'])<=refs and report['kernel'] not in refs
    assert all(r.startswith(OWNER+'/') for r in refs)
    report.update(kernel_id=0,absence_source='complete_authenticated_own_listing')
    report['status']='ready_to_launch';save(dest/'preflight.json',report)
    return report

def push(job,pref,tok):
    assert not job.get('reuse_completed_diagnostics'),'completed diagnostics are never resubmitted'
    dest=directory(job)/'launch';assert not (dest/'post_once.lock').exists(),'POST already attempted; GET only'
    assert (datetime.now(timezone.utc)-datetime.fromisoformat(pref['checked_at'])).total_seconds()<900
    assert pref['job']==job and sha(source(job))==job['notebook_sha256'] and pref['docker_image']==image()
    nb=read(source(job))
    for c in nb['cells']:
        if isinstance(c['source'],list):c['source']=''.join(c['source'])
    req=dict(id=pref['kernel_id'],slug=OWNER+'/'+job['slug'],newTitle=job['slug'],text=json.dumps(nb,ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[],competitionDataSources=[],modelDataSources=[],kernelDataSources=job.get('kernel_inputs',INPUTS),
        sessionTimeoutSeconds=job['timeout_seconds'],dockerImage=image(),dockerImagePinningType='original')
    save(dest/'request.json',req);data=json.dumps(req,ensure_ascii=False).encode()
    report=dict(status='acceptance_unknown',job=job,started_at=stamp(),post_attempted=True,
        request_sha256=hashlib.sha256(data).hexdigest(),docker_image_requested=image(),performance_samples_added=0)
    with (dest/'post_once.lock').open('x') as f:f.write(report['started_at']+'\n')
    save(dest/'launch_report.json',report)
    try:
        request=urllib.request.Request(API+'/kernels/push',data=data,method='POST',
            headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
        with urllib.request.urlopen(request) as response:result=json.loads(response.read())
        save(dest/'response.json',result)
        assert not result.get('error') and not any(result.get(k) for k in ('invalidDatasetSources','invalidKernelSources','invalidCompetitionSources','invalidModelSources'))
        assert result['versionNumber']==job['version']
        if pref['kernel_id']:assert result['kernelId']==pref['kernel_id']
        report.update(status='accepted_pending_saved_verification',kernel_id=result['kernelId'],version=result['versionNumber'],url=result['url'])
        save(dest/'launch_report.json',report)
        pulled=get(API+'/kernels/pull?'+query(job['slug']),tok);meta=pulled['metadata'];settings(meta,job)
        save(dest/'saved-metadata.json',meta);(dest/'saved-notebook.ipynb').write_text(pulled['blob']['source'])
        assert meta['id']==result['kernelId'] and meta['currentVersionNumber']==job['version']
        assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(nb)
        actual=meta.get('dockerImage')
        if actual:assert actual==image(),'server did not retain requested image'
        status=get(API+'/kernels/status?'+query(job['slug']),tok);save(dest/'status.json',status)
        report.update(status='saved_version_verified',saved_code_cells_verified=True,saved_settings_verified=True,
            docker_image_verified=bool(actual),session_status=status['status'],observed_at=stamp())
    except Exception as exc:
        report.update(exception_type=type(exc).__name__,reason=str(exc).replace(tok,'[REDACTED]'))
        raise
    finally:save(dest/'launch_report.json',report)
    print('開始:',job['name'],report['url'],'版',job['version'],'状態',report['session_status'],flush=True)
    return report

def current(job,tok):
    launch=read(directory(job)/'launch/launch_report.json')
    assert launch['status']=='saved_version_verified','acceptance or source verification unknown; stop new starts'
    pulled=get(API+'/kernels/pull?'+query(job['slug']),tok);meta=pulled['metadata'];settings(meta,job)
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==job['version']
    assert code_hashes(json.loads(pulled['blob']['source']))==code_hashes(read(source(job)))
    if meta.get('dockerImage'):assert meta['dockerImage']==image(),'actual image changed'
    status=get(API+'/kernels/status?'+query(job['slug']),tok)
    save(directory(job)/'launch/latest-status.json',dict(observed_at=stamp(),**status))
    return status,pulled

def archive(job,tok):
    status,pulled=current(job,tok)
    assert status['status'] in ('complete','error','cancelAcknowledged')
    dest=directory(job)/'recovered';dest.mkdir(exist_ok=True)
    files,log=fetch_files(OWNER,job['slug'],tok)
    selected=[f for f in files if (f.get('fileName') or f.get('fileNameNullable') or '').startswith(job['run_prefix'])
        and '/__pycache__/' not in (f.get('fileName') or f.get('fileNameNullable') or '')]
    names=[f.get('fileName') or f['fileNameNullable'] for f in selected]
    # Preserve terminal API evidence before validating project output. Empty
    # error notebooks have no run directory and must still be archived.
    entries=json.loads(log);assert isinstance(entries,list)
    texts={
        'metadata.json':json.dumps(pulled['metadata'],ensure_ascii=False,indent=2,allow_nan=False)+'\n',
        'notebook.ipynb':pulled['blob']['source'],
        'status.json':json.dumps(status,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
        'output-index.json':json.dumps([{k:v for k,v in f.items() if 'url' not in k.lower()} for f in selected],ensure_ascii=False,indent=2,allow_nan=False)+'\n',
        'kernel-log.json':log,'kernel-log.txt':''.join(e.get('data','') for e in entries)}
    for n,content in texts.items():
        path=dest/n
        if path.exists():assert path.read_text()==content,'saved API evidence changed: '+n
        else:
            temp=path.with_name(path.name+'.saving');temp.write_text(content);temp.replace(path)
    api_inventory={'api/'+n:dict(bytes=(dest/n).stat().st_size,sha256=sha(dest/n)) for n in texts}
    # A partial download has API evidence but no complete inventory. Resume GET
    # only; an existing complete inventory is verified and never replaced.
    if (dest/'inventory.json').exists():
        for n,v in read(dest/'inventory.json').items():
            path=dest/n[4:] if n.startswith('api/') else dest/'files'/n
            assert path.stat().st_size==v['bytes'] and sha(path)==v['sha256'],n
    if not names:
        if (dest/'inventory.json').exists():assert read(dest/'inventory.json')==api_inventory
        else:save(dest/'inventory.json',api_inventory)
        return None
    assert len(names)==len(set(names)) and len({n.split('/')[0] for n in names})==1
    assert all(not n.startswith('/') and '..' not in n.split('/') for n in names)
    for i,f in enumerate(selected,1):
        n=f.get('fileName') or f['fileNameNullable'];p=dest/'files'/n;p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            temp=p.with_name(p.name+'.downloading')
            with urllib.request.urlopen(f.get('url') or f['urlNullable']) as response, temp.open('wb') as out:
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    out.write(chunk)
            temp.replace(p)
        if i%25==0:print(job['name'],'取得',i,'/',len(selected),flush=True)
    inventory={n:dict(bytes=(dest/'files'/n).stat().st_size,sha256=sha(dest/'files'/n)) for n in names}
    inventory.update(api_inventory)
    if (dest/'inventory.json').exists():assert read(dest/'inventory.json')==inventory,'saved output changed'
    else:save(dest/'inventory.json',inventory)
    return dest/'files'/names[0].split('/')[0]

def verify_archive(job):
    dest=directory(job)/'recovered';launch=read(directory(job)/'launch/launch_report.json')
    assert launch['status']=='saved_version_verified' and launch['job']==job
    req=read(directory(job)/'launch/request.json')
    assert req['dockerImage']==image() and req['dockerImagePinningType']=='original'
    assert hashlib.sha256(json.dumps(req,ensure_ascii=False).encode()).hexdigest()==launch['request_sha256']
    meta=read(dest/'metadata.json');settings(meta,job)
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==job['version'] and meta['dockerImage']==image()
    assert code_hashes(read(dest/'notebook.ipynb'))==code_hashes(read(source(job)))
    names=[r.get('fileName') or r['fileNameNullable'] for r in read(dest/'output-index.json')]
    assert names and len(names)==len(set(names)) and len({n.split('/')[0] for n in names})==1
    assert all(n.startswith(job['run_prefix']) and '..' not in n.split('/') and not n.startswith('/') for n in names)
    inventory=read(dest/'inventory.json')
    assert set(inventory)==set(names)|{'api/'+n for n in ('metadata.json','notebook.ipynb','status.json','output-index.json','kernel-log.json','kernel-log.txt')}
    for n,v in inventory.items():
        p=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
    assert read(dest/'status.json')['status']=='complete','failed outputs are never performance success'
    return dest/'files'/names[0].split('/')[0]
