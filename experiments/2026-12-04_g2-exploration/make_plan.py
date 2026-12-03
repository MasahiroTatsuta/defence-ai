"""G2 探索・独立追試のカード（experiments/2026-12-03_g2-design/design.md 4章、初回POST前に固定）。段階は stage.py。土台・候補・速攻型の相手は g2_config.json。
監査・予約済みのseed（unit u ごとに s_u と u_u）だけを使う。unit u は18戦：
- Gブロック16戦：{土台, 候補} × {速攻型（2つなら s_u、1つならその相手を s_u と u_u）, B26, A25（s_u）} × {赤, 青}
- Hブロック2戦：s_u × {赤, 青}、候補が土台と対戦
job j は unit 2j・2j+1 の36戦。先頭job（<段階>_0）の全回収・検査に合格してから残りを最大5並列。再試行は2jobまで。
前の段階の判定（stage.PREVIOUS）が許す値のときだけ作る。"""
import json
from common import HERE,ROOT,read,sha
from stage import PHASE,UNITS,JOBS,PREVIOUS


def config():
    c=read(HERE/'g2_config.json');assert c['status']=='decided_from_V2'
    return c


def cards(j,units,cfg):
    out=[];hunter_slots=('S',) if len(cfg['hunters'])==2 else ('S','U')
    for u,s,w in units:
        seeds={'S':s,'U':w}
        for o in tuple(cfg['hunters'])+('B26','A25'):
            for slot in (hunter_slots if o in cfg['hunters'] else ('S',)):
                for c in ('Red','Blue'):
                    for v in (cfg['base'],cfg['cand']):
                        out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_G_{slot}_{o}_{c}_{v}_normal',phase=PHASE,block='G',job=j,unit=u,slot=slot,seed_slot=f'{slot}{u:02d}',
                                        opponent=o,color=c,variant=v,mode='normal',seed=seeds[slot]))
        for c in ('Red','Blue'):
            out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_H_S_{cfg["base"]}_{c}_{cfg["cand"]}_normal',phase=PHASE,block='H',job=j,unit=u,slot='S',seed_slot=f'S{u:02d}',
                            opponent=cfg['base'],color=c,variant=cfg['cand'],mode='normal',seed=s))
    assert len(out)==36==len({x['card_id'] for x in out})
    return out


def build_jobs(ranges,cfg):
    s=ranges[PHASE+'_s'];w=ranges[PHASE+'_u'];assert len(s)==len(w)==UNITS and len(set(s+w))==2*UNITS and UNITS==2*JOBS
    common=dict(phase=PHASE,session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[]
    for j in range(JOBS):
        units=[(u,s[u],w[u]) for u in (2*j,2*j+1)]
        jobs.append(dict(id=f'{PHASE}_{j}',index=j,units=[u for u,_,_ in units],seeds=[dict(unit=u,s=a,u=z) for u,a,z in units],
                         requires=[] if j==0 else [f'{PHASE}_0'],cards=cards(j,units,cfg),**common))
    assert sum(len(x['cards']) for x in jobs)==18*UNITS
    return jobs


def plan():
    b=read(HERE/'g2_seed_binding.json');assert b['status']=='audited_reserved'
    if PHASE=='confirmation':assert sha(HERE/'g2_seed_binding.json')==sha(ROOT/'experiments/2026-12-04_g2-exploration/g2_seed_binding.json')
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    cfg=config();jobs=build_jobs(b['reserved_ranges'],cfg)
    return dict(status=f'prepared_G2_{PHASE}{18*UNITS}',config=cfg,jobs=jobs,matches=18*UNITS,units=UNITS,max_parallel=5,max_retries=2,
        completion_status=f'G2_{PHASE}{18*UNITS}_all_recovered_verified',g2_seed_binding_SHA256=sha(HERE/'g2_seed_binding.json'),g2_config_SHA256=sha(HERE/'g2_config.json'),
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        performance_samples_added=0,criterion=f"analyze.py → experiments/2026-12-03_g2-design/judge.py judge_stage(records, '{PHASE}', config, ...) (design.md section 4, fixed before the first POST)")


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
