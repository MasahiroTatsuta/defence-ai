"""全API原票を再照合し、学習時計・教師・選択重みを独立監査して精算。"""
import ast,json,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from launch import ROOTS
from transport import API,get,token
from kaggle_nb.gpu_reservation import collect,assess,duration
from kaggle_nb.o1_raw_native_gate import validate_smoke_release
from src.terminal_teacher_raw import validated_utilities,CONTRACT_ID

def source_clock_helpers():
    with zipfile.ZipFile(HERE/'bundles/o1_raw_learning_sources.zip') as z:
        tree=ast.parse(z.read('helpers/control_contract.py'))
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
    assert {n.name for n in funcs}=={'records','select_checkpoint','verify_clock'}
    ns=dict(json=json,read=read)
    exec(compile(ast.Module(body=funcs,type_ignores=[]),'frozen_control_contract.py','exec'),ns)
    return ns

def audit_training(out,spec):
    native=read(out/'native_verification.json')
    assert native['status']=='passed' and native['mode']=='main' and set(native['arms'])=={'Ctrain','O1_raw'}
    assert read(out/'source_receipt.json')['reference']==read(HERE/'source_reference.json')
    assert read(out/'recovered_smoke_gate.json')==read(HERE/'smoke_gate.json')
    assert read(out/'smoke_input_binding.json')['status']=='same_source_and_full_raw_smoke_gate_verified'
    clock_helpers=source_clock_helpers();summary={};physical={};gpus=[]
    with zipfile.ZipFile(HERE/'bundles/o1_raw_learning_sources.zip') as z:
        for arm in ('Ctrain','O1_raw'):
            folder=out/'main'/arm;r=read(folder/'arm_report.json');ready=read(folder/'ready.json');end=read(folder/'process_end.json');cfg=read(folder/'config.json')
            expected=z.read('main/'+arm+'/config.json').decode().replace('{OUT}','/kaggle/working/'+spec['run_name']).replace('{RUNTIME}','/tmp/'+spec['run_name'])
            assert cfg==json.loads(expected)
            assert r['normal_shutdown'] and end['normal_shutdown'] and r['completed_matches']==r['issued_matches']>=16
            assert r['optimizer_updates']>=1000 and r['epoch']>=3 and r['elapsed_seconds']>=10800
            assert all(ready[k] is True for k in ('initial_equal','optimizer_fresh','replay_fresh'))
            assert all(w['initial_equal'] and not w['cuda'] and w['threads']==1 and w['tensors']==315 for w in ready['workers'])
            timing=clock_helpers['verify_clock'](folder,r,read(folder/'clock.json'))
            episodes=sorted((folder/'episodes').glob('*/episode.json'));assert len(episodes)==r['completed_matches'];physical[arm]={}
            for f in episodes:
                ep=read(f);record=read(f.parent/'terminal_score_probe.json');receipt=read(f.parent/'terminal_teacher.json');u=validated_utilities(record)
                assert receipt['schema']==CONTRACT_ID and receipt['arm']==arm and receipt['dense_actor_return_weight']==1
                assert receipt['teacher_outcome']==(u if arm=='O1_raw' else record['legacy_outcome']) and ep['outcome']==record['legacy_outcome']
                i=ep['generation']['index'];assert ep['generation']['seed']==cfg['pool']['seed']+i and i not in physical[arm]
                physical[arm][i]=(ep['generation']['scenario_sha256'],ep['initial_state_sha256'])
            assert set(physical[arm])==set(range(len(episodes)))
            checkpoints=[read(p) for p in (folder/'training/policies/checkpoints').glob('Learner-*.json')]
            selected=clock_helpers['select_checkpoint'](checkpoints,10800,'main')
            deployed=Path(selected['path']);rel=deployed.relative_to(Path('/kaggle/working')/spec['run_name'])
            assert '..' not in rel.parts and str(rel)==native['arms'][arm]['checkpoint']
            weight=out/rel;assert sha(weight)==selected['sha256']==native['arms'][arm]['checkpoint_sha256']
            assert native['arms'][arm]['strict_cpu_load'] is True and native['arms'][arm]['completed_matches']==r['completed_matches']
            assert native['arms'][arm]['optimizer_updates']==r['optimizer_updates']
            summary[arm]=dict(completed_matches=r['completed_matches'],optimizer_updates=r['optimizer_updates'],epoch=r['epoch'],elapsed_seconds=r['elapsed_seconds'],normal_shutdown=True,selected_checkpoint=str(rel),checkpoint_sha256=sha(weight),selected_optimizer_updates=selected['optimizer_updates'],selected_epoch=selected['epoch'],clock=timing,strict_cpu_load=True)
            gpus.append(r['gpu_uuid'])
    assert len(set(gpus))==1 and gpus[0] and gpus[0]!='None'
    common=set(physical['Ctrain'])&set(physical['O1_raw']);assert len(common)>=16
    assert all(physical['Ctrain'][i]==physical['O1_raw'][i] for i in common)
    return dict(arms=summary,common_scenario_initial_states_checked=len(common),gpu_uuid=gpus[0])

def finish():
    state=read(HERE/'controller_state.json');assert state['active_session'] is False and state['active_attempts']==0
    validate_smoke_release(read(HERE/'smoke_gate.json'),read(HERE/'source_reference.json')['archive']['sha256'])
    rows=[];candidates=[]
    for p in sorted((HERE/'runs').glob('*/job01/execution.json')):
        job=p.parent
        if not (job/'post_once.lock').exists():continue
        e=read(p);spec=read(p.parents[1]/'spec.json');arc=job/'recovered';inv=read(arc/'inventory.json')
        assert {str(f.relative_to(arc)) for f in arc.rglob('*') if f.is_file() and f!=arc/'inventory.json'}==set(inv)
        for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
        m=read(arc/'metadata.json');status=read(arc/'status.json')['status'];assert status in ('complete','error','cancelAcknowledged')
        assert m['ref']==OWNER+'/'+e['slug'] and m['currentVersionNumber']==1 and m['isPrivate'] and m['enableGpu'] and m['enableInternet'] and not m['enableTpu']
        assert m['dockerImage']==spec['gpu_image'] and m['datasetDataSources']==[spec['dataset_input']] and set(m['kernelDataSources'])==set(e['kernel_inputs'])
        import hashlib
        assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in read(arc/'notebook.ipynb')['cells']]==e['cell_sha256']
        rows.append(dict(attempt=p.parents[1].name,kernel_ref=m['ref'],remote_status=status,inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values())))
        if status!='complete' or not (job/'recovery_report.json').exists():continue
        assert read(job/'recovery_report.json')['status']=='passed_native'
        native,=list((arc/'files').rglob('native_verification.json'));out=native.parent
        assert read(out/'completion.json')['inventory_sha256']==sha(out/'evidence_inventory.json')
        for n,pin in read(out/'evidence_inventory.json').items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
        candidates.append(dict(audit_training(out,spec),kernel_ref=m['ref'],version=1,source_archive_sha256=read(HERE/'source_reference.json')['archive']['sha256'],native_verification_sha256=sha(native),api_inventory_sha256=sha(arc/'inventory.json')))
    assert rows
    verified_tls();quota=get(API+'/kernels/quota',token());save(HERE/'quota_final.json',quota);baseline=read(HERE/'quota_initial.json');assert quota['quotaRefreshTime']==baseline['quotaRefreshTime']
    used=duration(quota['gpuQuota']['timeUsed'])-duration(baseline['gpuQuota']['timeUsed']);assert duration(quota['gpuQuota']['timeReserved'])==0 and used<=46800
    save(HERE/'independent_verification.json',dict(status='all_submitted_versions_all_originals_independently_verified',attempts=rows,reported_gpu_usage_seconds=float(used),quota_final_sha256=sha(HERE/'quota_final.json'),raw_files=sum(r['raw_files'] for r in rows),raw_bytes=sum(r['raw_bytes'] for r in rows),native_raw_main_passed=bool(candidates),completed_utc=stamp()))
    ledger=collect(ROOTS,baseline,OWNER);budget=assess(ledger,baseline,quota,new_lease_seconds=1800,future_seconds=0,study_cap_seconds=46800,cap_approval=read(HERE/'approval.json'))
    assert budget['local_unsettled_full_lease_seconds']==0 and not budget['active_gpu_booking_keys']
    save(HERE/'settled_budget.json',dict(ledger=ledger,inspection_only_reservation=budget))
    if candidates:save(HERE/'main_gate.json',dict(status='all_o1_raw_main_api_outputs_verified',teacher_contract=CONTRACT_ID,**candidates[0]))
    result=dict(status='raw_main_all_originals_verified' if candidates else 'all_originals_recovered_raw_main_failed',at=stamp(),attempts=rows,reported_gpu_usage_seconds=float(used),accepted_main_pairs=int(bool(candidates)),performance_samples_added=0,all_gpu_reservations_released=True,study_remaining_seconds=float(46800-used),next_stage='CPU資源30戦とraw教師/全stream監査の接続' if candidates else '失敗理由の確認と残予算内の修正可否判定')
    save(HERE/'completion.json',result);print(json.dumps(result,ensure_ascii=False));return result

if __name__=='__main__':finish()
