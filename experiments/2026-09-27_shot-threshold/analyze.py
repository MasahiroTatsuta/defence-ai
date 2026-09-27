"""既存4条件の診断記述のみ。同条件反復を独立標本とせずSE/採用判定なし。"""
from collections import Counter
import math


def analyze(state,spec):
    expected={(v,s,c,r) for v in ('A','D') for s in spec['seeds'] for c in ('Red','Blue') for r in (0,1)}
    keys=[(r['variant'],r['seed'],r['color'],r['repeat']) for r in state['matches']]
    assert len(keys)==len(set(keys)) and set(keys)<=expected
    assert all(math.isfinite(r['score']) and 0<=r['score']<=1 for r in state['matches'])
    complete=(set(keys)==expected and state['status']=='shot_complete_pending_recovery' and state['error_matches']==0
        and state.get('baseline_checks')==[True]*8 and len(state.get('reproducibility',[]))==8
        and all(p['matched'] for p in state['reproducibility']) and len(state.get('initial_pairs',[]))==8
        and all(p['matched'] for p in state['initial_pairs']))
    report=dict(complete=complete,completed_matches=len(keys),planned_matches=16,groups={},
        decision='diagnostic_only_pending_recovery' if complete else 'pending',
        note='既存4条件×2案×2反復。記述はrepeat=0のみ。SE/性能採否/過去試合との合算なし。')
    if not complete:return report
    for v in ('A','D'):
        rows=[r for r in state['matches'] if r['variant']==v and r['repeat']==0]
        report['groups'][v]=dict(unique_conditions=4,outcomes=dict(Counter(r['outcome'] for r in rows)),
            descriptive_mean=sum(r['score'] for r in rows)/4,
            fire_commands=sum(r['own_fire_commands'] for r in rows),missiles_fired=sum(r['own_missiles_fired'] for r in rows),
            remaining_missiles_alive=sum(r['own_remaining_missiles_alive'] for r in rows),
            fighter_losses=sum(4-r['own_fighters_alive'] for r in rows),escort_losses=sum(not r['own_escort_alive'] for r in rows),
            changed_actions=sum(r['decision']['changed_actions'] for r in rows))
    report['candidate_action_exercised']=report['groups']['D']['changed_actions']>0
    return report
