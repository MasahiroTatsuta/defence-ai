"""Independent lossless evidence checks; standard library only on the Mac."""
import copy
from pathlib import Path
from types import SimpleNamespace
from ammo_core import field,tree_hash,verify_tree,parent_values,verify_intervention
from logits_check import decode_array,check_hidden_tree,layout,inspect
import json

class Discrete:
    def __init__(self,n):self.n=n

def read(path):return json.loads(Path(path).read_text())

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


def verify_data(result,before,actual,entry,encoded,remaining,config):
    assert result['status']=='single_forward_recorded' and result['forward_calls']==1
    assert result['snapshot_sha256']==before['source_snapshot_sha256']==entry['sha256']
    assert before['asset']==entry['asset'] and before['time_s']==entry['time_s']
    assert before['model_config']==config
    assert before['hidden']==encoded['hidden_before'] and verify_tree(before['hidden'])==entry['hidden_sha256']
    assert before['rng_before']==encoded['rng_before'] and verify_tree(before['rng_before'])==entry['rng_before_sha256']
    assert field(before['step_arguments'],'agent')==['str',entry['agent']]
    assert field(before['step_arguments'],'done')==['bool',False]
    verify_tree(before['step_arguments'])
    assert before['observation']==result['observation']
    assert verify_tree(result['observation'])==result['observation_sha256']
    changed=verify_intervention(encoded['observation'],result['observation'],remaining)
    assert result['input_bytes_changed']==changed and result['parent_remaining']==remaining
    assert result['hidden_before_sha256']==entry['hidden_sha256'] and result['rng_before_sha256']==entry['rng_before_sha256']
    assert result['non_ammo_inputs_unchanged'] and result['non_ammo_actual_model_arguments_unchanged']
    assert actual==result['actual_model_arguments'] and verify_tree(actual)==result['model_arguments_sha256']
    restored=copy.deepcopy(actual)
    a=field(field(encoded['actual_model_arguments'],'observation'),'parent')
    b=field(field(restored,'observation'),'parent')
    assert a[:3]==b[:3]==['array','<f4',[1,1,30]]
    ab,bb=bytes.fromhex(a[3]),bytes.fromhex(b[3])
    assert ab[:68]==bb[:68] and ab[72:]==bb[72:]
    b[3]=a[3]
    assert restored==encoded['actual_model_arguments']
    logits_sha,hidden_sha,checked=validate_nn(result['policy_logits'],result['hidden_after'],result['observation'],config)
    assert logits_sha==result['policy_logits_sha256'] and hidden_sha==result['hidden_after_sha256']
    assert checked==result['logits_validation']
    assert verify_tree(result['rng_after'])==result['rng_after_sha256']
    original_checks=dict(action=result['action']==entry['action'],hidden=result['hidden_after']==encoded['hidden_after'],
        rng=result['rng_after']==encoded['rng_after'],logits=result['policy_logits']==encoded['policy_logits'],
        model_arguments=actual==encoded['actual_model_arguments'],observation=result['observation']==encoded['observation'])
    assert original_checks==result['original_checks'] and result['original_reproduced']==all(original_checks.values())
    assert result['performance_samples_added']==0
    action=before['action_space']
    assert action['kind']=='Tuple' and len(action['spaces'])==1
    heads=action['spaces'][0]
    assert heads['kind']=='Dict' and [k for k,_ in heads['spaces']]==['pitch','shotInterval','shotThreshold','target','turn']
    assert [v['n'] for _,v in heads['spaces']]==[9,5,6,6,11]
    assert all(v['kind']=='Discrete' and v['start']==0 for _,v in heads['spaces'])
    assert len(result['action'])==1 and set(result['action'][0])=={k for k,_ in heads['spaces']}
    assert all(type(result['action'][0][k]) is int and 0<=result['action'][0][k]<v['n'] for k,v in heads['spaces'])
    return result


def verify_call(dest,pin,remaining,config,identity,weight_sha256,monitored,strict):
    dest=Path(dest);entry=pin['entry']
    result=read(dest/'result.json');encoded=pin['encoded']
    answer=verify_data(result,read(dest/'before.json'),read(dest/'actual_model_arguments.json'),entry,encoded,remaining,config)
    assert result['policy_logits']==read(dest/'raw_logits.json') and result['hidden_after']==read(dest/'raw_hidden.json')
    assert result['logits_validation']==read(dest/'validation.json')
    limits=read(dest/'limits.json')
    assert limits['action_limit_seconds']==3.0 and limits['memory_limit_gib']==7.5
    assert 0<limits['action_seconds']<3 and 0<limits['peak_rss_bytes']<7.5*1024**3
    assert limits['model_construction_before_restoring_captured_state']
    cpu=read(dest/'cpu_identity.json');assert cpu==identity
    assert cpu['torch_threads']==1 and cpu['deterministic_algorithms'] and len(cpu['cpu_affinity'])<=4
    context=read(dest/'context.json')
    assert context['monitored']==monitored and context['strict']==strict and context['source_sha256']==entry['sha256']
    assert context['fixed_weight_sha256']==weight_sha256 and context['standalone_policy_sha256']==pin['standalone_policy_sha256']
    assert context['parent_pid']==pin['notebook_parent_pid']
    assert context['restore']==(str(remaining) if strict and pin.get('restored_label') else '-')
    monitor=read(dest/'monitor.json')
    assert monitor['enabled']==monitored and monitor['checks']==([result['logits_validation']] if monitored else [])
    if strict and not result['input_bytes_changed']:assert result['original_reproduced']
    assert not (dest/'exception.json').exists()
    return answer


def diagnostic_results(dest,pins,config,identity,weight_sha256):
    from evidence_core import diagnostic_gate
    dest=Path(dest);rows={}
    for label,pin in pins.items():
        rows[label]={}
        for tag in ('original','repeat','monitored','monitored_repeat'):
            rows[label][tag]=verify_call(dest/label/tag,pin,pin['native_remaining'],config,identity,weight_sha256,
                tag.startswith('monitored'),False)
    return rows,diagnostic_gate(rows)


def resume_condition(dest,pins,condition,config,identity,weight_sha256):
    results={}
    for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored'):
        mode='A' if label.startswith('A_') else 'TF2F'
        pin=dict(pins[mode],restored_label=label=='TF2F_restored')
        remaining=condition['A_remaining'] if label=='TF2F_restored' else pin['native_remaining']
        results[label]=verify_call(Path(dest)/label,pin,remaining,config,identity,weight_sha256,False,True)
    assert results['TF2F_original']==results['TF2F_repeat']
    original,restored=results['TF2F_original'],results['TF2F_restored']
    if condition['A_remaining']==condition['TF2F_remaining']:assert original==restored
    return dict(condition=condition['condition'],forward_calls=4,original_exact=True,repeat_equal=True,
        non_ammo_inputs_and_starting_hidden_RNG_preserved=True,
        identical_ammo_control=condition['A_remaining']==condition['TF2F_remaining'],
        sampled_action_changed=original['action']!=restored['action'],policy_logits_changed=original['policy_logits']!=restored['policy_logits'],
        hidden_changed=original['hidden_after']!=restored['hidden_after'],
        original_action=original['action'],restored_action=restored['action'],A_action=results['A_original']['action'],
        performance_samples_added=0,causal_scope='one_scalar_one_step_only')
