"""回収した観測/判断を物理traceと照合。シミュレータ等のimportは不要。"""
from collections import Counter
import copy
import gzip
import hashlib
import itertools
import json
import math

from guard_core import Guard, apply_guard


def check_decisions(dest, row):
    manifest=json.loads((dest/'decision_manifest.json').read_text())
    assert manifest['completed'] and manifest['canonicalization_version']==2
    assert manifest['variant']==row['variant']
    counts=Counter();digest=hashlib.sha256();size=0;guard=Guard()
    with gzip.open(dest/'trace.jsonl.gz','rt') as physical, gzip.open(dest/'decisions.jsonl.gz','rb') as decisions:
        previous=json.loads(next(physical))['state']
        for step,(p,line) in enumerate(itertools.zip_longest(physical,decisions),1):
            assert p is not None and line is not None
            frame=json.loads(p);record=json.loads(line)
            assert json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'==line
            digest.update(line);size+=len(line);counts['frames']+=1
            assert record['time']==frame['action_time']==previous['time']
            agents=record['agents']
            own_actions={k:v for k,v in frame['actions'].items() if k.startswith(row['color']+'_') and v is not None}
            assert own_actions=={k:r['applied_action'] for k,r in agents.items()}
            if agents and row['variant']=='B':
                plan=guard.decide([r['observation'] for r in agents.values()],record['time'])
            assert sum(r['reason']=='return_to_escort' for r in agents.values())<=1
            for name,r in agents.items():
                obs=r['observation'];parent=obs['parent'];g=r['gates'];limits=r['gate_limits']
                assert r['time']==obs['time']==record['time'] and r['variant']==row['variant'] and r['deploy_seen']
                assert previous['fighters'][parent]['alive']
                assert obs['mws_count']==len(previous['fighters'][parent]['mws']['track'])
                changed=r['original_action']!=r.get('effective_deploy_action',r['applied_action'])
                assert r['changed']==changed
                if row['variant']=='B':
                    assert r['guard']==plan
                    action,reason=apply_guard(r['original_action'],obs,plan)
                    assert (action,reason)==(r['applied_action'],r['reason'])
                elif row['variant']=='D':
                    expected_action=copy.deepcopy(r['original_action'])
                    requested=expected_action[0]['target']>0
                    if requested:expected_action[0]['shotThreshold']=5
                    assert r['applied_action']==expected_action and r['guard'] is None
                    assert r['reason']==('shot_threshold_max' if requested else 'no_target')
                    if requested:assert limits['shot_threshold']==0.5
                elif row['variant']=='TF1':
                    assert r['original_action']==r['applied_action'] and r['guard'] is None
                    effective=r['effective_deploy_action']
                    expected_action=copy.deepcopy(r['original_action'])
                    expected_action[0]['target']=effective[0]['target']
                    assert expected_action==effective
                    assert r['reason']==('target_fallback' if changed else 'baseline')
                else:
                    assert not changed and r['guard'] is None
                    assert r['reason']==('baseline' if row['variant']=='A' else 'evasion_off')
                action=r.get('effective_deploy_action',r['applied_action'])[0]
                for key,value in action.items():assert obs['action_mask'][0][key][value]>0
                target=action['target']-1;tracks=obs['enemy_tracks']
                assert r['selected_target']==(tracks[target] if 0<=target<len(tracks) else None)
                assert g['target_requested']==(target>=0)
                expected=['flying_missiles','target_requested','fire_accepted']
                if g['target_requested']:
                    expected+=['track_available'];assert g['track_available']==(target<len(tracks))
                    if g['track_available']:
                        expected+=['launchable']
                        if g['launchable']:
                            expected+=['simultaneous_ok']
                            assert g['simultaneous_ok']==(g['flying_missiles']<limits['max_simultaneous'])
                            if g['simultaneous_ok']:
                                expected+=['r_norm','range_ok']
                                assert math.isfinite(g['r_norm']) and g['range_ok']==(g['r_norm']<=limits['shot_threshold'])
                                if g['range_ok']:
                                    expected+=['elapsed_since_shot','interval_ok']
                                    assert g['interval_ok']==(g['elapsed_since_shot']>=limits['shot_interval'])
                assert set(g)==set(expected)
                assert g['fire_accepted']==all(g.get(k,False) for k in ('target_requested','track_available','launchable','simultaneous_ok','range_ok','interval_ok'))
                assert set(r['not_evaluated_gates'])==set(('target_requested','track_available','launchable','simultaneous_ok','r_norm','range_ok','elapsed_since_shot','interval_ok'))-set(g)
                command=frame['state']['decisions'][name][parent]
                assert command['Fire'][0]==g['fire_accepted']
                if g['fire_accepted']:assert command['Fire'][1]['truth']==r['selected_target']['truth']
                expected_mode='Az_NED' if obs['mws_count']>0 and row['variant']!='C' else 'Az_BODY'
                assert command['Horizontal'][0]==expected_mode
                counts['policy_calls']+=1;counts['changed_actions']+=changed
                counts['fire_commands']+=g['fire_accepted']
                counts['return_actions']+=r['reason']=='return_to_escort'
                counts['mws_priority_actions']+=r['reason']=='mws_priority'
                counts['warning_actions']+=obs['mws_count']>0
            previous=frame['state']
    for k in ('frames','policy_calls','changed_actions','return_actions','mws_priority_actions'):
        assert counts[k]==manifest[k],(k,counts[k],manifest[k])
    assert counts['frames']==row['trace']['steps']
    assert digest.hexdigest()==manifest['sha256'] and size==manifest['uncompressed_bytes'] and size<=128*1024**2
    return dict(counts)
