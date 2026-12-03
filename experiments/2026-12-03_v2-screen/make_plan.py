"""V2 のカード（experiments/2026-12-03_v2-design/design.md 3章、初回POST前に固定）。段階は stage.py。
監査・予約済みのseed（unit u ごとに1つ）だけを使う。unit u＝job u の28戦：s_u × {R0,S1a,Q1,E1,S3,L1,S3G} × {HS3,HK2} × {赤,青}。
先頭job（screen_0）の全回収・検査に合格してから残りを最大5並列。再試行は2jobまで。"""
import json
from common import HERE,ROOT,read,sha
from stage import PHASE,UNITS,JOBS,PREVIOUS
ARMS=('R0','S1a','Q1','E1','S3','L1','S3G')
OPPONENTS=('HS3','HK2')
PER_JOB=len(ARMS)*len(OPPONENTS)*2


def cards(j,seed):
    out=[]
    for o in OPPONENTS:
        for c in ('Red','Blue'):
            for v in ARMS:
                out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{j:02d}_W_{o}_{c}_{v}_normal',phase=PHASE,block='W',job=j,unit=j,slot='S',seed_slot=f'S{j:02d}',
                                opponent=o,color=c,variant=v,mode='normal',seed=seed))
    assert len(out)==PER_JOB==28==len({x['card_id'] for x in out})
    return out


def build_jobs(ranges):
    s=ranges[PHASE];assert len(s)==len(set(s))==UNITS==JOBS
    common=dict(phase=PHASE,session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    return [dict(id=f'{PHASE}_{j}',index=j,units=[j],seeds=[dict(unit=j,s=s[j])],requires=[] if j==0 else [f'{PHASE}_0'],cards=cards(j,s[j]),**common) for j in range(JOBS)]


def plan():
    b=read(HERE/'v2_seed_binding.json');assert b['status']=='audited_reserved'
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    jobs=build_jobs(b['reserved_ranges'])
    return dict(status=f'prepared_V2_{PHASE}{PER_JOB*UNITS}',jobs=jobs,matches=PER_JOB*UNITS,units=UNITS,max_parallel=5,max_retries=2,
        completion_status=f'V2_{PHASE}{PER_JOB*UNITS}_all_recovered_verified',v2_seed_binding_SHA256=sha(HERE/'v2_seed_binding.json'),
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        performance_samples_added=0,criterion="analyze.py → experiments/2026-12-03_v2-design/judge.py judge(records) (design.md section 4, fixed 2026-12-03 before the first POST)")


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
