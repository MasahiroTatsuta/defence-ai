"""S1診断：既存D0の全160戦フレーム（新対戦0）から、相手護衛への到達・撃墜と自軍護衛の喪失の時系列を両視点の物理位置で分解する。
位置は診断専用（両チームの記録を合わせた事後解析）。提出Agentの入力には使わない。座標：相手チーム系→自チーム系は(x,y)→(-x,-y)（観測航跡との照合で確認）。"""
import csv,json,lzma,math,statistics as st,sys
from collections import defaultdict
from pathlib import Path
SRC=Path(__file__).resolve().parents[1]/'2026-11-13_mission-trace-diagnostic'
fr=defaultdict(lambda:defaultdict(dict))
with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as f:
    for line in f:
        r=json.loads(line);fr[r['card_id']][r['t']][r['module']]=r
meta={r['card_id']:r for r in csv.DictReader(open(SRC/'mission_cases.csv')) if r['module']=='SubmissionAgent'}
def h(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def side(card,me,op):
    T=sorted(t for t in fr[card] if me in fr[card][t] and op in fr[card][t]);o={}
    def first(cond):
        return next((t for t in T if cond(fr[card][t][me],fr[card][t][op])),None)
    def mind(a,b):  # my alive fighters to op escort (my frame)
        e=b['escort_pos'];e=(-e[0],-e[1]);ds=[h(x['p'],e) for x in a['fighters']]
        return min(ds) if ds else math.inf
    for km in (100,60,40,20):o[f'reach{km}_s']=first(lambda a,b:b['escort_alive'] and mind(a,b)<=km*1000)
    o['enemy_escort_dead_s']=first(lambda a,b:not b['escort_alive'])
    o['own_escort_dead_s']=first(lambda a,b:not a['escort_alive'])
    o['first_own_fighter_loss_s']=first(lambda a,b:a['alive_fighters']<4)
    o['first_enemy_fighter_loss_s']=first(lambda a,b:b['alive_fighters']<4)
    last=fr[card][T[-1]];o['last_t']=T[-1]
    o['final_own_fighters']=last[me]['alive_fighters'];o['final_enemy_fighters']=last[op]['alive_fighters']
    o['fighters_at_reach40']=fr[card][o['reach40_s']][me]['alive_fighters'] if o['reach40_s'] is not None else None
    # 突破の遅れ：40km到達までの最近接距離の推移（中央値）
    o['min_dist_to_enemy_escort_m']=min(mind(fr[card][t][me],fr[card][t][op]) for t in T if fr[card][t][op]['escort_alive'])
    return o
rows=[]
for card,m in meta.items():
    us=side(card,'SubmissionAgent','OpponentAgent');them=side(card,'OpponentAgent','SubmissionAgent')
    rows.append(dict(card_id=card,variant=m['variant'],opponent=m['opponent'],color=m['color'],seed=m['seed'],result=m['result'],duration_s=float(m['duration_s']),
        **{'our_'+k:v for k,v in us.items()},**{'their_'+k:v for k,v in them.items()}))
with open('reach_cases.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def q(v):
    v=sorted(x for x in v if x is not None);return dict(n=len(v),median=st.median(v) if v else None,q1=v[len(v)//4] if v else None,q3=v[3*len(v)//4] if v else None)
summary={}
for var in ('R0','SwitchResidual'):
    for res in ('Win','Lose'):
        s=[r for r in rows if r['variant']==var and r['result']==res]
        if not s:continue
        summary[f'{var}_{res}']=dict(cases=len(s),
          end_by_enemy_escort_dead=sum(r['our_enemy_escort_dead_s'] is not None for r in s),
          end_by_own_escort_dead=sum(r['our_own_escort_dead_s'] is not None for r in s),
          our_reach100=q([r['our_reach100_s'] for r in s]),our_reach40=q([r['our_reach40_s'] for r in s]),
          their_reach100=q([r['their_reach100_s'] for r in s]),their_reach40=q([r['their_reach40_s'] for r in s]),
          our_never_reach40=sum(r['our_reach40_s'] is None for r in s),their_never_reach40=sum(r['their_reach40_s'] is None for r in s),
          we_reach40_first=sum(r['our_reach40_s'] is not None and (r['their_reach40_s'] is None or r['our_reach40_s']<r['their_reach40_s']) for r in s),
          our_fighters_at_reach40=q([r['our_fighters_at_reach40'] for r in s]),
          our_min_dist_km=q([r['our_min_dist_to_enemy_escort_m']/1000 for r in s]),
          reach40_to_kill_s=q([r['our_enemy_escort_dead_s']-r['our_reach40_s'] for r in s if r['our_enemy_escort_dead_s'] is not None and r['our_reach40_s'] is not None]),
          their_reach40_to_kill_s=q([r['our_own_escort_dead_s']-r['their_reach40_s'] for r in s if r['our_own_escort_dead_s'] is not None and r['their_reach40_s'] is not None]),
          duration=q([r['duration_s'] for r in s]))
json.dump(summary,open('summary.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(summary,indent=1,ensure_ascii=False))
