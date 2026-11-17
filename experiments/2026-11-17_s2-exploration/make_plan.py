"""S2探索720のカード（design.md 3-3、初回POST前に固定）。監査・予約済みの探索seed 40個（s_j と u_j）だけを使う。
job j（0〜19）は36戦：
- Gブロック20戦：s_j × {B26, A25} × {赤, 青} × {S1a, S2a, S2b, S2c, S2d}
- Hブロック16戦：{s_j, u_j} × {S2a, S2b, S2c, S2d} × {赤, 青}、相手S1a
先頭job（exploration_0）の全回収・検査に合格してから残り19jobを最大5並列。再試行は2jobまで（design.md 4章）。
腕の構成はnative18の判定（experiments/2026-11-17_s2-native/analysis.json の explore_4_arms）に従う。"""
import json
from common import HERE,ROOT,read,sha
ARMS=('S2a','S2b','S2c','S2d');COLORS=('Red','Blue');G_OPPONENTS=('B26','A25');JOBS=20
NATIVE=ROOT/'experiments/2026-11-17_s2-native'


def cards(j,s,u):
    out=[]
    for o in G_OPPONENTS:
        for c in COLORS:
            for v in ('S1a',)+ARMS:
                out.append(dict(card_id=f'exploration_J{j:02d}_G_S_{o}_{c}_{v}_normal',phase='exploration',block='G',job=j,seed_slot=f'S{j:02d}',opponent=o,color=c,variant=v,mode='normal',seed=s))
    for slot,seed in (('S',s),('U',u)):
        for v in ARMS:
            for c in COLORS:
                out.append(dict(card_id=f'exploration_J{j:02d}_H_{slot}_S1a_{c}_{v}_normal',phase='exploration',block='H',job=j,seed_slot=f'{slot}{j:02d}',opponent='S1a',color=c,variant=v,mode='normal',seed=seed))
    assert len(out)==36==len({x['card_id'] for x in out})
    return out


def plan():
    b=read(HERE/'s2_seed_binding.json');assert b['status']=='audited_reserved' and sha(HERE/'s2_seed_binding.json')==sha(NATIVE/'s2_seed_binding.json')
    native=read(NATIVE/'analysis.json');assert native['verdict']=='explore_4_arms' and native['exploration_arms']==list(ARMS)
    s=b['reserved_ranges']['exploration_s'];u=b['reserved_ranges']['exploration_u'];assert len(s)==len(u)==JOBS and len(set(s+u))==2*JOBS
    common=dict(phase='exploration',session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[dict(id=f'exploration_{j}',index=j,seeds=dict(s=s[j],u=u[j]),requires=[] if j==0 else ['exploration_0'],cards=cards(j,s[j],u[j]),**common) for j in range(JOBS)]
    assert sum(len(x['cards']) for x in jobs)==720
    return dict(status='prepared_S2_exploration720',jobs=jobs,matches=720,arms=list(ARMS),max_parallel=5,max_retries=2,completion_status='S2_exploration720_all_recovered_verified',
        s2_seed_binding_SHA256=sha(HERE/'s2_seed_binding.json'),native_gate=dict(path='experiments/2026-11-17_s2-native/analysis.json',SHA256=sha(NATIVE/'analysis.json'),verdict=native['verdict']),
        performance_samples_added=0,criterion='analyze.py → experiments/2026-11-16_s2-design/judge.py judge_exploration (design.md 3-3, fixed 2026-11-16 before first POST)')


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
