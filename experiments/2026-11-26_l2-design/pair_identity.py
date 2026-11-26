"""L2設計の記録3：Gブロックの同じseed・相手・色の組は、規則が初めて行動を変えるまで同じ試合か（新しい対戦0、判定に使わない）。
Q1探索・追試の G（Q1とW2）全420組で、合法記録の行（input・nn_action）が最初に食い違う時刻と、Q1の差し替え（q1 applied）が最初に出た時刻を比べる。
食い違いが最初の差し替えより前なら、規則以外の原因（非決定性）で試合が分かれている。出力 pair_identity.json。"""
import json,lzma,glob
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def rows(m):
    return [r for r in map(json.loads,lzma.open(m/'s1_legal.jsonl.xz')) if r['kind']=='deploy']
out=dict(pairs=0,never_diverged=0,diverged_before_first_change=0,examples=[])
for d in ('2026-11-24_q1-exploration','2026-11-24_q1-confirmation'):
    for qm in sorted((ROOT/'experiments'/d).glob('runs/*/job01/recovered/files/*/matches/*_G_S_*_Q1_normal')):
        wm=qm.with_name(qm.name.replace('_Q1_normal','_W2_normal'))
        a,b=rows(qm),rows(wm);out['pairs']+=1
        fq=next((r['input']['t'] for r in a if (r['decision'].get('q1') or {}).get('applied') and r['applied_action']!=r['nn_action']),None)
        fd=next((x['input']['t'] for x,y in zip(a,b) if x['input']!=y['input'] or x['nn_action']!=y['nn_action']),None)
        if fd is None and len(a)==len(b):out['never_diverged']+=1;continue
        if fd is None:fd=min(len(a),len(b))
        if fq is None or fd<fq:
            out['diverged_before_first_change']+=1;out['examples'].append(dict(match=qm.name,first_diff_t=fd,first_q1_change_t=fq))
(Path(__file__).with_name('pair_identity.json')).write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
