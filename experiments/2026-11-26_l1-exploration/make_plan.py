"""L1 探索・独立追試のカード（experiments/2026-11-25_l1-design/design.md 5章、初回POST前に固定）。段階は stage.py。
監査・予約済みのseed（unit u ごとに s_u と u_u）だけを使う。unit u は12戦：
- Gブロック8戦：s_u × {B26, A25} × {赤, 青} × {Q1, L1}
- Hブロック4戦：{s_u, u_u} × {赤, 青}、L1が相手Q1と対戦
job j は unit 3j〜3j+2 の36戦。先頭job（<段階>_0）の全回収・検査に合格してから残りを最大5並列。再試行は2jobまで。
前の段階の判定（stage.PREVIOUS）が許す値のときだけ作る。"""
import json
from common import HERE,ROOT,read,sha
from stage import PHASE,UNITS,JOBS,PREVIOUS


def cards(j,units):
    out=[]
    for u,s,w in units:
        for o in ('B26','A25'):
            for c in ('Red','Blue'):
                for v in ('Q1','L1'):
                    out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_G_S_{o}_{c}_{v}_normal',phase=PHASE,block='G',job=j,unit=u,slot='S',seed_slot=f'S{u:02d}',
                                    opponent=o,color=c,variant=v,mode='normal',seed=s))
        for slot,seed in (('S',s),('U',w)):
            for c in ('Red','Blue'):
                out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_H_{slot}_Q1_{c}_L1_normal',phase=PHASE,block='H',job=j,unit=u,slot=slot,seed_slot=f'{slot}{u:02d}',
                                opponent='Q1',color=c,variant='L1',mode='normal',seed=seed))
    assert len(out)==36==len({x['card_id'] for x in out})
    return out


def build_jobs(ranges):
    s=ranges[PHASE+'_s'];w=ranges[PHASE+'_u'];assert len(s)==len(w)==UNITS and len(set(s+w))==2*UNITS and UNITS==3*JOBS
    common=dict(phase=PHASE,session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[]
    for j in range(JOBS):
        units=[(u,s[u],w[u]) for u in (3*j,3*j+1,3*j+2)]
        jobs.append(dict(id=f'{PHASE}_{j}',index=j,units=[u for u,_,_ in units],seeds=[dict(unit=u,s=a,u=z) for u,a,z in units],
                         requires=[] if j==0 else [f'{PHASE}_0'],cards=cards(j,units),**common))
    assert sum(len(x['cards']) for x in jobs)==12*UNITS
    return jobs


def plan():
    b=read(HERE/'l1_seed_binding.json');assert b['status']=='audited_reserved'
    if PHASE=='confirmation':assert sha(HERE/'l1_seed_binding.json')==sha(ROOT/'experiments/2026-11-26_l1-exploration/l1_seed_binding.json')
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    jobs=build_jobs(b['reserved_ranges'])
    return dict(status=f'prepared_L1_{PHASE}{12*UNITS}',jobs=jobs,matches=12*UNITS,units=UNITS,max_parallel=5,max_retries=2,
        completion_status=f'L1_{PHASE}{12*UNITS}_all_recovered_verified',l1_seed_binding_SHA256=sha(HERE/'l1_seed_binding.json'),
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        performance_samples_added=0,criterion=f"analyze.py → experiments/2026-11-25_l1-design/judge.py judge_stage(records, '{PHASE}', ...) (design.md section 5, fixed 2026-11-26 before the first POST)")


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
