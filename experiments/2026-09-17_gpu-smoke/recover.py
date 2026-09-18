"""取得済みGPU疎通の出所・重み・実更新を照合して保存する。"""
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
source = Path(sys.argv[1])
raw, = (source/'files').glob('gpu_smoke_*')
summary = json.loads((raw/'summary.json').read_text())
expected = json.loads((HERE/'payload_manifest.json').read_text())
assert summary['status'] == 'passed'
for key in ('source_sha256', 'wheel_sha256'):
    assert summary[key] == expected[key]
def code(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(path.read_text())['cells'] if c['cell_type']=='code']
assert code(source/'defence-ai.ipynb') == code(ROOT/'kaggle_nb/notebooks/gpu_training_smoke.ipynb')
check = summary['checkpoint_check']
assert check == json.loads((raw/'checkpoint_check.json').read_text())
assert hashlib.sha256((raw/check['checkpoint']).read_bytes()).hexdigest() == check['sha256']
events_dir, = (raw/'training').glob('*/logs/Learner')
ea = EventAccumulator(str(events_dir), size_guidance={'scalars': 0}).Reload()
updates = [x.value for x in ea.Scalars('trainer/num_updates')]
losses = [x.value for tag in ea.Tags()['scalars'] if tag.startswith('trainer/loss/') for x in ea.Scalars(tag)]
assert max(updates) == check['optimizer_updates'] > 0
assert len(losses) == check['finite_loss_samples'] and all(map(math.isfinite, losses))
matches, = (raw/'training').glob('*/matches/matches_*.csv')
with matches.open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == check['generated_matches'] == 14
assert check['cpu_load'] and check['epoch'] == check['target_epochs'] == 2
extras = ['defence-ai.ipynb', 'kernel-metadata.json', 'kernel-log.txt', 'kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()] + [source/n for n in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', p.read_bytes()), p.name
out = HERE/'recovered'/raw.name
shutil.copytree(raw, out)
for name in extras:
    shutil.copy2(source/name, out/name)
record = dict(run=raw.name, retrieved_on='2026-09-18',
    kaggle_version=json.loads((source/'kernel-metadata.json').read_text())['currentVersionNumber'],
    elapsed_seconds=summary['elapsed_seconds'],
    checks=['Notebook AST and all source/wheel hashes match prepared version',
            'checkpoint SHA256 verified; GPU runtime reports strict finite tensor CPU load',
            'TensorBoard optimizer updates and all loss samples independently recomputed',
            '14 CSV match records counted'],
    sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='sha256'}, ensure_ascii=False, indent=2))
