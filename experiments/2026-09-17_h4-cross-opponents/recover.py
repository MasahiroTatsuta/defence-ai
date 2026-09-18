"""取得済み相手変更実験を照合・保存。APIの署名URLは持ち込まない。"""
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

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
source=Path(sys.argv[1])
runs=list((source/'files').glob('h4_cross_*'))
assert len(runs)==1
raw=runs[0]
manifest=json.loads((raw/'manifest.json').read_text())
summary=json.loads((raw/'summary.json').read_text())
report=json.loads((raw/'cross_opponents.json').read_text())
progress=json.loads((raw/'screening_progress.json').read_text())
assert summary['status']=='complete' and summary['complete_main_matches']==600
assert len(summary['completed_blocks'])==15 and report['complete'] and progress['complete']
fixed=ROOT/'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4'
for label,hashes in manifest['condition_sha256'].items():
    for name,digest in hashes.items():
        assert hashlib.sha256((raw/label/name).read_bytes()).hexdigest()==digest
        assert (raw/label/name).read_bytes()==(fixed/name).read_bytes()
for name,digest in manifest['evaluation_sha256'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
for name,digest in manifest['baseline_sha256'].items():
    assert hashlib.sha256((ROOT/'Agents/RuleBasedV1'/name).read_bytes()).hexdigest()==digest
assert manifest['opponents']['A_benchmark']=='Agents/BenchMark'
assert manifest['opponents']['B_legacy']=='Agents/RuleBasedV1'
assert manifest['opponents']['C_mirror']==manifest['conditions']['A_benchmark']
def stats(rows):
    values=[m['scores'][m['color']] for m in rows]
    return dict(n=len(values),mean=statistics.mean(values),se=statistics.stdev(values)/math.sqrt(len(values)),
                outcomes=dict(Counter(m['outcome'] for m in rows)))
recomputed={}
for label in manifest['conditions']:
    rows=[]
    for path in sorted((raw/'chunks').glob(f'screening_*_{label}.json')):
        data=json.loads(path.read_text())
        assert data['args']['opponent_module_path']==manifest['opponents'][label]
        assert data['args']['myagent_module_path']==manifest['conditions'][label]
        block=data['matches']
        assert len(block)==40 and Counter(m['color'] for m in block)=={'Red':20,'Blue':20}
        rows.extend(block)
    assert len(rows)==200 and rows==progress['matches'][label]
    for m in rows:
        assert m['status']=='success' and not any(m.get(k) for k in ('crashed','error','red_error_message','blue_error_message'))
        assert all(math.isfinite(m['scores'][c]) for c in ('Red','Blue'))
        assert m['outcome'] in ('win','loss','draw')
    total=stats(rows)
    colors={c:stats([m for m in rows if m['color']==c]) for c in ('Red','Blue')}
    actual=report['results'][label]
    for a,b in [(total,actual['total'])]+[(colors[c],actual['by_color'][c]) for c in colors]:
        assert a['n']==b['n'] and a['outcomes']==b['outcomes']
        for field in ('mean','se'):assert math.isclose(a[field],b[field],abs_tol=1e-12)
    diff=colors['Red']['mean']-colors['Blue']['mean']
    se=math.hypot(colors['Red']['se'],colors['Blue']['se'])
    assert math.isclose(diff,actual['red_minus_blue'],abs_tol=1e-12)
    assert math.isclose(se,actual['color_difference_se'],abs_tol=1e-12)
    assert actual['color_diagnostic_flag']==(abs(diff)>3*se)
    if label=='C_mirror':
        assert actual['mirror_diagnostic_flag']==(abs(total['mean']-0.5)>3*total['se'])
    recomputed[label]=dict(total=total,by_color=colors)
paths=list(raw.glob('preflight/*/*/0/validation_results.json'))
assert len(paths)==6
for path in paths:
    data=json.loads(path.read_text())
    assert data['status']=='success' and len(data['details'])==1
    for d in data['details'].values():
        assert not any(d.get(k) for k in ('error','red_error_message','blue_error_message'))
        assert all(math.isfinite(d['scores'][c]) for c in ('Red','Blue'))
def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in json.loads(path.read_text())['cells'] if c['cell_type']=='code']
assert codes(source/'defence-ai.ipynb')==codes(ROOT/'kaggle_nb/notebooks/h4_cross_opponents.ipynb')
extras=['defence-ai.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json']
for p in [p for p in raw.rglob('*') if p.is_file()]+[source/n for n in extras]:
    assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()),p.name
out=HERE/'recovered'/raw.name
shutil.copytree(raw,out)
for name in extras:shutil.copy2(source/name,out/name)
record=dict(run=raw.name,retrieved_on='2026-09-18',
            kaggle_version=json.loads((source/'kernel-metadata.json').read_text())['currentVersionNumber'],
            elapsed_seconds=summary['elapsed_seconds_total'],recomputed=recomputed,
            checks=['600 matches and 6 preflights successful','all chunks match aggregate rows',
                    'scores, sample SE and diagnostic flags recomputed','opponent paths verified',
                    'all H4 copies match canonical bytes','policy/evaluation hashes and notebook AST verified'],
            sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob('*')) if p.is_file()})
(out/'recovery.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ('sha256','recomputed')},ensure_ascii=False,indent=2))
