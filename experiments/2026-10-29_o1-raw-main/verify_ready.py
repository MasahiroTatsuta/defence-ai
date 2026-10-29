"""475/476原票と保存4セル、全工程予算、既監査seedの本学習束縛を検査。"""
import ast,json,sys,tempfile,zipfile
from decimal import Decimal
from pathlib import Path
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle
from kaggle_nb.o1_raw_native_gate import validate_smoke_release
from build import notebook

def verify_prior():
    prior=ROOT/'experiments/2026-10-29_o1-raw-live-v4'
    assert read(prior/'completion.json')['status']=='raw_smoke_all_originals_verified'
    ref=read(HERE/'source_reference.json');assert ref==read(prior/'source_reference.json')
    verify_bundle(HERE/'bundles/o1_raw_learning_sources.zip',ref)
    gate=read(HERE/'smoke_gate.json');validate_smoke_release(gate,ref['archive']['sha256'])
    assert gate==read(prior/'smoke_gate.json') and gate['kernel_ref']=='masahirotatsuta/defence-ai476' and gate['version']==1
    pins={}
    for attempt in ('001_sources','002_smoke'):
        arc=prior/'runs'/attempt/'job01/recovered';inv=read(arc/'inventory.json')
        assert {str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}==set(inv)
        for n,v in inv.items():assert sha(arc/n)==v['sha256'] and (arc/n).stat().st_size==v['bytes']
        pins[str((arc/'inventory.json').relative_to(ROOT))]=sha(arc/'inventory.json')
    native,=list((prior/'runs/002_smoke/job01/recovered/files').rglob('native_verification.json'))
    assert sha(native)==gate['native_verification_sha256']
    assert sha(native.parents[2]/'inventory.json')==gate['api_inventory_sha256']
    for arm in ('Ctrain','O1_raw'):
        assert read(native.parent/'smoke'/arm/'fixed_batch_check.json')==gate['fixed_batch_reports'][arm]
    return pins

def main():
    pins=verify_prior();ref=read(HERE/'source_reference.json');b=read(HERE/'full_pipeline_budget.json');seed=read(HERE/'seed_binding.json')
    assert sum(b['stage_parts_seconds'].values())==b['main_lease_seconds']==24400
    assert Decimal(str(b['historical_spent_seconds']))+24400+1800==Decimal(str(b['total_upper_seconds']))<=46800
    assert b['total_retention_reserved_bytes']<=b['retention_cap_bytes']==10*1024**3
    assert seed['audit_sha256']==sha(HERE/'seed_audit.json.gz')
    with zipfile.ZipFile(HERE/'bundles/o1_raw_learning_sources.zip') as z:
        assert json.loads(z.read('seed_binding.json'))==seed
        configs=[]
        for arm in ('Ctrain','O1_raw'):
            c=json.loads(z.read('main/'+arm+'/config.json'));assert c['pool']['seed']==seed['seed_values']['main']==26972000
            assert c['pool']['max_issued']==2048 and c['pool']['seconds']==10800
            a=c['train_args']['Learner'];assert a['batch_size']==4 and a['burn_in_steps']==16 and a['forward_steps']==64 and a['record_hidden_in'] is False and a['actor_return_weight']==1
            c.pop('save_dir');configs.append(c)
        assert configs[0]==configs[1]
        run=z.read('run_native.py').decode();assert 'validate_smoke_release' in run and '(2-ordinal)*11220+600' in run and 'report["elapsed_seconds"] < 10800' in run
    prior=ROOT/'experiments/2026-10-29_o1-raw-live-v4'
    receipt,=list((prior/'runs/002_smoke/job01/recovered/files').rglob('source_receipt.json'))
    spec=dict(mode='main',lease_seconds=24400,run_name='synthetic_no_native',gpu_reservation=dict(permitted=True,study_cap_seconds=46800,active_gpu_booking_keys=[]),initial_zip_sha256='a'*64,initial_weight_sha256='b'*64,smoke_gate=read(HERE/'smoke_gate.json'),smoke_source_receipt_sha256=sha(receipt))
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);notebook('main',p,spec);nb=read(p/'notebook.ipynb');assert len(nb['cells'])==4
        for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
        assert 'same_source_and_full_raw_smoke_gate_verified' in nb['cells'][0]['source'] and 'timeout=900' in nb['cells'][1]['source']
        assert 'time.monotonic()-START>1300' in nb['cells'][2]['source'] and "CUDA_VISIBLE_DEVICES=''" in nb['cells'][3]['source']
    assert not any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules)
    pins.update({str(p.relative_to(ROOT)):sha(p) for p in HERE.glob('*.py')})
    for name in ('kaggle_nb/gpu_reservation.py','kaggle_nb/shared_source.py','kaggle_nb/o1_raw_native_gate.py','kaggle_nb/o1_raw_boundary.py','experiments/2026-10-29_o1-main/build.py'):
        pins[name]=sha(ROOT/name)
    for name in ('approval.json','seed_binding.json','seed_audit.json.gz','full_pipeline_budget.json','smoke_gate.json','source_gate.json','main_execution_authorization.json','seed_use.json'):
        pins[str((HERE/name).relative_to(ROOT))]=sha(HERE/name)
    save(HERE/'checks.json',dict(status='passed',source_reference_sha256=sha(HERE/'source_reference.json'),sources=pins,native=False,source_475_unchanged=True,smoke_476_all_originals_verified=True,main_started=False))
    print('本学習公開前検査合格: Source475/疎通476/保存4セル/各3h/累計13h/10GiB/既監査main seed')

if __name__=='__main__':main()
