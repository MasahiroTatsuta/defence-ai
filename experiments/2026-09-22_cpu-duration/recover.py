"""CPU比較原本を検証し、スコア・SE・資源使用量を独立再集計。"""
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
sys.path.insert(0,str(ROOT/'experiments/2026-09-18_cpu-checkpoint'))
from check_result import check_result

def read(path):
    return json.loads(path.read_text())

source = Path(sys.argv[1])
raw, = (source/'files').glob('cpu_duration_*')
summary = read(raw/'summary.json')
meta = read(source/'kernel-metadata.json')
manifest = read(HERE/'manifest.json')
assert summary['status']=='passed'
assert len(summary['matches'])==summary['planned_matches']==80
assert not meta['enableGpu']
assert summary['source_tree_sha256']==manifest['source_tree_sha256']
assert summary['checkpoints']==manifest['checkpoints']
payload = raw/'payload'
tree = hashlib.sha256()
for name,digest in sorted(manifest['source_sha256'].items()):
    data = (payload/name).read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest,name
    tree.update(name.encode()+b'\0'+data+b'\0')
assert tree.hexdigest()==manifest['source_tree_sha256']
for p in (payload/'eval/CpuShort').iterdir():
    if p.name in ('model.pth','checkpoint.json') or not p.is_file():
        continue
    assert p.read_bytes()==(payload/'eval/CpuCheckpoint'/p.name).read_bytes(),p.name
for model,spec in manifest['checkpoints'].items():
    assert hashlib.sha256((payload/'eval'/model/'model.pth').read_bytes()).hexdigest()==spec['sha256']
    assert read(payload/'eval'/model/'checkpoint.json')['sha256']==spec['sha256']
    env = read(raw/f'environment_{model}.json')
    assert env['status']=='passed' and not env['cuda_visible']
    expected = {'torch':'2.7.0+cpu','ray':'2.46.0','numpy':'1.26.4','pandas':'2.1.4',
        'scikit-learn':'1.6.1','lightgbm':'4.5.0','timeout-decorator':'0.5.0','opencv-python-headless':'4.11.0.86'}
    assert env['versions']==expected
assert (raw/'pip_check.log').read_text().strip()=='No broken requirements found.'
def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in read(path)['cells'] if c['cell_type']=='code']
notebook, = source.glob('*.ipynb')
assert codes(notebook)==codes(ROOT/'kaggle_nb/notebooks/cpu_duration_eval.ipynb')
prepared = read(ROOT/'kaggle_nb/notebooks/cpu_duration_eval.ipynb')
for node in ast.parse(''.join(prepared['cells'][1]['source'])).body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WHEEL_HASHES' for t in node.targets):
        assert summary['wheel_sha256']==ast.literal_eval(node.value)
assert {(r['model'],r['opponent'],r['color'],r['repeat']) for r in summary['matches']}=={
    (m,o,c,i) for m in ('CpuCheckpoint','CpuShort') for o in ('BenchMark','H4') for c in ('Red','Blue') for i in range(10)}
rows, first, later = [], [], []
for row in summary['matches']:
    dest = raw/row['directory']
    checked = check_result(dest,row['color'])
    assert all(row[k]==v for k,v in checked.items())
    metrics = read(dest/'metrics.json')
    assert 0<len(metrics['cpu_affinity'])<=4 and metrics['includes_first_model_load']
    times = metrics['team_action_seconds'][row['color']]
    first.append(times[0])
    later.extend(times[1:])
    rows.append(dict(checked,model=row['model'],opponent=row['opponent'],repeat=row['repeat']))
groups = {}
for model in ('CpuCheckpoint','CpuShort'):
    for opponent in ('BenchMark','H4'):
        for color in ('all','Red','Blue'):
            subset = [r for r in rows if r['model']==model and r['opponent']==opponent and (color=='all' or r['color']==color)]
            scores = [r['score'] for r in subset]
            groups[f'{model}/{opponent}/{color}'] = dict(n=len(scores),mean=statistics.mean(scores),
                se=statistics.stdev(scores)/math.sqrt(len(scores)),
                **{k:sum(r['outcome']==k for r in subset) for k in ('win','loss','draw')})
assert groups==read(raw/'aggregate.json')['groups']
comparisons = {}
for opponent in ('BenchMark','H4'):
    a,b = [groups[f'{model}/{opponent}/all'] for model in ('CpuCheckpoint','CpuShort')]
    delta,se = a['mean']-b['mean'],math.hypot(a['se'],b['se'])
    comparisons[opponent] = dict(delta=delta,combined_se=se,delta_in_se=delta/se,complete=True)
assert comparisons==read(raw/'aggregate.json')['comparisons']
analysis = dict(run=raw.name,kernel=meta['ref'],kaggle_version=meta['currentVersionNumber'],
    status='passed',matches=len(rows),errors=0,elapsed_seconds=summary['elapsed_seconds'],
    groups=groups,comparisons=comparisons,
    maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
    maximum_first_action_seconds=max(first),maximum_after_first_action_seconds=max(later),
    maximum_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
    note='長時間重みの改善を探索評価で確認。H4に対する優位・採用は未確定。独立追試が必要。')
extras = [notebook.name,'kernel-metadata.json','kernel-log.txt','kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()]+[source/name for name in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
out = HERE/'recovered'/raw.name
shutil.copytree(raw,out)
for name in extras:
    shutil.copy2(source/name,out/name)
record = dict(retrieved_on='2026-09-22',analysis=analysis,
    checks=['prepared Notebook AST matched','payload source tree and both checkpoint hashes matched',
            'generated CpuShort sources matched CpuCheckpoint','CPU environment and wheel manifest matched',
            'all 80 result files and metrics checked; balanced conditions verified',
            'means/sample SE/comparisons recomputed and matched aggregate'],
    sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
(out/'analysis.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps(analysis,ensure_ascii=False,indent=2))
