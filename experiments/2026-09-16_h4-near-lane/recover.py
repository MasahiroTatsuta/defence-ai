"""取得済みKaggle原本を照合して保存する。API一覧・認証情報は保存しない。"""
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
source = Path(sys.argv[1])
runs = list((source / 'files').glob('h4_lane_*'))
assert len(runs) == 1
run = runs[0]
manifest = json.loads((run / 'manifest.json').read_text())
comparison = json.loads((run / 'comparison.json').read_text())
canonical = ROOT / 'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4'
for label, hashes in manifest['condition_sha256'].items():
    for name, digest in hashes.items():
        assert hashlib.sha256((run / label / name).read_bytes()).hexdigest() == digest
for name, digest in manifest['evaluation_sha256'].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
for p in canonical.iterdir():
    if p.is_file():
        assert p.read_bytes() == (run / 'A_h4' / p.name).read_bytes()
assert (run / 'B_near_lane/__init__.py').read_bytes() == (HERE / 'lane_policy.py').read_bytes()
for label in manifest['conditions']:
    rows = json.loads((run / f'{label}.json').read_text())['matches']
    assert len(rows) == 200
    for color in ('Red', 'Blue'):
        assert sum(m['color'] == color for m in rows) == 100
    for m in rows:
        assert m['status'] == 'success'
        assert not any(m.get(k) for k in ('crashed', 'error', 'red_error_message', 'blue_error_message'))
        assert all(math.isfinite(m['scores'][c]) for c in ('Red', 'Blue'))
    values = [m['scores'][m['color']] for m in rows]
    expected = comparison['results'][label]['total']
    assert math.isclose(statistics.mean(values), expected['mean'], abs_tol=1e-12)
    assert math.isclose(statistics.stdev(values) / math.sqrt(len(values)), expected['se'], abs_tol=1e-12)
for p in run.glob('preflight/*/*/0/validation_results.json'):
    r = json.loads(p.read_text())
    assert r['status'] == 'success' and len(r['details']) == 1
    for d in r['details'].values():
        assert not any(d.get(k) for k in ('error', 'red_error_message', 'blue_error_message'))
        assert all(math.isfinite(d['scores'][c]) for c in ('Red', 'Blue'))
def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(path.read_text())['cells'] if c['cell_type'] == 'code']
assert codes(source / 'defence-ai.ipynb') == codes(ROOT / 'kaggle_nb/notebooks/h4_near_lane.ipynb')
extras = ['defence-ai.ipynb', 'kernel-metadata.json', 'kernel-log.txt', 'kernel-log.json']
files = [p for p in run.rglob('*') if p.is_file()] + [source / n for n in extras]
for p in files:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', p.read_bytes()), p.name
out = HERE / 'recovered' / run.name
shutil.copytree(run, out)
for name in extras:
    shutil.copy2(source / name, out / name)
meta = json.loads((source / 'kernel-metadata.json').read_text())
log = json.loads((source / 'kernel-log.json').read_text())
record = dict(run=run.name, kaggle_version=meta['currentVersionNumber'],
              notebook_elapsed_seconds=max(e['time'] for e in log),
              checks=['400 matches and 4 preflights successful', 'mean and SE recomputed',
                      'policy/evaluation hashes verified', 'notebook AST matches prepared version'],
              sha256={str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(out.rglob('*')) if p.is_file()})
(out / 'recovery.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in record.items() if k != 'sha256'}, ensure_ascii=False, indent=2))
