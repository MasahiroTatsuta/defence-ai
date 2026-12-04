"""V3 のカード（experiments/2026-12-05_v3-design/design.md 3章、初回POST前に固定）。段階は stage.py。
監査・予約済みのseed（unit u ごとに1つ）だけを使う。job j は unit 2j・2j+1 の16戦：各unit s_u × {L2,G2H,T1,L1H} × {赤,青}、相手はBMRだけ。
先頭job（screen_0）の全回収・検査に合格してから残りを最大5並列。再試行は2jobまで。"""
import json
from common import HERE,ROOT,read,sha
from stage import PHASE,UNITS,JOBS,PREVIOUS
ARMS=('L2','G2H','T1','L1H')
OPPONENT='BMR'
PER_JOB=UNITS//JOBS


def cards(j,units,seeds):
    out=[]
    for u in units:
        for c in ('Red','Blue'):
            for v in ARMS:
                out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_V_{OPPONENT}_{c}_{v}_normal',phase=PHASE,block='V',job=j,unit=u,slot='S',seed_slot=f'S{u:02d}',
                                opponent=OPPONENT,color=c,variant=v,mode='normal',seed=seeds[u]))
    assert len(out)==8*len(units)==len({x['card_id'] for x in out})
    return out


def build_jobs(ranges):
    s=ranges[PHASE];assert len(s)==len(set(s))==UNITS==PER_JOB*JOBS and PER_JOB==2
    common=dict(phase=PHASE,session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[]
    for j in range(JOBS):
        units=[PER_JOB*j+k for k in range(PER_JOB)]
        jobs.append(dict(id=f'{PHASE}_{j}',index=j,units=units,seeds=[dict(unit=u,s=s[u]) for u in units],requires=[] if j==0 else [f'{PHASE}_0'],cards=cards(j,units,s),**common))
    return jobs


def plan():
    b=read(HERE/'v3_seed_binding.json');assert b['status']=='audited_reserved'
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    jobs=build_jobs(b['reserved_ranges'])
    return dict(status=f'prepared_V3_{PHASE}{8*UNITS}',jobs=jobs,matches=8*UNITS,units=UNITS,max_parallel=5,max_retries=2,
        completion_status=f'V3_{PHASE}{8*UNITS}_all_recovered_verified',v3_seed_binding_SHA256=sha(HERE/'v3_seed_binding.json'),
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        performance_samples_added=0,criterion="analyze.py → experiments/2026-12-05_v3-design/judge.py judge(records, mechanism) (design.md section 3, fixed 2026-12-05 before the first POST)")


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
