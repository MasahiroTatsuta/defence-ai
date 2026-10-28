"""全GPU終端原本と同じ予算起点を独立照合。学習条件/保存選択は変更しない。"""
import hashlib,json,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp,verified_tls
sys.path.insert(0,str(ROOT))
from transport import API,get,token
from kaggle_nb.gpu_reservation import collect,assess

NAMES=('2026-10-28_o1-through-zip','2026-10-28_o1-gpu-first','2026-10-28_o1-gpu-retry','2026-10-28_o1-gpu-numeric-retry','2026-10-28_o1-gpu-target-retry','2026-10-28_o1-gpu-recheck','2026-10-28_o1-gpu-recheck-dataset','2026-10-29_o1-main')
def lines(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def close():
    main=ROOT/'experiments/2026-10-29_o1-main';state=read(main/'controller_state.json')
    assert state['status']=='main_all_api_outputs_verified_cpu_evaluation_pending' and state['active_session'] is False and state['active_attempts']==0
    roots=[ROOT/'experiments'/n for n in NAMES];raw=[];selected=[]
    for root in roots:
        for path in sorted((root/'runs').glob('*/job01/execution.json')):
            job=path.parent
            if not (job/'post_once.lock').exists():continue
            arc=job/'recovered';inv=read(arc/'inventory.json')
            assert {str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}==set(inv)
            for n,pin in inv.items():assert (arc/n).stat().st_size==pin['bytes'] and sha(arc/n)==pin['sha256']
            assert read(arc/'status.json')['status'] in ('complete','error','cancelAcknowledged')
            raw.append(dict(attempt=str(path.parents[1].relative_to(ROOT)),raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values()),inventory_sha256=sha(arc/'inventory.json')))
            if root!=main or not (job/'recovery_report.json').exists():continue
            r=read(job/'recovery_report.json')
            if r['status']!='passed_native':continue
            meta=read(arc/'metadata.json');e=read(path);spec=read(path.parents[1]/'spec.json')
            assert meta['ref']==r['kernel_ref'] and meta['currentVersionNumber']==1 and meta['enableGpu'] and meta['isPrivate'] and meta['enableInternet'] and not meta['enableTpu'] and meta['machineShape']=='NvidiaTeslaT4'
            assert meta['dockerImage']==spec['gpu_image'] and set(meta['kernelDataSources'])==set(e['kernel_inputs']) and meta['datasetDataSources']==[spec['dataset_input']]
            assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in read(arc/'notebook.ipynb')['cells']]==e['cell_sha256']
            native,=list((arc/'files').rglob('native_verification.json'));nr=read(native);assert nr['status']=='passed' and nr['mode']=='main'
            for a in ('Ctrain','O1'):
                arm=native.parent/'main'/a;v=nr['arms'][a];report=read(arm/'arm_report.json');clock=read(arm/'clock.json');ready=read(arm/'ready.json')
                assert v['strict_cpu_load'] and v['completed_matches']>=16 and v['optimizer_updates']>=1000 and read(arm/'process_end.json')['normal_shutdown']
                assert clock['deadline']-clock['t0']==10800 and report['elapsed_seconds']>=10800 and report['elapsed_seconds']<=11100
                assert all(ready[k] is True for k in ('initial_equal','optimizer_fresh','replay_fresh'))
                steps,requests=lines(arm/'optimizer_steps.jsonl'),lines(arm/'rollout_requests.jsonl')
                assert [s['step'] for s in steps]==list(range(1,report['optimizer_updates']+1)) and [s['index'] for s in requests]==list(range(report['issued_matches']))
                assert report['completed_matches']==report['issued_matches']==v['completed_matches']
                assert all(clock['t0']<=s['started']<clock['deadline'] for s in steps+requests)
                records=[read(p) for p in (arm/'training/policies/checkpoints').glob('Learner-*.json')];eligible=[x for x in records if x['eligible'] and 0<=x['elapsed_seconds']<=10800];chosen=max(eligible,key=lambda x:(x['optimizer_updates'],x['epoch']))
                assert chosen['epoch']>=3 and chosen['optimizer_updates']>=1000 and chosen['sha256']==v['checkpoint_sha256']==sha(native.parent/v['checkpoint'])
                assert Path(chosen['path']).name==Path(v['checkpoint']).name
            selected.append(dict(status='all_main_originals_verified',kernel_ref=r['kernel_ref'],native_root=str(native.parent.resolve()),native_verification_sha256=sha(native),archive_inventory_sha256=sha(arc/'inventory.json'),arms=nr['arms'],recovery_report_sha256=sha(job/'recovery_report.json')))
    assert selected;proof=selected[0];save(HERE/'main_proof.json',proof)
    verified_tls();quota=get(API+'/kernels/quota',token());save(HERE/'quota_after_main.json',quota)
    baseline=read(main/'quota_initial.json');ledger=collect(roots,baseline,'masahirotatsuta');a=assess(ledger,baseline,quota,new_lease_seconds=1,future_seconds=0)
    assert a['local_unsettled_full_lease_seconds']==0 and baseline['quotaRefreshTime']==quota['quotaRefreshTime']
    save(HERE/'all_gpu_settlement.json',dict(status='all_gpu_originals_settled',raw=raw,quota_final_sha256=sha(HERE/'quota_after_main.json'),assessment=a,ledger=ledger))
    full=read(main/'full_pipeline_budget.json');full.update(status='all_gpu_recovered_full_future_reserved',launch_ready=False,all_gpu_settlement_sha256=sha(HERE/'all_gpu_settlement.json'),main_proof_sha256=sha(HERE/'main_proof.json'),gpu_components_still_reserved_at_full_original_caps=True)
    assert sum(full['components'].values())==full['total_reserved_bytes']<=10*1024**3
    save(HERE/'full_future_budget.json',full)
    return proof

if __name__=='__main__':print(close())
