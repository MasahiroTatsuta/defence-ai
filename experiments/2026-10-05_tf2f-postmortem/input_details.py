"""Identify next-step input deltas and physical loss times on recorded trajectories."""
from collections import Counter
import analyze as a


def main():
    matches,_=a.load();paths={(r['seed'],r['color'],r['opponent'],r['variant']):(r,p) for r,p in matches}
    analysis=a.read(a.HERE/'analysis.json');a.pin(a.HERE/'analysis.json')
    detail=[];losses=[];feature_counts=Counter();block_counts=Counter();actor_missing=[]
    for pair in analysis['pairs']:
        key=(pair['seed'],pair['color'],pair['opponent']);first=pair['first_change_s']
        changed={e['asset'] for e in analysis['events'] if e['pair_id']==pair['pair_id'] and e['time_s']==first}
        frames=[]
        for mode in ('A','TF2F'):
            row,path=paths[(*key,mode)]
            a.pin(path/'decisions.jsonl.gz',row['files_sha256']['decisions.jsonl.gz'])
            frame=next((f for f in a.rows(path/'decisions.jsonl.gz') if first is not None and f['time']==first+3),None)
            frames.append({r['observation']['parent']:r for r in frame['agents'].values()} if frame else {})
            a.pin(path/'trace.jsonl.gz',row['files_sha256']['trace.jsonl.gz'])
            was_alive={};own_losses=[];enemy_losses=[]
            for f in a.rows(path/'trace.jsonl.gz'):
                state=f['state']
                for asset,fighter in state['fighters'].items():
                    alive=fighter['alive']
                    if was_alive.get(asset,False) and not alive:
                        loss=dict(pair_id=pair['pair_id'],seed=pair['seed'],color=pair['color'],opponent=pair['opponent'],
                            variant=mode,asset=asset,time_s=state['time'],own=fighter['team']==pair['color'],
                            escort=a.legacy.escort(asset),cause_known=False)
                        losses.append(loss);(own_losses if loss['own'] else enemy_losses).append(loss)
                    was_alive[asset]=alive
            pair[mode+'_own_escort_loss_s']=next((l['time_s'] for l in own_losses if l['escort']),None)
            pair[mode+'_enemy_escort_loss_s']=next((l['time_s'] for l in enemy_losses if l['escort']),None)
        for asset in sorted(changed):
            if asset not in frames[0] or asset not in frames[1]:
                actor_missing.append(dict(pair_id=pair['pair_id'],asset=asset,next_time_s=first+3,
                    available_A=asset in frames[0],available_TF2F=asset in frames[1]));continue
            da,db=frames[0][asset],frames[1][asset];oa,ob=da['observation'],db['observation']
            pa,pb=oa['parent_features'][0],ob['parent_features'][0]
            indices=[i for i,(x,y) in enumerate(zip(pa,pb)) if x!=y]
            blocks=[k for k in oa.keys() | ob.keys() if oa.get(k)!=ob.get(k)]
            masks=[k for k in oa['observation_mask'].keys() | ob['observation_mask'].keys()
                   if oa['observation_mask'].get(k)!=ob['observation_mask'].get(k)]
            feature_counts.update(indices);block_counts.update(blocks)
            detail.append(dict(pair_id=pair['pair_id'],seed=pair['seed'],color=pair['color'],opponent=pair['opponent'],asset=asset,
                time_s=first+3,parent_changed_indices=indices,A_parent=pa,TF2F_parent=pb,observation_blocks=sorted(blocks),
                observation_mask_blocks=sorted(masks),A_friend_missile_mask=oa['observation_mask']['friend_missile'],
                TF2F_friend_missile_mask=ob['observation_mask']['friend_missile'],A_action=da['original_action'],TF2F_action=db['original_action']))
        if (pair['pair_id']+1)%8==0:print('入力内訳・生存原票:',pair['pair_id']+1,'/80',flush=True)
    # Pin evaluated source/config that maps parent feature17 to remaining missiles.
    first_report=a.read(a.CAMPAIGN/'job04/recovery_report.json');run=a.CAMPAIGN/'job04/recovered/files'/first_report['run_id']
    inv=a.read(a.CAMPAIGN/'job04/recovered/inventory.json')
    for n in ('agent_config.json','R8ContestPyAgentSample01.py'):
        rel=first_report['run_id']+'/payload/eval/SubmissionAgent/'+n;a.pin(run/'payload/eval/SubmissionAgent'/n,inv[rel]['sha256'])
    config=a.read(run/'payload/eval/SubmissionAgent/agent_config.json')
    assert config['use_parent_last_action'] and not config['use_virtual_simulator']
    assert all(config[k] for k in ('use_friend_position','use_friend_velocity','use_friend_initial_num_missile','use_friend_current_num_missile'))
    feature17=9+3+4+1;assert feature17==17
    result=dict(status='recorded_input_and_loss_details_only',new_matches=0,performance_samples_added=0,
        remaining_missile_parent_index=feature17,feature_difference_counts=dict(feature_counts),
        observation_block_counts=dict(block_counts),next_changed_actor_count=len(detail),unobserved_next_actors=actor_missing,
        detailed_next_inputs=detail,pairs_with_loss_times=analysis['pairs'],losses=losses,
        caveats=['Loss time is first 3s sample with alive=false, not exact event time or cause.',
        'Absent loss within an ended trajectory is not future survival.',
        'NN observation excerpts omit some missile/enemy features; no claim of full-input equality.'])
    a.save('input_details.json',result);a.csv_save('losses.csv',losses)
    a.save('input_sources.json',dict(files=a.legacy.SOURCES,implementation_sha256=a.sha(a.HERE/'input_details.py'),local_nn_simulator_started=False))
    print(dict(feature_difference_counts=dict(feature_counts),observation_block_counts=dict(block_counts),
        next_changed_actors=len(detail),missing=actor_missing))


if __name__=='__main__':main()
