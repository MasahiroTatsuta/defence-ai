"""既存actor非有限ガードを正しく記録する同条件Source。"""
import ast,sys,tempfile,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import build_bundle,verify_bundle

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('anchor differs: '+a[:90])
    return s.replace(a,b)

def main():
    if (HERE/'source_reference.json').exists():raise FileExistsError('source immutable')
    old=ROOT/'experiments/2026-10-29_o1-raw-live-v3'
    ref=read(old/'source_reference.json');verify_bundle(old/'bundles/o1_raw_learning_sources.zip',ref)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(old/'bundles/o1_raw_learning_sources.zip') as z:
            for n in ref['files']:
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        p=stage/'gpu_verify.py';s=p.read_text()
        s=one(s,'    fault_rejections={}', '    fault_rejections={}\n    fault_reasons={}\n    from kaggle_nb.o1_raw_native_gate import numeric_fault_reason')
        s=one(s,"            if 'nonfinite fixed-batch diagnostic' not in str(exc):raise\n            fault_rejections[fault]=True", "            fault_reasons[fault]=numeric_fault_reason(exc,fault)\n            fault_rejections[fault]=True")
        s=one(s,"schema='o1-raw-fixed-batch-v3'","schema='o1-raw-fixed-batch-v4', boundary_fault_reasons=fault_reasons")
        p.write_text(s)
        (stage/'project/kaggle_nb/o1_raw_native_gate.py').write_bytes((ROOT/'kaggle_nb/o1_raw_native_gate.py').read_bytes())
        save(stage/'seed_binding.json',read(HERE/'seed_binding.json'))
        policy=read(stage/'launch_policy.json');policy['seed_binding_sha256']=sha(stage/'seed_binding.json');save(stage/'launch_policy.json',policy)
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1_raw'):
                n=mode+'/'+arm+'/config.json';assert sha(stage/n)==ref['files'][n]['sha256']
        for n in ('repo/handyrl/train.py','reference_train.py','repo/handyrl/generation.py','repo/handyrl/ReplayBuffer.py','reward_factor.py'):
            assert sha(stage/n)==ref['files'][n]['sha256']
        files={str(p.relative_to(stage)):p for p in stage.rglob('*') if p.is_file()}
        for p in files.values():
            if p.suffix=='.py':ast.parse(p.read_bytes(),feature_version=(3,10))
        reference=build_bundle(files,HERE/'bundles/o1_raw_learning_sources.zip')
    save(HERE/'source_reference.json',reference)
    print('数値拒否理由対応Source準備完了',len(reference['files']))

if __name__=='__main__':main()
