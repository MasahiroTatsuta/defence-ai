"""保存版2の診断実行を独立回収。故障注入と本学習の結果を分け、実torch等は起動しない。"""
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
import shutil
import sys
import types
import zipfile
import yaml
from build_notebook import HERE,ROOT,OLD
from patch_training import patch
sys.modules['tensorboard.compat.notf']=types.ModuleType('tensorboard.compat.notf')
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

# 前回の検査器を再利用。build_notebookという同名モジュールの衝突を隔離する。
saved=sys.modules.pop('build_notebook');sys.path.insert(0,str(OLD))
try:prior=runpy.run_path(str(OLD/'recover_run.py'),run_name='prior_recovery_helpers')
finally:
    sys.path.pop(0);sys.modules['build_notebook']=saved
sha,read,codes,storages,scan,audit=(prior[k] for k in ('sha','read','codes','storages','storage_finiteness','audit_arm'))
WEIGHT_SHA=prior['WEIGHT_SHA']


def main(source):
    raw,=(source/'files').glob('gpu_h4_diag_*');out=raw/'B_h4';s=read(raw/'summary.json');meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai7' and meta['currentVersionNumber']==2 and meta['enableGpu'] and meta['enableInternet']
    assert s['status']=='diagnostic_budget_exhausted' and s['diagnostic_revision']==1
    assert codes(source/'defence-ai7.ipynb')==codes(ROOT/'kaggle_nb/notebooks/gpu_h4_diagnostics.ipynb')
    expected=read(HERE/'manifest.json');base=read(OLD/'manifest.json')['source_manifest']
    assert s['base_source_sha256']==base['source_sha256'] and s['wheel_sha256']==base['wheel_sha256']
    hashes=dict(base['source_sha256'])
    for name,digest in expected['helper_sha256'].items():
        local=(HERE if (HERE/name).exists() else OLD)/name;assert sha(local)==digest
        hashes['helpers/'+name]=digest
    original=OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/payload/sample/handyrl/train.py'
    assert sha(original)==expected['training_before_sha256']
    patched=patch(original.read_text());assert hashlib.sha256(patched.encode()).hexdigest()==expected['training_after_sha256']
    hashes['sample/handyrl/train.py']=expected['training_after_sha256'];assert s['source_sha256']==hashes
    for name,digest in hashes.items():assert sha(raw/'payload'/name)==digest,name
    record=read(raw/'training_patch.json');assert record['before_sha256']==sha(original) and record['after_sha256']==hashes['sample/handyrl/train.py']
    assert sha(raw/'Learner-50.pth')==WEIGHT_SHA==sha(out/'Learner-50.pth')==sha(raw/'A_control/Learner-50.pth')
    assert not (raw/'A_control/training').exists()
    config=yaml.safe_load((out/'training_config.yaml').read_text());old=yaml.safe_load((OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/B_h4/training_config.yaml').read_text())
    config['save_dir']=old['save_dir'];config['policy_config']['Learner']['initial_weight']=old['policy_config']['Learner']['initial_weight']
    assert config['train_args']['Learner'].pop('diagnostic_max_updates')==20000
    assert config['train_args']['Learner']['time_limit']==14400;config['train_args']['Learner']['time_limit']=10800;assert config==old
    env=read(raw/'environment_check.json');assert env['status']=='passed' and env['cuda_backward']
    assert env['versions']['torch']=='2.7.0' and env['versions']['ray']=='2.46.0'
    selftest=read(raw/'selftest/selftest.json');assert selftest['status']=='passed' and selftest['device']=='cuda' and selftest['healthy_update_equal']
    expected_cases={'healthy':None,'batch':'batch','forward':'forward/raw/policy','legal':'distribution/no_finite_choice',
                    'loss':'loss','gradient':'gradients_before_clip','norm':'gradient_norm','step':'parameters_after','optimizer':'optimizer_after','exception':'batch_wait'}
    assert {c['mode']:c['expected_stage'] for c in selftest['cases']}==expected_cases
    for case in selftest['cases']:
        assert case['status']=='passed'
        if case['mode']=='healthy':continue
        f=read(raw/'selftest'/case['mode']/'failure.json');assert f['status']=='failed' and f['snapshot_saved'] and f['stage']==case['expected_stage']
        with zipfile.ZipFile(raw/'selftest'/case['mode']/'failure_bundle.pt') as z:assert z.testzip() is None and any(n.endswith('/data.pkl') for n in z.namelist())
    assert not list((out/'numeric_diagnostics').glob('failure*'))
    progress=read(out/'numeric_diagnostics/progress.json');assert progress['status']=='running' and progress['stage']=='optimizer_after'
    pre={color:read(out/f'preflight_{color}.json') for color in ('Blue','Red')}
    for color,p in pre.items():
        assert p['status']=='passed' and p['all_h4_actions_equal'] and p['initial_weight_sha256']==WEIGHT_SHA
        previous=read(OLD/'recovered/gpu_h4_compare_20260928T115539Z_e085a7/B_h4'/f'preflight_{color}.json')
        assert {k:v for k,v in p.items() if k!='elapsed_seconds'}=={k:v for k,v in previous.items() if k!='elapsed_seconds'}
    counts,cards=audit(out,'h4_half');assert counts['generated_matches']==counts['audited_episodes'] and counts['audits_not_in_csv']==0
    check=read(out/'diagnostic_check.json');assert check==s['diagnostic_check'] and check['status']=='diagnostic_budget_exhausted'
    assert not check['reached_target'] and not check['reached_update_target'] and check['cpu_load'] and check['initial_weight_verified'] and check['changed_from_initial']
    assert counts['generated_matches']==check['generated_matches']==174
    log=(out/'training.log').read_text();assert 'Learner finished server' in log and 'Time limit reached.' in log and 'Diagnostic update target reached.' not in log
    elapsed=float(re.findall(r'elapsedTime ([0-9.]+) sec\.',log)[-1]);assert 14400<elapsed<15600
    fatal=r'Traceback \(most recent call last\)|ActorDiedError|RayTaskError|CUDA out of memory|RuntimeError:|std::exception|DIAGNOSTIC_TRAINER_FAILURE'
    logs=[out/'training.log',*(out/'ray_logs').glob('worker-*')];assert len(logs)>1
    for p in logs:assert not re.search(fatal,p.read_text()),p.name
    preservation=read(out/'log_preservation.json');assert preservation['copied']>0 and not preservation['errors']
    directory,=out.glob('training/*/logs/Learner');acc=EventAccumulator(str(directory),size_guidance={'scalars':0}).Reload()
    updates=acc.Scalars('trainer/num_updates');losses=[v.value for t in acc.Tags()['scalars'] if t.startswith('trainer/loss/') for v in acc.Scalars(t)]
    assert updates and all(math.isfinite(x.value) for x in updates) and all(map(math.isfinite,losses))
    last=int(max(x.value for x in updates));assert last==check['optimizer_updates']==19159 and len(losses)==check['finite_loss_samples']==252
    assert int(re.findall(r'updated model\((\d+)\)',log)[-1])==last<20000
    weights={str(p.relative_to(raw)):dict(sha256=sha(p),**scan(p)) for p in raw.rglob('*.pth')}
    assert all(v['all_finite'] for v in weights.values())
    zero,=out.glob('training/*/policies/weight_pool/Learner-0.pth');initial=storages(out/'Learner-50.pth');assert storages(zero)==initial
    final=out/check['checkpoint'];assert sha(final)==check['sha256'];stored=storages(final);assert set(stored)==set(initial) and stored!=initial
    numbered=[(int(m[1]),p) for p in out.glob('training/*/policies/checkpoints/Learner-*.pth') if (m:=re.fullmatch(r'Learner-(\d+)\.pth',p.name))]
    assert max(numbered)==(check['epoch'],final)
    latest,=out.glob('training/*/policies/checkpoints/Learner-latest.pth');assert storages(latest)==stored
    assert sorted(str(p.relative_to(raw)) for p in raw.glob('*/training/*/policies/checkpoints/Learner-*.pth'))==s['saved_checkpoints']
    analysis=dict(status='recovered_diagnostic_budget_exhausted',run_id=raw.name,kaggle_version=2,revision=1,
        elapsed_seconds=s['elapsed_seconds'],training_elapsed_seconds=elapsed,training_process_seconds=s['training_process_seconds'],
        epochs=check['epoch'],optimizer_updates=last,target_updates=20000,remaining_updates=20000-last,
        exceeded_previous_last_recorded_updates=last-16714,finite_loss_samples=len(losses),**counts,
        selftest_cases=10,selftest_intentional_failures=9,training_numeric_failures=0,fatal_training_errors=0,
        preflight_matches=2,h4_preflight_actions=sum(p['policy_calls']['H4'] for p in pre.values()),
        source_files_verified=len(hashes),ray_logs_preserved=preservation['copied'],last_progress_updates=progress['updates_completed'],
        checkpoint=str(final.relative_to(raw)),checkpoint_sha256=check['sha256'],cpu_load_verified_on_kaggle=True,
        initial_storage_blocks_equal=len(initial),changed_storage_blocks=sum(initial[k]!=stored[k] for k in initial),
        weight_files=len(weights),injected_fault_bundles=9,
        note='4時間の内部上限で正常終了、2万更新未達。NaNは非再現で根本原因は未確定。故障注入9例と本学習を分離。性能未評価。')
    extra=['defence-ai7.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
    files=[p for p in raw.rglob('*') if p.is_file()]+[source/n for n in extra]
    for p in files:assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}|X-Goog-Signature=|X-Amz-Signature=',p.read_bytes()),p.name
    dest=HERE/'recovered'/raw.name;assert not dest.exists();weight_root=ROOT/'checkpoints/2026-09-29_h4-numeric-diagnostics'/raw.name;catalogue={}
    for p in files:
        rel=p.relative_to(raw) if p.is_relative_to(raw) else Path(p.name);target=(weight_root if p.suffix in ('.pth','.pt') else dest)/rel
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        catalogue[str(rel)]=dict(sha256=sha(target),bytes=target.stat().st_size,local_path=str(target.relative_to(ROOT)))
    for name,data in [('analysis.json',analysis),('weight_storage_scan.json',weights),('recovery.json',dict(analysis=analysis,files=catalogue,checkpoint_before_recovery='47bb852'))]:
        (dest/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1','tensorflow'))
    print(json.dumps(dict(analysis,archived_files=len(catalogue)),ensure_ascii=False,indent=2))

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
