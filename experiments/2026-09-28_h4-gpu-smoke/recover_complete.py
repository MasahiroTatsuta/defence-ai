"""fetch_kernel.py取得済みのH4 GPU疎通を独立集計。実torch/Ray/ASRCは起動しない。"""
import ast
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import types
import zipfile

sys.modules['tensorboard.compat.notf']=types.ModuleType('tensorboard.compat.notf')
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
from build_notebook import HERE,ROOT,OLD,SEED_SOURCE,SEED_PATCH,INITIALIZER_PATCH


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def codes(path):return [ast.dump(ast.parse(''.join(c['source']))) for c in read(path)['cells'] if c['cell_type']=='code']
def storages(path):
    # torch/pickleをロードせず、zip内のテンソル格納bytesを比較する補助検査。
    with zipfile.ZipFile(path) as z:
        return {n.split('/',1)[1]:z.read(n) for n in z.namelist() if '/data/' in n}


def main(source):
    raw,=(source/'files').glob('gpu_h4_smoke_*')
    s=read(raw/'summary.json');check=read(raw/'checkpoint_check.json');meta=read(source/'kernel-metadata.json')
    assert meta['ref']=='masahirotatsuta/defence-ai6' and meta['currentVersionNumber']==4
    assert meta['enableGpu'] and meta['enableInternet']
    assert s['status']=='passed_pending_recovery' and s['smoke_revision']==3
    assert check==s['checkpoint_check'] and check['status']=='passed' and check['epoch']==2 and check['reached_target']
    assert codes(source/'defence-ai6.ipynb')==codes(ROOT/'kaggle_nb/notebooks/gpu_h4_smoke.ipynb')
    expected=read(HERE/'manifest.json');base=read(OLD/'summary.json')
    assert s['base_source_sha256']==base['source_sha256'] and s['wheel_sha256']==base['wheel_sha256']
    assert s['base_manifest_sha256']==expected['base_manifest_sha256']
    hashes=dict(base['source_sha256'])
    for name,digest in expected['helper_sha256'].items():
        assert sha(HERE/name)==digest
        hashes['helpers/'+name]=digest
    for name,digest in expected['h4_sha256'].items():hashes['module/H4/'+name]=digest
    old_source=(HERE/'recovered/gpu_h4_smoke_20260928T065825Z_130291/payload'/SEED_SOURCE).read_text()
    assert hashlib.sha256(old_source.encode()).hexdigest()==base['source_sha256'][SEED_SOURCE]
    patched=old_source.replace(*SEED_PATCH).replace(*INITIALIZER_PATCH)
    hashes[SEED_SOURCE]=hashlib.sha256(patched.encode()).hexdigest()
    assert s['source_sha256']==hashes
    for name,digest in hashes.items():assert sha(raw/'payload'/name)==digest,name
    previous=HERE/'recovered/gpu_h4_smoke_20260928T075428Z_f0d6d1'
    assert (raw/'training_config.yaml').read_text().replace(raw.name,previous.name)==(previous/'training_config.yaml').read_text()
    assert sha(raw/'Learner-50.pth')==check['initial_weight_sha256']==expected['initial_weight_sha256']
    assert sha(raw/check['checkpoint'])==check['sha256']
    assert check['cpu_load'] and check['initial_weight_verified'] and check['changed_from_initial']
    zero,=raw.glob('training/*/policies/weight_pool/Learner-0.pth')
    initial=storages(raw/'Learner-50.pth');assert initial and initial==storages(zero)
    final=storages(raw/check['checkpoint']);assert set(initial)==set(final) and initial!=final
    latest,=raw.glob('training/*/policies/checkpoints/Learner-latest.pth');assert storages(latest)==final
    assert sorted(str(p.relative_to(raw)) for p in raw.glob('training/*/policies/checkpoints/Learner-*.pth'))==s['saved_checkpoints']
    events,=raw.glob('training/*/logs/Learner')
    acc=EventAccumulator(str(events),size_guidance={'scalars':0}).Reload()
    updates=[v.value for v in acc.Scalars('trainer/num_updates')]
    losses=[v.value for tag in acc.Tags()['scalars'] if tag.startswith('trainer/loss/') for v in acc.Scalars(tag)]
    assert max(updates)==check['optimizer_updates']==2018 and all(map(math.isfinite,updates))
    assert len(losses)==check['finite_loss_samples']==12 and all(map(math.isfinite,losses))
    csv_path,=raw.glob('training/*/matches/matches_*.csv')
    with csv_path.open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==check['generated_matches']==14
    assert [int(r['Episode']) for r in rows]==list(range(1,15))
    audits=[read(p) for p in (raw/'episode_audit').glob('*.json')]
    assert len(audits)==check['audited_episodes']==14 and check['h4_excluded_from_learning']
    assert all(a['trainable_players']==4 and a['h4_excluded_from_learning'] and a['policy_map'].count('Learner')==4 for a in audits)
    def audit_key(a):
        teams=a['match_info']['teams']
        return (teams['Blue']['Policy'],teams['Red']['Policy'],a['steps'])
    assert Counter(audit_key(a) for a in audits)==Counter((r['Blue'].rstrip('*'),r['Red'].rstrip('*'),int(r['numSteps'])) for r in rows)
    registrations=[read(p) for p in (raw/'process_initialization').glob('*.json')]
    assert len(registrations)==3 and all(r['h4_registered'] and r['episode_audit_installed'] for r in registrations)
    preflights={color:read(raw/f'preflight_{color}.json') for color in ('Blue','Red')}
    for color,p in preflights.items():
        assert p['status']=='passed' and p['all_h4_actions_equal'] and p['initial_weight_sha256']==expected['initial_weight_sha256']
        old=read(previous/f'preflight_{color}.json')
        assert {k:v for k,v in p.items() if k!='elapsed_seconds'}=={k:v for k,v in old.items() if k!='elapsed_seconds'}
    fatal=r'Traceback \(most recent call last\)|ActorDiedError|RayTaskError|CUDA out of memory|RuntimeError:|std::exception'
    for p in [raw/'training.log',*(raw/'ray_logs').glob('worker-*')]:assert not re.search(fatal,p.read_text()),p.name
    log=(raw/'training.log').read_text();assert 'Learner finished server' in log and 'updated model(2018)' in log
    env=read(raw/'environment_check.json');assert env['status']=='passed' and env['cuda_backward']
    assert env['versions']['torch']=='2.7.0' and env['versions']['ray']=='2.46.0'
    extras=['defence-ai6.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
    files=[p for p in raw.rglob('*') if p.is_file()]+[source/n for n in extras]
    for p in files:assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}|X-Goog-Signature=|X-Amz-Signature=',p.read_bytes()),p.name
    opponents=Counter('H4' if 'H4' in r['Blue']+r['Red'] else 'Initial' if 'Initial' in r['Blue']+r['Red'] else 'Self' for r in rows)
    analysis=dict(status='recovered_passed',run_id=raw.name,kaggle_version=4,revision=3,
        elapsed_seconds=s['elapsed_seconds'],epochs=2,optimizer_updates=int(max(updates)),finite_loss_samples=len(losses),
        preflight_matches=2,generated_matches=14,training_opponents=dict(opponents),audited_episodes=14,
        audited_steps=sum(a['steps'] for a in audits),registered_processes=3,fatal_training_errors=0,
        h4_preflight_actions=sum(p['policy_calls']['H4'] for p in preflights.values()),
        initial_storage_blocks_equal=len(initial),changed_storage_blocks=sum(initial[k]!=final[k] for k in initial),
        checkpoint=check['checkpoint'],checkpoint_sha256=check['sha256'],cpu_load_verified_on_kaggle=True,
        note='短いGPU疎通の完了。強さ/CPU提出制限は未評価。TensorBoard/CSV/格納bytesを独立照合、ローカルtorch/Ray/ASRCは未起動。')
    out=HERE/'recovered'/raw.name;assert not out.exists()
    weight_root=ROOT/'checkpoints/2026-09-28_h4-gpu-smoke'/raw.name
    catalogue={}
    for p in files:
        rel=p.relative_to(raw) if p.is_relative_to(raw) else Path(p.name)
        dest=(weight_root if p.suffix=='.pth' else out)/rel
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
        catalogue[str(rel)]=dict(sha256=sha(dest),local_path=str(dest.relative_to(ROOT)),bytes=dest.stat().st_size)
    record=dict(analysis=analysis,files=catalogue,checkpoint_before_recovery='36dae11')
    (out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    (out/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    assert not any(n in sys.modules for n in ('torch','ray','ASRCAISim1','tensorflow'))
    print(json.dumps(dict(analysis,archived_files=len(catalogue)),ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
