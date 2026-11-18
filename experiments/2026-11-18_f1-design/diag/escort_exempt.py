"""例外（相手護衛かもしれない航跡には重ね撃ちを許す）の判定規則を、D0全160戦の両側（v1.2.0、真値は答え合わせ専用）で比べる。
真値：自軍の観測航跡が相手護衛の真の位置から1.5km以内。座標は自チーム系（相手系→自系は (x,y)→(-x,-y)）。背景診断のみ。"""
import collections,json,lzma,math
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];SRC=ROOT/'experiments/2026-11-13_mission-trace-diagnostic'
RULES={'S1 strict: 105-155km, alt 10000+-500m':lambda p:105000<=p[0]<=155000 and abs(-p[2]-10000)<=500,
       'loose alt: x>=95km, alt 8500-11500m':lambda p:p[0]>=95000 and 8500<=-p[2]<=11500,
       'band: 90-150km, |y|<=125km':lambda p:90000<=p[0]<=150000 and abs(p[1])<=125000,
       'F1 exemption: x>=90km':lambda p:p[0]>=90000}


def main():
    fr=defaultdict(lambda:defaultdict(dict))
    with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as f:
        for line in f:
            r=json.loads(line);fr[r['card_id']][r['t']][r['module']]=r
    for limit in (math.inf,60000.):
        conf={k:collections.Counter() for k in RULES}
        for card,T in fr.items():
            for t,mods in T.items():
                if len(mods)!=2:continue
                for me,op in (('SubmissionAgent','OpponentAgent'),('OpponentAgent','SubmissionAgent')):
                    a=mods[me];b=mods[op]
                    if not b['escort_alive']:continue
                    e=b['escort_pos'];e=(-e[0],-e[1],e[2])
                    near=min([math.hypot(f['p'][0]-e[0],f['p'][1]-e[1]) for f in a['fighters']] or [math.inf])
                    if near>limit:continue
                    for p in a['observed_enemies']:
                        truth=math.dist(p,e)<=1500
                        for k,rule in RULES.items():conf[k][(truth,rule(p))]+=1
        print('own fighter within %s of the enemy escort:'%('any distance' if limit==math.inf else '%d km'%(limit/1000)))
        for k,c in conf.items():
            tp=c[(True,True)];fp=c[(False,True)];fn=c[(True,False)]
            print(f'  {k:40s} recall {tp/(tp+fn):.4f} precision {tp/(tp+fp):.4f} (tp {tp} fp {fp} fn {fn})')


if __name__=='__main__':main()
