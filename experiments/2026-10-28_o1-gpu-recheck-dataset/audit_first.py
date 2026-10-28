"""初回GPU疎通の全POST原票を独立照合し、同じquota起点で精算する。"""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT))
from common import read,save,sha,stamp,verified_tls
from transport import API,get,token
from terminal_batch import validate_fixed_batch_report
from kaggle_nb.gpu_reservation import collect,assess


def main():
    rows=[];total=0;native_ok=False
    for path in sorted((HERE/'runs').glob('*/job01/execution.json')):
        job=path.parent
        if not (job/'post_once.lock').exists():continue
        execution=read(path);arc=job/'recovered';inv=read(arc/'inventory.json')
        for name,pin in inv.items():
            p=arc/name;assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'],name
        status=read(arc/'status.json')['status'];meta=read(arc/'metadata.json')
        assert status in ('complete','error','cancelAcknowledged')
        assert meta['ref']=='masahirotatsuta/'+execution['slug'] and meta['currentVersionNumber']==1
        gpu=execution['kind']=='smoke';assert meta['enableGpu'] is gpu
        spec=read(path.parents[1]/'spec.json')
        assert meta['isPrivate'] and not meta['enableTpu'] and meta['enableInternet'] is gpu
        assert meta['dockerImage']==spec['gpu_image' if gpu else 'cpu_image']
        assert set(meta['datasetDataSources'])==set([spec['dataset_input'],spec['training_dataset_input']] if gpu else [spec['training_dataset_input']])
        assert set(meta['kernelDataSources'])==set(execution['kernel_inputs'])
        nb=read(arc/'notebook.ipynb')
        assert [hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in nb['cells']]==execution['cell_sha256']
        size=sum(p['bytes'] for p in inv.values());assert size<=execution['all_raw_cap_bytes'];total+=size
        if gpu and (job/'recovery_report.json').exists():
            gate=read(job/'recovery_report.json');assert gate['status']=='passed_native'
            native,=list((arc/'files').rglob('native_verification.json'))
            for arm in ('Ctrain','O1'):validate_fixed_batch_report(read(native.parent/'smoke'/arm/'fixed_batch_check.json'))
            native_ok=True
        rows.append(dict(attempt=path.parents[1].name,kernel_ref=meta['ref'],remote_status=status,
            inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=size))
    assert rows and not read(HERE/'controller_state.json')['active_session']
    verified_tls();quota=get(API+'/kernels/quota',token());save(HERE/'quota_final.json',quota)
    baseline=read(HERE/'quota_initial.json');assert baseline['quotaRefreshTime']==quota['quotaRefreshTime']
    sec=lambda v:float(v.get('seconds',0))+float(v.get('nanos',0))/1e9
    used=sec(quota['gpuQuota']['timeUsed'])-sec(baseline['gpuQuota']['timeUsed'])
    assert 3467.341<=used<=28800
    report=dict(status='all_submitted_versions_all_originals_independently_verified',completed_utc=stamp(),
        attempts=rows,raw_files=sum(x['raw_files'] for x in rows),raw_bytes=total,reported_gpu_usage_seconds=used,
        quota_final_sha256=sha(HERE/'quota_final.json'),native_smoke_passed=native_ok,main_started=False)
    save(HERE/'independent_verification.json',report)
    ledger=collect([ROOT/'experiments/2026-10-28_o1-through-zip',ROOT/'experiments/2026-10-28_o1-gpu-first',ROOT/'experiments/2026-10-28_o1-gpu-retry',ROOT/'experiments/2026-10-28_o1-gpu-numeric-retry',ROOT/'experiments/2026-10-28_o1-gpu-target-retry',ROOT/'experiments/2026-10-28_o1-gpu-recheck',HERE],baseline,'masahirotatsuta')
    budget=assess(ledger,baseline,quota,new_lease_seconds=1,future_seconds=24400)
    assert budget['local_unsettled_full_lease_seconds']==0
    save(HERE/'settled_budget.json',dict(ledger=ledger,assessment_for_future_main_with_one_second_margin=budget))
    print(json.dumps(dict(native_smoke_passed=native_ok,reported_gpu_usage_seconds=used,raw_files=report['raw_files'],raw_bytes=total),ensure_ascii=False))

if __name__=='__main__':main()
