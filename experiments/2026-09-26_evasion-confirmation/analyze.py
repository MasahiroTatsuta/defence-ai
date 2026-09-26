"""20 seedを独立単位に、赤青平均の対応差とSEを集計。標準ライブラリのみ。"""
import math
import statistics
from collections import Counter


def estimate(values):
    return dict(n=len(values),mean=statistics.mean(values) if values else None,
        se=statistics.stdev(values)/math.sqrt(len(values)) if len(values)>1 else None)


def analyze(state,spec):
    expected={(v,s,c) for s in spec['seeds'] for c in ('Red','Blue') for v in ('A','C')}
    grid={}
    for row in state['matches']:
        if row['phase']=='anchor':continue
        assert row['phase']=='evaluation'
        key=(row['variant'],row['seed'],row['color'])
        assert key in expected and key not in grid,'unknown or duplicate evaluation condition'
        assert math.isfinite(row['score']) and 0<=row['score']<=1
        assert row['outcome'] in ('win','loss','draw')
        assert isinstance(row['own_escort_alive'],bool) and row['own_fighters_alive'] in range(5)
        grid[key]=row
    pair_keys={(p['seed'],p['color']) for p in state.get('paired_checks',[]) if p['matched'] is True}
    complete=(set(grid)==expected and pair_keys=={(s,c) for _,s,c in expected} and len(state.get('paired_checks',[]))==40
        and sum(r['phase']=='anchor' for r in state['matches'])==4
        and state['error_matches']==0 and len(state.get('anchor_checks',[]))==4
        and all(state['anchor_checks']) and state['status']=='evasion_complete_pending_recovery')
    report=dict(complete=complete,evaluation_matches=len(grid),planned_evaluation_matches=len(expected),
        independent_seed_units=len(spec['seeds']),groups={},primary=dict(decision='pending'))
    if not complete:return report
    for v in ('A','C'):
        rows=[grid[v,s,c] for s in spec['seeds'] for c in ('Red','Blue')]
        means=[statistics.mean(grid[v,s,c]['score'] for c in ('Red','Blue')) for s in spec['seeds']]
        report['groups'][v]=dict(**estimate(means),matches=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows)),
            escort_losses=sum(not r['own_escort_alive'] for r in rows),fighter_losses=sum(4-r['own_fighters_alive'] for r in rows))
    sides={c:estimate([grid['C',s,c]['score']-grid['A',s,c]['score'] for s in spec['seeds']]) for c in ('Red','Blue')}
    differences=[statistics.mean(grid['C',s,c]['score']-grid['A',s,c]['score'] for c in ('Red','Blue')) for s in spec['seeds']]
    primary=estimate(differences);delta,se=primary['mean'],primary['se']
    side_flags=[c for c,r in sides.items() if r['se']>0 and r['mean']<=-2*r['se']]
    decision='inconclusive'
    if se==0 or any(r['se']==0 and r['mean']<0 for r in sides.values()):decision='pending_zero_se'
    elif delta>0 and delta>=2*se:decision='candidate_pending_recovery' if not side_flags else 'pending_side_regression'
    elif delta<0 and delta<=-2*se:decision='worse'
    report['primary']=dict(**primary,delta_over_se=delta/se if se>0 else None,decision=decision,
        side_regression_flags=side_flags,seed_differences=dict(zip(map(str,spec['seeds']),differences)))
    report['side_differences']=sides
    report['note']='A/Cは同seed・同陣営の対応比較。赤青をseed内で平均し20単位の標本SE。4再現戦は除外。回収前の自動採用なし。'
    return report
