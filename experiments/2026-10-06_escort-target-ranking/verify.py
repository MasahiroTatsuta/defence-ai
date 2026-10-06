"""Independent arithmetic and control checks for this read-only design probe."""
from collections import Counter
from pathlib import Path
import ast
import copy
import csv
import hashlib
import json
import math
from selection_probe import choose

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def main():
    analysis=read(HERE/'analysis.json');counts=read(HERE/'match_counts.json')
    sources=read(HERE/'source_verification.json')
    for n,v in sources['source_files'].items():
        p=ROOT/n;assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
    with (HERE/'fireable_decisions.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    groups={}
    for variant in ('A','TF2F'):
        for opponent in ('H4','BenchMark'):
            subset=[r for r in rows if (r['variant'],r['opponent'])==(variant,opponent)]
            derived=Counter()
            for r in counts:
                if (r['variant'],r['opponent'])==(variant,opponent):derived.update(r['counts'])
            saved=next(g for g in analysis['groups'] if (g['variant'],g['opponent'])==(variant,opponent))
            assert dict(derived)=={k:v for k,v in saved.items() if k not in ('variant','opponent')}
            assert len(subset)==saved['original_fireable'] and sum(r['changed']=='True' for r in subset)==saved['ranking_changes']
            assert sum(len(ast.literal_eval(r['eligible_targets']))>=2 for r in subset)==saved['multiple_eligible']
            groups[(variant,opponent)]=saved
    changed=read(HERE/'changed_inputs.json')
    assert len(changed)==sum(g['ranking_changes'] for g in analysis['groups'])==analysis['changed_inputs_saved']
    for case in changed:
        m,o=case['measurement'],case['observation'];original=copy.deepcopy([m,o])
        assert digest([m,o])==case['event']['input_sha256']
        assert all(c['all_pass']==all(c['gates'].values()) for c in m['candidates'])
        escorts=[f for f in o['friends'].values() if f['initial_missiles']==0];assert len(escorts)==1 and escorts[0]['alive']
        e=escorts[0]['pos'];eligible=[c for c in m['candidates'] if c['all_pass']]
        distances={c['action_target']:sum((o['enemy_tracks'][c['index']]['pos'][i]-e[i])**2 for i in range(3)) for c in eligible}
        winner=min(eligible,key=lambda c:(distances[c['action_target']],c['r_norm'],c['index']))
        assert winner['action_target']==case['result']['chosen_target']==case['event']['proposed_target']
        assert math.isclose(math.sqrt(distances[winner['action_target']]),case['event']['proposed_escort_distance_m'],rel_tol=1e-14)
        assert choose(m,o)==case['result'] and [m,o]==original
        # Opaque labels replace every enemy identity; targeting must not infer roles from names.
        renamed_m,renamed_o=copy.deepcopy([m,o])
        for c,t in zip(renamed_m['candidates'],renamed_o['enemy_tracks']):
            c['target_truth']=t['truth']='opaque-observed-id-'+str(c['index'])
        assert choose(renamed_m,renamed_o)==case['result']
    cases=read(HERE/'diagnostic_cases.json');pool=read(HERE/'diagnostic_case_pool.json')
    assert len(cases)==6 and not analysis['missing_case_categories']
    for case in cases:
        candidates=[c for c in pool if c['category']==case['category']]
        assert case==min(candidates,key=lambda c:(c['seed'],c['color'],c['opponent'],c['time_s'],c['asset']))
        assert case['variant']=='A' and choose(case['measurement'],case['observation'])==case['result']
        assert 'score' not in case and 'outcome' not in case
    # Nontrivial controls: a closer observed alternative cannot create a shot when the original NN instruction failed.
    m,o=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']]);selected=next(c for c in m['candidates'] if c['selected'])
    selected['all_pass']=False;assert not choose(m,o)['trigger'] and choose(m,o)['chosen_target'] is None
    m,o=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']]);m['requested_index']=-1
    assert not choose(m,o)['trigger'] and choose(m,o)['chosen_target'] is None
    m,o=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']])
    next(f for f in o['friends'].values() if f['initial_missiles']==0)['alive']=False
    assert choose(m,o)['reason']=='escort_dead' and choose(m,o)['chosen_target'] is None
    m,o=copy.deepcopy([changed[0]['measurement'],changed[0]['observation']]);c=next(c for c in m['candidates'] if c['all_pass'])
    o['enemy_tracks'][c['index']]['pos'][0]=float('nan')
    try:choose(m,o)
    except ValueError:pass
    else:raise AssertionError('invalid actor geometry accepted')
    assert analysis['performance_samples_added']==analysis['new_matches_started']==analysis['new_forwards_started']==0
    assert analysis['selection_status']=='no_candidate_selected'
    plan=read(HERE/'validation_plan.json')
    assert plan['design_sha256']==sha(HERE/'design.json') and plan['diagnostic_cases_sha256']==sha(HERE/'diagnostic_cases.json')
    assert [s['planned_matches'] for s in plan['stages']]==[8,8,160]
    assert sum(s['planned_matches'] for s in plan['stages'])==plan['total_planned_before_independent_confirmation']==176
    assert len(plan['stages'][0]['conditions'])==len(plan['stages'][1]['conditions'])==4
    cards=plan['stages'][2]['cards'];assert len(cards)==len({(c['seed'],c['color'],c['opponent'],c['variant']) for c in cards})==160
    assert {c['seed'] for c in cards}==set(range(26100610,26100630))
    assert {c['seed'] for c in cards}.isdisjoint({r['seed'] for r in counts})
    assert all(sum(c['variant']=='A' for c in cards if c['seed']==s)==4 and sum(c['variant']=='EP1' for c in cards if c['seed']==s)==4 for s in range(26100610,26100630))
    assert plan['limits']['action_seconds']==3.0 and plan['limits']['memory_gib']==7.5
    assert plan['new_matches_started']==plan['new_forwards_started']==plan['manual_POST_count']==0
    for file in ('analyze.py','selection_probe.py','verify.py'):ast.parse((HERE/file).read_text())
    files=['analysis.json','match_counts.json','changed_inputs.json','diagnostic_cases.json','diagnostic_case_pool.json',
        'fireable_decisions.csv','source_verification.json','design.json','validation_plan.json','analyze.py','selection_probe.py','verify.py']
    answer=dict(status='passed',source_files_rehashed=len(sources['source_files']),existing_matches=160,
        csv_decisions_rechecked=len(rows),changed_inputs_recomputed=len(changed),independent_squared_distance_winners_equal=True,
        inputs_not_mutated=True,enemy_role_names_not_used=True,invalid_original_and_target_zero_create_no_shot=True,
        dead_escort_disables_override=True,nonfinite_observed_position_rejected=True,
        six_cases_selected_by_identity_not_outcome=True,performance_samples_added=0,new_matches_started=0,new_forwards_started=0,
        actual_agent_or_simulator_executed=False,files_sha256={n:sha(HERE/n) for n in files})
    (HERE/'verification.json').write_text(json.dumps(answer,ensure_ascii=False,indent=2)+'\n')
    print('独立検算合格: 原票SHA、全CSV件数、194変更の距離順位・入力不変・名前不使用、6条件/失敗ゲート対照。')

if __name__=='__main__':main()
