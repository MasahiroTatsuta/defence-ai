"""夜間版の原本を検証・回収する。署名URL一覧はコピーしない。"""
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
source = Path(sys.argv[1])
runs = list((source / 'files').glob('h4_overnight_*'))
assert len(runs) == 1
raw = runs[0]
manifest = json.loads((raw / 'manifest.json').read_text())
summary = json.loads((raw / 'summary.json').read_text())
screen = json.loads((raw / 'screening.json').read_text())
progress = json.loads((raw / 'screening_progress.json').read_text())
assert summary['status'] == 'complete' and summary['complete_main_matches'] == 600
assert screen['complete'] and progress['complete']
assert len(summary['completed_blocks']) == 15
for label, hashes in manifest['condition_sha256'].items():
    for name, digest in hashes.items():
        assert hashlib.sha256((raw / label / name).read_bytes()).hexdigest() == digest
for name, digest in manifest['evaluation_sha256'].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
fixed = ROOT / 'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4'
for p in fixed.iterdir():
    if p.is_file():
        assert p.read_bytes() == (raw / 'A_h4' / p.name).read_bytes()
for label in ('B_all_flank', 'C_inner_defend'):
    assert (raw / label / '__init__.py').read_bytes() == (HERE / 'role_policy.py').read_bytes()
result = {}
for label in manifest['conditions']:
    rows = []
    for p in sorted((raw / 'chunks').glob(f'screening_*_{label}.json')):
        block = json.loads(p.read_text())['matches']
        assert len(block) == 40 and Counter(m['color'] for m in block) == {'Red':20, 'Blue':20}
        rows.extend(block)
    assert rows == progress['matches'][label] and len(rows) == 200
    for m in rows:
        assert m['status'] == 'success' and not any(m.get(k) for k in ('crashed','error','red_error_message','blue_error_message'))
        assert all(math.isfinite(m['scores'][c]) for c in ('Red','Blue'))
    values = [m['scores'][m['color']] for m in rows]
    result[label] = dict(n=200, mean=statistics.mean(values), se=statistics.stdev(values)/math.sqrt(200),
                         outcomes=dict(Counter(m['outcome'] for m in rows)))
for label, comparison in screen['comparisons'].items():
    for key, name in (('A','A_h4'), ('B',label)):
        assert result[name]['outcomes'] == comparison[key]['outcomes']
        for field in ('mean','se'):
            assert math.isclose(result[name][field],comparison[key][field],abs_tol=1e-12)
    delta = result[label]['mean'] - result['A_h4']['mean']
    se = math.hypot(result[label]['se'],result['A_h4']['se'])
    assert math.isclose(delta,comparison['difference'],abs_tol=1e-12)
    assert math.isclose(se,comparison['difference_se'],abs_tol=1e-12)
    assert comparison['worse'] and not comparison['improved']
preflights = list(raw.glob('preflight/*/*/0/validation_results.json'))
assert len(preflights) == 6
for p in preflights:
    r = json.loads(p.read_text())
    assert r['status'] == 'success' and len(r['details']) == 1
    for d in r['details'].values():
        assert not any(d.get(k) for k in ('error','red_error_message','blue_error_message'))
        assert all(math.isfinite(d['scores'][c]) for c in ('Red','Blue'))
def codes(p):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(p.read_text())['cells'] if c['cell_type']=='code']
assert codes(source/'defence-ai.ipynb') == codes(ROOT/'kaggle_nb/notebooks/h4_overnight.ipynb')
extras = ['defence-ai.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()] + [source / n for n in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
out = HERE/'recovered'/raw.name
shutil.copytree(raw,out)
for name in extras:
    shutil.copy2(source/name,out/name)
record = dict(run=raw.name, retrieved_on='2026-09-17',
              kaggle_version=json.loads((source/'kernel-metadata.json').read_text())['currentVersionNumber'],
              elapsed_seconds=summary['elapsed_seconds_total'], recomputed=result,
              checks=['600 matches and 6 preflights successful', 'all chunk/progress rows agree',
                      'means and sample SE agree', 'policies, evaluation and notebook match'],
              sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='sha256'},ensure_ascii=False,indent=2))
