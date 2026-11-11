"""CPU actual-recipe supplement. No GPU, no new matches or training."""
import fcntl,gzip,json,os,re,subprocess,sys,time,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import listing,live_slots,query,input_status
from bootstrap_control import total,failure_details,TERMINAL
from recover import fetch,codes
import build_semantic

def main():
    verified_tls()
    if not os.environ.get('SSL_CERT_FILE'):os.environ['SSL_CERT_FILE']=str(ROOT/'.venv/lib/python3.10/site-packages/certifi/cacert.pem')
    while not (HERE/'gpu_runs/smoke/recovery_done.json').exists():time.sleep(30)
    assert total(HERE/'bootstrap_runs')+4*1024**2<=16*1024**2
    safety=read(HERE/'semantic_safety.json')
    for n,h in safety['files_sha256'].items():assert sha(HERE/n)==h,n
    attempt=HERE/'semantic_run';spec=build_semantic.notebook(attempt);folder=attempt/'job01';folder.mkdir()
    credential=token()
    for ref in spec['dataset_inputs']:
        rows=listing('datasets',credential,folder/'datasets');found=[r for r in rows if r['ref']==ref]
        assert len(found)==1 and found[0]['isPrivate'] and found[0]['currentVersionNumber']==1
    for ref in spec['kernel_inputs']:
        m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
        assert m['currentVersionNumber']==1 and m['isPrivate'];save(folder/(ref.split('/')[-1]+'_metadata.json'),m);input_status(spec,ref,credential,folder)
    rows,active=live_slots(credential,folder/'slots');assert len(active)<5 and sum(not r.get('reserved_cpu_only',False) for r in active)<3
    numbers=[int(m[1]) for r in rows if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    slug='defence-ai'+str(max(numbers)+1)
    request=dict(id=0,slug=OWNER+'/'+slug,newTitle=slug,text=json.dumps(read(attempt/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,datasetDataSources=spec['dataset_inputs'],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=1800,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(folder/'execution.json',dict(slug=slug,version=1,started_utc=stamp(),all_raw_cap_bytes=4*1024**2));save(folder/'request.json',request)
    for p in folder.rglob('*.json'):
        if p.name.startswith('kernels-page') or p.name.endswith('_output-list.json'):
            p.with_suffix('.json.gz').write_bytes(gzip.compress(p.read_bytes(),mtime=0));p.unlink()
    paths=[str(p.relative_to(ROOT)) for p in attempt.rglob('*') if p.is_file()]
    subprocess.run(['git','add','-f','--',*paths],cwd=ROOT,check=True)
    subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze CPU actual training recipe feature-order supplement before POST','--',*paths],cwd=ROOT,check=True)
    (folder/'post_once.lock').write_text(stamp()+'\n');save(folder/'post.json',dict(status='acceptance_unknown',at=stamp()))
    req=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    try:
        with open_api(req,timeout=120) as response:r=json.loads(response.read())
        save(folder/'response.json',r);assert not r.get('error') and r['versionNumber']==1
    except Exception as exc:save(folder/'post_exception.json',failure_details(exc))
    with (attempt/'follow.log').open('ab') as log:
        follow=subprocess.Popen([sys.executable,'-B',str(HERE/'follow.py'),'--kernel',OWNER+'/'+slug,'--version','1','--out',str(attempt/'live')],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
    while True:
        try:r=get(API+'/kernels/status?'+query(slug),token());save(attempt/'status.json',r)
        except OSError:r=dict(status='unknown')
        if r['status'] in TERMINAL:
            try:fetch(slug,folder/'recovered')
            except Exception as exc:save(attempt/'recovery_error.json',failure_details(exc));time.sleep(30);continue
            break
        time.sleep(30)
    if follow.poll() is None:follow.terminate()
    return verify(attempt)

def verify(attempt):
    folder=attempt/'job01';spec=read(attempt/'spec.json');slug=read(folder/'execution.json')['slug']
    arc=folder/'recovered';inv=read(arc/'inventory.json')
    assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
    meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
    assert meta['currentVersionNumber']==1 and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    out=arc/'files'/spec['run_name'];proof=read(out/'evidence_inventory.json')
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'completion.json')['inventory_sha256']==sha(out/'evidence_inventory.json')
    assert read(out/'semantic_environment.json')['status']=='passed' and read(out/'semantic_environment.json')['distribution_version']=='1.2.0'
    loss=read(out/'semantic_loss.json');checkpoint=read(out/'checkpoint_verification.json');rollout=read(out/'rollout_verification.json')
    assert loss['status']=='passed' and loss['context_critic_order']==checkpoint['context_critic_order']==['return','value']
    assert loss['constructor_feature_order_from_actual_recipe'] and loss['batch_sha256']==spec['batch_sha256']
    assert checkpoint['base_all_315_tensors_exact'] and checkpoint['strict_CPU_reload'] and rollout['status']=='passed' and rollout['matches']==8
    assert total(attempt)<=4*1024**2
    save(HERE/'semantic_gate.json',dict(status='CPU_actual_recipe_loss_and_feature_order_passed',at=stamp(),context_critic_order=loss['context_critic_order'],
         raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values()),inventory_sha256=sha(arc/'inventory.json'),kernel_ref=OWNER+'/'+slug,
         sampled_batch_sha256=spec['batch_sha256'],GPU_raw_inventory_sha256=spec['GPU_raw_inventory_sha256'],new_GPU=0,new_matches=0))
    return read(HERE/'semantic_gate.json')

if __name__=='__main__':
    with (HERE/'semantic.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:main()
        except BaseException as exc:save(HERE/'live/semantic_error.json',failure_details(exc));raise
