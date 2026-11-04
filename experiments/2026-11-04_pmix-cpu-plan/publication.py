"""候補ZIPのprivate CPU/offline Input公開と保存版全回収。競技投稿は行わない。"""
import ast,base64,json,os,re,subprocess,sys,time,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import query,live_slots
from recover import fetch,codes

IMAGE='gcr.io/kaggle-images/python@sha256:dafd4ce5668bbf1ad422e4c109e0f18c9623c3a7c7f48b0235f13142755c40b9'

def notebook(provenance):
    source=(HERE/'publish_candidates.py').read_text()
    first='PROVENANCE='+repr(provenance)+'\n'+source+'''
from datetime import datetime,timezone
print('OUT',datetime.now(timezone.utc).isoformat(),'candidate publication start',flush=True)
MAIN={}
for arm,pin in PROVENANCE['native_verification_sha256_by_arm'].items():
    hits=[p for p in Path('/kaggle/input').rglob('native_verification.json') if sha(p)==pin]
    assert len(hits)==1
    MAIN[arm]=hits[0].parent
zips=[p for p in Path('/kaggle/input').rglob('*.zip') if sha(p)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13']
assert len(zips)==1
'''
    cells=[first,"manifest=generate(zips[0],MAIN,Path('/kaggle/working/pmix_candidates'),PROVENANCE)\n", "OUT=Path('/kaggle/working/pmix_candidates')\nassert all(sha(OUT/(a+'.zip'))==manifest['arms'][a]['zip_sha256'] for a in ARMS)\n", "save(OUT/'publication_receipt.json',dict(status='complete_pending_api_recovery',manifest_sha256=sha(OUT/'candidate_input_manifest.json'),performance_samples_added=0))\nprint('OUT',datetime.now(timezone.utc).isoformat(),'candidate publication complete',flush=True)\n"]
    for c in cells:ast.parse(c,feature_version=(3,10))
    return dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',metadata={},id='pub-'+str(i),execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])

def post(main_proof,full_budget,*,attempt_number=1):
    from clocks import deadline
    end=deadline('publication',activate=True)
    from datetime import datetime,timezone
    pubclock=HERE/'publication_clock.json'
    if pubclock.exists():end=datetime.fromisoformat(read(pubclock)['deadline_utc'])
    else:save(pubclock,dict(started_utc=datetime.now(timezone.utc).isoformat(),deadline_utc=end.isoformat()))
    if datetime.now(timezone.utc)>=end:raise TimeoutError('whole-pipeline publication deadline expired')
    verified_tls();proof=read(main_proof);assert proof['status']=='all_main_originals_verified'
    assert read(full_budget)['status']=='all_gpu_recovered_full_future_reserved'
    folder=HERE/('publication' if attempt_number==1 else 'publication_retry_'+str(attempt_number));folder.mkdir(exist_ok=False);(folder/'job01').mkdir()
    inputs=list(proof['kernel_refs_by_arm'].values())+[OWNER+'/defence-ai401'];provenance={k:proof[k] for k in ('kernel_refs_by_arm','native_verification_sha256_by_arm','archive_inventory_sha256_by_arm','main_gate_sha256','main_settlement_sha256','source_archive_sha256')}
    nb=notebook(provenance);save(folder/'notebook.ipynb',nb);save(folder/'spec.json',dict(kernel_inputs=inputs,full_budget_file=str(Path(full_budget).resolve())))
    cache=ROOT/'experiments/2026-11-02_pmix-live-backend/terminal_cache.json'
    if cache.exists():save(HERE/'terminal_cache.json',read(cache))
    owned,active=live_slots(token(),folder/'job01');assert len(active)<5
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    slug='defence-ai'+str(max(numbers)+1)
    for ref in inputs:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),token())['metadata'];assert m['currentVersionNumber']==1
        assert get(API+'/kernels/status?'+query(ref.split('/')[-1]),token())['status']=='complete'
        save(folder/'job01'/(ref.split('/')[-1]+'-metadata.json'),m)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(nb,ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=[],kernelDataSources=inputs,competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=3600,dockerImage=IMAGE,dockerImagePinningType='original')
    save(folder/'job01/execution.json',dict(slug=slug,version=1,started_utc=stamp(),cell_sha256=[sha_text(c['source']) for c in nb['cells']],all_raw_cap_bytes=32*1024**2))
    save(folder/'job01/request.json',request)
    paths=[str(p.relative_to(ROOT)) for p in folder.rglob('*') if p.is_file()]
    subprocess.run(['git','add','--',*paths],check=True,cwd=ROOT);subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze Pmix candidate publication CPU notebook','--',*paths],check=True,cwd=ROOT)
    (folder/'job01/post_once.lock').write_text(stamp()+'\n')
    save(folder/'job01/post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+token(),'Content-Type':'application/json'})
    with open_api(call,timeout=120) as response:r=json.loads(response.read())
    save(folder/'job01/response.json',r);assert not r.get('error') and r.get('versionNumber')==1
    print(stamp(),'candidate publication posted',slug,flush=True)
    return folder

def sha_text(v):
    import hashlib
    return hashlib.sha256(v.encode()).hexdigest()

def inspect(folder):
    e=read(folder/'job01/execution.json');slug=e['slug'];credential=token()
    m=get(API+'/kernels/pull?'+query(slug),credential)['metadata']
    if m['currentVersionNumber']==0:
        save(folder/'job01/latest-status.json',dict(status='readback_pending'))
        save(folder/'job01/metadata_readback_pending.json',dict(status='version0_pending_no_gate_release',at=stamp()))
        return None
    assert m['currentVersionNumber']==1 and m['isPrivate'] and m['dockerImage']==IMAGE
    assert all(not m[k] for k in ('enableGpu','enableTpu','enableInternet')) and not m['datasetDataSources']
    assert set(m['kernelDataSources'])==set(read(folder/'spec.json')['kernel_inputs'])
    s=get(API+'/kernels/status?'+query(slug),credential)
    save(folder/'job01/latest-status.json',s)
    if s['status'] not in ('complete','error','cancelAcknowledged'):return None
    arc=folder/'job01/recovered';fetch(slug,arc)
    inv=read(arc/'inventory.json')
    for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    assert sum(v['bytes'] for v in inv.values())<=e['all_raw_cap_bytes']
    assert codes(read(arc/'notebook.ipynb'))==codes(read(folder/'notebook.ipynb'))
    if s['status']!='complete':
        failure=dict(status='failed_all_raw_recovered',kernel_ref=OWNER+'/'+slug,archive_inventory_sha256=sha(arc/'inventory.json'),remote_status=s['status'])
        save(folder/'failure.json',failure);return failure
    root=arc/'files/pmix_candidates';manifest=read(root/'candidate_input_manifest.json')
    assert manifest['status']=='verified_main_candidates' and sha(root/'candidate_input_manifest.json')==read(root/'publication_receipt.json')['manifest_sha256']
    import zipfile,hashlib
    for a,pin in manifest['arms'].items():
        f=root/(a+'.zip');assert sha(f)==pin['zip_sha256'] and f.stat().st_size==pin['zip_bytes']
        with zipfile.ZipFile(f) as z:assert z.testzip() is None and {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==pin['members_sha256']
    result=dict(status='all_api_outputs_verified',kernel_ref=OWNER+'/'+slug,version=1,manifest_file=str((root/'candidate_input_manifest.json').resolve()),manifest_sha256=sha(root/'candidate_input_manifest.json'),archive_inventory_sha256=sha(arc/'inventory.json'),full_budget_file=read(folder/'spec.json')['full_budget_file'])
    save(folder/'completion.json',result);return result
