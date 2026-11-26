"""L1探索540の記録で、攻めの遅れを測る（新しい対戦0、判定に使わない）。Gブロックの同じseed・相手・色の組でQ1とL1を比べる。
- 相手護衛への最初の発射（自軍の行で launch_flag が立ち、targetの航跡が相手護衛と識別できる）の時刻と撃ち手（突破役／支援機／守り役）
- 試合の終わりの生存数、終了時刻
入力は合法記録 s1_legal（提出側の陣営）と validation_results だけ。"""
import json,lzma,statistics as st,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'experiments/2026-11-26_l1-exploration'
sys.path.insert(0,str(E/'helpers'))
from s1_reference import is_escort_track
def rows(p):
    with lzma.open(p,'rt') as f:
        for l in f:yield json.loads(l)
out={}
for acc in sorted((E/'accepted').glob('*.json')):
    a=json.loads(acc.read_text())
    for c in a['checks']:
        card=c['card']
        if card['block']!='G':continue
        m=Path(a['output_root'])/'matches'/card['card_id'];d=json.loads((m/'0/validation_results.json').read_text())['details']['0']
        first=None;who=None;esc_shots=Counter();guard_names=set()
        for r in rows(m/'s1_legal.jsonl.xz'):
            s=r['input'];dec=r['decision'];k=r['applied_action']['target']
            l1=dec.get('l1') or {}
            if l1.get('guard'):guard_names.add((s['t']//60,l1['guard']))
            if not r.get('launch_flag') or k<1 or k>len(s['enemies']):continue
            p,v=s['enemies'][k-1]
            if not is_escort_track(tuple(p),tuple(v)):continue
            role='striker' if dec.get('strikers') and s['own'] in dec['strikers'] else ('guard' if l1.get('guard')==s['own'] else 'support')
            esc_shots[role]+=1
            if first is None:first=s['t'];who=role
        own=card['color']
        out[(card['unit'],card['opponent'],own,card['variant'])]=dict(score=c['scores'][own],t=d['diagnostics']['spent_time'],first_escort_shot=first,first_by=who,escort_shot_rows=dict(esc_shots),alive=d['numAlives'])
pairs=[(k,out[k],out[k[:3]+('Q1',)]) for k in out if k[3]=='L1']
res=lambda x:'W' if x['score']>.5 else 'L' if x['score']<.5 else 'D'
summary={}
for label,sel in (('all',lambda q,l:True),('Q1_win_L1_loss',lambda q,l:res(q)=='W' and res(l)=='L'),('both_win',lambda q,l:res(q)=='W' and res(l)=='W')):
    xs=[(q,l) for _,l,q in pairs if sel(q,l)]
    fq=[q['first_escort_shot'] for q,l in xs if q['first_escort_shot'] is not None];fl=[l['first_escort_shot'] for q,l in xs if l['first_escort_shot'] is not None]
    dd=[l['first_escort_shot']-q['first_escort_shot'] for q,l in xs if q['first_escort_shot'] is not None and l['first_escort_shot'] is not None]
    by=lambda v:dict(Counter(x['first_by'] for x in [q if v=='Q1' else l for q,l in xs]))
    tot=lambda v:dict(sum((Counter((q if v=='Q1' else l)['escort_shot_rows']) for q,l in xs),Counter()))
    summary[label]=dict(pairs=len(xs),first_escort_shot_median=dict(Q1=st.median(fq) if fq else None,L1=st.median(fl) if fl else None),
        paired_delay_median=st.median(dd) if dd else None,paired_delay_mean=st.mean(dd) if dd else None,no_escort_shot=dict(Q1=sum(q['first_escort_shot'] is None for q,l in xs),L1=sum(l['first_escort_shot'] is None for q,l in xs)),
        first_by=dict(Q1=by('Q1'),L1=by('L1')),escort_shot_rows=dict(Q1=tot('Q1'),L1=tot('L1')),end_time_median=dict(Q1=st.median(q['t'] for q,l in xs),L1=st.median(l['t'] for q,l in xs)) if xs else None)
(Path(__file__).parent/'offense_delay.json').write_text(json.dumps(summary,indent=1)+'\n');print(json.dumps(summary,indent=1))
