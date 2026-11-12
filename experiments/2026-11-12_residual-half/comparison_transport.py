"""Private CPU comparison POST and all-output/score/replay verification."""
from datetime import datetime,timezone
import gzip,json,re,shutil,subprocess,sys,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from platform_api import live_slots,listing,query,input_status
from transport import API,get,token,open_api
from recover import codes
from bootstrap_control import failure_details,total
import build_half as build_comparison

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
    release=read(HERE/('comparison_release.json' if job['phase']=='contract' else 'native_release.json'))
    for n,h in release['files_sha256'].items():assert sha(HERE/n)==h,n
    assert datetime.now(timezone.utc)<datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])
    assert shutil.disk_usage(HERE).free>=12*1024**3
    attempt=RUNS/f"{job['id']}_{serial:02d}";preserve_unposted(attempt)
    debit=read(HERE/'budget.json')
    assert datetime.now(timezone.utc)<datetime.fromisoformat(debit['stage_deadline_utc'])
    duplicates=[read(f) for f in RUNS.glob('*/job.json') if read(f)['serial']>1]
    assert len(duplicates)+(serial>1)<=debit['CPU_retry_jobs_max']
    retry=sum(j['all_raw_cap_bytes'] for j in duplicates)+total(HERE/'comparison_prepost_failures')
    assert retry+(job['all_raw_cap_bytes'] if serial>1 else 0)<=debit['components_bytes']['retry_all_attempts']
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
    arc=attempt/'job01/recovered';inv=read(arc/'inventory.json');spec=read(attempt/'spec.json');job=read(attempt/'job.json')
    assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
    for n,pin in inv.items():
        p=(arc/n).resolve();assert p.is_relative_to(arc.resolve()) and sha(p)==pin['sha256'] and p.stat().st_size==pin['bytes']
    assert {n[6:] for n in inv if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
    meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
    assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
    assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    roots=list((arc/'files').rglob('evidence_inventory.json'));assert len(roots)==1;out=roots[0].parent;proof=read(roots[0])
    assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
    for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
    assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
    binding=read(out/'extension_binding.json');assert binding['files_sha256']==spec['extension_sha256'] and binding['candidate']==spec['candidate_sha256']
    sys.path.insert(0,str(build_comparison.base.PARENT/'helpers'));from check_result import check
    if job['phase']=='contract':
        contract=read(out/'half_contract.json');assert contract['status']=='passed'
        for name in ('exact_delta_half','gate_and_context_identical','base315_unchanged','all339_unchanged','hidden_target_masks_critics_identical','constructor_RNG_identical','inference_RNG_unchanged','strict_CPU_load'):assert contract[name],name
        assert contract['tensor_count']==339 and contract['base_tensor_count']==315 and contract['observations_with_changed_logits']>0 and contract['max_absolute_delta']<=.25
        candidate=read(HERE/'candidate_binding.json')
        assert contract['weight_sha256']==candidate['model_sha256'] and contract['fixture_sha256']==sha(HERE/'model_fixture.json.gz')
        assert sha(out/'SwitchResidual_half_candidate.zip')==candidate['zip_sha256']
        import zipfile,hashlib
        with zipfile.ZipFile(out/'SwitchResidual_half_candidate.zip') as z:
            assert z.testzip() is None and len(z.namelist())==14 and all(Path(n).name==n for n in z.namelist())
            assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==candidate['members_sha256']
        assert total(attempt)<=job['all_raw_cap_bytes']
        return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),verified_rows=[],verified_matches=0,raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json'),output_root=str(out),contract=contract,kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],performance_samples_added=0)
    rows=[];timings=[];sizes=[]
    for card in job['cards']:
        d=out/'matches'/card['card_id'];assert read(d/'card.json')==card
        result=check(d,card);assert result==read(d/'check.json')
        replay=read(d/'replay.json')
        assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG'] and replay['combined_both_teams_order']
        assert len(replay['proofs'])==2 and replay['proofs'][0]['calls']>0 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
        switch=read(d/'metrics.json')['switch_context_summary']
        assert replay['proofs'][0]['switch_context_summary']==replay['proofs'][1]['switch_context_summary']==switch
        if card['variant']=='SwitchResidual':assert switch,'trained wrapper diagnostics missing'
        for values in switch.values():assert values['calls']==values['observer_RNG_checks'] and values['max_absolute_delta']<=.25+1e-7
        raw=d/'0/validation_results.json'
        rows.append(dict(card,score=result['scores'][card['color']],verified=True,error=None,score_contract='official_v120_raw_S_no_clipping',raw_result_sha256=sha(raw),
                         max_action_seconds=max(result['max_action_seconds'].values()),peak_rss_bytes=result['peak_rss_bytes']))
        timings.append(dict(card_id=card['card_id'],**read(d/'timing.json')));sizes.append(dict(card_id=card['card_id'],case_bytes=total(d)))
    assert len(rows)==len(job['cards']) and all(s['case_bytes']<=3*MIB for s in sizes) and total(attempt)<=job['all_raw_cap_bytes']
    if job['phase']=='selected_ZIP':
        actual=read(out/'actual_ZIP_binding.json');selected=read(HERE/'selection.json')['selected']
        expected=read(HERE/'candidate_binding.json')['zip_sha256'] if selected=='SwitchResidual' else spec['bindings']['weights']['R0']['zip_sha256']
        assert actual==dict(selected=selected,zip_sha256=expected)
    return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),verified_matches=len(rows),verified_rows=rows,times=timings,sizes=sizes,
                raw_files=len(inv),raw_bytes=sum(p['bytes'] for p in inv.values()),inventory_sha256=sha(arc/'inventory.json'),
                fixed_all_host_API_bytes=total(attempt)-sum(s['case_bytes'] for s in sizes),notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
                full_POST_to_host_audit_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(read(attempt/'job01/execution.json')['started_utc'])).total_seconds(),performance_samples_added=len(rows) if job['phase'] in ('exploration','confirmation') else 0)
