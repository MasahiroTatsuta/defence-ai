"""472のfloat32同値caseを正しく検査。同条件・同seedのSource v3。"""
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
    old=ROOT/'experiments/2026-10-29_o1-raw-live-v2'
    ref=read(old/'source_reference.json');verify_bundle(old/'bundles/o1_raw_learning_sources.zip',ref)
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(old/'bundles/o1_raw_learning_sources.zip') as z:
            for n in ref['files']:
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        p=stage/'gpu_verify.py';s=p.read_text()
        s=one(s,'        control_batch, o1_batch, provenance = build_terminal_batch(batch_path, captured_args, mode, boundary_case)',
            "        restore_rng(bundle['rng'])\n        control_batch, o1_batch, provenance = build_terminal_batch(batch_path, captured_args, mode, boundary_case)")
        s=one(s,'    actor_changes = {}','    actor_changes = {}\n    teacher_changes = {}\n    critic_changes = {}\n    controls = {}\n    progress = {}')
        s=one(s,"        reference = run(reference_path, 1, control_batch)\n        control = run(candidate_path, 1, control_batch)\n        equal(reference, control, mode + ' original vs Ctrain alpha1')", """        # 同じ元batchの原版対照を各modeで一度だけ計算し、再利用前に全tensorを照合。
        if mode not in controls:
            reference = run(reference_path, 1, control_batch)
            control = run(candidate_path, 1, control_batch)
            equal(reference, control, mode + ' original vs Ctrain alpha1')
            controls[mode]=(clone(control_batch),control)
            del reference
        else:
            prior_batch,control=controls[mode]
            equal(prior_batch,control_batch,'cached control exact batch')""")
        s=one(s,"        if torch.equal(control['targets'][critic_index][0][valid],candidate['targets'][critic_index][0][valid]):\n            raise ValueError('raw critic target did not change on valid rows: '+label)", """        teacher_changes[label] = not torch.equal(control_batch['outcome'],o1_batch['outcome'])
        critic_changes[label] = not torch.equal(control['targets'][critic_index][0][valid],candidate['targets'][critic_index][0][valid])
        progress[label]=dict(teacher_changed=teacher_changes[label],critic_changed=critic_changes[label],actor_changed=actor_changes[label],provenance=provenance)
        Path(output).with_suffix('.case_progress.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2,allow_nan=False)+'\\n')
        if teacher_changes[label] != critic_changes[label]:
            raise ValueError('raw critic response differs from float32 teacher change: '+label)
        if not teacher_changes[label]:
            equal(control_batch,o1_batch,'identical float32 raw teacher batch')
            equal(control,candidate,'identical raw teacher full loss gradient Adam result')""")
        s=one(s,'        del reference, control, candidate, control_batch, o1_batch','        del candidate, control_batch, o1_batch')
        s=one(s,"    fault_base, _, _ = build_terminal_batch(batch_path,captured_args,'padding')","    del controls\n    fault_base, _, _ = build_terminal_batch(batch_path,captured_args,'padding')")
        s=one(s,"schema='o1-raw-fixed-batch-v2'","schema='o1-raw-fixed-batch-v3'")
        s=one(s,'terminal_value_target_changed=True, padding_value_target_changed=True, actor_value_changed_by_case=actor_changes',"terminal_value_target_changed=critic_changes['terminal'], padding_value_target_changed=critic_changes['padding'], actor_value_changed_by_case=actor_changes, teacher_batch_changed_by_case=teacher_changes, critic_value_changed_by_case=critic_changes, exact_critic_target_response=True")
        p.write_text(s)
        (stage/'project/kaggle_nb/o1_raw_native_gate.py').write_bytes((ROOT/'kaggle_nb/o1_raw_native_gate.py').read_bytes())
        save(stage/'seed_binding.json',read(HERE/'seed_binding.json'))
        policy=read(stage/'launch_policy.json');policy['seed_binding_sha256']=sha(stage/'seed_binding.json');save(stage/'launch_policy.json',policy)
        for mode in ('smoke','main'):
            for arm in ('Ctrain','O1_raw'):
                n=mode+'/'+arm+'/config.json';assert sha(stage/n)==ref['files'][n]['sha256']
        for n in ('repo/handyrl/train.py','reference_train.py','repo/handyrl/generation.py','repo/handyrl/ReplayBuffer.py'):
            assert sha(stage/n)==ref['files'][n]['sha256']
        files={str(p.relative_to(stage)):p for p in stage.rglob('*') if p.is_file()}
        for p in files.values():
            if p.suffix=='.py':ast.parse(p.read_bytes(),feature_version=(3,10))
        reference=build_bundle(files,HERE/'bundles/o1_raw_learning_sources.zip')
    save(HERE/'source_reference.json',reference)
    print('同条件Source v3準備完了',len(reference['files']))

if __name__=='__main__':main()
