"""次の案のための診断：長い試合の終盤の守り（新しい対戦0、判定に使わない）。
記録：W2探索540・W2追試720・Q1探索540・Q1追試720の合法記録 s1_legal（自軍側の deploy 行、3秒ごと）。
試合ごとに、終わりの時刻・勝敗、時間帯ごとの支援機と自軍護衛対象機の距離・残弾、侵入航跡（d2_reference.incoming）の有無と
50km以内に支援機がいるか、負け試合の最後の60秒の配置を集める。入力は合法観測だけ。"""
import json,lzma,math,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-11-24_q1-exploration/helpers'))
import d2_reference as d2
from s1_reference import is_escort_track
DIRS=['experiments/2026-11-23_w2-exploration','experiments/2026-11-23_w2-confirmation','experiments/2026-11-24_q1-exploration','experiments/2026-11-24_q1-confirmation']
H=lambda a,b:math.hypot(float(a[0])-float(b[0]),float(a[1])-float(b[1]))
def matches():
    for d in DIRS:
        for m in sorted((ROOT/d).glob('runs/*/job01/recovered/files/*/matches/*')):
            if (m/'s1_legal.jsonl.xz').exists():yield d,m
def one(d,m):
    card=json.loads((m/'card.json').read_text());chk=json.loads((m/'check.json').read_text())
    sides={}  # team -> list of (t, row)
    for line in lzma.open(m/'s1_legal.jsonl.xz'):
        r=json.loads(line)
        if r['kind']!='deploy' or not r.get('S1'):continue
        sides.setdefault(r['team'],[]).append(r)
    out=[]
    for team,rs in sides.items():
        # 自軍の側：Gブロックは腕の陣営、Hブロックは両陣営とも自軍の土台/腕
        frames=defaultdict(list)
        for r in rs:frames[round(float(r['input']['t']))].append(r)
        ts=sorted(frames);T=ts[-1]
        own_score=chk['scores'][team];result='win' if own_score>0.5 else ('draw' if own_score==0.5 else 'loss')
        series=[]
        for t in ts:
            r=frames[t][0];inp=r['input'];esc=inp['escort']['p'];strikers=r['decision'].get('strikers') or []
            fr=inp['friends'];sup=[f for f in fr if f['name'] not in strikers]
            enemies=inp['enemies']
            inc=[e for e in enemies if d2.incoming(e[0],e[1],esc)]
            near=[e for e in enemies if H(e[0],esc)<60000 and not is_escort_track(*e)]
            covered=[any(H(f['p'],e[0])<=d2.ENGAGE_RANGE_M for f in sup) for e in inc]
            series.append(dict(t=t,n_friends=len(fr),n_support=len(sup),
                sup_dist=sorted(H(f['p'],esc) for f in sup),sup_ammo=[f['ammo'] for f in sup],all_ammo=sum(f['ammo'] for f in fr),
                n_inc=len(inc),n_inc_uncovered=sum(1 for c in covered if not c),n_near=len(near),
                near_min=min((H(e[0],esc) for e in near),default=None),
                sup_x=[float(f['p'][0]) for f in sup],esc_x=float(esc[0])))
        out.append(dict(dir=d.split('/')[-1],card=card['card_id'],block=card['block'],variant=card['variant'] if card['block']=='G' or team==card['color'] else card['opponent'],
            opponent=card['opponent'] if card['block']=='G' else ('W2/D2 base' if team==card['color'] else card['variant']),team=team,
            own=(team==card['color']),T=T,result=result,end=chk['end_reason'],series=series[::5]+([series[-1]] if (len(series)-1)%5 else []),last=series[-20:]))
    return out
if __name__=='__main__':
    allm=[]
    for d,m in matches():
        for x in one(d,m):
            if x['block']=='G' and not x['own']:continue  # Gブロックの相手（B26/A25）の側は使わない
            allm.append(x)
    json.dump(allm,lzma.open(Path(__file__).with_name('series.json.xz'),'wt'))
    print(len(allm),'sides')
