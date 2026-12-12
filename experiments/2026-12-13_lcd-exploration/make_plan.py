"""LCD 探索・独立追試のカード（experiments/2026-12-13_lcd-design/design.md 3章、初回POST前に固定）。段階は stage.py。
監査・予約済みのseed（unit u ごとに s_u）だけを使う。unit u は22戦：
- Gブロック20戦：{LC, LCD} × {HS3, HK2, BMR, B26, A25} × {赤, 青}（seed s_u）
- Hブロック2戦：s_u × {赤, 青}、LCDがLCと対戦
job j は unit 2j・2j+1 の44戦。先頭job（<段階>_0）の全回収・検査に合格してから残りを最大5並列。再試行は2jobまで。
前の段階の判定（stage.PREVIOUS）が許す値のときだけ作る。"""
import json
from common import HERE,ROOT,read,sha
from stage import PHASE,UNITS,JOBS,PREVIOUS
BASE='LC'
CAND='LCD'
OPPONENTS=('HS3','HK2','BMR','B26','A25')


def cards(j,units):
    out=[]
    for u,s in units:
        for o in OPPONENTS:
            for c in ('Red','Blue'):
                for v in (BASE,CAND):
                    out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_G_S_{o}_{c}_{v}_normal',phase=PHASE,block='G',job=j,unit=u,slot='S',seed_slot=f'S{u:02d}',
                                    opponent=o,color=c,variant=v,mode='normal',seed=s))
        for c in ('Red','Blue'):
            out.append(dict(card_id=f'{PHASE}_J{j:02d}_U{u:02d}_H_S_{BASE}_{c}_{CAND}_normal',phase=PHASE,block='H',job=j,unit=u,slot='S',seed_slot=f'S{u:02d}',
                            opponent=BASE,color=c,variant=CAND,mode='normal',seed=s))
    assert len(out)==44==len({x['card_id'] for x in out})
    return out


def build_jobs(ranges):
    s=ranges[PHASE];assert len(s)==len(set(s))==UNITS==2*JOBS
    common=dict(phase=PHASE,session_seconds=21600,all_raw_cap_bytes=62914560,output_cap_bytes=61865984,replay_seconds_each=600)
    jobs=[]
    for j in range(JOBS):
        units=[(u,s[u]) for u in (2*j,2*j+1)]
        jobs.append(dict(id=f'{PHASE}_{j}',index=j,units=[u for u,_ in units],seeds=[dict(unit=u,s=a) for u,a in units],
                         requires=[] if j==0 else [f'{PHASE}_0'],cards=cards(j,units),**common))
    assert sum(len(x['cards']) for x in jobs)==22*UNITS
    return jobs


def plan():
    b=read(HERE/'lcd_seed_binding.json');assert b['status']=='audited_reserved'
    if PHASE=='confirmation':assert sha(HERE/'lcd_seed_binding.json')==sha(ROOT/'experiments/2026-12-13_lcd-exploration/lcd_seed_binding.json')
    previous=read(ROOT/PREVIOUS['path']);assert previous[PREVIOUS['field']] in PREVIOUS['allowed'],previous[PREVIOUS['field']]
    jobs=build_jobs(b['reserved_ranges'])
    return dict(status=f'prepared_LCD_{PHASE}{22*UNITS}',base=BASE,cand=CAND,opponents=list(OPPONENTS),jobs=jobs,matches=22*UNITS,units=UNITS,max_parallel=5,max_retries=2,
        completion_status=f'LCD_{PHASE}{22*UNITS}_all_recovered_verified',lcd_seed_binding_SHA256=sha(HERE/'lcd_seed_binding.json'),
        previous_gate=dict(path=PREVIOUS['path'],SHA256=sha(ROOT/PREVIOUS['path']),value=previous[PREVIOUS['field']]),
        performance_samples_added=0,criterion=f"analyze.py → experiments/2026-12-13_lcd-design/judge.py judge_stage(records, '{PHASE}', rows_per_match by factor) (design.md section 3, fixed before the first POST)")


if __name__=='__main__':
    dest=HERE/'plan.json';assert not dest.exists();dest.write_text(json.dumps(plan(),ensure_ascii=False,indent=1)+'\n');print('plan written')
