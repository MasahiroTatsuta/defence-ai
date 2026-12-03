"""V1の補助診断（判断に使わない）：こちらの合法入力のtrace（s1_legal.jsonl.xz）から、1秒ごとの相手がこちらの護衛へどう近づくかを試合ごとに数える。
チーム座標（こちらの陣は x<0、相手の陣は x>0）。護衛との距離は水平距離。
出力：最初に相手の航跡が護衛の60km・40km以内に入った時刻、その時刻にいちばん護衛に近いこちらの戦闘機の距離と高度、
試合の最後の観測で護衛60km以内にいた相手の航跡の数、こちらの戦闘機の高度の中央値（180秒以降）。"""
import json,lzma,math,statistics as st,sys
from pathlib import Path


def h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])


def match_trace(dest):
    rows=[json.loads(l) for l in lzma.open(Path(dest)/'s1_legal.jsonl.xz')]
    by_t={}
    for r in rows:
        i=r['input'];by_t.setdefault(i['t'],[]).append(i)
    out=dict(first_within={},guard_at_first={},last_t=max(by_t),enemies_near_escort_at_end=None,own_alt_median_after_180=None)
    alts=[]
    for t in sorted(by_t):
        snaps=by_t[t];esc=snaps[0]['escort']['p']
        enemies=[e[0] for s in snaps for e in s['enemies']]
        friends={f['name']:f for s in snaps for f in s['friends']}
        if t>=180:alts+=[-f['p'][2] for f in friends.values()]
        for r_km in (60,40):
            if r_km not in out['first_within'] and any(h(e,esc)<=r_km*1000 for e in enemies):
                out['first_within'][r_km]=t
                near=min(friends.values(),key=lambda f:h(f['p'],esc))
                out['guard_at_first'][r_km]=dict(distance_km=h(near['p'],esc)/1000,altitude_m=-near['p'][2],ammo=near['ammo'])
        out['enemies_near_escort_at_end']=len({(round(e[0]),round(e[1])) for e in enemies if h(e,esc)<=60000})
    out['own_alt_median_after_180']=st.median(alts) if alts else None
    return out


if __name__=='__main__':
    for d in sys.argv[1:]:print(Path(d).name,json.dumps(match_trace(d)))
