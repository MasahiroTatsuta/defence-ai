"""v1.2.0のS1a（S2探索720の全回収・検査済みGブロック80戦）と各腕の得点の内訳：発射数・命中数・命中率・勝ちの点、
負けた試合の弾切れ、重ね撃ちの割合（合法記録の位置照合による推定）。背景診断のみ、新対戦0。"""
import collections,glob,json,lzma,math,statistics as st,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];S2=ROOT/'experiments/2026-11-17_s2-exploration'
sys.path.insert(0,str(S2/'helpers'))
from s1_reference import is_escort_track


def load():
    rows=[]
    for acc in sorted(glob.glob(str(S2/'accepted/*.json'))):
        r=json.loads(Path(acc).read_text());root=Path(r['output_root'])
        assert r['status']=='all_raw_independently_verified'
        for c in r['checks']:
            card=c['card'];d=json.loads((root/'matches'/card['card_id']/'0/validation_results.json').read_text())['details']['0']
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            rows.append(dict(card=card,dir=root/'matches'/card['card_id'],score=c['scores'][own],launch=g['launched_missiles'][own],hit=g['hit_counts'][own],
                             olaunch=g['launched_missiles'][opp],ohit=g['hit_counts'][opp],bonus=g['time_bonus']))
    return rows


def main():
    rows=load()
    for block,arms in (('G',('S1a','S2a','S2b','S2c','S2d')),('H',('S2a','S2b','S2c','S2d'))):
        for arm in arms:
            s=[r for r in rows if r['card']['block']==block and r['card']['variant']==arm];w=[r for r in s if r['score']>.5]
            print(f'{block} {arm}: n {len(s)} wins {len(w)} mean {st.mean(r["score"] for r in s):.3f} | in wins: launches {st.mean(r["launch"] for r in w):.2f} '
                  f'hits {st.mean(r["hit"] for r in w):.2f} hit rate {st.mean(r["hit"]/r["launch"] if r["launch"] else 0 for r in w):.3f} win score {st.mean(r["score"] for r in w):.3f}')
    # S1aの弾の残り方と、重ね撃ち（推定）
    s1a=[r for r in rows if r['card']['block']=='G' and r['card']['variant']=='S1a'];tot=collections.Counter();ammo={'win':[],'loss':[]}
    for r in s1a:
        recs=sorted((json.loads(l) for l in lzma.open(r['dir']/'s1_legal.jsonl.xz','rt')),key=lambda x:(x['input']['t'],x['agent']))
        last=max(x['input']['t'] for x in recs);fin=[x for x in recs if x['input']['t']==last][0]['input']['friends']
        key='win' if r['score']>.5 else 'loss' if r['score']<.5 else None
        if key:ammo[key].append((len(fin),sum(f['ammo'] for f in fin)))
        last_ammo={};last_cmd={};launches=[]
        for x in recs:
            s=x['input'];me=next(f for f in s['friends'] if f['name']==s['own'])
            if s['own'] in last_ammo and me['ammo']<last_ammo[s['own']] and s['own'] in last_cmd:
                launches+= [last_cmd[s['own']]]*(last_ammo[s['own']]-me['ammo'])
            last_ammo[s['own']]=me['ammo'];ti=x['applied_action']['target']-1
            if x['launch_flag'] and 0<=ti<len(s['enemies']):
                p,v=s['enemies'][ti];last_cmd[s['own']]=(s['t'],p,v,is_escort_track(p,v))
        for i,(t,p,v,esc) in enumerate(launches):
            prev=[L for L in launches[:i] if 0<t-L[0]<=45 and L[3]==esc and math.dist([L[1][k]+L[2][k]*(t-L[0]) for k in range(3)],p)<5000]
            tot[('escort' if esc else 'fighter','follow' if prev else 'first')]+=1
    for key,v in ammo.items():
        print(f'S1a {key}: {len(v)} matches, alive fighters with zero team ammo at the end {sum(a>0 and m==0 for a,m in v)}, '
              f'mean team ammo left {st.mean(m for a,m in v):.1f}')
    f=tot[('fighter','follow')]/(tot[('fighter','follow')]+tot[('fighter','first')]);e=tot[('escort','follow')]/(tot[('escort','follow')]+tot[('escort','first')])
    print(f'S1a launches (ammo decrease matched to the last launch command): {dict(tot)}; follow-up share fighter {f:.2f} escort {e:.2f}'
          ' (follow-up = same kind of target within 5 km of an earlier launch target extrapolated, within 45 s; approximate)')


if __name__=='__main__':main()
