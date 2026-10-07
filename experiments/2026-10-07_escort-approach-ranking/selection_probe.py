"""EP2: closing-only escort-distance rank on recorded Actor observations.

Pure diagnostic probe, not installed in any Agent. Original valid NN shot is
required; an empty closing subset preserves that NN action, never suppresses it.
"""
import math


def vector(v):
    if not isinstance(v,list) or len(v)!=3 or not all(type(x) in (int,float) and math.isfinite(x) for x in v):
        raise ValueError('missing/nonfinite observed motion vector')
    return v


def choose(measurement, observation):
    candidates=measurement['candidates']
    selected=next((c for c in candidates if c['selected']),None)
    trigger=measurement['requested_index']>=0 and selected is not None and selected['all_pass'] is True
    result=dict(trigger=trigger,eligible_targets=[],chosen_target=None,changed=False,geometry=[],reason='original_not_fireable')
    if not trigger:return result
    escorts=[f for f in observation['friends'].values() if f['initial_missiles']==0]
    if len(escorts)!=1:raise ValueError('missing/ambiguous friendly escort')
    if not escorts[0]['alive']:return dict(result,reason='escort_dead')
    pos=vector(escorts[0]['pos']);vel=vector(escorts[0]['vel'])
    tracks=observation['enemy_tracks']
    if len(tracks)!=len(candidates):raise ValueError('track/candidate shape mismatch')
    for c in candidates:
        if c['all_pass'] is not True:continue
        track=tracks[c['index']]
        if track['truth']!=c['target_truth']:raise ValueError('track/candidate identity mismatch')
        if not math.isfinite(c['r_norm']):raise ValueError('nonfinite raw range')
        tp=vector(track['pos']);tv=vector(track['vel'])
        distance=math.dist(tp,pos)
        if not math.isfinite(distance) or distance<=0:raise ValueError('invalid escort/track distance')
        dot=sum((tp[i]-pos[i])*(tv[i]-vel[i]) for i in range(3))
        rate=dot/distance
        if not math.isfinite(rate):raise ValueError('nonfinite observed range rate')
        result['geometry'].append(dict(index=c['index'],action_target=c['action_target'],
            distance_m=distance,range_rate_mps=rate,closing=dot<0,r_norm=c['r_norm'],selected=c['selected']))
    eligible=[c for c in result['geometry'] if c['closing']]
    if not eligible:return dict(result,reason='no_closing_eligible_preserve_original')
    winner=min(eligible,key=lambda c:(c['distance_m'],c['r_norm'],c['index']))
    result.update(eligible_targets=[c['action_target'] for c in eligible],chosen_target=winner['action_target'],
        changed=winner['action_target']!=selected['action_target'],
        reason='closing_escort_priority' if winner['action_target']!=selected['action_target'] else 'original_already_nearest_closing')
    return result
