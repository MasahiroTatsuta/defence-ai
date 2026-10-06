"""EP1 geometry probe for saved Actor observations. Never installed into an Agent."""
import math

def vector(value):
    if not isinstance(value,list) or len(value)!=3 or not all(type(x) in (int,float) and math.isfinite(x) for x in value):
        raise ValueError('missing or nonfinite observed position')
    return value

def choose(measurement,observation):
    candidates=measurement['candidates']
    selected=next((c for c in candidates if c['selected']),None)
    trigger=measurement['requested_index']>=0 and selected is not None and selected['all_pass'] is True
    result=dict(trigger=trigger,eligible_targets=[],chosen_target=None,changed=False,geometry=[],reason='original_not_fireable')
    if not trigger:return result
    escorts=[f for f in observation['friends'].values() if f['initial_missiles']==0]
    if len(escorts)!=1:raise ValueError('missing or ambiguous friendly escort')
    if not escorts[0]['alive']:return dict(result,reason='escort_dead')
    pos=vector(escorts[0]['pos'])
    tracks=observation['enemy_tracks']
    if len(tracks)!=len(candidates):raise ValueError('track/candidate shape mismatch')
    eligible=[c for c in candidates if c['all_pass'] is True]
    for c in eligible:
        track=tracks[c['index']]
        if track['truth']!=c['target_truth']:raise ValueError('track/candidate identity mismatch')
        if not math.isfinite(c['r_norm']):raise ValueError('nonfinite raw range')
        distance=math.dist(vector(track['pos']),pos)
        if not math.isfinite(distance):raise ValueError('nonfinite target distance')
        result['geometry'].append(dict(index=c['index'],action_target=c['action_target'],
            distance_m=distance,r_norm=c['r_norm'],selected=c['selected']))
    winner=min(result['geometry'],key=lambda c:(c['distance_m'],c['r_norm'],c['index']))
    result.update(eligible_targets=[c['action_target'] for c in eligible],chosen_target=winner['action_target'],
        changed=winner['action_target']!=selected['action_target'],reason='escort_priority' if winner['action_target']!=selected['action_target'] else 'original_already_nearest')
    return result
