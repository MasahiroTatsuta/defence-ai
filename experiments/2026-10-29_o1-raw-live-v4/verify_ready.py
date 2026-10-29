"""公開前のSource/4セル/予約和/新seed束縛を純粋検査。API呼出し・ML起動なし。"""
import ast,json,sys,tempfile,zipfile
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle
from build import notebook

def main():
    ref=read(HERE/'source_reference.json');verify_bundle(HERE/'bundles/o1_raw_learning_sources.zip',ref)
    b=read(HERE/'full_pipeline_budget.json');a=read(HERE/'approval.json');seed=read(HERE/'seed_binding.json')
    assert a['approved'] and a['cap_seconds']==46800 and b['all_gpu_attempts_cap_seconds']==46800
    assert sum(b['stage_parts_seconds'].values())==b['smoke_lease_seconds']==4500
    assert b['historical_spent_seconds']+4500+24400+1800==b['total_upper_seconds']<=46800
    assert b['total_retention_reserved_bytes']<=b['retention_cap_bytes']==10*1024**3
    assert seed['audit_sha256']==sha(HERE/'seed_audit.json.gz') and seed['retry_of']=='masahirotatsuta/defence-ai474'
    with zipfile.ZipFile(HERE/'bundles/o1_raw_learning_sources.zip') as z:
        policy=json.loads(z.read('launch_policy.json'));assert policy['native_allowed'] and policy['study_cap_seconds']==46800
        for mode in ('smoke','main'):
            configs=[]
            for arm in ('Ctrain','O1_raw'):
                c=json.loads(z.read(mode+'/'+arm+'/config.json'));assert c['pool']['seed']==seed['seed_values'][mode];c.pop('save_dir');configs.append(c)
            assert configs[0]==configs[1]
        s=z.read('run_native.py').decode();assert 'timeout=600 if mode == "smoke" else 11220' in s and 'timeout=120)' in s and 'timeout=600)' in s
        for n in ref['files']:
            if n.endswith('.py'):ast.parse(z.read(n),feature_version=(3,10))
    old=read(ROOT/'experiments/2026-10-29_o1-main/source_reference.json')
    for n in ('reference_train.py','repo/handyrl/train.py','repo/handyrl/ReplayBuffer.py','repo/handyrl/generation.py'):
        assert old['files'][n]==ref['files'][n]
    for kind in ('sources','smoke'):
        with tempfile.TemporaryDirectory() as tmp:
            p=__import__('pathlib').Path(tmp)
            spec=dict(mode='smoke',lease_seconds=4500,run_name='synthetic_not_native',gpu_reservation=dict(permitted=True,study_cap_seconds=46800,active_gpu_booking_keys=[]),initial_zip_sha256='a'*64,initial_weight_sha256='b'*64)
            notebook(kind,p,spec);nb=read(p/'notebook.ipynb');assert len(nb['cells'])==4
            for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
            if kind=='smoke':
                assert 'host_gpu_reservation.json' in nb['cells'][0]['source'];assert 'timeout=900' in nb['cells'][1]['source'];assert 'else 1500' not in nb['cells'][1]['source']
    assert not any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules)
    pins={str(p.relative_to(ROOT)):sha(p) for p in HERE.glob('*.py')}
    for name in ('kaggle_nb/gpu_reservation.py','kaggle_nb/shared_source.py','kaggle_nb/o1_raw_native_gate.py','kaggle_nb/o1_raw_boundary.py'):pins[name]=sha(ROOT/name)
    for name in ('approval.json','seed_binding.json','seed_audit.json.gz','full_pipeline_budget.json'):pins[str((HERE/name).relative_to(ROOT))]=sha(HERE/name)
    save(HERE/'checks.json',dict(status='passed',source_reference_sha256=sha(HERE/'source_reference.json'),sources=pins,native=False,public_source_ready=True,actual_new_execution_started=False))
    print('公開前検査合格: Source117 / 新seed監査 / 累計13h / 全保持10GiB / 保存4セル / 凍結train維持')
if __name__=='__main__':main()
