"""Independent stdlib capture/replay verification; no local pickle/model loads."""
import copy
import itertools
from pathlib import Path
from types import SimpleNamespace
from ammo_core import tree_hash,verify_tree,field,parent_values,verify_intervention
from channel_verify import check_match
from capture_verify import equal_shared
from fallback_verify import read,rows
from snapshot_core import sha_bytes
from logits_check import decode_array,check_hidden_tree,layout,inspect


class Discrete:
    def __init__(self,n):self.n=n


def validate_nn(logits,hidden,observation,config):
    values,logits_sha = decode_array(logits)
    hidden_values,hidden_sha = check_hidden_tree(hidden)
    assert logits['shape'] == [37] and len(hidden_values) == 512
    masks = field(observation,'action_mask')
    # Lossless tree to small mask lists, avoiding NumPy/pickle on the Mac.
    def native(n):
        if n[0] == 'array':
            import struct
            fmt = {'f4':'f','f8':'d','i4':'i','i8':'q','b1':'?','u1':'B'}[n[1][1:]]
            return [v[0] for v in struct.iter_unpack(('<' if n[1][0]=='|' else n[1][0])+fmt,bytes.fromhex(n[3]))]
        if n[0]=='dict':return {k:native(v) for k,v in n[1]}
        if n[0] in ('list','tuple'):return [native(v) for v in n[1]]
        return n[1]
    inputs=dict(parent=[None],enemy=[None]*5,action_mask=native(masks),
        observation_mask={'enemy':native(field(field(observation,'observation_mask'),'enemy'))})
    heads={key:Discrete(n) for key,n in zip(('pitch','shotInterval','shotThreshold','target','turn'),(9,5,6,6,11))}
    mapping=layout(inputs,SimpleNamespace(spaces=[SimpleNamespace(spaces=heads)]),config,['parent','enemy'])
    checked=inspect(values,mapping,hidden_values)
    assert checked['valid']
    return logits_sha,hidden_sha,checked


def check_full_capture(dest,row,condition,config):
    checked=check_match(dest,row)
    manifest=read(Path(dest)/'feedback_capture_manifest.json')
    assert len(manifest['snapshots']) == 1
    entry=manifest['snapshots'][0]
    assert entry['asset']==condition['asset'] and entry['time_s']==condition['capture_time_s']
    blob=(Path(dest)/entry['full_input_file']).read_bytes()
    assert sha_bytes(blob)==entry['full_input_sha256']
    encoded=read(Path(dest)/entry['full_input_file'])
    for name,key in (('observation','observation_sha256'),('hidden_before','hidden_sha256'),
                     ('rng_before','rng_before_sha256'),('rng_after','rng_after_sha256'),
                     ('actual_model_arguments','model_arguments_sha256')):
        assert verify_tree(encoded[name])==entry[key]
    logits_sha,hidden_sha,_=validate_nn(encoded['policy_logits'],encoded['hidden_after'],encoded['observation'],config)
    assert logits_sha==entry['policy_logits_sha256'] and hidden_sha==entry['hidden_after_sha256']
    assert parent_values(encoded['observation'])[17] == condition[row['variant']+'_remaining']
    assert entry['action'] == condition['anchors'][row['variant']]['expected_next_action']
    assert field(encoded['actual_model_arguments'],'seq_len') == ['NoneType',None]
    assert field(encoded['actual_model_arguments'],'mask') == ['NoneType',None]
    checked['ammo_capture']=dict(full_input_bytes_verified=True,actual_logits_hidden_verified=True,snapshots=1)
    return checked


def match_anchor(dest,anchor):
    checked=equal_shared(anchor,dest)
    for a,b in itertools.zip_longest(rows(Path(anchor)/'channel.jsonl.gz'),rows(Path(dest)/'channel.jsonl.gz')):
        assert a is not None and b is not None
        # These guards include raw process UUIDs (target and lastShotTimes keys).
        # Check each guard internally; all normalized physical/NN/RNG streams above
        # and every remaining channel field must reproduce exactly across processes.
        for record in (a,b):
            assert record['physical_state_before_sha256']==record['physical_state_after_sha256']
            record.pop('physical_state_before_sha256');record.pop('physical_state_after_sha256')
        assert a==b, 'channel full replay mismatch'
    return dict(checked,full_channel_stream_equal_except_process_UUID_guard_digests=True,
        physical_guard_internal_equal=True)


def verify_call(dest,entry,encoded,remaining,config):
    dest=Path(dest);result=read(dest/'result.json')
    limits=read(dest/'limits.json')
    assert limits['action_limit_seconds']==3.0 and limits['memory_limit_gib']==7.5
    assert 0 < limits['action_seconds'] < 3.0 and 0 < limits['peak_rss_bytes'] < 7.5*1024**3
    assert limits['model_construction_before_restoring_captured_state']
    assert result['status']=='single_forward_verified' and result['forward_calls']==1
    assert result['snapshot_sha256']==entry['sha256']
    assert result['hidden_before_sha256']==entry['hidden_sha256'] and result['rng_before_sha256']==entry['rng_before_sha256']
    assert verify_tree(result['observation'])==result['observation_sha256']
    assert verify_tree(result['actual_model_arguments'])==result['model_arguments_sha256']
    assert verify_tree(result['rng_after'])==result['rng_after_sha256']
    changed=verify_intervention(encoded['observation'],result['observation'],remaining)
    assert result['parent_remaining']==remaining and result['input_bytes_changed']==changed
    assert result['original_reproduced']==(not changed) and result['non_ammo_inputs_unchanged']
    logits_sha,hidden_sha,validation=validate_nn(result['policy_logits'],result['hidden_after'],result['observation'],config)
    assert result['policy_logits']==read(dest/'raw_logits.json') and result['hidden_after']==read(dest/'raw_hidden.json')
    assert logits_sha==result['policy_logits_sha256'] and hidden_sha==result['hidden_after_sha256']
    assert validation==result['logits_validation']==read(dest/'validation.json')
    actual=copy.deepcopy(result['actual_model_arguments'])
    original_parent=field(field(encoded['actual_model_arguments'],'observation'),'parent')
    parent=field(field(actual,'observation'),'parent')
    assert parent[:3]==original_parent[:3]==['array','<f4',[1,1,30]]
    ab,bb=bytes.fromhex(original_parent[3]),bytes.fromhex(parent[3])
    assert ab[:68]==bb[:68] and ab[72:]==bb[72:]
    parent[3]=original_parent[3]
    assert actual==encoded['actual_model_arguments']
    assert result['performance_samples_added']==0
    if not changed:
        assert result['observation']==encoded['observation'] and result['action']==entry['action']
        assert result['policy_logits']==encoded['policy_logits'] and result['hidden_after']==encoded['hidden_after']
        assert result['rng_after']==encoded['rng_after']
    return result


def verify_condition(dest,sources,condition,config):
    dest=Path(dest)
    labels=('A_original','TF2F_original','TF2F_repeat','TF2F_restored')
    answers={}
    for label in labels:
        mode='A' if label.startswith('A_') else 'TF2F'
        entry,encoded=sources[mode]
        remaining=condition['A_remaining'] if label=='TF2F_restored' else condition[mode+'_remaining']
        answers[label]=verify_call(dest/label,entry,encoded,remaining,config)
    assert answers['TF2F_original']==answers['TF2F_repeat'], 'identical input control failed'
    original,intervention=answers['TF2F_original'],answers['TF2F_restored']
    if condition['A_remaining']==condition['TF2F_remaining']:
        assert original==intervention, 'same ammo control failed'
    return dict(condition=condition['condition'],pair_id=condition['pair_id'],forward_calls=4,
        original_action_hidden_rng_logits_reproduced=True,identical_input_repeat=True,
        non_ammo_inputs_unchanged=True,identical_ammo_control=condition['A_remaining']==condition['TF2F_remaining'],
        sampled_action_changed=original['action']!=intervention['action'],
        policy_logits_changed=original['policy_logits_sha256']!=intervention['policy_logits_sha256'],
        hidden_changed=original['hidden_after_sha256']!=intervention['hidden_after_sha256'],
        original_action=original['action'],restored_action=intervention['action'],A_action=answers['A_original']['action'],
        performance_samples_added=0,causal_scope='one_scalar_one_step_only')
