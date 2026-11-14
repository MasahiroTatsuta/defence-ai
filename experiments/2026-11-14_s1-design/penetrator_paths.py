"""突破に成功した機体の経路（D0のR0 80戦・両チーム記録の事後診断、新対戦0）。
各側で最初に相手護衛40km圏へ入った戦闘機について、中央線(x=0)通過時の横ずれ|y|、所要時間、平均速度、直線比、
到達までに相手側の観測航跡へ載っていた割合を数える。診断専用で提出Agentの入力には使わない。"""
import json,lzma,math,csv,statistics as st
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).parent;SRC=HERE.parent/'2026-11-13_mission-trace-diagnostic'
fr=defaultdict(lambda:defaultdict(dict))
with lzma.open(SRC/'all_team_frames.jsonl.xz','rt') as f:
    for line in f:
        r=json.loads(line)
        if '_R0' in r['card_id']:fr[r['card_id']][r['t']][r['module']]=r
meta={r['card_id']:r for r in csv.DictReader(open(SRC/'mission_cases.csv')) if r['module']=='SubmissionAgent'}
def hd(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
rows=[]
for card in fr:
    T=sorted(t for t in fr[card] if len(fr[card][t])==2)
    for me,op in(('SubmissionAgent','OpponentAgent'),('OpponentAgent','SubmissionAgent')):
        who=None;tr=None
        for t in T:
            a=fr[card][t][me];b=fr[card][t][op];e=b['escort_pos'];e=(-e[0],-e[1])
            c=[(hd(x['p'],e),x['id']) for x in a['fighters']]
            if c and min(c)[0]<=40000:who=min(c)[1];tr=t;break
        won=(meta[card]['result']=='Win')==(me=='SubmissionAgent')
        base=dict(card_id=card,side='us' if me=='SubmissionAgent' else 'them',side_won=won,reach40_s=tr)
        if who is None:rows.append(base);continue
        path=[];seenn=0;n=0;ycross=None;tcross=None
        for t in T:
            if t>tr:break
            a=fr[card][t][me];b=fr[card][t][op];p=next((x['p'] for x in a['fighters'] if x['id']==who),None)
            if p is None:continue
            path.append(p)
            if ycross is None and p[0]>=0:ycross=abs(p[1]);tcross=t
            if t>=tr-240:
                n+=1;q=(-p[0],-p[1],p[2])
                if any(math.dist(q,o)<=1500 for o in b['observed_enemies']):seenn+=1
        L=sum(hd(path[i],path[i+1]) for i in range(len(path)-1));D=hd(path[0],path[-1])
        e=fr[card][tr][op]['escort_pos']
        base.update(y_at_midline_km=ycross and ycross/1000,t_midline_s=tcross,max_abs_y_km=max(abs(p[1]) for p in path)/1000,path_km=L/1000,straight_ratio=L/D,
            mean_speed=L/tr,alt_mean_m=-st.mean(p[2] for p in path),escort_abs_y_at_reach_km=abs(e[1])/1000,tracked_by_defender_last240_frac=seenn/n if n else None)
        rows.append(base)
with open(HERE/'penetrator_paths.csv','w',newline='') as f:
    k=[];[k.append(x) for r in rows for x in r if x not in k];w=csv.DictWriter(f,fieldnames=k);w.writeheader();w.writerows(rows)
def q(v):
    v=sorted(x for x in v if x is not None);return dict(n=len(v),q1=round(v[len(v)//4],1),median=round(st.median(v),1),q3=round(v[3*len(v)//4],1)) if v else {}
out={}
for side in('us','them'):
    for won in(True,False):
        s=[r for r in rows if r['side']==side and r['side_won']==won];x=[r for r in s if r['reach40_s'] is not None]
        out[f'{side}_{"won" if won else "lost"}']=dict(cases=len(s),reached=len(x),**{k:q([r.get(k) for r in x]) for k in('reach40_s','t_midline_s','y_at_midline_km','max_abs_y_km','straight_ratio','mean_speed','alt_mean_m','tracked_by_defender_last240_frac')})
json.dump(out,open(HERE/'penetrator_paths.json','w'),indent=1);print(json.dumps(out,indent=1))
