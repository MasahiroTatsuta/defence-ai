"""取得済みCPU疎通を照合し、原本と独立再集計を保存する。"""
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import sys

from check_result import check_result

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
source = Path(sys.argv[1])
raw, = (source/'files').glob('cpu_checkpoint_*')
summary = json.loads((raw/'summary.json').read_text())
meta = json.loads((source/'kernel-metadata.json').read_text())
assert summary['status'] == 'passed' and len(summary['matches']) == summary['planned_matches'] == 8
manifest = json.loads((HERE/'payload_manifest.json').read_text())
payload = raw/'payload'
for name, digest in manifest['source_sha256'].items():
    assert hashlib.sha256((payload/name).read_bytes()).hexdigest() == digest, name
assert summary['wheel_sha256'] == manifest['wheel_sha256']
assert summary['checkpoint']['sha256'] == manifest['checkpoint_sha256']
tree = hashlib.sha256()
for name in sorted(manifest['source_sha256']):
    if name.endswith('.pth'):
        continue
    tree.update(name.encode()+b'\0'+(payload/name).read_bytes()+b'\0')
assert tree.hexdigest() == summary['source_tree_sha256']
def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(path.read_text())['cells'] if c['cell_type']=='code']
assert codes(source/'defence-ai2.ipynb') == codes(ROOT/'checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval.ipynb')
assert not meta['enableGpu']
environment = json.loads((raw/'environment_check.json').read_text())
assert environment['status'] == 'passed' and not environment['cuda_visible']
assert environment['versions']['torch'] == '2.7.0+cpu'
assert not (raw/'pip_check.log').read_text().strip().replace('No broken requirements found.', '')
assert {(r['opponent'],r['color'],r['repeat']) for r in summary['matches']} == {
    (opponent,color,repeat) for opponent in ('BenchMark','H4') for color in ('Red','Blue') for repeat in range(2)}
recomputed = []
after_first = []
first = []
for row in summary['matches']:
    dest = raw/row['directory']
    checked = check_result(dest,row['color'])
    assert all(row[k] == v for k,v in checked.items())
    metrics = json.loads((dest/'metrics.json').read_text())
    assert 0 < len(metrics['cpu_affinity']) <= 4 and metrics['includes_first_model_load']
    times = metrics['team_action_seconds'][row['color']]
    first.append(times[0])
    after_first.extend(times[1:])
    recomputed.append(dict(checked,opponent=row['opponent'],repeat=row['repeat']))
by_opponent = {}
for opponent in ('BenchMark','H4'):
    rows = [r for r in recomputed if r['opponent']==opponent]
    values = [r['score'] for r in rows]
    by_opponent[opponent] = dict(n=len(rows), mean=statistics.mean(values),
        se=statistics.stdev(values)/math.sqrt(len(values)), outcomes=dict(Counter(r['outcome'] for r in rows)))
analysis = dict(status='passed', run=raw.name, kernel=meta['ref'], kaggle_version=meta['currentVersionNumber'],
    elapsed_seconds=summary['elapsed_seconds'], matches=8, errors=0,
    outcomes=dict(Counter(r['outcome'] for r in recomputed)), by_opponent=by_opponent,
    maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in recomputed),
    maximum_first_action_seconds=max(first), maximum_after_first_action_seconds=max(after_first),
    maximum_rss_bytes=max(r['peak_rss_bytes'] for r in recomputed),
    note='8戦のCPU疎通。性能採用・オフライン提出互換性の保証ではない。')
extras = ['defence-ai2.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()]+[source/name for name in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
out = HERE/'recovered'/raw.name
shutil.copytree(raw,out)
for name in extras:
    shutil.copy2(source/name,out/name)
record = dict(retrieved_on='2026-09-21', analysis=analysis,
    checks=['Notebook AST matched prepared 4 cells','all 34 payload hashes including checkpoint matched',
            'source tree and wheel manifest matched','all 8 result files and metrics independently checked',
            'score mean and sample SE recomputed; first/subsequent action time separated'],
    sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
(out/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps(analysis,ensure_ascii=False,indent=2))
