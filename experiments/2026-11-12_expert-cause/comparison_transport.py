"""Private CPU comparison POST and all-output/score/replay verification."""
from datetime import datetime,timezone
import gzip,json,re,shutil,subprocess,sys,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from recover import codes
from bootstrap_control import failure_details,total
import build_diagnostic as build_comparison

MIB=1024**2
RUNS=HERE/'comparison_runs'

def preserve_unposted(attempt):
    if not attempt.exists():return
    assert not list(attempt.rglob('post_once.lock')),'refuse to reuse an already submitted attempt'
    target=HERE/'comparison_prepost_failures'/attempt.name
    index=1
    while target.with_name(target.name+'_'+str(index)).exists():index+=1
    target=target.with_name(target.name+'_'+str(index));target.parent.mkdir(parents=True,exist_ok=True)
    save(attempt/'unposted_preservation.json',dict(at=stamp(),no_POST_lock=True,reason='preflight folder preserved before retry; no push was issued'))
    attempt.rename(target)

def post(job,serial=1):
    release=read(HERE/'comparison_release.json')
    for n,h in release['files_sha256'].items():assert sha(HERE/n)==h,n
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert shutil.disk_usage(HERE).free>=12*1024**3
    attempt=RUNS/f"{job['id']}_{serial:02d}";preserve_unposted(attempt)
    debit=read(HERE/'diagnostic_budget.json');assert serial<=debit['CPU_attempts']
    retry=total(HERE/'comparison_prepost_failures')
    for f in RUNS.glob('*/job.json'):
        j=read(f)
        if j['serial']>1:retry+=j['all_raw_cap_bytes']
    assert retry+(job['all_raw_cap_bytes'] if serial>1 else 0)<=debit['CPU_attempts']*debit['all_raw_bytes_each']
    credential=token();snap=HERE/'live/comparison_prepost'/f"{job['id']}_{serial}"
    rows,active=live_slots(credential,snap/'slots')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:raise BlockingIOError('CPU reservations full')
    spec=build_comparison.notebook(job,attempt)
    save(attempt/'job.json',dict(job,serial=serial));folder=attempt/'job01';folder.mkdir()
    shutil.move(str(snap/'slots'),str(folder/'slots'))
    for ref in spec['dataset_inputs']:
        ready=get(API+'/datasets/status/'+ref,credential);assert (ready if isinstance(ready,str) else ready['status'])=='ready'
        found=[r for r in listing('datasets',credential,folder/'datasets') if r['ref']==ref]
        assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1;save(folder/'dataset.json',found[0])
    for ref in spec['kernel_inputs']:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m)
        input_status(spec,ref,credential,folder)
    rows,active=live_slots(credential,folder/'slots_final')
    if len(active)>=5 or sum(not r.get('reserved_cpu_only',False) for r in active)>=3:raise BlockingIOError('CPU reservations changed; preserve unposted folder')
    used=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    used += [int(read(p)['slug'].removeprefix('defence-ai')) for p in RUNS.glob('*/job01/execution.json')]
    slug='defence-ai'+str(max(used)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=job['session_seconds'],dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=job['all_raw_cap_bytes']))
    save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]+[str((HERE/'comparison_release.json').relative_to(ROOT))]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze residual CPU comparison '+job['id']+' before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
        save(folder/'acceptance.json',dict(status='accepted',at=stamp(),version=1))
    except Exception as exc:save(folder/'post_exception.json',dict(failure_details(exc),acceptance_unknown=True))
    return attempt


def verify(attempt):
    arc=attempt/'job01/recovered';inv=read(arc/'inventory.json');spec=read(attempt/'spec.json')
    assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
    meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
    assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    roots=list((arc/'files').rglob('evidence_inventory.json'));assert len(roots)==1;out=roots[0].parent;proof=read(roots[0])
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
    assert read(out/'extension_binding.json')['files_sha256']==spec['extension_sha256']
    assert sha(HERE/'panel.json')==spec['panel_sha256'];panel=read(HERE/'panel.json');rows=[]
    import lzma
    for i,item in enumerate(panel['cases']):
        r=read(out/f'case_{i}/report.json');assert r['status']=='exact_replay_and_mechanism_probes_passed' and r['card']==item['card']
        assert r['new_matches']==r['new_training']==0 and r['replay']['input_sha256']==item['calls_sha256']
        assert all(x['output_sha256']==item['output_sha256'] for x in r['replay']['proofs']) and len(r['replay']['proofs'])==2
        for name,n in item['expected_context_counts'].items():
            assert r['groups'].get(name,dict(calls=0))['calls']==n
            if n:assert r['groups'][name]['RNG_checks']==n
        with lzma.open(out/f'case_{i}/probes.jsonl.xz','rt') as stream:probes=[json.loads(line) for line in stream]
        assert len(probes)==r['probes']==sum(len(v) for v in item['sample_positions'].values()) and all(x['analytic_Jacobian_verified'] for x in probes)
        rows.append(dict(card_id=item['card']['card_id'],probes=len(probes),new_matches=0))
    assert total(attempt)<=16*MIB
    return dict(status='all_raw_independently_verified',job_id='diagnostic_001',verified_rows=rows,at=stamp(),output_root=str(out),inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values()),new_GPU=0,new_matches=0,new_training=0)

