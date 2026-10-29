"""実windowへ投入する人工境界教師。実対戦票は上書きせず診断専用と明記。"""
import copy
from src.official_terminal_score import score_terminal, TEAMS
from src.terminal_teacher_raw import connect, digest

CASES=('winner_multihit_positive','winner_multihit_negative','loser_multihit','zero_shots','timeup')

def teacher_probe(original,player,case):
    if case not in CASES:raise ValueError('unknown boundary case')
    r=copy.deepcopy(original);team=r['player_teams'][str(player)];other=next(t for t in TEAMS if t!=team)
    winner=other if case=='winner_multihit_negative' else team
    shots={t:1 for t in TEAMS};hits={t:0 for t in TEAMS}
    hits[winner]=3 if case.startswith('winner_multihit') else 1
    if case=='loser_multihit':hits[other]=3
    if case=='zero_shots':shots={t:0 for t in TEAMS};hits={t:0 for t in TEAMS}
    if case=='timeup':winner='';reason='TIMEUP'
    else:reason='ELIMINATION'
    for t in TEAMS:
        left=shots[t]
        for f in r['final_fighters'].values():
            if f['team']!=t:continue
            take=min(left,f['initial_missiles']);f['remaining_missiles']=f['initial_missiles']-take;left-=take
        if left:raise ValueError('synthetic inventory unavailable')
    r['remaining_missiles']={t:sum(f['remaining_missiles'] for f in r['final_fighters'].values() if f['team']==t) for t in TEAMS}
    r.update(launched_missiles=shots,hit_counts=hits,raw_winner=winner)
    r['legacy_outcome']={p:0 if not winner else 1 if t==winner else -1 for p,t in r['player_teams'].items()}
    r['official']=score_terminal(winner=winner or 'Draw',end_reason=reason,spent_time=600.,hit_counts=hits,launched_missiles=shots,error=False)
    r['candidate_utility_by_player']={p:r['official']['utilities'][t] for p,t in r['player_teams'].items()}
    episode=dict(outcome=r['legacy_outcome'],score=r['legacy_manager_score'])
    result,receipt=connect(episode,r,'O1_raw')
    return {int(p):v for p,v in result['outcome'].items()},dict(case=case,synthetic_teacher_only=True,
        actual_game_score=False,original_probe_digest=digest(original),synthetic_probe=r,
        synthetic_probe_digest=digest(r),teacher_receipt=receipt)
