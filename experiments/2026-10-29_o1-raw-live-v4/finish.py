"""全投入版の保存4セル/全原票を独立照合し、13hの同じ起点で精算する。"""
import hashlib,json,subprocess,sys
from common import HERE,ROOT,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from launch import ROOTS
from transport import API,get,token
from kaggle_nb.gpu_reservation import collect,assess,duration
from kaggle_nb.o1_raw_native_gate import validate_report,validate_smoke_release
from src.terminal_teacher_raw import validated_utilities,CONTRACT_ID

def finish():
    state=read(HERE/'controller_state.json');assert state['active_session'] is False and state['active_attempts']==0
    rows=[];candidates=[]
    for p in sorted((HERE/'runs').glob('*/job01/execution.json')):
        job=p.parent
        if not (job/'post_once.lock').exists():continue
        e=read(p);spec=read(p.parents[1]/'spec.json');arc=job/'recovered';inv=read(arc/'inventory.json')
        assert {str(f.relative_to(arc)) for f in arc.rglob('*') if f.is_file() and f!=arc/'inventory.json'}==set(inv)
        for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
        m=read(arc/'metadata.json');status=read(arc/'status.json')['status'];assert status in ('complete','error','cancelAcknowledged')
        assert m['ref']=='masahirotatsuta/'+e['slug'] and m['currentVersionNumber']==1 and m['isPrivate'] and m['enableGpu'] is (e['kind']=='smoke')
        assert set(m['kernelDataSources'])==set(e['kernel_inputs']) and m['dockerImage']==spec['gpu_image' if e['kind']=='smoke' else 'cpu_image']
        assert m['enableInternet'] is (e['kind']=='smoke') and not m['enableTpu'] and m['datasetDataSources']==([spec['dataset_input']] if e['kind']=='smoke' else [])
        assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in read(arc/'notebook.ipynb')['cells']]==e['cell_sha256']
        rows.append(dict(attempt=p.parents[1].name,kernel_ref=m['ref'],remote_status=status,inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values())))
        if e['kind']!='smoke' or status!='complete' or not (job/'recovery_report.json').exists():continue
        report=read(job/'recovery_report.json');assert report['status']=='passed_native'
        native,=list((arc/'files').rglob('native_verification.json'));out=native.parent;v=read(native);assert v['status']=='passed' and v['mode']=='smoke'
        fbc={};training={};physical={};gpu=[]
        for arm in ('Ctrain','O1_raw'):
            folder=out/'smoke'/arm;fbc[arm]=validate_report(read(folder/'fixed_batch_check.json'));r=read(folder/'arm_report.json');ready=read(folder/'ready.json');end=read(folder/'process_end.json')
            assert r['normal_shutdown'] and end['normal_shutdown'] and r['completed_matches']==r['issued_matches']==4 and r['optimizer_updates']>=32 and v['arms'][arm]['strict_cpu_load'] is True
            assert all(ready[k] is True for k in ('initial_equal','optimizer_fresh','replay_fresh'))
            assert all(w['initial_equal'] and not w['cuda'] and w['threads']==1 and w['tensors']==315 for w in ready['workers'])
            training[arm]=dict(completed_matches=4,optimizer_updates=r['optimizer_updates'],normal_shutdown=True)
            episodes=sorted((folder/'episodes').glob('*/episode.json'));assert len(episodes)==4;physical[arm]=[]
            for f in episodes:
                ep=read(f);probe=read(f.parent/'terminal_score_probe.json');receipt=read(f.parent/'terminal_teacher.json');u=validated_utilities(probe)
                assert receipt['schema']==CONTRACT_ID and receipt['arm']==arm and receipt['teacher_outcome']==(u if arm=='O1_raw' else probe['legacy_outcome'])
                assert ep['generation']['seed']==read(folder/'config.json')['pool']['seed']+ep['generation']['index']
                physical[arm].append((ep['generation']['scenario_sha256'],ep['initial_state_sha256']))
            checkpoint=out/v['arms'][arm]['checkpoint'];assert sha(checkpoint)==v['arms'][arm]['checkpoint_sha256'];gpu.append(r['gpu_uuid'])
        assert len(set(gpu))==1 and physical['Ctrain']==physical['O1_raw']
        gate=dict(status='all_o1_raw_smoke_api_outputs_verified',teacher_contract=CONTRACT_ID,source_archive_sha256=read(HERE/'source_reference.json')['archive']['sha256'],api_inventory_sha256=sha(arc/'inventory.json'),native_verification_sha256=sha(native),fixed_batch_reports=fbc,training=training,kernel_ref=m['ref'],version=1)
        validate_smoke_release(gate,gate['source_archive_sha256']);candidates.append(gate)
    assert rows
    verified_tls();quota=get(API+'/kernels/quota',token());save(HERE/'quota_final.json',quota);baseline=read(HERE/'quota_initial.json');assert quota['quotaRefreshTime']==baseline['quotaRefreshTime']
    used=duration(quota['gpuQuota']['timeUsed'])-duration(baseline['gpuQuota']['timeUsed']);assert duration(quota['gpuQuota']['timeReserved'])==0 and used<=46800
    save(HERE/'independent_verification.json',dict(status='all_submitted_versions_all_originals_independently_verified',attempts=rows,reported_gpu_usage_seconds=float(used),quota_final_sha256=sha(HERE/'quota_final.json'),raw_files=sum(r['raw_files'] for r in rows),raw_bytes=sum(r['raw_bytes'] for r in rows),native_raw_smoke_passed=bool(candidates),completed_utc=stamp()))
    ledger=collect(ROOTS,baseline,'masahirotatsuta');budget=assess(ledger,baseline,quota,new_lease_seconds=24400,future_seconds=1800,study_cap_seconds=46800,cap_approval=read(HERE/'approval.json'))
    assert budget['local_unsettled_full_lease_seconds']==0 and not budget['active_gpu_booking_keys']
    save(HERE/'settled_budget.json',dict(ledger=ledger,next_main_and_inspection_reservation=budget))
    if candidates:save(HERE/'smoke_gate.json',candidates[0])
    result=dict(status='raw_smoke_all_originals_verified' if candidates else 'all_originals_recovered_raw_smoke_failed',at=stamp(),attempts=rows,reported_gpu_usage_seconds=float(used),accepted_smoke_matches=8 if candidates else 0,performance_samples_added=0,main_started=False,next_main_budget_fits=budget['permitted'],all_gpu_reservations_released=True,approval_sha256=sha(HERE/'approval.json'))
    save(HERE/'completion.json',result);print(json.dumps(result,ensure_ascii=False));return result
if __name__=='__main__':finish()
