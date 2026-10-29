"""承認13h・全旧消費を継承し、475/476から本学習を一度だけ投入。"""
import hashlib,json,re,shutil,subprocess,sys,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import collect,assess,require,key,booking_lock,ReservationError
from kaggle_nb.shared_source import verify_bundle
from kaggle_nb.o1_raw_native_gate import validate_smoke_release
from src.terminal_teacher_raw import validated_utilities,CONTRACT_ID
from build import notebook
from recover import fetch
from transport import API,get,token,open_api
from platform_api import query,live_slots,listing,input_status
TERMINAL={'complete','error','cancelAcknowledged'}
NAMES=('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry','2026-10-28_o1-gpu-target-retry','2026-10-28_o1-gpu-recheck','2026-10-28_o1-gpu-recheck-dataset','2026-10-29_o1-main','2026-10-29_o1-raw-live','2026-10-29_o1-raw-live-v2','2026-10-29_o1-raw-live-v3','2026-10-29_o1-raw-live-v4')
ROOTS=[ROOT/'experiments'/n for n in NAMES]+[HERE]

def frozen():
    c=read(HERE/'checks.json');assert c['status']=='passed'
    for n,pin in c['sources'].items():assert sha(ROOT/n)==pin,n
    assert sha(HERE/'source_reference.json')==c['source_reference_sha256']
    verify_bundle(HERE/'bundles/o1_raw_learning_sources.zip',read(HERE/'source_reference.json'))
    assert read(HERE/'approval.json')['cap_seconds']==46800
    validate_smoke_release(read(HERE/'smoke_gate.json'),read(HERE/'source_reference.json')['archive']['sha256'])
    assert read(HERE/'source_gate.json')['kernel_ref']==OWNER+'/defence-ai475'
    assert read(HERE/'smoke_gate.json')['kernel_ref']==OWNER+'/defence-ai476'

def report(quota,kind,exclude=None):
    ledger=collect(ROOTS,read(HERE/'quota_initial.json'),OWNER)
    assert kind=='main'
    new=24400;future=1800
    r=assess(ledger,read(HERE/'quota_initial.json'),quota,new_lease_seconds=new,future_seconds=future,exclude_key=exclude,study_cap_seconds=46800,cap_approval=read(HERE/'approval.json'))
    return ledger,r

def storage(exclude=None):
    b=read(HERE/'full_pipeline_budget.json')
    priors=[ROOT/'experiments'/name/'runs' for name in ('2026-10-29_o1-raw-live','2026-10-29_o1-raw-live-v2','2026-10-29_o1-raw-live-v3')]
    extra=sum(p.stat().st_size for prior in priors for p in prior.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    # 既存失敗は検査retry poolへ。新mainは正常枠1GiBを固定予約する。
    for kind,cap in [('main',1024**3)]:
        paths=[p for p in (HERE/'runs').glob('*/job01/execution.json') if read(p)['kind']==kind and p!=exclude]
        for p in paths[:-1]:
            inv=p.parent/'recovered/inventory.json'
            extra+=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size if inv.exists() else cap
    # 検査再試行pool256MiBの範囲でのみ同条件再POST。
    fits=extra<=256*1024**2 and b['total_retention_reserved_bytes']<=b['retention_cap_bytes']
    roots=[p for p in (ROOT/'experiments').iterdir() if p.is_dir() and ('_o1-' in p.name or p.name=='2026-10-27_full-pipeline-budget')]
    metadata=sum(p.stat().st_size for root in roots for p in root.rglob('*') if p.is_file() and 'recovered' not in p.parts and '__pycache__' not in p.parts and not ('transfer' in p.parts and p.suffix=='.bundle'))
    return dict(fits=fits and metadata+b['next_protocol_metadata_reservation_bytes']<=128*1024**2,older_extra_bytes=extra,metadata_bytes=metadata,metadata_cap_bytes=128*1024**2,total_reserved_bytes=b['total_retention_reserved_bytes'])

def active_gpu_check(active,ledger,credential,snap):
    if any(r['gpu'] and r['state'] not in ('settled','cancelled_before_post') for r in ledger['bookings']):raise ReservationError('unsettled prior GPU blocks next GPU')
    for a in active:
        m=get(API+'/kernels/pull?'+query(a['ref'].split('/')[-1]),credential)['metadata'];save(snap/(a['ref'].split('/')[-1]+'-active.json'),m)
        if m['currentVersionNumber']<=0 or m['enableGpu'] is not False or m['machineShape']!='None':raise ReservationError('active or unknown external GPU')

def prepare(kind):
    assert kind=='main'
    with booking_lock(HERE):
        frozen();assert storage()['fits'];assert shutil.disk_usage(ROOT).free>=12*1024**3
        assert read(HERE/'source_gate.json')['status']=='all_source_api_outputs_verified'
        ordinal=len(list((HERE/'runs').iterdir()))+1 if (HERE/'runs').exists() else 1
        a=HERE/'runs'/f'{ordinal:03d}_{kind}';snap=a/'job01/preflight';snap.mkdir(parents=True)
        verified_tls();cred=token();owned,active=live_slots(cred,snap);assert len(active)<5
        quota=get(API+'/kernels/quota',cred);save(snap/'quota.json',quota);ledger,res=report(quota,kind);save(snap/'gpu-ledger.json',ledger);save(snap/'gpu-reservation.json',res);require(res)
        active_gpu_check(active,ledger,cred,snap)
        old=read(ROOT/'experiments/2026-10-27_o1-generator-rest/campaign.json')
        m=get(API+'/kernels/pull?'+query('defence-ai7'),cred)['metadata'];assert m['currentVersionNumber']==2 and m['machineShape']=='NvidiaTeslaT4';save(snap/'gpu-reference.json',m)
        receipt,=list((ROOT/'experiments/2026-10-29_o1-raw-live-v4/runs/002_smoke/job01/recovered/files').rglob('source_receipt.json'))
        spec=dict(mode='main',kind=kind,dataset_input=old['dataset_input'],cpu_image=old['docker_image'],gpu_image=m['dockerImage'],initial_zip_sha256='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13',initial_weight_sha256='c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14',lease_seconds=24400,run_name='o1_raw_main_'+stamp().replace('-','').replace(':','').split('.')[0].replace('+0000','Z'),archived_input_proofs=old['archived_input_proofs'],gpu_reservation=res,source_reference_sha256=sha(HERE/'source_reference.json'),approval_sha256=sha(HERE/'approval.json'),resource_budget_sha256=sha(HERE/'full_pipeline_budget.json'),smoke_gate=read(HERE/'smoke_gate.json'),smoke_source_receipt_sha256=sha(receipt))
        inputs=[]
        if kind=='main':
            inputs=[read(HERE/'source_gate.json')['kernel_ref'],OWNER+'/defence-ai270',OWNER+'/defence-ai401',spec['smoke_gate']['kernel_ref']]
            for ref in inputs:
                meta=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),cred)['metadata'];assert meta['currentVersionNumber']==1;save(snap/(ref.split('/')[-1]+'.json'),meta);input_status(spec,ref,cred,snap)
            datasets=listing('datasets',cred,snap);d,=[x for x in datasets if x['ref']==spec['dataset_input']];assert d['currentVersionNumber']==1 and d['isPrivate']
            ready=get(API+'/datasets/status/'+spec['dataset_input'],cred);save(snap/'dataset-status.json',ready);assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
        numbers=[int(z[1]) for x in owned if (z:=re.fullmatch(OWNER+r'/defence-ai(\d+)',x['ref']))]
        numbers += [int(read(p)['slug'].removeprefix('defence-ai')) for p in (HERE/'runs').glob('*/job01/execution.json')]
        notebook(kind,a,spec);save(a/'spec.json',spec)
        save(a/'job01/execution.json',dict(kind=kind,slug='defence-ai'+str(max(numbers)+1),version=1,created_utc=stamp(),kernel_inputs=inputs,notebook_sha256=sha(a/'notebook.ipynb'),spec_sha256=sha(a/'spec.json'),lease_seconds=spec['lease_seconds'],all_raw_cap_bytes=768*1024**2,cell_sha256=[hashlib.sha256(c['source'].encode()).hexdigest() for c in read(a/'notebook.ipynb')['cells']]))
        paths=[str((a/n).relative_to(ROOT)) for n in ('notebook.ipynb','spec.json','job01/execution.json')];subprocess.run(['git','add','--',*paths],cwd=ROOT,check=True);subprocess.run(['git','-c','gc.auto=0','commit','--quiet','-m','Freeze raw source/smoke attempt '+a.name,'--',*paths],cwd=ROOT,check=True)
        return a

def push(a):
    with booking_lock(HERE):
        frozen();d=a/'job01';e=read(d/'execution.json');s=read(a/'spec.json');assert not (d/'post_once.lock').exists()
        assert sha(a/'notebook.ipynb')==e['notebook_sha256'] and sha(a/'spec.json')==e['spec_sha256']
        assert storage(exclude=d/'execution.json')['fits'];snap=d/'pre_post';snap.mkdir();cred=token();_,active=live_slots(cred,snap);assert len(active)<5
        q=get(API+'/kernels/quota',cred);save(snap/'quota.json',q);ledger,r=report(q,e['kind'],key(OWNER+'/'+e['slug'],1));save(snap/'gpu-ledger.json',ledger);save(snap/'gpu-reservation.json',r);require(r)
        # 自身のprepared予約だけを除いて他GPUの不在を確認。
        other=dict(ledger,bookings=[x for x in ledger['bookings'] if x['key']!=key(OWNER+'/'+e['slug'],1)]);active_gpu_check(active,other,cred,snap)
        gpu=e['kind']=='main'
        req=dict(id=0,slug=OWNER+'/'+e['slug'],newTitle=e['slug'],text=json.dumps(read(a/'notebook.ipynb'),ensure_ascii=False),language='python',kernelType='notebook',isPrivate=True,enableGpu=gpu,enableTpu=False,enableInternet=gpu,datasetDataSources=[s['dataset_input']] if gpu else [],kernelDataSources=e['kernel_inputs'],competitionDataSources=[],modelDataSources=[],sessionTimeoutSeconds=s['lease_seconds'],dockerImage=s['gpu_image'] if gpu else s['cpu_image'],dockerImagePinningType='original')
        if gpu:req['machineShape']='NvidiaTeslaT4'
        save(d/'request.json',req)
        with (d/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
        save(d/'post.json',dict(status='acceptance_unknown',at=stamp()))
        call=urllib.request.Request(API+'/kernels/push',data=json.dumps(req,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+cred,'Content-Type':'application/json'},method='POST')
        with open_api(call,timeout=120) as response:result=json.loads(response.read())
        save(d/'response.json',result);assert not result.get('error') and result['versionNumber']==1
        meta=get(API+'/kernels/pull?'+query(e['slug']),cred)['metadata'];save(d/'post_metadata.json',meta)
        if meta['currentVersionNumber']==0:
            save(d/'metadata_readback_pending.json',dict(status='version0_pending_no_budget_release',at=stamp()));return
        assert meta['currentVersionNumber']==1 and meta['isPrivate'] and meta['enableGpu'] is gpu and meta['enableInternet'] is gpu and meta['dockerImage']==req['dockerImage']
        if 'sessionTimeoutSeconds' in meta:assert meta['sessionTimeoutSeconds']==s['lease_seconds']
        save(d/'lease_validation.json',dict(requested_seconds=s['lease_seconds'],notebook_deadline_seconds=s['lease_seconds'],server_timeout_readback_available='sessionTimeoutSeconds' in meta))
        assert meta['datasetDataSources']==req['datasetDataSources'] and set(meta['kernelDataSources'])==set(e['kernel_inputs'])

def recover(a):
    d=a/'job01';e=read(d/'execution.json');s=read(a/'spec.json');arc=d/'recovered';fetch(e['slug'],arc);inv=read(arc/'inventory.json')
    for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
    size=sum(v['bytes'] for v in inv.values());assert size<=e['all_raw_cap_bytes']
    m=read(arc/'metadata.json');gpu=e['kind']=='main'
    assert m['ref']==OWNER+'/'+e['slug'] and m['currentVersionNumber']==1 and m['isPrivate'] and m['enableGpu'] is gpu and m['enableInternet'] is gpu and not m['enableTpu']
    assert m['dockerImage']==s['gpu_image' if gpu else 'cpu_image'] and m['datasetDataSources']==([s['dataset_input']] if gpu else []) and set(m['kernelDataSources'])==set(e['kernel_inputs'])
    assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in read(arc/'notebook.ipynb')['cells']]==e['cell_sha256']
    report0=dict(status='all_raw_recovered',verified_matches=0,raw_bytes=size,inventory_sha256=sha(arc/'inventory.json'),kernel_ref=m['ref'],version=1)
    save(d/'raw_recovery.json',report0);assert read(arc/'status.json')['status']=='complete','失敗原本は全回収済み'
    if not gpu:
        path,=list((arc/'files').rglob('source_input_reference.json'));assert read(path)==read(HERE/'source_reference.json');verify_bundle(path.parent/'o1_raw_learning_sources.zip',read(path));save(HERE/'source_gate.json',dict(report0,status='all_source_api_outputs_verified'))
    else:
        native,=list((arc/'files').rglob('native_verification.json'));v=read(native);assert v['status']=='passed' and v['mode']=='main' and set(v['arms'])=={'Ctrain','O1_raw'}
        c=read(native.parent/'completion.json');assert c['status']=='passed_pending_api_recovery' and c['inventory_sha256']==sha(native.parent/'evidence_inventory.json')
        for n,pin in read(native.parent/'evidence_inventory.json').items():assert sha(native.parent/n)==pin['sha256'] and (native.parent/n).stat().st_size==pin['bytes']
        for arm in ('Ctrain','O1_raw'):
            folder=native.parent/'main'/arm;r=read(folder/'arm_report.json')
            assert r['normal_shutdown'] and r['completed_matches']>=16 and r['optimizer_updates']>=1000 and r['epoch']>=3 and r['elapsed_seconds']>=10800
            assert v['arms'][arm]['strict_cpu_load'] is True
            for probe in (folder/'episodes').glob('*/terminal_score_probe.json'):
                record=read(probe);receipt=read(probe.parent/'terminal_teacher.json');u=validated_utilities(record)
                assert receipt['schema']==CONTRACT_ID and receipt['arm']==arm and receipt['teacher_outcome']==(u if arm=='O1_raw' else record['legacy_outcome'])
        report0['verified_matches']=sum(r['completed_matches'] for r in v['arms'].values())
    report0['status']='passed_native' if gpu else 'sources_verified';save(d/'recovery_report.json',report0);return report0,size
