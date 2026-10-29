"""学習条件を変えず、UPGOの不変を正しく検査するSource v2を作る。"""
import ast,json,sys,tempfile,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import build_bundle,verify_bundle

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('anchor differs: '+a[:80])
    return s.replace(a,b)
def main():
    if (HERE/'source_reference.json').exists():raise FileExistsError('source immutable')
    old=ROOT/'experiments/2026-10-29_o1-raw-live';ref=read(old/'source_reference.json');verify_bundle(old/'bundles/o1_raw_learning_sources.zip',ref)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(old/'bundles/o1_raw_learning_sources.zip') as z:
            for n in ref['files']:
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        p=stage/'gpu_verify.py';s=p.read_text()
        s=one(s,'    provenances = {}','    provenances = {}\n    actor_changes = {}')
        s=one(s,'        candidate = run(candidate_path, 1, o1_batch)',"        candidate_reference = run(reference_path, 1, o1_batch)\n        candidate = run(candidate_path, 1, o1_batch)\n        equal(candidate_reference,candidate,'raw candidate vs frozen original loss math')\n        del candidate_reference")
        s=one(s,"        if torch.equal(control['parts']['value_advantage'][valid], candidate['parts']['value_advantage'][valid]):\n            raise ValueError(mode + ' batch did not change value advantage on valid actor rows')", """        actor_changes[label] = not torch.equal(control['parts']['value_advantage'][valid], candidate['parts']['value_advantage'][valid])
        critic_index=next(i for i,(role,_) in enumerate(trace_plan['roles']) if role=='critic_value')
        if torch.equal(control['targets'][critic_index][0][valid],candidate['targets'][critic_index][0][valid]):
            raise ValueError('raw critic target did not change on valid rows: '+label)
        if boundary_case=='winner_multihit_positive' and not actor_changes[label]:
            raise ValueError('positive boundary failed to affect actor advantage')""")
        s=one(s,"            for name in ('critic_value_gradient','policy_value_gradient'):","            for name in (('critic_value_gradient','policy_value_gradient') if boundary_case=='winner_multihit_positive' else ('critic_value_gradient',)):")
        s=s.replace("schema='o1-raw-fixed-batch-v1'","schema='o1-raw-fixed-batch-v2'")
        s=s.replace('boundary_value_gradients_nonzero=True','boundary_critic_value_gradients_nonzero=True, raw_candidate_matches_original_loss_math=True, positive_boundary_actor_advantage_changed=True, terminal_value_target_changed=True, padding_value_target_changed=True, actor_value_changed_by_case=actor_changes')
        s=s.replace('terminal_value_advantage_changed=True','terminal_value_advantage_changed=actor_changes[\'terminal\']').replace('padding_value_advantage_changed=True','padding_value_advantage_changed=actor_changes[\'padding\']');p.write_text(s)
        (stage/'project/kaggle_nb/o1_raw_native_gate.py').write_bytes((ROOT/'kaggle_nb/o1_raw_native_gate.py').read_bytes())
        save(stage/'seed_binding.json',read(HERE/'seed_binding.json'));policy=read(stage/'launch_policy.json');policy['seed_binding_sha256']=sha(stage/'seed_binding.json');save(stage/'launch_policy.json',policy)
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1_raw'):
                name=mode+'/'+arm+'/config.json';assert sha(stage/name)==ref['files'][name]['sha256']
        for name in ('repo/handyrl/train.py','reference_train.py','repo/handyrl/generation.py','repo/handyrl/ReplayBuffer.py'):assert sha(stage/name)==ref['files'][name]['sha256']
        files={str(p.relative_to(stage)):p for p in stage.rglob('*') if p.is_file()}
        for p in files.values():
            if p.suffix=='.py':ast.parse(p.read_bytes(),feature_version=(3,10))
        reference=build_bundle(files,HERE/'bundles/o1_raw_learning_sources.zip')
    save(HERE/'source_reference.json',reference)
    print('同条件Source v2準備完了',len(reference['files']))
if __name__=='__main__':main()
