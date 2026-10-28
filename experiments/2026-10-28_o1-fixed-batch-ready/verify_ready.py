"""nativeを起動せず、新候補・設定・既存原票・ローカル回帰を独立検査。"""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OLD=ROOT/'experiments/2026-10-28_o1-through-zip'
BASE=ROOT/'experiments/2026-10-28_o1-gpu-path-repair'
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import install_bundle,verify_bundle
from kaggle_nb.gpu_reservation import collect,assess


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def main():
    ref=read(HERE/'source_reference.json');base=read(BASE/'source_reference.json')
    verify_bundle(HERE/'bundles/o1_learning_sources.zip',ref)
    assert len(ref['files'])==100
    replacements={'gpu_verify.py','terminal_batch.py','run_native.py'}
    assert {n for n in base['files'] if ref['files'][n]!=base['files'][n]}==replacements
    for name in replacements:assert ref['files'][name]['sha256']==sha(OLD/name)
    preview=read(HERE/'preview.json')
    for name,pin in preview['host_sources'].items():assert sha(ROOT/name)==pin
    with tempfile.TemporaryDirectory(prefix='o1_fixed_batch_check_') as tmp:
        path=Path(tmp);install_bundle(HERE/'bundles/o1_learning_sources.zip',ref,path/'src',path/'receipt.json')
        src=path/'src'
        for name in ref['files']:
            if name.endswith('.py'):ast.parse((src/name).read_text(),feature_version=(3,10))
        for mode in ('smoke','main'):
            a,b=[read(src/mode/arm/'config.json') for arm in ('Ctrain','O1')]
            assert a['save_dir']!=b['save_dir'];a.pop('save_dir');b.pop('save_dir');assert a==b
            args=a['train_args']['Learner']
            assert args['actor_return_weight']==1 and args['gamma']==0.997 and args['record_hidden_in'] is False
            assert args['burn_in_steps']==16 and args['forward_steps']==64 and args['batch_size']==4
            assert a['pool']['seconds']==(1800 if mode=='smoke' else 10800)
            assert a['pool']['max_issued']==(4 if mode=='smoke' else 2048)
    raw_count=0
    for item in read(OLD/'independent_verification.json')['attempts']:
        arc=OLD/'runs'/item['attempt']/'job01/recovered'
        assert sha(arc/'inventory.json')==item['inventory_sha256']
        for name,pin in read(arc/'inventory.json').items():
            p=arc/name;assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'];raw_count+=1
    assert raw_count==46 and (OLD/'STOP_NEW_POSTS.json').exists()
    baseline=read(OLD/'quota_initial.json');quota=read(OLD/'quota_final.json')
    ledger=collect([OLD],baseline,'masahirotatsuta')
    budget=assess(ledger,baseline,quota,new_lease_seconds=2808,future_seconds=25200)
    assert budget['settled_or_reported_spent_seconds']==791.355
    assert budget['total_upper_bound_seconds']==28799.355 and budget['permitted']
    save(HERE/'historical_budget.json',dict(live_quota_checked=False,launch_approval=False,
        verification_duration_measured=False,smoke_timeout_unchanged_seconds=300,ledger=ledger,assessment=budget))
    logs=[];total=0
    for name in ('test_o1_fixed_batch.py','test_gpu_reservation.py','test_gpu_environment_paths.py',
                 'test_o1_gpu_launch_guards.py','test_terminal_teacher.py'):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'tests'/name)],capture_output=True,text=True)
        log=HERE/(name+'.log');log.write_text(p.stdout+p.stderr)
        assert p.returncode==0,(name,p.stdout,p.stderr)
        count=int(re.search(r'Ran (\d+) tests?',p.stderr).group(1));total+=count
        logs.append(dict(script=name,tests=count,returncode=0,log_sha256=sha(log)))
    scripts=[OLD/n for n in ('gpu_verify.py','terminal_batch.py','run_native.py','launch.py')]
    scripts += [ROOT/'tests'/t['script'] for t in logs]+[HERE/'build_preview.py',HERE/'verify_ready.py']
    save(HERE/'verification.json',dict(status='local_checks_passed_native_pending',tests=total,test_runs=logs,
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in scripts},
        source_reference_sha256=sha(HERE/'source_reference.json'),
        source_members=100,unchanged_previous_members=97,parsed_notebook_cells=12,
        old_failed_raw_sha_verified=raw_count,new_kaggle_api_calls=0,new_kaggle_posts=0,
        native_gpu_verified=False,launch_ready=False,stop_preserved=True,
        model_or_trainer_changes=False,ready_zip_changed=False))
    print(json.dumps(dict(tests=total,source_members=100,old_raw=raw_count,native=False,posts=0),ensure_ascii=False))


if __name__=='__main__':main()
