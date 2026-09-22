"""取得済み6時間学習の記録を独立照合し、原本・全checkpointを保存。"""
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
import yaml

# イベントの読取りだけにTensorFlowの実行環境を起動する必要はない。
sys.modules['tensorboard.compat.notf'] = types.ModuleType('tensorboard.compat.notf')
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
from verify_duration import check_duration

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
source = Path(sys.argv[1])
raw, = (source/'files').glob('gpu_duration_*')
summary = json.loads((raw/'summary.json').read_text())
check = json.loads((raw/'checkpoint_check.json').read_text())
meta = json.loads((source/'kernel-metadata.json').read_text())
expected = json.loads((HERE/'manifest.json').read_text())
base = json.loads((ROOT/'experiments/2026-09-17_gpu-smoke/payload_manifest.json').read_text())
assert summary['status'] == check['status'] == 'passed' and summary['checkpoint_check'] == check
assert meta['enableGpu'] and meta['ref'] == 'masahirotatsuta/defence-ai2'
assert summary['base_manifest_sha256'] == expected['base_manifest_sha256']
assert hashlib.sha256(json.dumps(base, sort_keys=True, separators=(',',':')).encode()).hexdigest() == summary['base_manifest_sha256']
assert summary['base_source_sha256'] == base['source_sha256'] and summary['wheel_sha256'] == base['wheel_sha256']
source_hashes = dict(base['source_sha256'])
for name,digest in expected['helper_sha256'].items():
    assert hashlib.sha256((HERE/name).read_bytes()).hexdigest() == digest
    source_hashes['helpers/'+name] = digest
assert summary['source_sha256'] == source_hashes
def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(path.read_text())['cells'] if c['cell_type']=='code']
assert codes(source/'defence-ai2.ipynb') == codes(ROOT/'kaggle_nb/notebooks/gpu_duration.ipynb')
actual_config = yaml.safe_load((raw/'training_config.yaml').read_text())
old_config = yaml.safe_load((ROOT/'experiments/2026-09-17_gpu-smoke/recovered/gpu_smoke_20260918T022512Z_4862d4/smoke_config.yaml').read_text())
old_config['save_dir'] = actual_config['save_dir']
old_config['train_args']['Learner'].update(epochs=-1,time_limit=21600)
assert actual_config == old_config
log = (raw/'training.log').read_text()
assert not re.search(r'Traceback \(most recent call last\)|RayTaskError|RayActorError|CUDA out of memory',log)
assert check_duration(log,check) == check and check['cpu_load']
assert hashlib.sha256((raw/check['checkpoint']).read_bytes()).hexdigest() == check['sha256']
paths = sorted(str(p.relative_to(raw)) for p in raw.glob('training/*/policies/checkpoints/Learner-*.pth'))
assert paths == summary['saved_checkpoints']
epochs = sorted(int(m[1]) for name in paths if (m:=re.fullmatch(r'Learner-(\d+)\.pth',Path(name).name)))
assert epochs == list(range(1,check['epoch']+1))
event_dir, = raw.glob('training/*/logs/Learner')
ea = EventAccumulator(str(event_dir),size_guidance={'scalars':0}).Reload()
updates = [x.value for x in ea.Scalars('trainer/num_updates')]
losses = [x.value for tag in ea.Tags()['scalars'] if tag.startswith('trainer/loss/') for x in ea.Scalars(tag)]
assert max(updates) == check['optimizer_updates'] and all(map(math.isfinite,updates))
assert len(losses) == check['finite_loss_samples'] and all(map(math.isfinite,losses))
csv_path, = raw.glob('training/*/matches/matches_*.csv')
with csv_path.open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == check['generated_matches']
assert [int(row['Episode']) for row in rows] == list(range(1,len(rows)+1))
environment = json.loads((raw/'environment_check.json').read_text())
assert environment['status']=='passed' and environment['cuda_backward'] and environment['randomization_checked']
assert environment['versions']['torch']=='2.7.0' and environment['versions']['ray']=='2.46.0'
analysis = dict(run=raw.name, kernel=meta['ref'], kaggle_version=meta['currentVersionNumber'], status='passed',
    elapsed_seconds=summary['elapsed_seconds'], training_elapsed_seconds=check['training_elapsed_seconds'],
    epochs=check['epoch'], optimizer_updates=int(max(updates)), finite_loss_samples=len(losses),
    generated_matches=len(rows), numbered_checkpoints=len(epochs), saved_weight_files=len(paths),
    final_checkpoint=check['checkpoint'], checkpoint_sha256=check['sha256'],
    training_opponent_pairs=dict(Counter(row['Blue']+' vs '+row['Red'] for row in rows)),
    note='学習の正常終了・KaggleでのCPU重み読込みを確認。評価用BenchMark/H4との対戦性能は未測定。')
extras = ['defence-ai2.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()]+[source/name for name in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
out = HERE/'recovered'/raw.name
shutil.copytree(raw,out)
for name in extras:
    shutil.copy2(source/name,out/name)
record = dict(retrieved_on='2026-09-22',analysis=analysis,
    checks=['4-cell Notebook AST matched','base/source/wheel manifest hashes matched prepared sources',
            'configuration differs only by epochs/time_limit and save directory',
            'checkpoint 1 through final present; final SHA256 matched; all weights catalogued',
            'TensorBoard updates/losses and CSV episode sequence independently recomputed',
            'normal time-limit termination and successful Kaggle CPU weight verification'],
    sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
(out/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps(analysis,ensure_ascii=False,indent=2))
