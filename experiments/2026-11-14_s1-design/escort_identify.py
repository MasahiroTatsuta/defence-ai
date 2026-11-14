"""S1設計の前提確認（新対戦0）。D0の両チーム記録を事後に重ねて、
(1) 自軍の観測航跡に相手護衛が現れる時刻と距離、(2) 公開ルール（相手護衛は東西120km線の周囲・高度10000mを周回）だけを使う
位置規則で相手護衛の航跡を見分けられるか、(3) 相手護衛が見えているのに近づいていない時間、を数える。
真の相手護衛位置は採点（診断）専用で、提出Agentの入力には使わない。座標：相手系→自系は(x,y)→(-x,-y)。"""
import json,lzma,math,statistics as st,csv
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).parent;SRC=HERE.parent/'2026-11-13_mission-trace-diagnostic'
fr=defaultdict(lambda:defaultdict(dict))
with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as f:
    for line in f:
        r=json.loads(line);fr[r['card_id']][r['t']][r['module']]=r
meta={r['card_id']:r for r in csv.DictReader(open(SRC/'mission_cases.csv')) if r['module']=='SubmissionAgent'}
reach={r['card_id']:r for r in csv.DictReader(open(HERE.parent/'2026-11-14_s1-reach-diagnostic'/'reach_cases.csv'))}
def rule(p,xtol=8000,ztol=300):  # 公開ルールだけの位置規則（自チーム系：相手護衛は x=+120km±5km、高度10000m）
    return abs(p[0]-120000)<=xtol and abs(p[2]+10000)<=ztol and abs(p[1])<=110000
def q(v):
    v=sorted(x for x in v if x is not None)
    return dict(n=len(v),median=st.median(v),q1=v[len(v)//4],q3=v[3*len(v)//4],min=v[0],max=v[-1]) if v else dict(n=0)
conf=defaultdict(int);err=[];rows=[]
for card,m in meta.items():
    T=sorted(t for t in fr[card] if len(fr[card][t])==2)
    first=None;first_rule=None;seen=0;seen_far=0;alive_T=0;d_first=None;maxx=[]
    for t in T:
        a=fr[card][t]['SubmissionAgent'];b=fr[card][t]['OpponentAgent']
        e=b['escort_pos'];e=(-e[0],-e[1],e[2])
        ds=[math.hypot(x['p'][0]-e[0],x['p'][1]-e[1]) for x in a['fighters']]
        near=min(ds) if ds else None
        hit=False
        for p in a['observed_enemies']:
            d=math.dist(p,e);truth=d<=1500;pred=rule(p)
            conf[(truth,pred)]+=1
            if truth:err.append(d);hit=True
            if pred and first_rule is None:first_rule=t
        alive_T+=1
        if hit:
            seen+=1
            if near is not None and near>60000:seen_far+=1
            if first is None:first=t;d_first=near
    rows.append(dict(card_id=card,variant=m['variant'],opponent=m['opponent'],color=m['color'],result=m['result'],
        first_escort_track_s=first,first_rule_track_s=first_rule,nearest_own_at_first_m=d_first,
        tracked_frac=seen/alive_T,tracked_while_over60km_frac=seen_far/alive_T,frames=alive_T,
        our_reach40_s=reach[card]['our_reach40_s'] or None,their_reach40_s=reach[card]['their_reach40_s'] or None))
with open(HERE/'escort_track_cases.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
out={'position_rule':'|x-120km|<=8km and |alt-10000m|<=300m and |y|<=110km (own team frame, public rule only)',
 'confusion_all160':{f'truth={k[0]},rule={k[1]}':v for k,v in sorted(conf.items())},
 'match_error_m':q(err)}
tp=conf[(True,True)];fp=conf[(False,True)];fn=conf[(True,False)]
out['precision']=tp/(tp+fp) if tp+fp else None;out['recall']=tp/(tp+fn) if tp+fn else None
for var in('R0','SwitchResidual'):
    for res in('Win','Lose'):
        s=[r for r in rows if r['variant']==var and r['result']==res]
        out[f'{var}_{res}']=dict(cases=len(s),never_tracked=sum(r['first_escort_track_s'] is None for r in s),
          first_track_s=q([r['first_escort_track_s'] for r in s]),nearest_own_at_first_km=q([r['nearest_own_at_first_m']/1000 for r in s if r['nearest_own_at_first_m'] is not None]),
          tracked_frac=q([r['tracked_frac'] for r in s]),tracked_while_over60km_frac=q([r['tracked_while_over60km_frac'] for r in s]))
s=[r for r in rows if r['variant']=='R0' and r['result']=='Lose' and not r['our_reach40_s']]
out['R0_only_them_losses']=dict(cases=len(s),never_tracked=sum(r['first_escort_track_s'] is None for r in s),
    first_track_s=q([r['first_escort_track_s'] for r in s]),their_reach40_s=q([float(r['their_reach40_s']) for r in s if r['their_reach40_s']]),
    lead_s_track_before_their_reach=q([float(r['their_reach40_s'])-r['first_escort_track_s'] for r in s if r['their_reach40_s'] and r['first_escort_track_s'] is not None]),
    tracked_frac=q([r['tracked_frac'] for r in s]))
json.dump(out,open(HERE/'escort_identify.json','w'),indent=1,ensure_ascii=False);print(json.dumps(out,indent=1,ensure_ascii=False))
