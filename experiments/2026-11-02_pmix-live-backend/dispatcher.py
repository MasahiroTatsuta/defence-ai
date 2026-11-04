"""固定版の同条件再POST。未検証のSource/Notebook・承認票はAPIより前に拒否。"""
import hashlib,json,os,re,shutil,sys,time,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import collect,booking_lock,ReservationError
from kaggle_nb.shared_source import verify_bundle
from gpu_two_epoch import assess as assess_two_epoch
from platform_api import live_slots,query,listing
from transport import API,get,token,open_api

LEGACY=('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry','2026-10-28_o1-gpu-target-retry','2026-10-28_o1-gpu-recheck','2026-10-28_o1-gpu-recheck-dataset','2026-10-29_o1-main','2026-10-29_o1-raw-live','2026-10-29_o1-raw-live-v2','2026-10-29_o1-raw-live-v3','2026-10-29_o1-raw-live-v4','2026-10-29_o1-raw-main')

def release_check(original,*,initial=False):
    release=HERE/'release.json';approval=HERE/'approval.json';budget=HERE/'budget.json';seed=HERE/'seed_binding.json';source=HERE/'source_gate.json'
    if not all(p.is_file() for p in (release,approval,budget,seed,source)):raise ReservationError('Pmix実行固定票・承認票が未完成')
    r,a,b,s,g=map(read,(release,approval,budget,seed,source))
    if r.get('schema')!='pmix-release-v1' or r.get('launch_ready') is not True:raise ReservationError('Pmix release未検証')
    if r.get('gpu_parallel_limit')!=2 or r.get('device_comparison_policy')!='same_t4_model_record_both_uuids':raise ReservationError('GPU2比較条件未固定')
    if a.get('schema')!='gpu-study-cap-approval-v1' or a.get('scope')!='2026-10-27_o1-study' or a.get('approved') is not True or a.get('cap_seconds')!=79200 or not str(a.get('user_instruction','')).strip():raise ReservationError('22h承認票不足')
    if b.get('retention_cap_bytes')!=16*1024**3 or b.get('total_reserved_bytes',16*1024**3+1)>b['retention_cap_bytes'] or b.get('approved') is not True or b.get('approval_sha256')!=sha(approval):raise ReservationError('16GiB保持予算の固定/承認不足')
    if s.get('status')!='audited_reserved' or g.get('status')!='all_source_api_outputs_verified':raise ReservationError('seed/Source全回収ゲート不足')
    for name,path in (('approval_sha256',approval),('budget_sha256',budget),('seed_sha256',seed),('source_gate_sha256',source)):
        if r.get(name)!=sha(path):raise ReservationError('release evidence mismatch: '+name)
    if r.get('source_generation')=='source497_v4':
        source_root=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
        ref_path=source_root/'source_input_reference.json';bundle=source_root/'bundles/pmix_sources_input.zip'
        candidate=source_root/'seed_preflight_candidate.json'
        if r.get('source_reference_sha256')!=sha(ref_path) or g.get('kernel_ref')!='masahirotatsuta/defence-ai497' or g.get('version')!=1 or s.get('schema')!='pmix-seed-binding-v1' or s.get('scope')!='2026-10-27_o1-study/pmix-gpu2' or s.get('candidate_sha256')!=sha(candidate) or s.get('source_archive_sha256')!=read(ref_path)['archive']['sha256'] or s.get('reserved_ranges')!=read(candidate)['expected_ranges']:raise ReservationError('Source 497 or seed release binding mismatch')
    elif r.get('source_generation') in (None,'original'):
        ref_path=HERE/'source_reference.json';bundle=HERE/'bundles/pmix_sources.zip'
    else:raise ReservationError('unknown Source generation')
    ref=read(ref_path);verify_bundle(bundle,ref)
    if r.get('source_archive_sha256')!=ref['archive']['sha256'] or g.get('source_archive_sha256')!=ref['archive']['sha256']:raise ReservationError('source binding mismatch')
    req=read(original/'job01/request.json');e=read(original/'job01/execution.json');nb=original/'notebook.ipynb'
    lock_exists=(original/'job01/post_once.lock').exists()
    if (lock_exists if initial else not lock_exists) or sha(nb)!=e.get('notebook_sha256') or sha(original/'spec.json')!=e.get('spec_sha256'):raise ReservationError('original frozen attempt mismatch')
    if req.get('text')!=json.dumps(read(nb),ensure_ascii=False) or req.get('enableGpu') is not True or req.get('machineShape')!='NvidiaTeslaT4':raise ReservationError('request differs from frozen notebook')
    if 'UNBOUND TEMPLATE' in req['text'] or 'PREVIEW ONLY' in req['text']:raise ReservationError('unbound Notebook cannot be posted')
    if e.get('kind') not in ('smoke','main') or e.get('lease_seconds')!=req.get('sessionTimeoutSeconds') or e.get('version')!=1:raise ReservationError('retry hardware/lease mismatch')
    role=e.get('role');selected=r
    if e.get('kind')=='main':
        main_path=HERE/'main_release.json';root=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
        if not main_path.is_file():raise ReservationError('main release missing')
        main=read(main_path)
        paths={'initial_release_sha256':release,'route_release_sha256':HERE/'route_release.json','route_settlement_sha256':HERE/'route_independent_verification.json','all_routes_gate_sha256':root/'all_routes_gate.json','main_input_binding_sha256':root/'main_input_binding.json','main_pair_plan_sha256':HERE/'main_pair_plan.json','main_gate_plan_sha256':root/'main_gate_plan.json'}
        if main.get('schema')!='pmix-main-release-v1' or main.get('launch_ready') is not True or main.get('future_gpu_seconds')!=1800 or main.get('source_archive_sha256')!=r['source_archive_sha256'] or e.get('lease_seconds')!=12880 or e.get('all_raw_cap_bytes')!=512*1024**2 or role not in ('Ctrain','Pmix'):raise ReservationError('main release/conditions differ')
        for name,path in paths.items():
            if not path.is_file() or main.get(name)!=sha(path):raise ReservationError('main release evidence differs: '+name)
        selected=main
    elif role in ('Pmix-route0','Pmix-route4'):
        route_path=HERE/'route_release.json';pair=ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate.json';settled=HERE/'independent_verification.json';route_plan=HERE/'route_pair_plan.json'
        if not all(x.is_file() for x in (route_path,pair,settled,route_plan)):raise ReservationError('route release/gate/settlement missing')
        route=read(route_path)
        if route.get('schema')!='pmix-route-release-v1' or route.get('launch_ready') is not True or route.get('initial_release_sha256')!=sha(release) or route.get('paired_gate_sha256')!=sha(pair) or route.get('initial_settlement_sha256')!=sha(settled) or route.get('route_pair_plan_sha256')!=sha(route_plan) or route.get('source_archive_sha256')!=r['source_archive_sha256'] or route.get('future_gpu_seconds')!=27560:raise ReservationError('route release binding differs')
        selected=route
    pins=selected.get('notebook_sha256_by_role',{})
    input_release=selected if e.get('kind')=='main' else r
    if role not in ('Ctrain','Pmix','Pmix-route0','Pmix-route4') or pins.get(role)!=sha(nb) or set(req.get('kernelDataSources',[]))!=set(input_release.get('kernel_inputs',[])) or set(input_release.get('input_versions',{}))!=set(input_release.get('kernel_inputs',[])):raise ReservationError('notebook/Input binding mismatch')
    if set(r.get('dataset_versions',{}))!=set(req.get('datasetDataSources',[])):raise ReservationError('dataset version binding mismatch')
    canonical={k:v for k,v in req.items() if k not in ('slug','newTitle')}
    canonical_sha=hashlib.sha256(json.dumps(canonical,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    if selected.get('request_template_sha256_by_role',{}).get(role)!=canonical_sha:raise ReservationError('same-workload request binding mismatch')
    plan_path=HERE/('main_pair_plan.json' if e.get('kind')=='main' else 'route_pair_plan.json' if role in ('Pmix-route0','Pmix-route4') else 'initial_pair_plan.json')
    expected_plan=selected.get('main_pair_plan_sha256') if e.get('kind')=='main' else selected.get('route_pair_plan_sha256') if selected is not r else r.get('initial_pair_plan_sha256')
    if not plan_path.is_file() or sha(plan_path)!=expected_plan:raise ReservationError('frozen attempt plan missing')
    row=read(plan_path)['jobs'][role];rel=Path(row['prepared'])
    if rel.is_absolute() or '..' in rel.parts:raise ReservationError('unsafe prepared audit path')
    reference=(HERE/rel/'audit_spec.json').resolve()
    if not reference.is_relative_to(HERE.resolve()) or sha(reference)!=row['sha256']['audit_spec.json']:raise ReservationError('frozen audit specification changed')
    audit=read(reference);audit['kernel_ref']=OWNER+'/'+e['slug']
    if read(original/'audit_spec.json')!=audit:raise ReservationError('attempt audit specification differs')
    result=dict(r)
    if selected is not r:result['future_gpu_seconds']=selected['future_gpu_seconds']
    if e.get('kind')=='main':result.update(kernel_inputs=selected['kernel_inputs'],input_versions=selected['input_versions'])
    return result,a,b,e,req

def repost(original):
    original=Path(original).resolve()
    try:original.relative_to((HERE/'runs').resolve())
    except ValueError as exc:raise ReservationError('original outside Pmix runs') from exc
    with booking_lock(HERE):
        r,a,b,e,req=release_check(original)
        if e['kind']=='main':raise ReservationError('full main retry is not reserved; preserve and recover every submitted version')
        if shutil.disk_usage(ROOT).free<b.get('minimum_free_disk_bytes',12*1024**3):raise ReservationError('insufficient disk space')
        if not (original/'response_watch/snapshot_inventory.json').is_file():raise ReservationError('retry snapshot missing')
        verified_tls();credential=token();snap=original/('retry_preflight_'+str(time.time_ns()));snap.mkdir(exist_ok=False)
        rows,active=live_slots(credential,snap)
        quota=get(API+'/kernels/quota',credential);save(snap/'quota.json',quota)
        baseline=read(HERE/'quota_initial.json')
        history=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/completion.json'
        independent=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/final_independent_verification.json'
        if sha(history)!=r.get('historical_completion_sha256') or sha(independent)!=r.get('historical_verification_sha256'):
            raise ReservationError('historical study evidence changed')
        history_data=read(history)
        if history_data.get('gpu_total_seconds')!=39120.573 or history_data.get('final_independent_verification_sha256')!=sha(independent):
            raise ReservationError('historical GPU carry not verified')
        # 新週の研究台帳だけをcollect。旧週39,120.573秒は別途carryする。
        ledger=collect([HERE],baseline,OWNER)
        live_gpu=[]
        for item in active:
            meta=get(API+'/kernels/pull?'+query(item['ref'].split('/')[-1]),credential)['metadata']
            if type(meta.get('enableGpu')) is not bool:raise ReservationError('unknown live hardware')
            if meta['enableGpu']:live_gpu.append(item['ref'])
        result=assess_two_epoch(ledger,quota,expected_epoch=baseline['quotaRefreshTime'],carry_seconds='39120.573',lease_seconds=e['lease_seconds'],future_seconds=r['future_gpu_seconds'],approval=a,live_gpu_refs=live_gpu,cap_seconds=79200)
        save(snap/'reservation.json',result)
        if not result['permitted']:raise ReservationError('GPU total/parallel reservation refused')
        for ref,version in r['input_versions'].items():
            meta=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata']
            if meta['currentVersionNumber']!=version:raise ReservationError('Input version changed')
        datasets=listing('datasets',credential,snap)
        for ref,version in r['dataset_versions'].items():
            matches=[x for x in datasets if x.get('ref')==ref]
            if len(matches)!=1 or matches[0].get('currentVersionNumber')!=version or matches[0].get('isPrivate') is not True:raise ReservationError('dataset version/private status changed')
            ready=get(API+'/datasets/status/'+ref,credential)
            if (ready if isinstance(ready,str) else ready.get('status'))!='ready':raise ReservationError('dataset not ready')
        nums=[int(m.group(1)) for row in rows if (m:=re.fullmatch(re.escape(OWNER)+r'/defence-ai(\d+)',row['ref']))]
        nums += [int(m.group(1)) for p in (HERE/'runs').glob('*/job01/execution.json') if (m:=re.fullmatch(r'defence-ai(\d+)',read(p)['slug']))]
        if not nums:raise ReservationError('cannot allocate unambiguous slug')
        slug='defence-ai'+str(max(nums)+1);new=HERE/'runs'/('retry_'+slug);job=new/'job01';job.mkdir(parents=True,exist_ok=False)
        request=dict(req,slug=OWNER+'/'+slug,newTitle=slug)
        notebook=read(original/'notebook.ipynb');(new/'notebook.ipynb').write_bytes((original/'notebook.ipynb').read_bytes());(new/'spec.json').write_bytes((original/'spec.json').read_bytes())
        audit=read(original/'audit_spec.json');audit['kernel_ref']=OWNER+'/'+slug;save(new/'audit_spec.json',audit)
        execution=dict(e,slug=slug,created_utc=stamp(),retry_of=str(original.relative_to(HERE)))
        save(job/'execution.json',execution);save(job/'request.json',request)
        # 受付不明も予約として保持し、常に終端・全回収へ渡す。
        with (job/'post_once.lock').open('x') as f:
            f.write(stamp()+'\n');f.flush();os.fsync(f.fileno())
        save(job/'post.json',{'status':'acceptance_unknown','at':stamp()})
        call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'},method='POST')
        try:
            with open_api(call,timeout=120) as response:value=json.loads(response.read())
            save(job/'response.json',value)
            if value.get('error') or value.get('versionNumber')!=1:raise ValueError('unexpected POST response')
        except Exception as exc:
            save(job/'acceptance_unknown.json',{'status':'acceptance_unknown_watch_to_terminal','error_type':type(exc).__name__,'at':stamp()})
        return new
