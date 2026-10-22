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
    assert m['campaign_sha256']==sha(HERE/'campaign.json') and m['templates_sha256']==sha(HERE/'templates.json')
    assert sha(ROOT/spec['performance_proof_path'])==spec['performance_proof_sha256']
    assert read(ROOT/spec['performance_proof_path'])['performance_confirmed_candidate']
    for name,pin in m['sources_sha256'].items():assert sha(HERE/name)==pin,name
    for name,pin in m['helpers_sha256'].items():assert sha(HERE/'runtime'/name)==pin,name
    package=spec['packages']['R0'];assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    files=[HERE/n for n in m['sources_sha256']]+[HERE/'campaign.json',HERE/'templates.json',HERE/'build_manifest.json',HERE/'verification.json']+[HERE/'runtime'/n for n in m['helpers_sha256']]
    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str(f.relative_to(ROOT)) for f in files]],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    for f in files:subprocess.run(['git','ls-files','--error-unmatch',str(f.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return spec


def resource(spec,state):
    normal=extra=0
    for job in spec['jobs']:
        item=state['jobs'][job['id']];accepted=item.get('accepted_attempt');chosen=accepted
        if not chosen and item['attempts']:
            last=item['attempts'][-1];w=HERE/last/'watch_state.json'
            if not w.exists() or read(w).get('status')!='failed':chosen=last
        normal+=item['accepted_raw_bytes'] if accepted else job['all_raw_lease_bytes']
        for name in item['attempts']:
            if name==chosen:continue
            inv=HERE/name/'job01/recovered/inventory.json'
            extra+=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size if inv.exists() else job['all_raw_lease_bytes']
    b=spec['budget'];total=b['baseline_retained_bytes']+b['new_zip_bytes']+normal+max(b['retry_reserved_bytes'],extra)
    return dict(total_reserved_bytes=total,cap_bytes=b['cap_bytes'],fits=total<=b['cap_bytes'])


def metadata_matches(meta,spec,release):
    assert meta['currentVersionNumber']==1 and meta['isPrivate']
    assert all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and meta['datasetDataSources']==[spec['dataset_input']]
    refs=spec['kernel_inputs']+[g['kernel_ref'] for g in release['gates'].values()]
    assert set(meta['kernelDataSources'])==set(refs)
    assert meta['language']=='python' and meta['kernelType']=='notebook'


def preflight(job,state,attempt):
    spec=frozen();dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True)
    assert datetime.now(timezone.utc)<datetime.fromisoformat(spec['stage_deadline_utc'])
    assert shutil.disk_usage(ROOT).free>=spec['budget']['min_free_bytes']
    reserve=resource(spec,state);assert reserve['fits']
    gates={}
    for number in job['requires']:
        prior=state['jobs'][spec['jobs'][number-1]['id']];assert prior.get('accepted_attempt')
        a=HERE/prior['accepted_attempt'];report=read(a/'job01/recovery_report.json')
        assert sha(a/'job01/recovery_report.json')==prior['accepted_report_sha256']
        from audit import verify
        assert verify(a)==report
        gates[str(number)]=dict(status=report['status'],kernel_ref=report['kernel_ref'],receipt_sha256=report['receipt_sha256'])
    credential=token();owned,active=live_slots(credential,snap)
    if len(active)>=5:raise BlockingIOError('five live Kaggle slots occupied')
    for ref in spec['kernel_inputs']:
        data=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential);save(snap/(ref.split('/')[-1]+'.json'),data['metadata'])
        assert data['metadata']['currentVersionNumber']==1
        if ref==spec['kernel_inputs'][0]:assert data['metadata']['dockerImage']==spec['docker_image']
        input_status(spec,ref,credential,snap)
    for gate in gates.values():
        ref=gate['kernel_ref'];assert get(API+'/kernels/status?'+query(ref.split('/')[-1]),credential)['status']=='complete'
    datasets=listing('datasets',credential,snap);target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    assert target['currentVersionNumber']==1 and target['isPrivate']
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential);save(snap/'dataset-status.json',ready)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    numbers += [int(read(f)['slug'].removeprefix('defence-ai')) for f in (HERE/'runs').glob('*/job01/execution.json')]
    release=dict(gates=gates,resource_reservation=reserve);notebook(spec,job,release,attempt)
    save(dest/'execution.json',dict(status='preflight_passed',slug='defence-ai'+str(max(numbers)+1),version=1,job=job['job'],job_id=job['id'],checked_at=stamp(),notebook_sha256=sha(attempt/'notebook.ipynb'),spec_sha256=sha(attempt/'spec.json'),release_sha256=sha(attempt/'release.json'),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))
    save(snap/'resource_reservation.json',reserve)


def commit_attempt(attempt):
    paths=[str((attempt/n).relative_to(ROOT)) for n in ('notebook.ipynb','spec.json','job.json','release.json','job01/execution.json')]
    subprocess.run(['git','add','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze final R0 ZIP attempt '+attempt.name,'--',*paths],cwd=ROOT,check=True)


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
    request=dict(id=0,slug=OWNER+'/'+e['slug'],newTitle=e['slug'],text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=[spec['dataset_input']],kernelDataSources=refs,competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=14400,dockerImage=spec['docker_image'],dockerImagePinningType='original')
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

def query(slug):return urllib.parse.urlencode(dict(userName=OWNER,kernelSlug=slug))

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
