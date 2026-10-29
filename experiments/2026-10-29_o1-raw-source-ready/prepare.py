"""検証済みSource106から別名のO1_raw候補を作る。旧版保存、公開/POST/ML実行なし。"""
import ast,hashlib,json,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import build_bundle,verify_bundle

def read(p):return json.loads(p.read_bytes())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('source anchor differs: '+a[:70])
    return s.replace(a,b)

def prepare():
    archive=HERE/'bundles/o1_raw_learning_sources.zip'
    if archive.exists():raise FileExistsError('candidate archive overwrite prohibited')
    old=ROOT/'experiments/2026-10-29_o1-main';ref=read(old/'source_reference.json');verify_bundle(old/'bundles/o1_learning_sources.zip',ref)
    with tempfile.TemporaryDirectory(prefix='o1-raw-source-') as tmp:
        stage=Path(tmp)
        with zipfile.ZipFile(old/'bundles/o1_learning_sources.zip') as z:
            for n in ref['files']:
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
        additions=['src/official_terminal_score.py','src/terminal_score_probe.py','src/terminal_teacher_raw.py','src/terminal_teacher.py','src/official_raw_result.py',
                   'kaggle_nb/o1_raw_boundary.py','kaggle_nb/o1_raw_native_gate.py','kaggle_nb/o1_raw_cpu_check.py','kaggle_nb/o1_raw_cold_gate.py','kaggle_nb/o1_raw_evaluate.py']
        for n in additions:
            p=stage/'project'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
        hook=stage/'project/kaggle_nb/terminal_teacher_hooks.py'
        s=replace(hook.read_text(),'from src.terminal_teacher import connect','from src.terminal_teacher_raw import connect, CONTRACT_ID')
        s=replace(s,'    if getattr(Generator, "_terminal_teacher_installed", False):\n        return', '    if getattr(Generator, "_terminal_teacher_installed", False):\n        if getattr(Generator, "_terminal_teacher_contract", None) != CONTRACT_ID:raise ValueError("old installed teacher hook rejected")\n        return')
        s=replace(s,'    Generator._terminal_teacher_installed = True', '    Generator._terminal_teacher_installed = True\n    Generator._terminal_teacher_contract = CONTRACT_ID')
        s=replace(s,'    if receipt["arm"] != arm or', '    if receipt.get("schema") != "o1-raw-terminal-teacher-v1" or receipt["arm"] != arm or')
        s=replace(s,'generation_index=index, players=selected, arm=arm, teacher_outcome=', 'generation_index=index, players=selected, arm=arm, teacher_contract=receipt["schema"], teacher_outcome=')
        hook.write_text(s)
        # 新しい固定batch gateとraw教師を既存の実batch監査へ接続。
        tb=stage/'terminal_batch.py';s=tb.read_text();a=s.index('def validate_fixed_batch_report(');b=s.index('def window_layout(',a)
        s=s[:a]+'from kaggle_nb.o1_raw_native_gate import validate_report as validate_fixed_batch_report\n\n\n'+s[b:]
        s=replace(s,'def build_terminal_batch(captured_path, args, mode="terminal"):', 'def build_terminal_batch(captured_path, args, mode="terminal", boundary_case=None):')
        s=replace(s,'from src.terminal_teacher import validate_probe','from src.terminal_teacher_raw import validated_utilities as validate_probe')
        s=replace(s,'        receipts.append(dict(generation_index=generation, players=players, legacy_outcome=old,', '        if boundary_case is not None:\n            from kaggle_nb.o1_raw_boundary import teacher_probe\n            candidate, boundary = teacher_probe(probe, players[0], boundary_case)\n        receipts.append(dict(generation_index=generation, players=players, legacy_outcome=old,')
        anchor='moment_sha256=[b["sha256"] for b in report["blocks"]]))'
        s=replace(s,anchor,anchor+'\n        if boundary_case is not None:receipts[-1]["synthetic_boundary"]=boundary')
        s=replace(s,'        expected = np.array([row["teacher_outcome"]', '        if row.get("teacher_contract") != "o1-raw-terminal-teacher-v1":raise ValueError("old replay receipt rejected")\n        expected = np.array([row["teacher_outcome"]')
        tb.write_text(s)
        driver=stage/'gpu_verify.py';s=driver.read_text()
        s=replace(s,"    for mode in ('terminal', 'padding'):\n        control_batch, o1_batch, provenance = build_terminal_batch(batch_path, captured_args, mode)","    from kaggle_nb.o1_raw_boundary import CASES\n    for label, mode, boundary_case in [(m,m,None) for m in ('terminal','padding')]+[(c+':'+m,m,c) for c in CASES for m in ('terminal','padding')]:\n        control_batch, o1_batch, provenance = build_terminal_batch(batch_path, captured_args, mode, boundary_case)")
        s=replace(s,'        provenances[mode] = provenance', '''        if boundary_case is not None:
            for name in ('critic_value_gradient','policy_value_gradient'):
                if not any(g is not None and torch.count_nonzero(g).item() for g in candidate['parts'][name]):
                    raise ValueError('boundary value gradient absent: '+label+'/'+name)
            values=o1_batch['outcome']
            if boundary_case=='winner_multihit_positive' and not (values>1).all().item():raise ValueError('positive raw boundary missing')
            if boundary_case=='winner_multihit_negative' and not (values< -1).all().item():raise ValueError('negative raw boundary missing')
        provenances[label] = provenance''')
        s=replace(s,"        del wrapped, raw, optimizer", "        cpu_model=cls(obs_space, action_space, action_dist, copy.deepcopy(model_config)).cpu()\n        cpu_model.load_state_dict(result['model_after'], strict=True)\n        if len(cpu_model.state_dict())!=315:raise ValueError('strict CPU model tensor count differs')\n        del cpu_model\n        del wrapped, raw, optimizer")
        s=replace(s,"    report = dict(schema=", """    fault_base, _, _ = build_terminal_batch(batch_path,captured_args,'padding')
    fault_rejections={}
    for fault,value in [('nan',float('nan')),('inf',float('inf')),('float32_loss_overflow',1e20)]:
        fault_batch=clone(fault_base)
        fault_batch['outcome']=torch.full_like(fault_batch['outcome'],value)
        try:
            run(candidate_path,1,fault_batch)
        except ValueError as exc:
            if 'nonfinite fixed-batch diagnostic' not in str(exc):raise
            fault_rejections[fault]=True
        else:raise ValueError('numeric boundary fault was not rejected: '+fault)
    del fault_base
    report = dict(boundary_faults_rejected=fault_rejections,schema=""")
        s=replace(s,"schema='o1-fixed-batch-v2'", "schema='o1-raw-fixed-batch-v1', teacher_contract='o1-raw-terminal-teacher-v1', score_contract='official-raw-terminal-score-v1', strict_cpu_reload_of_updated_models=True, boundary_value_gradients_nonzero=True")
        driver.write_text(s)
        for n in ('run_native.py','native_verify.py'):
            p=stage/n;s=p.read_text().replace('"O1"','"O1_raw"')
            if n=='run_native.py':
                s=replace(s,'    if mode == "main" and read(out / "recovered_smoke_gate.json")["status"] != "all_smoke_api_outputs_verified":\n        raise ValueError("全API回収済み疎通ゲートが必要")', '    if mode == "main":\n        from kaggle_nb.o1_raw_native_gate import validate_smoke_release\n        validate_smoke_release(read(out/"recovered_smoke_gate.json"), read(out/"source_receipt.json")["reference"]["archive"]["sha256"])')
                s=replace(s,'    from io_utils import read, save, sha','    from raw_launch_policy import require_prepared_only\n    require_prepared_only(Path(runtime))\n    from io_utils import read, save, sha')
                s=replace(s,'check=True, timeout=300)\n            validate_fixed_batch_report', 'check=True, timeout=600)\n            validate_fixed_batch_report')
            else:
                s=replace(s,'from src.terminal_teacher import validate_probe','from src.terminal_teacher_raw import validated_utilities as validate_probe')
                s=replace(s,'        timing = verify_clock(root, report, clock)', '        if mode=="smoke":\n            from terminal_batch import validate_fixed_batch_report\n            validate_fixed_batch_report(read(root/"fixed_batch_check.json"))\n        timing = verify_clock(root, report, clock)')
                s=replace(s,'            utility = validate_probe(record)', '            if teacher.get("schema")!="o1-raw-terminal-teacher-v1":raise ValueError("old teacher receipt rejected")\n            utility = validate_probe(record)')
            p.write_text(s)
        # 再検査口にも新gateを使用。過去完成pairを今回のraw教師として再受理しない。
        p=stage/'recheck_native.py'
        if p.exists():p.unlink()
        for mode in ('smoke','main'):
            original=read(stage/mode/'Ctrain/config.json')
            for arm in ('Ctrain','O1_raw'):
                cfg=json.loads(json.dumps(original));cfg['save_dir']='{OUT}/'+mode+'/'+arm+'/training'
                cfg['pool']['seed']='{'+mode.upper()+'_SEED}'
                cfg['match_maker_args']['seed']=cfg['pool']['seed'];cfg['match_maker_args']['pool']['seed']=cfg['pool']['seed']
                cfg['train_args']['Learner']['seed']=cfg['pool']['seed'];cfg['train_args']['Learner']['r1_replay_seed']='{'+mode.upper()+'_REPLAY_SEED}'
                p=stage/mode/arm/'config.json';p.parent.mkdir(parents=True,exist_ok=True);save(p,cfg)
            (stage/mode/'O1/config.json').unlink();(stage/mode/'O1').rmdir()
        (stage/'raw_launch_policy.py').write_text('''"""準備候補の誤起動を拒否。承認後は別Source版として作り直す。"""
import json
from pathlib import Path
def require_prepared_only(runtime):
    policy=json.loads((Path(runtime)/'launch_policy.json').read_bytes())
    if policy.get('native_allowed') is not True:
        raise RuntimeError('O1_raw source is preparation only: budget approval, new seed audit and fresh source promotion required')
    raise RuntimeError('This preparation entry has no approved live launcher')
''')
        save(stage/'launch_policy.json',dict(native_allowed=False,budget13h_approved=False,new_seed_audit_verified=False,scope='O1_raw preparation only'))
        save(stage/'raw_contract.json',read(ROOT/'experiments/2026-10-29_o1-raw-contract/contract.json'))
        files={str(p.relative_to(stage)):p for p in stage.rglob('*') if p.is_file()}
        for p in files.values():
            if p.suffix=='.py':ast.parse(p.read_bytes(),feature_version=(3,10))
        reference=build_bundle(files,archive)
    save(HERE/'source_reference.json',reference)
    unchanged=[n for n in ref['files'] if n in reference['files'] and ref['files'][n]==reference['files'][n]]
    changed=[n for n in ref['files'] if n in reference['files'] and ref['files'][n]!=reference['files'][n]]
    save(HERE/'preparation.json',dict(status='source_prepared_not_uploaded',source_reference_sha256=sha(HERE/'source_reference.json'),base_reference_sha256=sha(old/'source_reference.json'),base_archive_sha256=sha(old/'bundles/o1_learning_sources.zip'),unchanged_members=unchanged,changed_members=changed,removed_members=sorted(set(ref['files'])-set(reference['files'])),added_members=sorted(set(reference['files'])-set(ref['files'])),native_executed=False,seeds_bound=False,budget_approval=False,launch_ready=False))
    print('新Source候補:',len(reference['files']),'ファイル、既存不変',len(unchanged),'、POST 0')

if __name__=='__main__':prepare()
