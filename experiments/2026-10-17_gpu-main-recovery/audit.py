"""原本不変を確認し、補正した回収器で全出力を照合。モデルはロードしない。"""
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
RUNTIME=ROOT/'experiments/2026-10-17_gpu-pool-main'
sys.path.insert(0,str(RUNTIME))
from io_utils import read,save,sha

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj

def audit():
    from launch import pins
    spec=pins()
    repair=read(HERE/'repair_evidence.json')
    if sha(RUNTIME/'job01/recovered/archive_inventory.json')!=repair['archive_inventory_sha256']:raise ValueError('original archive inventory changed')
    for name,key in [('recover.py','original_recover_sha256'),('audit_output.py','original_audit_sha256')]:
        if sha(RUNTIME/name)!=repair[key]:raise ValueError('frozen validator was overwritten')
    for name,key in [('recover.py','repaired_recover_sha256'),('audit_output.py','repaired_audit_sha256')]:
        if sha(HERE/name)!=repair[key]:raise ValueError('repaired validator changed')
    sys.path.insert(0,str(HERE))
    fixed=module('fixed_gpu_recover',HERE/'recover.py');fixed.HERE=RUNTIME
    controls=module('fixed_gpu_controls',HERE/'audit_output.py')
    with patch.dict(sys.modules,audit_output=controls):
        result=fixed.verify_api(RUNTIME/'job01/recovered',spec,ROOT/spec['notebook'])
    from evidence_contract import verify_storage_policy,verify_duration
    root=Path(result['run_root'])
    policy=verify_storage_policy(root,spec,ROOT/spec['notebook'])
    clocks={m+a:verify_duration(read(root/m/a/'clock.json'),10800 if m=='main' else 1800) for m in ('smoke','main') for a in ('A','B')}
    # Native検査器の選択関数を使わず、全checkpoint台帳から期限内最大更新を別計算する。
    selected={}
    for arm in ('A','B'):
        entries=[read(p) for p in (root/'main'/arm/'training/policies/checkpoints').glob('*.json')]
        candidates=[r for r in entries if 0<=r['elapsed_seconds']<=10800]
        chosen=sorted(candidates,key=lambda r:(r['optimizer_updates'],r['epoch']))[-1]
        cert=read(root/'main'/arm/'candidate_certificate.json')
        if (chosen['sha256'],chosen['epoch'],chosen['optimizer_updates'])!=(cert['sha256'],cert['epoch'],cert['optimizer_updates']):raise ValueError('independent last-checkpoint selection differs')
        selected[arm]=cert
    answer=dict(status='passed',recovery=result,storage_policy=policy,clocks=clocks,selected=selected,
        native_files_unchanged=True,training_reruns=0,local_model_loads=0,performance_samples_added=0,
        repair_sources_sha256={n:sha(HERE/n) for n in ('recover.py','audit_output.py','evidence_contract.py','audit.py','verify_local.py')})
    save(HERE/'audit.json',answer);save(HERE/'recovery_report.json',result)
    print(dict(status='passed',raw_files=result['raw_files'],verified_matches=result['verified_matches'],updates=result['optimizer_updates'],output_bytes=result['output_bytes']))
    return answer

if __name__=='__main__':audit()
